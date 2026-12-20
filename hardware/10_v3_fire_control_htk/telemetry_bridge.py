"""QEMWS v3.0 — Open Zero-Dependency UDP/WebSocket Telemetry Bridge (Link-16 J3.2-inspired).

Streams live 3D track coordinates, covariance ellipsoids, Predicted Intercept Points (PIP),
and authenticated fire-control metadata in an open JSON schema compatible with JSBSim, PX4,
Gazebo, and custom research consoles.

Uses strictly Python standard library (``socket``, ``json``, ``struct``, ``hashlib``,
``base64``) — zero third-party networking dependencies required.
"""

from __future__ import annotations

import base64
import hashlib
import json
import socket
import struct
import time
from typing import Any

from multi_sensor_3d_tracker import enu_to_ecef

SCHEMA_ID = "J3.2-QEMWS-V3"
WS_MAGIC_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def build_j32_track_message(
    track_id: str,
    threat_code: str,
    pos_enu_m: list[float] | tuple[float, float, float],
    vel_enu_mps: list[float] | tuple[float, float, float],
    ellipsoid_3sigma_m: list[float] | tuple[float, float, float],
    pip_enu_m: list[float] | tuple[float, float, float] | None = None,
    t_intercept_s: float | None = None,
    closing_speed_mps: float | None = None,
    dominant_model: str = "CV",
    seq: int = 1,
    auth_tag_hex: str | None = None,
) -> dict[str, Any]:
    """Build a Link-16 J3.2-inspired JSON telemetry frame."""
    pos_ecef = enu_to_ecef(pos_enu_m)
    msg: dict[str, Any] = {
        "schema": SCHEMA_ID,
        "seq": int(seq),
        "timestamp_ns": time.time_ns(),
        "track_id": track_id,
        "threat_code": threat_code,
        "dominant_model": dominant_model,
        "position_enu_m": [round(float(v), 4) for v in pos_enu_m],
        "position_ecef_m": [round(float(v), 3) for v in pos_ecef.tolist()],
        "velocity_enu_mps": [round(float(v), 4) for v in vel_enu_mps],
        "covariance_3sigma_m": [round(float(v), 4) for v in ellipsoid_3sigma_m],
        "pip": None,
        "auth_hmac_sha256_prefix": auth_tag_hex[:16] if auth_tag_hex else None,
    }
    if pip_enu_m is not None:
        msg["pip"] = {
            "enu_m": [round(float(v), 4) for v in pip_enu_m],
            "t_intercept_s": round(float(t_intercept_s or 0.0), 5),
            "closing_velocity_mps": round(float(closing_speed_mps or 0.0), 3),
        }
    return msg


def ws_compute_accept_key(client_key: str) -> str:
    """Compute RFC 6455 Sec-WebSocket-Accept header value."""
    digest = hashlib.sha1(
        (client_key.strip() + WS_MAGIC_GUID).encode("ascii"), usedforsecurity=False
    ).digest()
    return base64.b64encode(digest).decode("ascii")


def ws_encode_text_frame(payload_text: str) -> bytes:
    """Encode an unmasked server-to-client RFC 6455 WebSocket text frame."""
    data = payload_text.encode("utf-8")
    n = len(data)
    header = bytearray([0x81])  # FIN=1, opcode=0x1 (text)
    if n < 126:
        header.append(n)
    elif n < 65536:
        header.append(126)
        header.extend(struct.pack("!H", n))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", n))
    return bytes(header) + data


def ws_decode_text_frame(frame: bytes) -> str:
    """Decode an RFC 6455 WebSocket text frame with strict bounds validation."""
    if len(frame) < 2:
        raise ValueError("WebSocket frame too short")
    b0, b1 = frame[0], frame[1]
    if (b0 & 0x0F) != 0x01:
        raise ValueError(f"Unsupported opcode: {b0 & 0x0F}")
    masked = bool(b1 & 0x80)
    length = b1 & 0x7F
    idx = 2
    if length == 126:
        if len(frame) < idx + 2:
            raise ValueError("Truncated 16-bit WebSocket payload length")
        length = struct.unpack("!H", frame[idx : idx + 2])[0]
        idx += 2
    elif length == 127:
        if len(frame) < idx + 8:
            raise ValueError("Truncated 64-bit WebSocket payload length")
        length = struct.unpack("!Q", frame[idx : idx + 8])[0]
        idx += 8
    mask_len = 4 if masked else 0
    if len(frame) < idx + mask_len + length:
        raise ValueError("Truncated WebSocket frame payload")
    if masked:
        mask = frame[idx : idx + 4]
        idx += 4
        raw = bytes(frame[idx + i] ^ mask[i % 4] for i in range(length))
    else:
        raw = frame[idx : idx + length]
    return raw.decode("utf-8")


class UDPTelemetryEmitter:
    """Zero-dependency UDP JSON emitter for external simulators (JSBSim/PX4/Gazebo)."""

    def __init__(self, host: str = "127.0.0.1", port: int = 14555) -> None:
        self.host = host
        self.port = int(port)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sent_count = 0

    def send(self, msg: dict[str, Any]) -> int:
        payload = json.dumps(msg, separators=(",", ":")).encode("utf-8")
        n = self._sock.sendto(payload, (self.host, self.port))
        self.sent_count += 1
        return n

    def close(self) -> None:
        self._sock.close()


def run_loopback_selftest() -> dict[str, Any]:
    """Verify real local UDP JSON round-trip and RFC 6455 WebSocket frame encode/decode."""
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.bind(("127.0.0.1", 0))
    rx.settimeout(2.0)
    port = rx.getsockname()[1]

    tx = UDPTelemetryEmitter("127.0.0.1", port)
    try:
        msg = build_j32_track_message(
            track_id="TRK-001",
            threat_code="S4",
            pos_enu_m=[12000.0, 18000.0, 9000.0],
            vel_enu_mps=[-320.0, -380.0, 0.0],
            ellipsoid_3sigma_m=[0.467, 0.093, 0.081],
            pip_enu_m=[8500.0, 13800.0, 9000.0],
            t_intercept_s=10.84,
            closing_speed_mps=2350.0,
            dominant_model="CT",
            seq=42,
            auth_tag_hex="deadbeefcafebabe0123456789abcdef",
        )
        bytes_sent = tx.send(msg)
        raw_rx, _ = rx.recvfrom(65535)
        parsed = json.loads(raw_rx.decode("utf-8"))
        udp_ok = (
            parsed["schema"] == SCHEMA_ID
            and parsed["seq"] == 42
            and parsed["threat_code"] == "S4"
        )

        ws_frame = ws_encode_text_frame(json.dumps(msg, separators=(",", ":")))
        ws_decoded = json.loads(ws_decode_text_frame(ws_frame))
        ws_ok = (
            ws_decoded["schema"] == SCHEMA_ID
            and ws_decoded["pip"]["t_intercept_s"] == 10.84
        )
        accept_key = ws_compute_accept_key("dGhlIHNhbXBsZSBub25jZQ==")
        rfc_ok = accept_key == "s3pPLMBiTxaQ9kYGzzhZRbK+xOo="
        return {
            "udp_loopback_ok": udp_ok,
            "udp_bytes": bytes_sent,
            "ws_frame_roundtrip_ok": ws_ok,
            "ws_rfc6455_accept_ok": rfc_ok,
            "schema": SCHEMA_ID,
        }
    finally:
        tx.close()
        rx.close()


if __name__ == "__main__":
    print(json.dumps(run_loopback_selftest(), indent=2))
