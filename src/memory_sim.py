"""Simulator subsistem memori interleaved dengan penjadwal in-order dan hazard-safe reorder."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from src.bank_mapping import compute_hardware_cost, map_address_to_bank
from src.models import (
    AccessScheduleEvent,
    MemoryAccess,
    MemoryConfig,
    SimulationResult,
)


@dataclass
class _PendingRequest:
    access: MemoryAccess
    word_addr: int
    bank_id: int


class InterleavedMemorySimulator:
    """Memodelkan paralelisme antar-bank (BLP), konflik bank, dan antrean reorder bebas-hazard."""

    def __init__(
        self,
        config: MemoryConfig,
        baseline_cost_score: Optional[float] = None,
    ) -> None:
        self.config = config
        self.baseline_cost_score = baseline_cost_score
        self.bank_free_at: List[int] = [0] * config.num_banks
        self.bank_access_counts: Dict[int, int] = {b: 0 for b in range(config.num_banks)}

    def _has_address_hazard(
        self,
        window: List[_PendingRequest],
        candidate_idx: int,
    ) -> bool:
        """Memeriksa hazard RAW, WAR, atau WAW terhadap permintaan lebih tua di jendela."""
        cand = window[candidate_idx]
        for older in window[:candidate_idx]:
            if older.word_addr == cand.word_addr and (
                older.access.op == "W" or cand.access.op == "W"
            ):
                return True
        return False

    def run(
        self,
        trace: List[MemoryAccess],
        workload_name: str = "custom",
        record_events: bool = True,
    ) -> SimulationResult:
        """Menjalankan seluruh trace akses memori dari kondisi awal bank kosong."""
        self.bank_free_at = [0] * self.config.num_banks
        self.bank_access_counts = {b: 0 for b in range(self.config.num_banks)}

        reads = sum(1 for a in trace if a.op == "R")
        writes = len(trace) - reads

        pending: List[_PendingRequest] = []
        trace_idx = 0
        total_trace = len(trace)

        def refill_window() -> None:
            nonlocal trace_idx
            while len(pending) < self.config.reorder_window and trace_idx < total_trace:
                acc = trace[trace_idx]
                word_addr = acc.address >> self.config.word_offset_bits
                bank_id = map_address_to_bank(acc.address, self.config)
                pending.append(_PendingRequest(access=acc, word_addr=word_addr, bank_id=bank_id))
                trace_idx += 1

        current_cycle = 0
        max_done_cycle = 0
        total_busy_bank_cycles = 0
        bank_conflict_events = 0
        total_stall_cycles = 0
        reordered_bypasses = 0
        events: List[AccessScheduleEvent] = []

        refill_window()
        while pending:
            chosen_idx: Optional[int] = None
            for idx, req in enumerate(pending):
                if self._has_address_hazard(pending, idx):
                    continue
                if self.bank_free_at[req.bank_id] <= current_cycle:
                    chosen_idx = idx
                    break

            stall = 0
            if chosen_idx is None:
                # Semua kandidat bebas-hazard menarget bank yang masih sibuk: maju ke bank tercepat
                best_ready = None
                best_idx = 0
                for idx, req in enumerate(pending):
                    if self._has_address_hazard(pending, idx):
                        continue
                    ready_t = self.bank_free_at[req.bank_id]
                    if best_ready is None or ready_t < best_ready:
                        best_ready = ready_t
                        best_idx = idx
                assert best_ready is not None
                stall = max(0, best_ready - current_cycle)
                current_cycle += stall
                chosen_idx = best_idx
                if stall > 0:
                    bank_conflict_events += 1
                    total_stall_cycles += stall

            was_reordered = chosen_idx > 0
            if was_reordered:
                reordered_bypasses += 1

            req = pending.pop(chosen_idx)
            issue_cycle = current_cycle
            done_cycle = issue_cycle + self.config.bank_service_cycles
            self.bank_free_at[req.bank_id] = done_cycle
            self.bank_access_counts[req.bank_id] += 1
            total_busy_bank_cycles += self.config.bank_service_cycles
            if done_cycle > max_done_cycle:
                max_done_cycle = done_cycle

            if record_events:
                events.append(
                    AccessScheduleEvent(
                        step=req.access.step,
                        op=req.access.op,
                        address=req.access.address,
                        word_addr=req.word_addr,
                        bank_id=req.bank_id,
                        issue_cycle=issue_cycle,
                        done_cycle=done_cycle,
                        stall_cycles=stall,
                        was_reordered=was_reordered,
                    )
                )

            current_cycle += self.config.bus_issue_cycles
            refill_window()

        total_accesses = len(trace)
        total_cycles = max_done_cycle
        avg_cycles = (total_cycles / total_accesses) if total_accesses else 0.0
        throughput = (total_accesses / total_cycles * 1000.0) if total_cycles else 0.0
        conflict_rate = (bank_conflict_events / total_accesses * 100.0) if total_accesses else 0.0
        effective_blp = (total_busy_bank_cycles / total_cycles) if total_cycles else 0.0

        counts = list(self.bank_access_counts.values())
        avg_cnt = sum(counts) / len(counts) if counts else 1.0
        max_cnt = max(counts) if counts else 0
        imbalance_ratio = (max_cnt / avg_cnt) if avg_cnt > 0 else 1.0

        hw_cost = compute_hardware_cost(self.config, self.baseline_cost_score)

        return SimulationResult(
            model_name=self.config.name,
            mapping_policy=self.config.mapping_policy,
            workload_name=workload_name,
            total_accesses=total_accesses,
            reads=reads,
            writes=writes,
            total_cycles=total_cycles,
            avg_cycles_per_access=round(avg_cycles, 3),
            throughput_accesses_per_1k_cycles=round(throughput, 2),
            bank_conflict_events=bank_conflict_events,
            bank_conflict_rate_pct=round(conflict_rate, 2),
            total_stall_cycles=total_stall_cycles,
            reordered_bypasses=reordered_bypasses,
            effective_blp=round(effective_blp, 2),
            bank_access_counts=dict(self.bank_access_counts),
            bank_imbalance_ratio=round(imbalance_ratio, 2),
            hardware_cost=hw_cost,
            events=events,
        )
