"""Live QuantumGuard CNSA 2.0 Fire-Control Launch Bus Adapter (QEMWS v3.1).

Replaces simulated HKDF key derivation with REAL FIPS 203/204 + RFC 10024
cryptographic transport from ``quantumguard-cnsa2`` (>= 0.2.0, OpenSSL 4.0):
- Warm-standby handshake: ``SecP384r1MLKEM1024`` + mutual ``ML-DSA-87`` auth
  bound via ``HKDF-SHA384`` into direction-separated ``AES-256-GCM`` keys.
- Steady-state launch packets: compact binary ``QGF3`` frames encrypted and
  authenticated via ``AES256GCMChannel`` (strict monotonic nonce + epoch checks).
- Audited attestation mode: optional per-engagement ``ML-DSA-87`` signature
  (4,627 B) over the full wire frame.
- Zero mocks, zero silent fallback to simulated HKDF.
"""

from __future__ import annotations

import hashlib
import math
import struct
import time
from typing import Any

import cryptography
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.bindings.openssl import binding

import quantumguard
from quantumguard.crypto_core import (
    AES256GCMChannel,
    CNSA2_SUITE_PQC_ONLY,
    CryptoEngineError,
    HybridEphemeralInitiator,
    IdentityKeyPair,
    MLDSA87_SIG_BYTES,
    derive_hybrid_session_keys,
    responder_encapsulate_hybrid,
)

WIRE_MAGIC = b"QGF3"
FLAG_AEAD_ONLY = 0x00
FLAG_MLDSA87_ATTESTED = 0x01

_HDR_STRUCT = struct.Struct(">4sBIQ")  # magic(4), flag(1), epoch(4), channel_seq(8) = 17 B
_PAYLOAD_STRUCT = struct.Struct(
    ">QQddddHB"
)  # order_seq, ts_ns, pip_x, pip_y, pip_z, t_int, threat_id, cmd = 51 B
_GCM_TAG_BYTES = 16
_AEAD_FRAME_BYTES = _HDR_STRUCT.size + _PAYLOAD_STRUCT.size + _GCM_TAG_BYTES  # 84 B
_ATTESTED_FRAME_BYTES = _AEAD_FRAME_BYTES + MLDSA87_SIG_BYTES  # 4,711 B


def _openssl_version_str() -> str:
    lib, ffi = binding.Binding.lib, binding.Binding.ffi
    return ffi.string(lib.OpenSSL_version(0)).decode("utf-8", errors="replace")


class QuantumGuardFireBus:
    """Real CNSA 2.0 hybrid session bus protecting 3D intercept & launch orders."""

    def __init__(
        self,
        *,
        threat_id_map: dict[str, int],
        context: bytes = b"QEMWS-V31-FIRE-CONTROL-CNSA2",
    ) -> None:
        self.threat_id_map = dict(threat_id_map)
        self._valid_threat_ids = frozenset(self.threat_id_map.values())
        self.context = context

        self.quantumguard_version = str(quantumguard.__version__)
        self.cryptography_version = str(cryptography.__version__)
        self.openssl_version = _openssl_version_str()
        self.pqc_backend = "live_quantumguard_cnsa2_v020"
        self.suite_id = CNSA2_SUITE_PQC_ONLY

        # Warm-standby battery (client/sender) <-> launcher (server/receiver) CNSA 2.0 handshake
        t0 = time.perf_counter_ns()
        self._tx_id = IdentityKeyPair.generate("qemws-battery-tx")
        self._rx_id = IdentityKeyPair.generate("qemws-launcher-rx")
        self._tx_ch, self._rx_ch, self.session_id = self._perform_live_handshake()
        self.handshake_ms = round((time.perf_counter_ns() - t0) / 1e6, 4)

        self._rx_last_order_seq = 0
        self.authorized_launches = 0
        self.rejected_packets = 0

    def _perform_live_handshake(
        self,
    ) -> tuple[AES256GCMChannel, AES256GCMChannel, str]:
        """Execute real RFC 10024 SecP384r1MLKEM1024 + mutual ML-DSA-87 handshake."""
        eph = HybridEphemeralInitiator.generate()
        ch_unsigned = self.context + b"|CH|" + eph.client_share + self._tx_id.public_bytes
        ch_sig = self._tx_id.sign(ch_unsigned)
        IdentityKeyPair.verify_with_public_bytes(
            self._tx_id.public_bytes, ch_sig, ch_unsigned
        )

        srv_share, k_p384_rx, k_mlkem_rx = responder_encapsulate_hybrid(eph.client_share)
        sh_unsigned = self.context + b"|SH|" + ch_unsigned + ch_sig + srv_share + self._rx_id.public_bytes
        sh_sig = self._rx_id.sign(sh_unsigned)
        IdentityKeyPair.verify_with_public_bytes(
            self._rx_id.public_bytes, sh_sig, sh_unsigned
        )

        k_p384_tx, k_mlkem_tx = eph.complete(srv_share)
        transcript = ch_unsigned + ch_sig + sh_unsigned + sh_sig
        mat_tx = derive_hybrid_session_keys(
            k_p384=k_p384_tx,
            k_mlkem1024=k_mlkem_tx,
            k_qkd=b"",
            transcript_bytes=transcript,
            suite_id=self.suite_id,
            qkd_key_id="",
        )
        mat_rx = derive_hybrid_session_keys(
            k_p384=k_p384_rx,
            k_mlkem1024=k_mlkem_rx,
            k_qkd=b"",
            transcript_bytes=transcript,
            suite_id=self.suite_id,
            qkd_key_id="",
        )
        if mat_tx.session_fingerprint != mat_rx.session_fingerprint:
            raise CryptoEngineError("QuantumGuard fire-control session fingerprint mismatch")
        tx_ch = AES256GCMChannel.from_session_material("client", mat_tx)
        rx_ch = AES256GCMChannel.from_session_material("server", mat_rx)
        return tx_ch, rx_ch, mat_tx.session_fingerprint

    @property
    def epoch(self) -> int:
        return self._tx_ch.epoch

    def ratchet_epoch(self) -> int:
        """Advance both ends forward securely via HKDF-SHA384 epoch ratchet."""
        e_tx = self._tx_ch.ratchet()
        e_rx = self._rx_ch.ratchet()
        if e_tx != e_rx:
            raise CryptoEngineError(f"Epoch ratchet desync: tx={e_tx}, rx={e_rx}")
        return e_tx

    def provenance_dict(self) -> dict[str, Any]:
        return {
            "pqc_backend": self.pqc_backend,
            "suite_id": self.suite_id,
            "quantumguard_version": self.quantumguard_version,
            "cryptography_version": self.cryptography_version,
            "openssl_version": self.openssl_version,
            "handshake_ms": self.handshake_ms,
            "session_id": self.session_id,
        }

    def build_launch_packet(
        self,
        seq: int,
        pip: Any,
        threat_code: str,
        launch_cmd: int = 1,
        timestamp_ns: int | None = None,
        *,
        attest_mldsa87: bool = False,
    ) -> bytes:
        """Encrypt & authenticate a compact launch-order frame over live AES-256-GCM."""
        order_seq = int(seq)
        if order_seq < 1:
            raise ValueError(f"Launch packet sequence must be >= 1, got {seq}")
        if threat_code not in self.threat_id_map:
            raise ValueError(f"Unknown threat_code: {threat_code!r}")
        coords = (float(pip.x_int), float(pip.y_int), float(pip.z_int))
        t_int = float(pip.t_intercept_s)
        if not (all(math.isfinite(c) for c in coords) and math.isfinite(t_int)):
            raise ValueError(f"PIP coordinates/time must be finite, got {coords}, t={t_int}")

        ts_ns = time.time_ns() if timestamp_ns is None else int(timestamp_ns)
        tid = self.threat_id_map[threat_code]
        plaintext = _PAYLOAD_STRUCT.pack(
            order_seq,
            ts_ns,
            coords[0],
            coords[1],
            coords[2],
            t_int,
            tid,
            int(launch_cmd) & 0xFF,
        )
        epoch, ch_seq, ct_and_tag = self._tx_ch.encrypt_record(plaintext)
        flag = FLAG_MLDSA87_ATTESTED if attest_mldsa87 else FLAG_AEAD_ONLY
        frame = _HDR_STRUCT.pack(WIRE_MAGIC, flag, epoch, ch_seq) + ct_and_tag
        if attest_mldsa87:
            sig = self._tx_id.sign(frame)
            return frame + sig
        return frame

    def verify_launch_packet(
        self,
        packet: bytes,
        max_skew_ns: int = 2_000_000_000,
        *,
        require_mldsa87_attestation: bool = False,
    ) -> tuple[bool, str, dict[str, Any]]:
        """Authenticate, decrypt, and replay/epoch-check a live QuantumGuard launch frame."""
        if len(packet) < _HDR_STRUCT.size:
            self.rejected_packets += 1
            return False, "invalid_length", {}
        magic, flag, epoch, ch_seq = _HDR_STRUCT.unpack_from(packet, 0)
        if magic != WIRE_MAGIC:
            self.rejected_packets += 1
            return False, "downgrade_or_invalid_magic", {}
        if flag not in (FLAG_AEAD_ONLY, FLAG_MLDSA87_ATTESTED):
            self.rejected_packets += 1
            return False, "invalid_suite_flag", {}
        if require_mldsa87_attestation and flag != FLAG_MLDSA87_ATTESTED:
            self.rejected_packets += 1
            return False, "missing_mldsa87_attestation", {}

        expected_len = (
            _ATTESTED_FRAME_BYTES if flag == FLAG_MLDSA87_ATTESTED else _AEAD_FRAME_BYTES
        )
        if len(packet) != expected_len:
            self.rejected_packets += 1
            return False, "invalid_length", {}

        body_end = _AEAD_FRAME_BYTES
        if flag == FLAG_MLDSA87_ATTESTED:
            signed_body = packet[:body_end]
            sig = packet[body_end:]
            try:
                IdentityKeyPair.verify_with_public_bytes(
                    self._tx_id.public_bytes, sig, signed_body
                )
            except CryptoEngineError:
                self.rejected_packets += 1
                return False, "mldsa87_sig_invalid", {}

        if epoch != self._rx_ch.epoch:
            self.rejected_packets += 1
            return False, "epoch_mismatch", {}
        if ch_seq != self._rx_ch.rx_seq:
            self.rejected_packets += 1
            return False, "replay_detected", {}

        ct_and_tag = packet[_HDR_STRUCT.size : body_end]
        try:
            plaintext = self._rx_ch.decrypt_record(epoch, ch_seq, ct_and_tag)
        except InvalidTag:
            self.rejected_packets += 1
            return False, "aead_tag_mismatch", {}
        except CryptoEngineError:
            self.rejected_packets += 1
            return False, "crypto_channel_rejected", {}

        order_seq, ts_ns, px, py, pz, t_int, tid, cmd = _PAYLOAD_STRUCT.unpack(plaintext)
        if order_seq <= self._rx_last_order_seq:
            self.rejected_packets += 1
            return False, "replay_detected", {}
        if not (
            math.isfinite(px)
            and math.isfinite(py)
            and math.isfinite(pz)
            and math.isfinite(t_int)
        ):
            self.rejected_packets += 1
            return False, "invalid_coordinates", {}
        if tid not in self._valid_threat_ids:
            self.rejected_packets += 1
            return False, "invalid_threat_id", {}
        if abs(time.time_ns() - ts_ns) > max_skew_ns:
            self.rejected_packets += 1
            return False, "timestamp_skew", {}

        self._rx_last_order_seq = order_seq
        self.authorized_launches += 1
        return (
            True,
            "ok",
            {
                "seq": order_seq,
                "channel_seq": ch_seq,
                "epoch": epoch,
                "timestamp_ns": ts_ns,
                "pip_enu_m": [px, py, pz],
                "t_intercept_s": t_int,
                "threat_id": tid,
                "launch_cmd": cmd,
                "session_id": self.session_id,
                "pqc_backend": self.pqc_backend,
                "mldsa87_attested": flag == FLAG_MLDSA87_ATTESTED,
            },
        )


def build_raw_unauthenticated_downgrade_frame(seq: int = 1) -> bytes:
    """Test helper generating a legacy unauthenticated packet (must be rejected)."""
    return b"LG25" + struct.pack(">BQ", 0x00, seq) + (b"\x00" * 32)


def hash_frame_sha256(frame: bytes) -> str:
    return hashlib.sha256(frame).hexdigest()[:16]
