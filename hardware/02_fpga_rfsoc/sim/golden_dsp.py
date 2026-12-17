"""Bit-exact Python golden reference for Stage S2 RFSoC DSP RTL modules."""

from __future__ import annotations

from typing import List, Sequence, Tuple


def golden_beamform(
    x_i: Sequence[int],
    x_q: Sequence[int],
    w_i: Sequence[int],
    w_q: Sequence[int],
) -> Tuple[int, int]:
    """Bit-exact complex conjugate beamformer sum_{k} x_k * conj(w_k)."""
    acc_i = 0
    acc_q = 0
    for xi, xq, wi, wq in zip(x_i, x_q, w_i, w_q, strict=True):
        acc_i += xi * wi + xq * wq
        acc_q += xq * wi - xi * wq
    return acc_i, acc_q


def golden_polyphase_4ch(samples: Sequence[Tuple[int, int]]) -> List[Tuple[Tuple[int, int], ...]]:
    """Bit-exact 2-tap/branch 4-channel polyphase filterbank + 4-pt DFT."""
    h0_t0 = 4096
    h0_t1 = 4096
    dly_i = [0, 0, 0, 0]
    dly_q = [0, 0, 0, 0]
    fir_i = [0, 0, 0, 0]
    fir_q = [0, 0, 0, 0]
    outputs = []

    for idx, (si, sq) in enumerate(samples):
        ph = idx % 4
        fir_i[ph] = si * h0_t0 + dly_i[ph] * h0_t1
        fir_q[ph] = sq * h0_t0 + dly_q[ph] * h0_t1
        dly_i[ph] = si
        dly_q[ph] = sq
        if ph == 3:
            c0 = (fir_i[0] + fir_i[1] + fir_i[2] + fir_i[3], fir_q[0] + fir_q[1] + fir_q[2] + fir_q[3])
            c1 = (fir_i[0] + fir_q[1] - fir_i[2] - fir_q[3], fir_q[0] - fir_i[1] - fir_q[2] + fir_i[3])
            c2 = (fir_i[0] - fir_i[1] + fir_i[2] - fir_i[3], fir_q[0] - fir_q[1] + fir_q[2] - fir_q[3])
            c3 = (fir_i[0] - fir_q[1] - fir_i[2] + fir_q[3], fir_q[0] + fir_i[1] - fir_q[2] - fir_i[3])
            outputs.append((c0, c1, c2, c3))
    return outputs


def golden_ca_cfar(
    powers: Sequence[int],
    alpha_q4: int = 48,
    n_guard: int = 2,
    n_train: int = 4,
) -> List[Tuple[int, int, bool]]:
    """Bit-exact sliding-window CA-CFAR matching cfar_detector.sv (cfg_os_mode=0)."""
    win_len = 2 * (n_train + n_guard) + 1
    cut_idx = n_train + n_guard
    shift = [0] * win_len
    results = []
    for step, pwr in enumerate(powers):
        shift = [pwr] + shift[:-1]
        if step >= win_len - 1:
            train_sum = sum(shift[:n_train]) + sum(shift[cut_idx + n_guard + 1:])
            cut_val = shift[cut_idx]
            det = (cut_val * 16 * (2 * n_train)) > (train_sum * alpha_q4)
            results.append((cut_val, train_sum, det))
    return results


def golden_os_cfar(
    powers: Sequence[int],
    alpha_q4: int = 48,
    os_rank: int = 5,
    n_guard: int = 2,
    n_train: int = 4,
) -> List[Tuple[int, int, bool]]:
    """Bit-exact sliding-window OS-CFAR matching cfar_detector.sv (cfg_os_mode=1)."""
    win_len = 2 * (n_train + n_guard) + 1
    cut_idx = n_train + n_guard
    shift = [0] * win_len
    results = []
    rank = min(os_rank, 2 * n_train - 1)
    for step, pwr in enumerate(powers):
        shift = [pwr] + shift[:-1]
        if step >= win_len - 1:
            train_cells = sorted(shift[:n_train] + shift[cut_idx + n_guard + 1:])
            os_val = train_cells[rank]
            cut_val = shift[cut_idx]
            det = (cut_val * 16) > (os_val * alpha_q4)
            results.append((cut_val, os_val, det))
    return results
