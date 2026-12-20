"""Antarmuka baris perintah (CLI) dan harness eksperimen memori interleaved."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import List, Optional, Tuple

from src.bank_mapping import compute_hardware_cost
from src.memory_sim import InterleavedMemorySimulator
from src.models import MemoryAccess, MemoryConfig, SimulationResult


def load_config(path: Path) -> MemoryConfig:
    with path.open("r", encoding="utf-8") as fh:
        return MemoryConfig(**json.load(fh))


def load_trace(path: Path) -> List[MemoryAccess]:
    trace: List[MemoryAccess] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            addr_raw = row["address"].strip()
            addr = int(addr_raw, 16) if addr_raw.lower().startswith("0x") else int(addr_raw)
            trace.append(
                MemoryAccess(
                    step=int(row["step"]),
                    op=row["op"].strip().upper(),  # type: ignore[arg-type]
                    address=addr,
                    label=row.get("label", "").strip(),
                )
            )
    return trace


def run_benchmark_suite(
    config_paths: List[Path],
    workload_paths: List[Path],
    baseline_config_path: Optional[Path] = None,
) -> List[SimulationResult]:
    configs = [load_config(p) for p in config_paths]
    base_cfg = load_config(baseline_config_path) if baseline_config_path else configs[0]
    base_score = compute_hardware_cost(base_cfg).cost_score

    workloads: List[Tuple[str, List[MemoryAccess]]] = [
        (wp.stem, load_trace(wp)) for wp in workload_paths
    ]

    results: List[SimulationResult] = []
    for wl_name, trace in workloads:
        for cfg in configs:
            sim = InterleavedMemorySimulator(cfg, baseline_cost_score=base_score)
            results.append(sim.run(trace, workload_name=wl_name, record_events=False))
    return results


def format_results_table(results: List[SimulationResult]) -> str:
    header = (
        f"{'Workload':<18} | {'Model':<26} | {'Cycles':>6} | {'AvgCyc':>6} | "
        f"{'Tput/1k':>7} | {'Conf%':>6} | {'Stall':>5} | {'Bypass':>6} | "
        f"{'BLP':>4} | {'Imbal':>5} | {'Cost':>5}"
    )
    sep = "-" * len(header)
    lines = [header, sep]
    for r in results:
        lines.append(
            f"{r.workload_name:<18} | {r.model_name:<26} | {r.total_cycles:>6d} | "
            f"{r.avg_cycles_per_access:>6.2f} | {r.throughput_accesses_per_1k_cycles:>7.2f} | "
            f"{r.bank_conflict_rate_pct:>5.2f}% | {r.total_stall_cycles:>5d} | "
            f"{r.reordered_bypasses:>6d} | {r.effective_blp:>4.2f} | "
            f"{r.bank_imbalance_ratio:>5.2f} | {r.hardware_cost.relative_cost_to_baseline:>4.2f}x"
        )
    return "\n".join(lines)


def format_hardware_cost_table(config_paths: List[Path], baseline_path: Path) -> str:
    base_score = compute_hardware_cost(load_config(baseline_path)).cost_score
    header = (
        f"{'Model':<26} | {'Banks':>5} | {'XOR':>3} | {'Queue':>5} | "
        f"{'HazCmp':>6} | {'Mux':>3} | {'Score':>7} | {'RelCost':>7}"
    )
    sep = "-" * len(header)
    lines = [header, sep]
    for p in config_paths:
        cfg = load_config(p)
        hc = compute_hardware_cost(cfg, base_score)
        lines.append(
            f"{cfg.name:<26} | {hc.num_banks:>5d} | {hc.xor_gates:>3d} | {hc.queue_entries:>5d} | "
            f"{hc.hazard_comparators:>6d} | {hc.bank_mux_units:>3d} | {hc.cost_score:>7.0f} | "
            f"{hc.relative_cost_to_baseline:>6.2f}x"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulasi Organisasi Memori Interleaved (Project Akhir OAK)"
    )
    parser.add_argument(
        "--configs",
        nargs="+",
        type=Path,
        default=[
            Path("configs/baseline_single_bank.json"),
            Path("configs/alt_high_order.json"),
            Path("configs/alt_low_order.json"),
            Path("configs/proposed_v1_xor_inorder.json"),
            Path("configs/proposed_v2_foldxor_reorder.json"),
        ],
    )
    parser.add_argument(
        "--workloads",
        nargs="+",
        type=Path,
        default=[
            Path("workloads/w1_sequential.csv"),
            Path("workloads/w2_random.csv"),
            Path("workloads/w3_strided_matrix.csv"),
            Path("workloads/w4_mixed_phased.csv"),
        ],
    )
    parser.add_argument(
        "--trace-steps",
        type=int,
        default=0,
        help="Tampilkan N langkah penjadwalan awal untuk Low-Order dan Proposed-v2 pada W3 (strided).",
    )
    parser.add_argument(
        "--trace-workload",
        type=Path,
        default=Path("workloads/w3_strided_matrix.csv"),
        help="Workload yang dipakai saat --trace-steps aktif.",
    )
    parser.add_argument(
        "--show-cost",
        action="store_true",
        help="Tampilkan rincian biaya logika perangkat keras.",
    )
    args = parser.parse_args()

    if args.trace_steps > 0:
        base_score = compute_hardware_cost(load_config(args.configs[0])).cost_score
        trace = load_trace(args.trace_workload)[: args.trace_steps]
        pick_paths = []
        if len(args.configs) >= 3:
            pick_paths = [args.configs[2], args.configs[-1]]
        else:
            pick_paths = args.configs

        for cfg_path in pick_paths:
            cfg = load_config(cfg_path)
            sim = InterleavedMemorySimulator(cfg, baseline_cost_score=base_score)
            res = sim.run(trace, workload_name=args.trace_workload.stem, record_events=True)
            print(f"=== Trace Detail: {cfg.name} on {args.trace_workload.stem} (first {len(trace)} steps) ===")
            for ev in res.events:
                print(
                    f"[step={ev.step:04d}] {ev.op} 0x{ev.address:08X} -> bank={ev.bank_id} | "
                    f"issue={ev.issue_cycle:3d} done={ev.done_cycle:3d} stall={ev.stall_cycles:2d} "
                    f"reordered={int(ev.was_reordered)}"
                )
            print()

    results = run_benchmark_suite(args.configs, args.workloads, baseline_config_path=args.configs[0])
    print("=== Benchmark Results (All Workloads x All Models) ===")
    print(format_results_table(results))

    if args.show_cost:
        print()
        print("=== Hardware Logic Cost Breakdown ===")
        print(format_hardware_cost_table(args.configs, args.configs[0]))


if __name__ == "__main__":
    main()
