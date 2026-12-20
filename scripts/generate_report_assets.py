"""Mengekspor hasil eksperimen ke CSV/JSON dan membangun dashboard visual interaktif."""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.cli import run_benchmark_suite
from src.models import SimulationResult

CONFIG_PATHS = [
    ROOT_DIR / "configs" / "baseline_single_bank.json",
    ROOT_DIR / "configs" / "alt_high_order.json",
    ROOT_DIR / "configs" / "alt_low_order.json",
    ROOT_DIR / "configs" / "proposed_v1_xor_inorder.json",
    ROOT_DIR / "configs" / "proposed_v2_foldxor_reorder.json",
]

WORKLOAD_PATHS = [
    ROOT_DIR / "workloads" / "w1_sequential.csv",
    ROOT_DIR / "workloads" / "w2_random.csv",
    ROOT_DIR / "workloads" / "w3_strided_matrix.csv",
    ROOT_DIR / "workloads" / "w4_mixed_phased.csv",
]


def export_csv_and_json(results: List[SimulationResult], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_rows = []
    for r in results:
        d = asdict(r)
        d.pop("events", None)
        json_rows.append(d)

    with (out_dir / "summary_metrics.json").open("w", encoding="utf-8") as fh:
        json.dump(json_rows, fh, indent=2)

    fieldnames = [
        "workload_name",
        "model_name",
        "mapping_policy",
        "total_accesses",
        "reads",
        "writes",
        "total_cycles",
        "avg_cycles_per_access",
        "throughput_accesses_per_1k_cycles",
        "bank_conflict_events",
        "bank_conflict_rate_pct",
        "total_stall_cycles",
        "reordered_bypasses",
        "effective_blp",
        "bank_imbalance_ratio",
        "relative_cost_to_baseline",
    ]
    with (out_dir / "summary_metrics.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(
                {
                    "workload_name": r.workload_name,
                    "model_name": r.model_name,
                    "mapping_policy": r.mapping_policy,
                    "total_accesses": r.total_accesses,
                    "reads": r.reads,
                    "writes": r.writes,
                    "total_cycles": r.total_cycles,
                    "avg_cycles_per_access": r.avg_cycles_per_access,
                    "throughput_accesses_per_1k_cycles": r.throughput_accesses_per_1k_cycles,
                    "bank_conflict_events": r.bank_conflict_events,
                    "bank_conflict_rate_pct": r.bank_conflict_rate_pct,
                    "total_stall_cycles": r.total_stall_cycles,
                    "reordered_bypasses": r.reordered_bypasses,
                    "effective_blp": r.effective_blp,
                    "bank_imbalance_ratio": r.bank_imbalance_ratio,
                    "relative_cost_to_baseline": r.hardware_cost.relative_cost_to_baseline,
                }
            )


def build_dashboard_html(results: List[SimulationResult], out_path: Path) -> None:
    payload = []
    for r in results:
        d = asdict(r)
        d.pop("events", None)
        payload.append(d)
    data_json = json.dumps(payload)

    html = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Organisasi Memori Interleaved — Dashboard Eksperimen OAK</title>
  <style>
    :root {{
      --bg: #0f172a; --card: #1e293b; --card2: #0b1120; --border: #334155;
      --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; --green: #10b981;
      --amber: #f59e0b; --rose: #f43f5e; --purple: #a78bfa;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; background: var(--bg); color: var(--text); }}
    .wrap {{ max-width: 1260px; margin: 0 auto; padding: 26px 20px 56px; }}
    header {{
      background: linear-gradient(135deg, #0b1120 0%, #172554 100%);
      border: 1px solid var(--border); border-radius: 14px; padding: 22px 26px; margin-bottom: 22px;
    }}
    header h1 {{ margin: 0 0 6px; font-size: 1.55rem; }}
    header p {{ margin: 0; color: var(--muted); font-size: 0.94rem; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 22px; }}
    .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }}
    .kpi .lbl {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; }}
    .kpi .val {{ font-size: 1.45rem; font-weight: 700; color: var(--green); margin-top: 4px; }}
    .kpi .sub {{ font-size: 0.82rem; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 20px; margin-bottom: 22px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px 20px; }}
    .card h2 {{ margin: 0 0 12px; font-size: 1.1rem; }}
    .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
    .tab {{
      background: var(--card2); color: var(--muted); border: 1px solid var(--border);
      padding: 8px 16px; border-radius: 9px; cursor: pointer; font-weight: 600;
    }}
    .tab.active {{ background: var(--accent); color: #0b1120; border-color: var(--accent); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: right; }}
    th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) {{ text-align: left; }}
    th {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; }}
    tr.hl {{ background: rgba(16, 185, 129, 0.1); }}
    svg {{ width: 100%; height: auto; display: block; }}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Organisasi Memori Interleaved 8-Bank dengan Pemetaan Multi-Fold XOR dan Reorder Bebas-Hazard</h1>
    <p>Project Akhir Organisasi dan Arsitektur Komputer — Universitas Bengkulu (Fahsya Salsabila, Alicia Khairunnisya, Jenny Ramadhani Putri)</p>
  </header>

  <div class="kpis">
    <div class="kpi"><div class="lbl">Speedup Random (W2)</div><div class="val" id="kpi-w2">-</div><div class="sub">v2 vs Low-Order 8-Bank</div></div>
    <div class="kpi"><div class="lbl">Speedup Strided Matriks (W3)</div><div class="val" id="kpi-w3">-</div><div class="sub">v2 vs Low-Order (dan v1)</div></div>
    <div class="kpi"><div class="lbl">Bank-Level Parallelism (W4)</div><div class="val" id="kpi-blp">-</div><div class="sub">Bank aktif paralel rata-rata</div></div>
    <div class="kpi"><div class="lbl">Biaya Logika Relatif</div><div class="val" id="kpi-cost">-</div><div class="sub">Terhadap Baseline 1-Bank</div></div>
  </div>

  <div class="grid">
    <div class="card">
      <h2>Diagram Blok Arsitektur Usulan (v2)</h2>
      <svg viewBox="0 0 640 310" xmlns="http://www.w3.org/2000/svg">
        <rect x="8" y="8" width="624" height="294" rx="12" fill="#0b1120" stroke="#334155"/>
        <rect x="24" y="105" width="105" height="90" rx="8" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
        <text x="76" y="142" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">CPU / Bus</text>
        <text x="76" y="162" fill="#94a3b8" font-size="10.5" text-anchor="middle">Addr 32-bit</text>
        <text x="76" y="178" fill="#94a3b8" font-size="10.5" text-anchor="middle">R / W (4B)</text>

        <rect x="165" y="42" width="190" height="86" rx="8" fill="#1e293b" stroke="#f59e0b" stroke-width="2"/>
        <text x="260" y="68" fill="#f59e0b" font-size="12" font-weight="bold" text-anchor="middle">4-Tap Multi-Fold XOR</text>
        <text x="260" y="88" fill="#e2e8f0" font-size="10" text-anchor="middle">w ^ (w&gt;&gt;3) ^ (w&gt;&gt;6) ^ (w&gt;&gt;9)</text>
        <text x="260" y="106" fill="#94a3b8" font-size="10" text-anchor="middle">9 Gerbang XOR2 (Pecah Stride)</text>

        <rect x="165" y="164" width="190" height="98" rx="8" fill="#1e293b" stroke="#10b981" stroke-width="2"/>
        <text x="260" y="190" fill="#10b981" font-size="12" font-weight="bold" text-anchor="middle">Reorder Window (4-Entri)</text>
        <text x="260" y="210" fill="#e2e8f0" font-size="10" text-anchor="middle">Cek Hazard RAW/WAR/WAW</text>
        <text x="260" y="227" fill="#e2e8f0" font-size="10" text-anchor="middle">Pilih Bank Idle (Bypass HoL)</text>
        <text x="260" y="245" fill="#94a3b8" font-size="9.5" text-anchor="middle">Issue: 1 req / siklus</text>

        <rect x="405" y="26" width="205" height="258" rx="8" fill="#1e293b" stroke="#a78bfa" stroke-width="2"/>
        <text x="507" y="50" fill="#a78bfa" font-size="12.5" font-weight="bold" text-anchor="middle">8 Bank Memori Independen</text>
        <text x="507" y="70" fill="#94a3b8" font-size="10" text-anchor="middle">Latensi Layanan = 8 Siklus / Bank</text>
        <rect x="425" y="85" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="463" y="106" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 0</text>
        <rect x="515" y="85" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="553" y="106" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 1</text>
        <rect x="425" y="130" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="463" y="151" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 2</text>
        <rect x="515" y="130" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="553" y="151" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 3</text>
        <rect x="425" y="175" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="463" y="196" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 4</text>
        <rect x="515" y="175" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="553" y="196" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 5</text>
        <rect x="425" y="220" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="463" y="241" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 6</text>
        <rect x="515" y="220" width="76" height="34" rx="5" fill="#0b1120" stroke="#475569"/><text x="553" y="241" fill="#e2e8f0" font-size="11" text-anchor="middle">Bank 7</text>

        <defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L6,3 z" fill="#94a3b8"/></marker></defs>
        <line x1="129" y1="135" x2="163" y2="95" stroke="#f59e0b" stroke-width="2" marker-end="url(#ar)"/>
        <line x1="129" y1="168" x2="163" y2="205" stroke="#10b981" stroke-width="2" marker-end="url(#ar)"/>
        <line x1="260" y1="128" x2="260" y2="162" stroke="#f59e0b" stroke-width="2" marker-end="url(#ar)"/>
        <line x1="355" y1="210" x2="403" y2="160" stroke="#10b981" stroke-width="2.2" marker-end="url(#ar)"/>
      </svg>
    </div>

    <div class="card">
      <h2>Grafik Total Siklus &amp; Throughput per Workload</h2>
      <div class="tabs" id="wl-tabs"></div>
      <svg id="chart-cycles" viewBox="0 0 540 245"></svg>
    </div>
  </div>

  <div class="card">
    <h2>Tabel Metrik Lengkap (Pilih Workload di Atas)</h2>
    <div style="overflow-x:auto;">
      <table id="tbl">
        <thead>
          <tr>
            <th>Model</th><th>Kebijakan</th><th>Cycles</th><th>AvgCyc</th>
            <th>Tput / 1k</th><th>Konflik %</th><th>Stall</th><th>Bypass</th>
            <th>BLP</th><th>Imbal</th><th>RelCost</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
</div>

<script>
const DATA = {data_json};
const WL_NAMES = {{
  w1_sequential: "W1: Sequential",
  w2_random: "W2: Random",
  w3_strided_matrix: "W3: Strided Matrix",
  w4_mixed_phased: "W4: Mixed Phased"
}};
const COLORS = {{
  "Baseline-SingleBank": "#94a3b8",
  "Alt-HighOrder-8Bank": "#f59e0b",
  "Alt-LowOrder-8Bank": "#a78bfa",
  "Proposed-v1-XOR-InOrder": "#f43f5e",
  "Proposed-v2-FoldXOR-Reorder": "#10b981"
}};
function getRec(wl, m) {{ return DATA.find(r => r.workload_name === wl && r.model_name === m); }}
function initKpis() {{
  const w2l = getRec("w2_random", "Alt-LowOrder-8Bank"), w2v = getRec("w2_random", "Proposed-v2-FoldXOR-Reorder");
  document.getElementById("kpi-w2").textContent = (w2l.total_cycles / w2v.total_cycles).toFixed(2) + "x";
  const w3l = getRec("w3_strided_matrix", "Alt-LowOrder-8Bank"), w3v = getRec("w3_strided_matrix", "Proposed-v2-FoldXOR-Reorder");
  document.getElementById("kpi-w3").textContent = (w3l.total_cycles / w3v.total_cycles).toFixed(2) + "x";
  const w4v = getRec("w4_mixed_phased", "Proposed-v2-FoldXOR-Reorder");
  document.getElementById("kpi-blp").textContent = w4v.effective_blp.toFixed(2) + " / 8";
  document.getElementById("kpi-cost").textContent = w4v.hardware_cost.relative_cost_to_baseline.toFixed(2) + "x";
}}
function renderWl(wl) {{
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.wl === wl));
  const rows = DATA.filter(r => r.workload_name === wl);
  const svg = document.getElementById("chart-cycles");
  svg.innerHTML = "";
  const W = 540, padL = 205, padR = 65, padT = 16, barH = 28, gap = 14;
  const maxVal = Math.max(...rows.map(r => r.total_cycles)) * 1.1;
  rows.forEach((r, i) => {{
    const y = padT + i * (barH + gap);
    const w = Math.max(3, (r.total_cycles / maxVal) * (W - padL - padR));
    const t = document.createElementNS("http://www.w3.org/2000/svg", "text");
    t.setAttribute("x", padL - 10); t.setAttribute("y", y + 19); t.setAttribute("text-anchor", "end");
    t.setAttribute("fill", r.model_name.includes("v2") ? "#10b981" : "#e2e8f0");
    t.setAttribute("font-size", "11.5"); if (r.model_name.includes("v2")) t.setAttribute("font-weight", "bold");
    t.textContent = r.model_name; svg.appendChild(t);

    const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("x", padL); rect.setAttribute("y", y); rect.setAttribute("width", w);
    rect.setAttribute("height", barH); rect.setAttribute("rx", "5");
    rect.setAttribute("fill", COLORS[r.model_name] || "#38bdf8"); svg.appendChild(rect);

    const v = document.createElementNS("http://www.w3.org/2000/svg", "text");
    v.setAttribute("x", padL + w + 8); v.setAttribute("y", y + 19);
    v.setAttribute("fill", "#f8fafc"); v.setAttribute("font-size", "11.5");
    v.textContent = r.total_cycles + " cyc"; svg.appendChild(v);
  }});

  const tbody = document.querySelector("#tbl tbody");
  tbody.innerHTML = "";
  rows.forEach(r => {{
    const tr = document.createElement("tr");
    if (r.model_name.includes("v2")) tr.className = "hl";
    tr.innerHTML = `
      <td><strong>${{r.model_name}}</strong></td><td>${{r.mapping_policy}}</td>
      <td><strong>${{r.total_cycles}}</strong></td><td>${{r.avg_cycles_per_access.toFixed(2)}}</td>
      <td>${{r.throughput_accesses_per_1k_cycles.toFixed(1)}}</td><td>${{r.bank_conflict_rate_pct.toFixed(2)}}%</td>
      <td>${{r.total_stall_cycles}}</td><td>${{r.reordered_bypasses}}</td>
      <td>${{r.effective_blp.toFixed(2)}}</td><td>${{r.bank_imbalance_ratio.toFixed(2)}}</td>
      <td>${{r.hardware_cost.relative_cost_to_baseline.toFixed(2)}}x</td>`;
    tbody.appendChild(tr);
  }});
}}
initKpis();
const tabs = document.getElementById("wl-tabs");
Object.keys(WL_NAMES).forEach((wl, idx) => {{
  const b = document.createElement("button");
  b.className = "tab" + (idx === 0 ? " active" : "");
  b.dataset.wl = wl; b.textContent = WL_NAMES[wl];
  b.onclick = () => renderWl(wl);
  tabs.appendChild(b);
}});
renderWl("w3_strided_matrix");
</script>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")


def main() -> None:
    results = run_benchmark_suite(CONFIG_PATHS, WORKLOAD_PATHS, baseline_config_path=CONFIG_PATHS[0])
    out_dir = ROOT_DIR / "results"
    export_csv_and_json(results, out_dir)
    build_dashboard_html(results, out_dir / "dashboard.html")
    print("Exported CSV, JSON, and dashboard to", out_dir)


if __name__ == "__main__":
    main()
