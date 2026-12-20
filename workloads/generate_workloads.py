"""Generator trace beban kerja deterministik untuk simulasi memori interleaved."""

from __future__ import annotations

import csv
import random
from pathlib import Path
from typing import List, Tuple

TraceRow = Tuple[int, str, str, str]


def write_trace(path: Path, rows: List[TraceRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["step", "op", "address", "label"])
        writer.writerows(rows)


def gen_sequential(num_accesses: int = 1024, base: int = 0x00010000) -> List[TraceRow]:
    """W1: Akses array 32-bit sekuensial (+4 Byte), 80% Read / 20% Write."""
    rows: List[TraceRow] = []
    for step in range(num_accesses):
        addr = base + step * 4
        op = "W" if (step % 5 == 4) else "R"
        rows.append((step, op, f"0x{addr:08X}", "seq_stream"))
    return rows


def gen_random(
    num_accesses: int = 1024,
    base: int = 0x00020000,
    span_bytes: int = 32768,
    seed: int = 42,
) -> List[TraceRow]:
    """W2: Akses acak seragam pada ruang alamat 32 KB, 75% Read / 25% Write."""
    rng = random.Random(seed)
    max_word = (span_bytes // 4) - 1
    rows: List[TraceRow] = []
    for step in range(num_accesses):
        addr = base + rng.randint(0, max_word) * 4
        op = "W" if rng.random() < 0.25 else "R"
        rows.append((step, op, f"0x{addr:08X}", "rand_lookup"))
    return rows


def gen_strided_matrix(num_accesses: int = 1024, base: int = 0x00030000) -> List[TraceRow]:
    """W3: Pola strided matriks & adversarial (Stride-32B, Stride-256B, dan Stride-36B).

    - Stride-32B (+8 kata): memicu konflik penuh pada Low-Order 8-Bank.
    - Stride-256B (+64 kata): memicu konflik penuh pada Low-Order & 2-Tap XOR (v1).
    - Stride-36B (+9 kata) berinterleaving dengan stream ke-2: menguji antrean reorder v2.
    """
    rows: List[TraceRow] = []
    strides = (32, 256, 36)
    stream_bases = (base, base + 0x10000, base + 0x20000)
    cursors = [0, 0, 0]

    for step in range(num_accesses):
        # Bergantian antar stream kolom matriks agar jendela reorder bisa melewati bank sibuk
        idx = step % 3
        phase_block = (step // 96) % 3
        stride = strides[(phase_block + idx) % 3]
        addr = stream_bases[idx] + cursors[idx]
        cursors[idx] = (cursors[idx] + stride) % 0x8000
        op = "W" if (step % 4 == 3) else "R"
        rows.append((step, op, f"0x{addr:08X}", f"stride_{stride}B"))
    return rows


def gen_mixed_phased(seed: int = 99) -> List[TraceRow]:
    """W4: Beban kerja berfase (256 Sekuensial -> 256 Acak -> 256 Strided -> 256 Sekuensial)."""
    p1 = gen_sequential(256, base=0x00040000)
    p2 = gen_random(256, base=0x00050000, span_bytes=32768, seed=seed)
    p3 = gen_strided_matrix(256, base=0x00060000)
    p4 = gen_sequential(256, base=0x00080000)

    combined: List[TraceRow] = []
    step = 0
    for phase in (p1, p2, p3, p4):
        for _, op, addr, label in phase:
            combined.append((step, op, addr, label))
            step += 1
    return combined


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    write_trace(out_dir / "w1_sequential.csv", gen_sequential())
    write_trace(out_dir / "w2_random.csv", gen_random())
    write_trace(out_dir / "w3_strided_matrix.csv", gen_strided_matrix())
    write_trace(out_dir / "w4_mixed_phased.csv", gen_mixed_phased())
    print("Generated 4 workload traces in", out_dir)


if __name__ == "__main__":
    main()
