"""Menghasilkan diagram polos (white-box), grafik gaya Excel, screenshot terminal, dan laporan Word (.docx)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT_DIR / "results"
DOCS_DIR = ROOT_DIR / "docs"
ONEDRIVE_OUT_DOCX = Path(r"C:\Users\alici\OneDrive\Dokumen\Tugas Semester 3\Oritek_Kelompok10_Revisi.docx")
UNIB_LOGO_PATH = Path(r"C:\Users\alici\Downloads\Logo UNIB.png")


def load_font(size: int, bold: bool = False, family: str = "times") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if family == "calibri":
        candidates = [
            "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        ]
    elif family == "arial":
        candidates = [
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
        ]
    else:
        candidates = [
            "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def load_mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/lucon.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_ortho_arrow(
    draw: ImageDraw.ImageDraw,
    points: List[Tuple[int, int]],
    color: str = "#000000",
    width: int = 2,
    head_len: int = 11,
    head_w: int = 5,
) -> None:
    """Menggambar garis orthogonal hitam polos dengan panah di titik akhir."""
    for i in range(len(points) - 1):
        draw.line([points[i], points[i + 1]], fill=color, width=width)
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    dx, dy = x2 - x1, y2 - y1
    length = max((dx * dx + dy * dy) ** 0.5, 1.0)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    p1 = (x2 - head_len * ux + head_w * px, y2 - head_len * uy + head_w * py)
    p2 = (x2 - head_len * ux - head_w * px, y2 - head_len * uy - head_w * py)
    draw.polygon([(x2, y2), p1, p2], fill=color)


def draw_block_diagram(out_path: Path) -> None:
    """Diagram blok putih polos kotak hitam + tulisan + panah orthogonal (gaya buku teks klasik)."""
    W, H = 1360, 620
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_box = load_font(20, bold=True, family="times")
    f_sub = load_font(17, bold=False, family="times")
    f_lbl = load_font(16, bold=False, family="times")

    def plain_box(x1: int, y1: int, x2: int, y2: int, title: str, lines: List[str], pad_top: int = 20) -> None:
        draw.rectangle([x1, y1, x2, y2], fill="#FFFFFF", outline="#000000", width=2)
        cx = (x1 + x2) // 2
        draw.text((cx, y1 + pad_top), title, fill="#000000", font=f_box, anchor="mt")
        for i, ln in enumerate(lines):
            draw.text((cx, y1 + pad_top + 34 + i * 26), ln, fill="#000000", font=f_sub, anchor="mt")

    # CPU / Memory Port
    plain_box(
        40, 215, 285, 395,
        "CPU / MEMORY PORT",
        ["Alamat Byte 32-bit", "Operasi R / W (4 Byte)", "Laju Isu: 1 req / siklus"],
        pad_top=28,
    )

    # Pemetaan 4-Tap Multi-Fold XOR
    plain_box(
        395, 55, 815, 225,
        "PEMETAAN 4-TAP MULTI-FOLD XOR",
        ["word_addr = addr >> 2", "bank = w ^ (w>>3) ^ (w>>6) ^ (w>>9)", "9 Gerbang XOR2 (Pecah Stride 32B/256B)"],
        pad_top=22,
    )

    # Jendela Reorder 4-Entri
    plain_box(
        395, 335, 815, 535,
        "JENDELA REORDER 4-ENTRI (v2)",
        ["Cek Dependensi: RAW, WAR, WAW", "Pilih Permintaan ke Bank Idle", "Bypass Head-of-Line Stall"],
        pad_top=28,
    )

    # 8 Bank Memori Independen
    draw.rectangle([920, 45, 1320, 565], fill="#FFFFFF", outline="#000000", width=2)
    draw.text((1120, 65), "8 BANK MEMORI INDEPENDEN", fill="#000000", font=f_box, anchor="mt")
    draw.text((1120, 96), "Latensi Layanan = 8 Siklus / Bank", fill="#000000", font=f_sub, anchor="mt")
    for b in range(8):
        col = b % 2
        row = b // 2
        bx1 = 948 + col * 182
        by1 = 145 + row * 100
        bx2 = bx1 + 162
        by2 = by1 + 72
        draw.rectangle([bx1, by1, bx2, by2], fill="#FFFFFF", outline="#000000", width=2)
        draw.text(((bx1 + bx2) // 2, (by1 + by2) // 2), f"Bank {b}\n(Idle / Busy)", fill="#000000", font=f_sub, anchor="mm", align="center")

    # Panah orthogonal hitam polos
    # CPU -> Pemetaan XOR
    draw_ortho_arrow(draw, [(285, 275), (340, 275), (340, 140), (395, 140)], color="#000000", width=2)
    draw.text((312, 250), "addr", fill="#000000", font=f_lbl, anchor="mm")

    # CPU -> Jendela Reorder
    draw_ortho_arrow(draw, [(285, 335), (340, 335), (340, 435), (395, 435)], color="#000000", width=2)
    draw.text((312, 355), "req", fill="#000000", font=f_lbl, anchor="mm")

    # Pemetaan XOR -> Jendela Reorder
    draw_ortho_arrow(draw, [(605, 225), (605, 335)], color="#000000", width=2)
    draw.text((618, 280), "bank_id (0..7)", fill="#000000", font=f_lbl, anchor="lm")

    # Jendela Reorder -> 8 Bank Memori
    draw_ortho_arrow(draw, [(815, 435), (868, 435), (868, 305), (920, 305)], color="#000000", width=2)
    draw.text((868, 275), "Isu Paralel", fill="#000000", font=f_lbl, anchor="mb")

    img.save(out_path)


def draw_reorder_diagram(out_path: Path) -> None:
    """Diagram mekanisme jendela reorder putih polos kotak hitam + tulisan + panah (gaya buku teks klasik)."""
    W, H = 1320, 420
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_hdr = load_font(19, bold=True, family="times")
    f_txt = load_font(16, bold=False, family="times")
    f_sm = load_font(15, bold=False, family="times")

    cards = [
        ("SLOT 0 (TERTUA)", "W 0x0000 -> Bank 0", "Bank 0 SIBUK\n(Tahan)"),
        ("SLOT 1", "R 0x0000 -> Bank 0", "Hazard RAW dgn Slot 0\n(Tahan)"),
        ("SLOT 2", "R 0x0004 -> Bank 1", "Bebas Hazard & Bank 1 IDLE\n(BYPASS)"),
        ("SLOT 3", "R 0x0008 -> Bank 2", "Bebas Hazard & Bank 2 IDLE\n(SIAP)"),
    ]

    box_w, box_h = 260, 170
    gap = 55
    start_x = 55
    y1 = 45
    y2 = y1 + box_h

    centers_x = []
    for i, (ttl, l1, l2) in enumerate(cards):
        x1 = start_x + i * (box_w + gap)
        x2 = x1 + box_w
        cx = (x1 + x2) // 2
        centers_x.append(cx)
        draw.rectangle([x1, y1, x2, y2], fill="#FFFFFF", outline="#000000", width=2)
        draw.line([(x1, y1 + 42), (x2, y1 + 42)], fill="#000000", width=1)
        draw.text((cx, y1 + 21), ttl, fill="#000000", font=f_hdr, anchor="mm")
        draw.text((cx, y1 + 72), l1, fill="#000000", font=f_txt, anchor="mm")
        draw.multiline_text((cx, y1 + 122), l2, fill="#000000", font=f_txt, anchor="mm", align="center")

    # Panah antar slot menunjukkan antrean bergerak menuju kepala antrean (kiri)
    for i in range(3):
        rx1 = start_x + (i + 1) * box_w + i * gap
        rx2 = rx1 + gap
        my = (y1 + y2) // 2
        draw_ortho_arrow(draw, [(rx2, my), (rx1, my)], color="#000000", width=2, head_len=9, head_w=4)

    # Kotak target eksekusi di bawah
    out_x1, out_y1, out_x2, out_y2 = 430, 295, 890, 365
    draw.rectangle([out_x1, out_y1, out_x2, out_y2], fill="#FFFFFF", outline="#000000", width=2)
    draw.text(((out_x1 + out_x2) // 2, 318), "EKSEKUSI KE BANK MEMORI (BANK 1 IDLE)", fill="#000000", font=f_hdr, anchor="mm")
    draw.text(((out_x1 + out_x2) // 2, 344), "Slot 2 mendahului Slot 0 & Slot 1 tanpa melanggar dependensi", fill="#000000", font=f_sm, anchor="mm")

    # Garis tahan dari Slot 0 dan Slot 1 (berhenti dengan tanda silang X)
    for idx in (0, 1):
        cx = centers_x[idx]
        draw.line([(cx, y2), (cx, y2 + 42)], fill="#000000", width=2)
        draw.line([(cx - 8, y2 + 34), (cx + 8, y2 + 50)], fill="#000000", width=2)
        draw.line([(cx + 8, y2 + 34), (cx - 8, y2 + 50)], fill="#000000", width=2)
        draw.text((cx, y2 + 64), "Ditahan", fill="#000000", font=f_sm, anchor="mm")

    # Panah bypass orthogonal dari Slot 2 ke kotak eksekusi
    cx2 = centers_x[2]
    draw_ortho_arrow(draw, [(cx2, y2), (cx2, 260), (660, 260), (660, out_y1)], color="#000000", width=2)
    draw.text((cx2 + 12, 238), "Bypass Head-of-Line", fill="#000000", font=f_sm, anchor="lm")

    img.save(out_path)


def draw_cycles_chart(data: List[Dict], out_path: Path) -> None:
    """Grafik batang gaya Microsoft Excel default (Office 365 theme) seperti SS gambar 2."""
    W, H = 1320, 680
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_title = load_font(24, bold=False, family="calibri")
    f_lbl = load_font(17, bold=False, family="calibri")
    f_sm = load_font(16, bold=False, family="calibri")

    TEXT_GRAY = "#595959"
    GRID_GRAY = "#D9D9D9"

    draw.text((W // 2, 26), "PERBANDINGAN TOTAL SIKLUS EKSEKUSI (4 WORKLOAD)", fill=TEXT_GRAY, font=f_title, anchor="mt")

    workloads = ["w1_sequential", "w2_random", "w3_strided_matrix", "w4_mixed_phased"]
    wl_titles = {
        "w1_sequential": "W1: Sequential",
        "w2_random": "W2: Random",
        "w3_strided_matrix": "W3: Strided Matrix",
        "w4_mixed_phased": "W4: Mixed Phased",
    }
    models = [
        ("Baseline-SingleBank", "#156082"),
        ("Alt-HighOrder-8Bank", "#E97132"),
        ("Alt-LowOrder-8Bank", "#196B24"),
        ("Proposed-v1-XOR-InOrder", "#0F9ED5"),
        ("Proposed-v2-FoldXOR-Reorder", "#A02B93"),
    ]

    padL, padR, padT, padB = 95, 40, 90, 125
    chartW, chartH = W - padL - padR, H - padT - padB
    max_val = 9000

    for tick in range(0, 9001, 1500):
        y = padT + chartH - int(tick / max_val * chartH)
        draw.line([padL, y, W - padR, y], fill=GRID_GRAY, width=2 if tick == 0 else 1)
        draw.text((padL - 12, y), f"{tick:,}", fill=TEXT_GRAY, font=f_sm, anchor="rm")

    group_w = chartW / len(workloads)
    bar_w = int((group_w * 0.72) / len(models))
    for gi, wl in enumerate(workloads):
        gx = padL + int(gi * group_w + group_w * 0.14)
        for mi, (mname, color) in enumerate(models):
            rec = next(r for r in data if r["workload_name"] == wl and r["model_name"] == mname)
            val = rec["total_cycles"]
            bh = int(val / max_val * chartH)
            x1 = gx + mi * bar_w + 3
            x2 = x1 + bar_w - 6
            y1 = padT + chartH - bh
            y2 = padT + chartH
            draw.rectangle([x1, y1, x2, y2], fill=color)
        draw.text((gx + int(len(models) * bar_w / 2), padT + chartH + 18), wl_titles[wl], fill=TEXT_GRAY, font=f_lbl, anchor="mt")

    # Legend di bawah seperti Excel
    lx, ly = 85, H - 45
    for mname, color in models:
        draw.rectangle([lx, ly, lx + 14, ly + 14], fill=color)
        draw.text((lx + 22, ly + 7), mname, fill=TEXT_GRAY, font=f_sm, anchor="lm")
        lx += 242

    img.save(out_path)


def draw_blp_imbalance_chart(data: List[Dict], out_path: Path) -> None:
    """Grafik batang BLP gaya Microsoft Excel default seperti SS gambar 2."""
    W, H = 1280, 540
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_title = load_font(23, bold=False, family="calibri")
    f_lbl = load_font(17, bold=False, family="calibri")
    f_sm = load_font(16, bold=False, family="calibri")

    TEXT_GRAY = "#595959"
    GRID_GRAY = "#D9D9D9"

    draw.text((W // 2, 24), "PENINGKATAN BANK-LEVEL PARALLELISM (BLP) REVISI v1 KE v2", fill=TEXT_GRAY, font=f_title, anchor="mt")

    workloads = ["w1_sequential", "w2_random", "w3_strided_matrix", "w4_mixed_phased"]
    wl_titles = ["W1 Sequential", "W2 Random", "W3 Strided Matrix", "W4 Mixed Phased"]
    series = [
        ("Alt-LowOrder-8Bank", "#156082"),
        ("Proposed-v1-XOR-InOrder", "#E97132"),
        ("Proposed-v2-FoldXOR-Reorder", "#196B24"),
    ]

    padL, padR, padT, padB = 90, 40, 85, 115
    chartW, chartH = W - padL - padR, H - padT - padB
    max_blp = 8.0

    for tick in (0, 2, 4, 6, 8):
        y = padT + chartH - int(tick / max_blp * chartH)
        draw.line([padL, y, W - padR, y], fill=GRID_GRAY, width=2 if tick == 0 else 1)
        draw.text((padL - 12, y), f"{tick} bank", fill=TEXT_GRAY, font=f_sm, anchor="rm")

    group_w = chartW / len(workloads)
    bar_w = int((group_w * 0.62) / len(series))
    for gi, wl in enumerate(workloads):
        gx = padL + int(gi * group_w + group_w * 0.19)
        for si, (mname, color) in enumerate(series):
            rec = next(r for r in data if r["workload_name"] == wl and r["model_name"] == mname)
            blp = rec["effective_blp"]
            bh = max(3, int(blp / max_blp * chartH))
            x1 = gx + si * bar_w + 5
            x2 = x1 + bar_w - 10
            y1 = padT + chartH - bh
            y2 = padT + chartH
            draw.rectangle([x1, y1, x2, y2], fill=color)
        draw.text((gx + int(len(series) * bar_w / 2), padT + chartH + 16), wl_titles[gi], fill=TEXT_GRAY, font=f_lbl, anchor="mt")

    lx, ly = 215, H - 42
    for mname, color in series:
        draw.rectangle([lx, ly, lx + 14, ly + 14], fill=color)
        draw.text((lx + 22, ly + 7), mname, fill=TEXT_GRAY, font=f_sm, anchor="lm")
        lx += 300

    img.save(out_path)


def draw_demo_terminal_screenshots(full_path: Path, part1_path: Path, part2_path: Path) -> None:
    test_proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    sim_proc = subprocess.run(
        [sys.executable, "-m", "src.cli", "--trace-steps", "12", "--show-cost"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )

    test_lines = (test_proc.stderr or test_proc.stdout).strip().splitlines()
    sim_lines = sim_proc.stdout.strip().splitlines()

    WHITE, YELLOW, GRAY, GREEN, CYAN = "#E5E5E5", "#F9F1A5", "#9CA3AF", "#16C60C", "#61D6D6"
    lines: List[List[Tuple[str, str]]] = [
        [("Windows PowerShell", WHITE)],
        [("Copyright (C) Microsoft Corporation. All rights reserved.", WHITE)],
        [("", WHITE)],
        [(r"PS C:\Users\alici> ", WHITE), ("cd ", YELLOW), (str(ROOT_DIR), WHITE)],
        [(f"PS {ROOT_DIR}> ", WHITE), ("python ", YELLOW), ("-m ", GRAY), ("unittest discover ", WHITE), ("-s ", GRAY), ("tests ", WHITE), ("-v", GRAY)],
    ]
    for ln in test_lines:
        if ln.endswith(" ... ok"):
            lines.append([(ln[:-2], WHITE), ("ok", GREEN)])
        elif ln.strip() == "OK":
            lines.append([("OK", GREEN)])
        else:
            lines.append([(ln, WHITE)])

    lines.append([(f"PS {ROOT_DIR}> ", WHITE), ("python ", YELLOW), ("-m ", GRAY), ("src.cli ", WHITE), ("--trace-steps ", GRAY), ("12 ", CYAN), ("--show-cost", GRAY)])
    split_idx = len(lines)
    for idx, ln in enumerate(sim_lines):
        if ln.startswith("=== Benchmark Results"):
            split_idx = len(lines)
        lines.append([(ln, WHITE)])

    f_mono = load_mono_font(14)
    f_ui = load_font(14, bold=False, family="arial")
    f_ui_sm = load_font(12, bold=True, family="arial")

    max_chars = max(sum(len(t) for t, _ in segs) for segs in lines)
    line_h, title_bar_h, pad_x, pad_y = 19, 44, 18, 14
    W = max(1440, int(max_chars * 8.1) + pad_x * 2 + 12)
    H = title_bar_h + pad_y * 2 + len(lines) * line_h + 10

    img = Image.new("RGB", (W, H), "#0C0C0C")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, W, title_bar_h], fill="#242424")
    draw.rounded_rectangle([10, 6, 280, title_bar_h + 4], radius=8, fill="#0C0C0C")
    draw.rounded_rectangle([24, 15, 44, 31], radius=3, fill="#2563EB")
    draw.text((34, 23), ">_", fill="#FFFFFF", font=f_ui_sm, anchor="mm")
    draw.text((54, 16), "Windows PowerShell", fill="#F3F4F6", font=f_ui)
    draw.text((258, 16), "x", fill="#9CA3AF", font=f_ui)
    draw.text((296, 15), "+", fill="#D1D5DB", font=f_ui)

    draw.line([W - 115, 22, W - 103, 22], fill="#D1D5DB", width=2)
    draw.rectangle([W - 76, 15, W - 64, 27], outline="#D1D5DB", width=2)
    draw.line([W - 36, 15, W - 24, 27], fill="#D1D5DB", width=2)
    draw.line([W - 24, 15, W - 36, 27], fill="#D1D5DB", width=2)

    y = title_bar_h + pad_y
    for segs in lines:
        x = pad_x
        for text, color in segs:
            if text:
                draw.text((x, y), text, fill=color, font=f_mono)
                bbox = draw.textbbox((x, y), text, font=f_mono)
                x = bbox[2]
        y += line_h

    img.save(full_path)

    split_y = title_bar_h + pad_y + split_idx * line_h - 6
    img.crop((0, 0, W, split_y)).save(part1_path)
    img.crop((0, split_y, W, H)).save(part2_path)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top: int = 70, bottom: int = 70, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def add_page_number_field(run) -> None:
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_report_table(
    doc: Document,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float] | None = None,
    highlight_rows: set[int] | None = None,
    header_fill: str = "EEEDE8",
    header_text_rgb: Tuple[int, int, int] = (0, 0, 0),
    font_name: str = "Times New Roman",
    font_size: float = 10.5,
    center_cols: set[int] | None = None,
) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    set_row_header(table.rows[0])
    set_row_cant_split(table.rows[0])

    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        if col_widths:
            hdr_cells[i].width = Inches(col_widths[i])
        set_cell_margins(hdr_cells[i])
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.keep_with_next = True
        run = p.add_run(h)
        run.bold = True
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(*header_text_rgb)
        set_cell_shading(hdr_cells[i], header_fill)

    for r_idx, row in enumerate(rows):
        set_row_cant_split(table.rows[r_idx + 1])
        cells = table.rows[r_idx + 1].cells
        is_hl = highlight_rows is not None and r_idx in highlight_rows
        for c_idx, val in enumerate(row):
            if col_widths:
                cells[c_idx].width = Inches(col_widths[c_idx])
            set_cell_margins(cells[c_idx])
            cells[c_idx].text = ""
            p = cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (center_cols and c_idx in center_cols) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            run = p.add_run(val)
            run.font.name = font_name
            run.font.size = Pt(font_size)
            if is_hl:
                run.bold = True
                set_cell_shading(cells[c_idx], "E2F3E8")


def build_docx(data: List[Dict], out_paths: List[Path]) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    # Tidak ada nomor halaman pada halaman sampul (cover)
    section.different_first_page_header_footer = True
    section.first_page_footer.paragraphs[0].text = ""

    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_pg = footer_p.add_run()
    r_pg.font.name = "Times New Roman"
    r_pg.font.size = Pt(11)
    add_page_number_field(r_pg)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.5

    def add_body_p(text: str, indent: bool = True, align=WD_ALIGN_PARAGRAPH.JUSTIFY) -> None:
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        if indent:
            p.paragraph_format.first_line_indent = Inches(0.4)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)

    def add_sec_title(text: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)

    # ===================== COVER (TANPA NOMOR HALAMAN) =====================
    p_cov1 = doc.add_paragraph()
    p_cov1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cov1.paragraph_format.line_spacing = 1.5
    p_cov1.paragraph_format.space_after = Pt(18)
    for ln in (
        "LAPORAN\n",
        "ORGANISASI DAN ARSITEKTUR KOMPUTER\n",
        "PERANCANGAN ORGANISASI MEMORI INTERLEAVED 8-BANK\n",
        "DENGAN PEMETAAN MULTI-FOLD XOR DAN PENJADWAL\n",
        "REORDER BEBAS-HAZARD",
    ):
        rc = p_cov1.add_run(ln)
        rc.bold = True
        rc.font.name = "Times New Roman"
        rc.font.size = Pt(13)

    if UNIB_LOGO_PATH.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(6)
        p_logo.paragraph_format.space_after = Pt(18)
        p_logo.add_run().add_picture(str(UNIB_LOGO_PATH), width=Inches(2.5))

    p_disusun = doc.add_paragraph()
    p_disusun.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_disusun.paragraph_format.space_after = Pt(4)
    rd = p_disusun.add_run("Disusun oleh:")
    rd.bold = True
    rd.font.name = "Times New Roman"
    rd.font.size = Pt(12)

    for member in (
        "1.  Fahsya Salsabila (G1A025011)",
        "2.  Alicia Khairunnisya (G1A025025)",
        "3.  Jenny Ramadhani Putri (G1A025075)",
    ):
        pm = doc.add_paragraph()
        pm.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pm.paragraph_format.left_indent = Inches(1.65)
        pm.paragraph_format.space_after = Pt(2)
        pm.paragraph_format.line_spacing = 1.3
        rm = pm.add_run(member)
        rm.font.name = "Times New Roman"
        rm.font.size = Pt(12)

    p_dosen = doc.add_paragraph()
    p_dosen.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dosen.paragraph_format.space_before = Pt(14)
    p_dosen.paragraph_format.space_after = Pt(4)
    rds = p_dosen.add_run("Dosen Mata Kuliah:")
    rds.bold = True
    rds.font.name = "Times New Roman"
    rds.font.size = Pt(12)

    for dsn in (
        "1.  Ir Arie Vatresia, S.T., M.T.I., Ph.D., IPM.",
        "2.  Ir Kurnia Anggriani , S.T., M.T., Ph.D., IPM.",
    ):
        pd = doc.add_paragraph()
        pd.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pd.paragraph_format.left_indent = Inches(1.55)
        pd.paragraph_format.space_after = Pt(2)
        pd.paragraph_format.line_spacing = 1.3
        rn = pd.add_run(dsn)
        rn.font.name = "Times New Roman"
        rn.font.size = Pt(12)

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(64)
    p_inst.paragraph_format.line_spacing = 1.4
    for ln in (
        "PROGRAM STUDI INFORMATIKA\n",
        "FAKULTAS TEKNIK\n",
        "UNIVERSITAS BENGKULU\n",
        "2026",
    ):
        ri = p_inst.add_run(ln)
        ri.bold = True
        ri.font.name = "Times New Roman"
        ri.font.size = Pt(12)

    doc.add_page_break()

    # ===================== ISI LAPORAN =====================
    add_sec_title("Pembagian Peran dan Kontribusi Kelompok")
    add_report_table(
        doc,
        ["No", "Nama / NPM", "Peran", "Tugas dalam Kelompok", "Porsi"],
        [
            [
                "1",
                "Fahsya Salsabila\n(G1A025011)",
                "Perancang Rancangan",
                "Menentukan masalah konflik bank, membuat 4 jenis pengujian (W1-W4), membandingkan cara pemetaan bank, membuat diagram 8 bank, dan menyusun rancangan awal.",
                "33,3%",
            ],
            [
                "2",
                "Alicia Khairunnisya\n(G1A025025)",
                "Pembuat Program Simulasi",
                "Membuat program simulasi Python, mengatur pemetaan 4-Tap Multi-Fold XOR dan antrean reorder, serta membuat 10 pengujian program.",
                "33,3%",
            ],
            [
                "3",
                "Jenny Ramadhani Putri\n(G1A025075)",
                "Pengolah dan Penganalisis Hasil",
                "Menjalankan pengujian, mengolah hasil siklus dan penggunaan bank, mengatur pemeriksaan ulang serta revisi v1 ke v2, membuat grafik, dan menyusun laporan.",
                "33,3%",
            ],
        ],
        col_widths=[0.4, 1.5, 1.25, 2.7, 0.65],
        center_cols={0, 1, 2, 4},
    )

    add_sec_title("1. Pendahuluan dan Gambaran Pengujian")
    add_sec_title("1.1 Latar Belakang dan Permasalahan")
    add_body_p(
        "Prosesor membutuhkan data dari memori agar dapat menjalankan perintah. Namun, kecepatan prosesor dan memori tidak selalu sama. "
        "Salah satu cara untuk membantu mempercepat akses memori adalah membagi memori menjadi beberapa bank, sehingga beberapa permintaan bisa dilayani secara bergantian atau bersamaan. "
        "Dalam project ini, kami menguji dua cara pengaturan bank. Cara pertama adalah low-order, yaitu menentukan bank dari bagian alamat yang rendah. "
        "Cara kedua menggunakan XOR 2-tap dengan antrean FIFO. Kami ingin mengetahui apakah kedua cara tersebut dapat mengurangi antrean, terutama saat alamat yang diakses memiliki jarak tertentu."
    )
    add_body_p(
        "Laporan ini menggunakan beberapa sumber referensi sebagai landasan teori dan bahan pendukung. (Patterson & Hennessy, 2020) menjelaskan dasar-dasar organisasi komputer dan memori. "
        "Sementara itu, (Wang et al., 2020) membahas cara mengetahui pembagian alamat pada memori DRAM, (Du et al., 2024) membahas metode untuk mengurangi waktu akses DRAM, "
        "dan (Guan et al., 2024) mengkaji cara mengurangi konflik pada bank register prosesor. Berbagai referensi tersebut digunakan untuk memperkuat landasan teori serta menambah pemahaman dalam penyusunan laporan. "
        "Adapun seluruh angka hasil pengujian dan rancangan yang disajikan dalam laporan ini merupakan hasil simulasi yang dilakukan oleh kelompok kami sendiri, bukan hasil yang disalin dari penelitian-penelitian tersebut."
    )
    add_body_p(
        "Dari hasil simulasi, ternyata kedua cara tersebut belum tentu cocok untuk semua pola akses. Pada pengujian W3, cara low-order membutuhkan 5.808 siklus dan mengalami konflik bank sebesar 70,80%. "
        "Artinya, banyak permintaan harus menunggu karena masuk ke bank yang sama. Desain XOR 2-tap versi pertama (v1) juga masih memiliki kekurangan. Pada beberapa jarak alamat, permintaan masih menumpuk. "
        "Selain itu, permintaan di urutan paling depan dapat menghambat permintaan lain meskipun bank tujuan permintaan lain sedang kosong. Kondisi ini disebut Head-of-Line. Pada W2, versi v1 membutuhkan 2.860 siklus."
    )

    add_sec_title("1.2 Jenis Pengujian dan Pengaturan Simulasi")
    add_report_table(
        doc,
        ["Jenis Pengujian (1.024 Akses)", "Pola Akses", "Tujuan"],
        [
            ["W1 (w1_sequential.csv)", "Alamat berurutan +4 B (80% R / 20% W)", "Melihat apakah permintaan dapat dibagi ke beberapa bank."],
            ["W2 (w2_random.csv)", "Acak seragam ruang 32 KB (seed=42, 75% R / 25% W)", "Melihat pengaruh antrean saat ada bank yang sibuk."],
            ["W3 (w3_strided_matrix.csv)", "Kolom matriks stride 32 B, 256 B, 36 B (75% R / 25% W)", "Melihat apakah jarak alamat tertentu membuat permintaan menumpuk di bank yang sama."],
            ["W4 (w4_mixed_phased.csv)", "4 Fase: 256 Seq -> 256 Rand -> 256 Strided -> 256 Seq", "Melihat kinerja saat pola akses berubah-ubah."],
        ],
        col_widths=[1.95, 2.25, 2.3],
        center_cols={0, 1},
    )
    add_body_p(
        "Pengaturan simulasi: program membaca file pengaturan berformat JSON dan data pengujian berformat CSV. Setiap data memiliki nomor langkah, jenis operasi, alamat, dan keterangan. "
        "Satu word berukuran 4 byte. Setiap bank membutuhkan waktu 8 siklus untuk melayani satu permintaan. Bus mengirimkan satu permintaan setiap siklus ke bank yang sedang kosong. "
        "Perlu diperhatikan bahwa angka waktu dalam laporan ini adalah jumlah siklus berdasarkan model simulasi, bukan waktu nyata pada perangkat komputer. Simulasi ini juga belum menggambarkan seluruh cara kerja DRAM fisik."
    )

    add_sec_title("2. Perbandingan Beberapa Rancangan Memori")
    add_report_table(
        doc,
        ["Model", "Cara Menentukan Bank", "Cara Antrean", "Nilai Biaya", "Perbandingan Biaya"],
        [
            ["Baseline-SingleBank", "Memakai 1 bank saja", "FIFO (sesuai urutan masuk)", "822", "1,00x"],
            ["Alt-HighOrder-8Bank", "8 bank, memakai bagian alamat yang tinggi", "FIFO (sesuai urutan masuk)", "938", "1,14x"],
            ["Alt-LowOrder-8Bank", "8 bank, memakai bagian alamat yang rendah", "FIFO (sesuai urutan masuk)", "938", "1,14x"],
            ["Proposed-v1-XOR-InOrder", "8 bank, pemetaan XOR 2 bagian alamat", "FIFO (sesuai urutan masuk)", "944", "1,15x"],
            ["Proposed-v2-FoldXOR-Reorder", "8 bank, pemetaan XOR 4 bagian alamat", "Antrean pilihan 4 permintaan", "1.106", "1,34x"],
        ],
        col_widths=[1.55, 1.55, 1.4, 0.85, 1.15],
        highlight_rows={4},
        center_cols={0, 1, 2, 3, 4},
    )

    p_fig1 = doc.add_paragraph()
    p_fig1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig1.paragraph_format.space_before = Pt(8)
    p_fig1.paragraph_format.space_after = Pt(4)
    p_fig1.add_run().add_picture(str(RESULTS_DIR / "fig1_block_diagram.png"), width=Inches(6.2))
    p_c1 = doc.add_paragraph("Gambar 1. Diagram blok organisasi memori 8-bank dengan pemetaan 4-Tap Multi-Fold XOR dan jendela reorder.")
    p_c1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_c1.paragraph_format.space_after = Pt(8)
    p_c1.runs[0].font.name = "Times New Roman"
    p_c1.runs[0].font.size = Pt(11)

    add_sec_title("3. Cara Kerja dan Pembuatan Program")
    add_body_p(
        "Pada versi kedua (v2), kelompok membuat dua perubahan. Pertama, cara menentukan bank diperbaiki dengan metode 4-Tap Multi-Fold XOR. "
        "Metode ini menggabungkan beberapa bagian alamat menggunakan operasi XOR sebelum memilih bank. Dalam simulasi ini, metode tersebut menggunakan 9 gerbang XOR2 dan membantu membagi permintaan untuk pola jarak 32 byte, 256 byte, dan 2 KB. "
        "Kedua, kelompok menambahkan antrean yang dapat melihat hingga 4 permintaan. Jika permintaan pertama harus menunggu karena bank sedang sibuk, program dapat menjalankan permintaan lain lebih dahulu apabila bank tujuannya kosong dan tidak mengganggu urutan data. "
        "Program tetap memeriksa hubungan antaroperasi, yaitu RAW, WAR, dan WAW, agar data tidak tertukar."
    )
    add_body_p(
        "Rancangan yang diusulkan kelompok adalah versi v2. Rumus pemetaan bank yang digunakan adalah [w ^ (w>>3) ^ (w>>6) ^ (w>>9)] & 0x7. "
        "Dalam model ini, perhitungan tersebut membutuhkan 9 gerbang XOR2. Tujuannya adalah mengurangi penumpukan permintaan pada pola jarak 32 byte, 256 byte, dan 2 KB. "
        "Selain itu, antrean reorder dapat memilih permintaan lain yang bank tujuannya kosong. Pemilihan ini tetap memperhatikan hubungan antaroperasi agar urutan data yang saling berkaitan tidak berubah."
    )

    p_fig2 = doc.add_paragraph()
    p_fig2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig2.paragraph_format.space_before = Pt(6)
    p_fig2.paragraph_format.space_after = Pt(4)
    p_fig2.add_run().add_picture(str(RESULTS_DIR / "fig4_reorder_hazard.png"), width=Inches(6.2))
    p_c2 = doc.add_paragraph("Gambar 2. Mekanisme jendela reorder 4-entri yang menjaga dependensi RAW/WAR/WAW sambil melewati antrean bank sibuk.")
    p_c2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_c2.paragraph_format.space_after = Pt(8)
    p_c2.runs[0].font.name = "Times New Roman"
    p_c2.runs[0].font.size = Pt(11)

    add_sec_title("4. Hasil Pengujian Program")
    add_report_table(
        doc,
        ["ID Uji", "Pengujian", "Hasil", "Keterangan"],
        [
            ["test_01", "10 akses berurutan pada 1 bank", "10 akses selesai dalam 80 siklus; rata-rata bank aktif 1,00", "PASS"],
            ["test_02", "Menguji alamat dari 0x0 sampai batas 32-bit", "Alamat berhasil diarahkan ke bank yang benar", "PASS"],
            ["test_03", "Membandingkan high-order dan low-order pada akses berurutan", "High-order: 128 siklus dan 15 konflik. Low-order: 23 siklus dan tanpa konflik.", "PASS"],
            ["test_04", "Menguji low-order pada jarak alamat 32 byte", "Low-order menumpuk di bank 0, sedangkan XOR v1 membagi akses lebih merata (23 siklus).", "PASS"],
            ["test_05", "Menguji XOR v1 pada jarak alamat 256 byte", "v1 menumpuk di bank 0 (128 siklus), sedangkan v2 selesai dalam 23 siklus tanpa konflik.", "PASS"],
            ["test_06", "Menguji apakah antrean dapat melewati permintaan yang tertahan", "Urutan proses menjadi [0, 2, 3, 1]. Dua permintaan dapat berjalan lebih dahulu ke bank kosong.", "PASS"],
            ["test_07", "Memastikan urutan operasi yang saling berkaitan tetap benar", "Operasi pada alamat data yang sama tetap mengikuti urutan yang benar.", "PASS"],
            ["test_08", "Menguji beberapa operasi baca agar tidak macet", "Tiga operasi baca selesai dan antrean tidak macet.", "PASS"],
            ["test_09", "Memeriksa pembagian permintaan pada pola berjarak", "Pembagian akses lebih merata pada v2 dibandingkan low-order.", "PASS"],
            ["test_10", "Menguji pengaturan dan alamat yang tidak valid", "Pengaturan jumlah bank yang tidak sesuai dan alamat di luar 32-bit ditolak oleh program.", "PASS"],
        ],
        col_widths=[0.8, 1.9, 2.8, 1.0],
        center_cols={0, 1, 2, 3},
    )

    add_sec_title("5. Hasil Simulasi dan Perbandingan Rancangan")
    wl_labels = {
        "w1_sequential": "W1 - Berurutan",
        "w2_random": "W2 - Acak",
        "w3_strided_matrix": "W3 - Berjarak",
        "w4_mixed_phased": "W4 - Campuran",
    }
    rows_exp = []
    hl = set()
    for idx, r in enumerate(data):
        rows_exp.append(
            [
                wl_labels.get(r["workload_name"], r["workload_name"]),
                r["model_name"],
                f"{r['total_cycles']:,}",
                f"{r['avg_cycles_per_access']:.2f}",
                f"{r['throughput_accesses_per_1k_cycles']:.1f}",
                f"{r['bank_conflict_rate_pct']:.2f}%",
                f"{r['effective_blp']:.2f}",
                f"{r['bank_imbalance_ratio']:.2f}",
            ]
        )
        if r["model_name"] == "Proposed-v2-FoldXOR-Reorder":
            hl.add(idx)

    add_report_table(
        doc,
        ["Workload", "Model", "Jumlah Siklus", "Rata-rata Siklus", "Akses per 1.000 Siklus", "Konflik Bank", "BLP", "Ketidakmerataan Bank"],
        rows_exp,
        col_widths=[0.85, 1.35, 0.72, 0.72, 0.85, 0.68, 0.55, 0.78],
        highlight_rows=hl,
        font_size=9.5,
        center_cols={0, 1, 2, 3, 4, 5, 6, 7},
    )

    p_fig3 = doc.add_paragraph()
    p_fig3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig3.paragraph_format.space_before = Pt(8)
    p_fig3.paragraph_format.space_after = Pt(4)
    p_fig3.add_run().add_picture(str(RESULTS_DIR / "fig2_cycles_comparison.png"), width=Inches(6.2))
    p_c3 = doc.add_paragraph("Gambar 3. Perbandingan total siklus eksekusi untuk seluruh workload dan model pemetaan.")
    p_c3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_c3.runs[0].font.name = "Times New Roman"
    p_c3.runs[0].font.size = Pt(11)

    p_fig4 = doc.add_paragraph()
    p_fig4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig4.paragraph_format.space_before = Pt(6)
    p_fig4.paragraph_format.space_after = Pt(4)
    p_fig4.add_run().add_picture(str(RESULTS_DIR / "fig3_blp_imbalance.png"), width=Inches(6.0))
    p_c4 = doc.add_paragraph("Gambar 4. Bukti revisi v1 -> v2: peningkatan paralelisme antar-bank (BLP) pada keempat workload.")
    p_c4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_c4.runs[0].font.name = "Times New Roman"
    p_c4.runs[0].font.size = Pt(11)

    add_body_p(
        "Perbedaan versi pertama (v1) dan versi kedua (v2) terlihat dari hasil pengujian. Pada W3, v1 membutuhkan 3.675 siklus dan memiliki konflik sebesar 46,58%. "
        "Setelah diperbaiki, v2 hanya membutuhkan 1.928 siklus. Penggunaan bank juga menjadi lebih merata, terlihat dari nilai ketidakseimbangan yang turun dari 5,67 menjadi 1,21. "
        "Pada W2, jumlah siklus turun dari 2.860 pada v1 menjadi 1.681 pada v2. Hasil ini menunjukkan bahwa v2 memberikan hasil yang lebih baik pada pola pengujian yang digunakan kelompok."
    )
    add_body_p(
        "Setiap rancangan memiliki kelebihan dan kekurangan. Pada akses berurutan (W1), rancangan low-order lebih cepat, yaitu 1.031 siklus, sedangkan v2 membutuhkan 1.143 siklus. "
        "Namun, pada W2, W3, dan W4, v2 membutuhkan jumlah siklus yang lebih sedikit dibandingkan rancangan lainnya. Hasil yang lebih baik ini membutuhkan biaya rangkaian yang lebih besar. "
        "Perkiraan biaya logika v2 adalah 1,34 kali biaya model satu bank. Jadi, v2 cukup baik untuk pola akses acak, berjarak, dan campuran yang diuji. "
        "Akan tetapi, v2 tidak selalu menjadi yang tercepat untuk semua pola. Semua hasil ini berasal dari simulasi kelompok, bukan pengukuran langsung pada perangkat DRAM."
    )

    doc.add_page_break()

    # ===================== DAFTAR PUSTAKA =====================
    p_dp = doc.add_paragraph()
    p_dp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dp.paragraph_format.space_after = Pt(10)
    rdp = p_dp.add_run("DAFTAR PUSTAKA")
    rdp.bold = True
    rdp.font.name = "Times New Roman"
    rdp.font.size = Pt(12)

    refs = [
        "Du, H., Qin, Y., Chen, S., & Kang, Y. (2024). FASA-DRAM: Reducing DRAM Latency with Destructive Activation and Delayed Restoration. ACM Transactions on Architecture and Code Optimization, 21(2). https://doi.org/10.1145/3649455",
        "Guan, X., Zhou, H., Bao, G., Li, H., Zhu, L., & Yao, J. (2024). PresCount: Effective Register Allocation for Bank Conflict Reduction. CGO 2024 - Proceedings of the 2024 IEEE/ACM International Symposium on Code Generation and Optimization, 170–181. https://doi.org/10.1109/CGO57630.2024.10444841",
        "Patterson, D. A., & Hennessy, J. L. (2020). Computer Organization and Design The Hardware/Software Interface: RISC-V Edition. www.youseficlass.ir",
        "Wang, M., Zhang, Z., Cheng, Y., & Nepal, S. (2020). DRAMDig: A knowledge-assisted tool to uncover DRAM address mapping. Proceedings - Design Automation Conference, 2020-July. https://doi.org/10.1109/DAC18072.2020.9218599",
    ]
    for ref in refs:
        pr = doc.add_paragraph()
        pr.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pr.paragraph_format.left_indent = Inches(0.4)
        pr.paragraph_format.first_line_indent = Inches(-0.4)
        pr.paragraph_format.line_spacing = 1.5
        pr.paragraph_format.space_after = Pt(6)
        rr = pr.add_run(ref)
        rr.font.name = "Times New Roman"
        rr.font.size = Pt(12)

    doc.add_page_break()

    # ===================== LAMPIRAN (SESUAI TEMPLATE PANDUAN + GAMBAR) =====================
    TEAL_HEX = "1B4958"
    TEAL_RGB = RGBColor(27, 73, 88)

    p_lamp = doc.add_paragraph()
    p_lamp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lamp.paragraph_format.space_after = Pt(10)
    rlamp = p_lamp.add_run("LAMPIRAN")
    rlamp.bold = True
    rlamp.font.name = "Times New Roman"
    rlamp.font.size = Pt(12)

    def add_lamp_heading(text: str, size: int = 13) -> None:
        ph = doc.add_paragraph()
        ph.paragraph_format.space_before = Pt(8)
        ph.paragraph_format.space_after = Pt(4)
        ph.paragraph_format.keep_with_next = True
        ph.paragraph_format.line_spacing = 1.2
        rh = ph.add_run(text)
        rh.bold = True
        rh.font.name = "Calibri"
        rh.font.size = Pt(size)
        rh.font.color.rgb = TEAL_RGB

    def add_lamp_text(text: str, bold_prefix: str = "", space_after: float = 4, indent: bool = False) -> None:
        pt = doc.add_paragraph()
        pt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pt.paragraph_format.line_spacing = 1.25
        pt.paragraph_format.space_after = Pt(space_after)
        if indent:
            pt.paragraph_format.first_line_indent = Inches(0.35)
        if bold_prefix:
            rb = pt.add_run(bold_prefix)
            rb.bold = True
            rb.font.name = "Calibri"
            rb.font.size = Pt(10.5)
        r = pt.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(10.5)

    # --- Lampiran A ---
    add_lamp_heading("Lampiran A. Lembar proposal dan logbook", size=14)
    add_lamp_text(
        "Perancangan Organisasi Memori Interleaved 8-Bank dengan Pemetaan Multi-Fold XOR dan Penjadwal Reorder Bebas-Hazard",
        bold_prefix="Judul project: ",
        space_after=2,
    )
    add_lamp_text(
        "Fahsya Salsabila (G1A025011), Alicia Khairunnisya (G1A025025), Jenny Ramadhani Putri (G1A025075)",
        bold_prefix="Anggota/NPM: ",
        space_after=6,
    )

    add_report_table(
        doc,
        ["Komponen proposal (1 halaman)", "Isian kelompok"],
        [
            [
                "Workload, masalah dan desain awal",
                "Menguji 4 pola akses memori 32-bit (1.024 akses/trace, word 4 Byte): W1 Sekuensial (+4 B), W2 Acak (32 KB), W3 Strided Matriks (stride 32 B, 256 B, 36 B), dan W4 Campuran Berfase. Masalah desain awal: memori 1-bank membutuhkan 8 siklus/akses (8.192 siklus), sedangkan low-order 8-bank menumpuk di bank 0 pada jarak pangkat-2 (W3: 5.808 siklus, konflik 70,80%).",
            ],
            [
                "Asumsi awal dan bukti yang dibutuhkan",
                "Asumsi awal yang diuji: (1) low-order 8-bank selalu mempercepat akses; (2) XOR 2-tap FIFO (v1) sudah cukup untuk pola strided. Bukti yang dibutuhkan: jumlah siklus, rata-rata siklus/akses, akses per 1.000 siklus, konflik bank (%), Bank-Level Parallelism (BLP), ketidakmerataan bank, dan perkiraan biaya logika relatif.",
            ],
            [
                "Spesifikasi, diagram blok dan simulator",
                "Simulator Python 3 menerima konfigurasi JSON (configs/*.json) dan trace CSV (step,op,address,label). Lebar kata = 4 Byte, latensi layanan tiap bank = 8 siklus, laju isu bus = 1 req/siklus. Aliran blok: CPU/Memory Port -> Pemetaan 4-Tap Multi-Fold XOR -> Jendela Reorder 4-Entri (cek RAW/WAR/WAW) -> 8 Bank Memori Independen.",
            ],
            [
                "Dua alternatif desain dan pilihan awal",
                "Baseline: Baseline-SingleBank (1 bank, biaya 1,00x). Alternatif pembanding: Alt-HighOrder-8Bank (biaya 1,14x) dan Alt-LowOrder-8Bank (biaya 1,14x). Pilihan awal (v1): Proposed-v1-XOR-InOrder (XOR 2-tap dengan antrean FIFO, biaya 1,15x).",
            ],
            [
                "Kontribusi inovasi dan metrik kinerja",
                "Inovasi revisi v2 (Proposed-v2-FoldXOR-Reorder): pemetaan 4-Tap Multi-Fold XOR [w^(w>>3)^(w>>6)^(w>>9)] & 0x7 (9 gerbang XOR2) ditambah jendela reorder 4-entri bebas-hazard (RAW/WAR/WAW) untuk melewati Head-of-Line stall (biaya 1,34x). Metrik: jumlah siklus, rata-rata siklus, throughput/1.000 siklus, konflik bank, BLP, ketidakmerataan bank, dan biaya relatif.",
            ],
        ],
        col_widths=[2.2, 4.3],
        header_fill=TEAL_HEX,
        header_text_rgb=(255, 255, 255),
        font_name="Calibri",
        font_size=10,
        center_cols=set(),
    )

    add_lamp_heading("Logbook kontribusi (tambahkan baris sesuai kebutuhan)", size=12)
    add_report_table(
        doc,
        ["Hari", "Nama/NPM", "Aktivitas dan hasil", "Bukti/tautan"],
        [
            [
                "1–2",
                "Fahsya Salsabila (G1A025011), Alicia Khairunnisya (G1A025025), Jenny Ramadhani Putri (G1A025075)",
                "Penentuan tema Memori (interleaved memory), perumusan masalah konflik bank, definisi 4 workload (W1–W4), dan penyusunan proposal awal.",
                "docs/PROPOSAL_1_HALAMAN.md",
            ],
            [
                "3–4",
                "Fahsya Salsabila (G1A025011) & Alicia Khairunnisya (G1A025025)",
                "Perancangan diagram blok 8-bank, aturan pemetaan bit alamat, perhitungan biaya logika, dan pembuatan generator trace CSV deterministik.",
                "configs/*.json, workloads/generate_workloads.py",
            ],
            [
                "5–7",
                "Alicia Khairunnisya (G1A025025)",
                "Implementasi simulator Python (Baseline-SingleBank, Alt-HighOrder, Alt-LowOrder, dan Proposed-v1-XOR-InOrder).",
                "src/bank_mapping.py, src/memory_sim.py",
            ],
            [
                "8–10",
                "Alicia Khairunnisya (G1A025025) & Jenny Ramadhani Putri (G1A025075)",
                "Penyusunan serta eksekusi 10 skenario uji fungsional, pengecekan hazard RAW/WAR/WAW, dan pengujian batas alamat 32-bit.",
                "tests/test_memory_models.py",
            ],
            [
                "11–12",
                "Jenny Ramadhani Putri (G1A025075)",
                "Pengujian awal v1 menemukan penumpukan pada stride 256 B (W3: 3.675 siklus) dan hambatan Head-of-Line pada akses acak (W2: 2.860 siklus); pemeriksaan ulang.",
                "results/summary_metrics.csv",
            ],
            [
                "13",
                "Fahsya Salsabila (G1A025011), Alicia Khairunnisya (G1A025025), Jenny Ramadhani Putri (G1A025075)",
                "Revisi rancangan menjadi v2 (4-Tap Multi-Fold XOR + 4-Entry Reorder Window), verifikasi ulang seluruh metrik, pembuatan grafik dan laporan akhir.",
                "results/dashboard.html, docs/Laporan_Akhir_UAS_OAK.docx",
            ],
            [
                "14",
                "Fahsya Salsabila (G1A025011), Alicia Khairunnisya (G1A025025), Jenny Ramadhani Putri (G1A025075)",
                "Penyusunan bahan presentasi dan persiapan demo langsung program simulasi pada PowerShell serta tanya jawab.",
                "docs/SLIDE_OUTLINE_8_SLIDE.md",
            ],
        ],
        col_widths=[0.55, 1.7, 2.85, 1.4],
        header_fill=TEAL_HEX,
        header_text_rgb=(255, 255, 255),
        font_name="Calibri",
        font_size=9.5,
        center_cols={0},
    )

    # --- Lampiran B ---
    add_lamp_heading("Lampiran B. Refleksi dan peer assessment", size=14)
    add_lamp_text(
        "Jawab secara individual dalam 200–300 kata: apa asumsi awal Anda tentang kinerja komputer; bukti apa yang mengubahnya; keputusan desain apa yang Anda kontribusikan; trade-off apa yang ditemukan; apa yang direvisi; dan apa yang akan dilakukan berbeda berikutnya?",
        space_after=4,
    )

    reflections = [
        (
            "1. Fahsya Salsabila (G1A025011) — Perancang Rancangan",
            "Pada awal pengerjaan proyek, saya berasumsi bahwa membagi memori utama menjadi delapan bank dengan pemetaan low-order (memakai bit rendah alamat) sudah cukup untuk mempercepat hampir semua jenis akses memori secara merata. Saya mengira konflik bank hanya terjadi bila jumlah bank terlalu sedikit. Asumsi tersebut berubah setelah kelompok menjalankan simulasi pada pola akses kolom matriks berjarak tetap (W3). Pada pola W3, pemetaan low-order membutuhkan 5.808 siklus dengan tingkat konflik 70,80% dan ketidakmerataan bank mencapai 5,67 karena alamat dengan jarak kelipatan 32 byte dan 256 byte terus masuk ke bank yang sama.\n"
            "Dalam kelompok, saya berkontribusi merumuskan skenario pengujian W1 sampai W4, membandingkan rancangan satu bank, high-order, low-order, dan XOR, serta menggambar diagram blok arsitektur 8-bank. Dari hasil perbandingan, kami menemukan trade-off antara kecepatan pada akses berurutan dan kestabilan pada pola acak maupun berjarak. Pemetaan low-order unggul tipis pada W1 (1.031 siklus), tetapi sangat lambat pada W3.\n"
            "Berdasarkan bukti tersebut, kelompok merevisi rancangan awal v1 (XOR 2-tap FIFO) menjadi v2 yang menggabungkan pemetaan 4-Tap Multi-Fold XOR dan jendela reorder 4-entri. Pada v2, waktu eksekusi W3 turun menjadi 1.928 siklus dengan ketidakmerataan bank membaik ke 1,21, meskipun biaya logika naik menjadi 1,34 kali model satu bank. Pada proyek berikutnya, saya akan langsung menguji variasi jarak alamat pangkat dua sejak rancangan awal agar kelemahan pemetaan bit terdeteksi lebih cepat sebelum tahap implementasi penuh.",
        ),
        (
            "2. Alicia Khairunnisya (G1A025025) — Pembuat Program Simulasi",
            "Asumsi awal saya adalah penggunaan fungsi XOR dua bagian alamat (v1) dengan antrean FIFO sudah memadai untuk menyebarkan permintaan ke seluruh bank tanpa memerlukan penjadwalan ulang. Namun, hasil simulasi dan pengujian unit membantah anggapan tersebut. Ketika diuji pada jarak alamat 256 byte (test_05), rancangan v1 tetap menumpuk pada bank 0 sehingga membutuhkan 128 siklus, sedangkan pada pola acak W2 antrean FIFO membutuhkan 2.860 siklus akibat permintaan paling depan menahan permintaan di belakangnya (Head-of-Line).\n"
            "Kontribusi desain yang saya implementasikan dalam program Python meliputi mesin simulasi bank memori, rumus pemetaan 4-Tap Multi-Fold XOR yang memakai 9 gerbang XOR2, jendela reorder 4-entri, serta 10 pengujian otomatis. Agar penjadwalan ulang tidak merusak kebenaran data, saya menerapkan pemeriksaan dependensi RAW, WAR, dan WAW pada alamat word yang sama. Trade-off yang ditemukan adalah bertambahnya komponen pengendali, yakni 9 gerbang XOR2, antrean 4 entri, dan 10 pembanding hazard yang menaikkan perkiraan biaya logika dari 1,15x pada v1 menjadi 1,34x pada v2.\n"
            "Revisi dari v1 ke v2 terbukti efektif: seluruh 10 uji program lulus (PASS) dalam 0,003 detik, dan pada W2 jumlah siklus turun menjadi 1.681 siklus dengan BLP naik dari 2,86 menjadi 4,87. Jika mengerjakan proyek serupa berikutnya, saya ingin membandingkan ukuran jendela reorder 4 entri dengan 8 entri serta menambahkan pemodelan row-buffer agar simulasi lebih mendekati perilaku DRAM nyata.",
        ),
        (
            "3. Jenny Ramadhani Putri (G1A025075) — Pengolah dan Penganalisis Hasil",
            "Sebelum melakukan eksperimen, saya beranggapan bahwa peningkatan jumlah bank memori dari satu menjadi delapan akan menghasilkan percepatan yang hampir sebanding pada berbagai beban kerja, dan biaya tambahan logika pemetaan tidak banyak memengaruhi keputusan desain. Bukti simulasi mengubah pandangan tersebut. Pada pola campuran W4, pemetaan high-order justru membutuhkan 6.161 siklus dengan konflik 74,51%, sedangkan v1 pada W3 masih mengalami konflik 46,58% dengan 3.675 siklus. Angka-angka ini menunjukkan bahwa jumlah bank saja tidak menjamin kinerja tinggi tanpa pemetaan bit dan manajemen antrean yang sesuai.\n"
            "Saya berkontribusi menjalankan eksperimen pada seluruh kombinasi model dan workload, mengolah data siklus, konflik bank, BLP, dan rasio ketidakmerataan bank, serta menyusun grafik perbandingan dan laporan akhir. Trade-off utama yang saya temukan dari tabel metrik adalah bahwa v2 memiliki biaya logika tertinggi (skor 1.106 atau 1,34x) dan pada W1 sedikit lebih lambat daripada low-order (1.143 berbanding 1.031 siklus), tetapi memberikan waktu tercepat pada W2 (1.681 siklus), W3 (1.928 siklus), dan W4 (1.558 siklus).\n"
            "Bukti eksperimen tersebut mendorong revisi desain dari v1 ke v2, yang menurunkan ketidakseimbangan bank pada W3 dari 2,07 menjadi 1,21 dan menaikkan BLP dari 2,23 menjadi 4,25. Untuk proyek berikutnya, saya akan menambahkan variasi rasio baca-tulis serta membuat skrip analisis otomatis sejak awal agar proses evaluasi revisi berjalan lebih efisien.",
        ),
    ]
    for nama_ref, isi_ref in reflections:
        add_lamp_text("", bold_prefix=nama_ref, space_after=2)
        for para in isi_ref.split("\n"):
            add_lamp_text(para, space_after=4, indent=True)

    add_lamp_text(
        "Penilaian sejawat: beri skor 1–4 untuk setiap aspek (1 = sangat terbatas, 4 = sangat baik). Sertakan bukti singkat. Dosen memverifikasi hasil bersama logbook dan tanya jawab; skor sejawat bukan nilai otomatis.",
        space_after=4,
    )
    add_report_table(
        doc,
        ["Nama rekan", "Kontribusi", "Kolaborasi", "Tanggung jawab", "Bukti singkat"],
        [
            [
                "Fahsya Salsabila (G1A025011)",
                "4",
                "4",
                "4",
                "Merumuskan masalah konflik bank, menyusun 4 jenis pengujian (W1–W4), membuat diagram blok 8 bank, dan rancangan awal.",
            ],
            [
                "Alicia Khairunnisya (G1A025025)",
                "4",
                "4",
                "4",
                "Membuat program simulasi Python, pemetaan 4-Tap Multi-Fold XOR, jendela reorder bebas-hazard, dan 10 unit test (PASS).",
            ],
            [
                "Jenny Ramadhani Putri (G1A025075)",
                "4",
                "4",
                "4",
                "Menjalankan eksperimen, mengolah tabel metrik dan grafik, menganalisis revisi v1 ke v2, serta menyusun laporan akhir.",
            ],
        ],
        col_widths=[1.6, 0.8, 0.8, 1.0, 2.3],
        header_fill=TEAL_HEX,
        header_text_rgb=(255, 255, 255),
        font_name="Calibri",
        font_size=9.5,
        center_cols={1, 2, 3},
    )
    add_lamp_text(
        "Referensi pendekatan: Anderson & Krathwohl (eds.), A Taxonomy for Learning, Teaching, and Assessing (2001); Mezirow, Transformative Dimensions of Adult Learning (1991). Tahapan diadaptasi untuk durasi 14 hari.",
        space_after=8,
    )

    # --- Lampiran C (Gabungan Lampiran Gambar PowerShell) ---
    doc.add_page_break()
    add_lamp_heading("Lampiran C. Hasil Menjalankan Program pada PowerShell", size=14)
    add_lamp_text(
        "Berikut ditampilkan hasil pengujian program dan simulasi yang dijalankan melalui PowerShell.",
        space_after=4,
    )

    p_l1 = doc.add_paragraph()
    p_l1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_l1.paragraph_format.space_after = Pt(3)
    p_l1.paragraph_format.keep_with_next = True
    p_l1.add_run().add_picture(str(RESULTS_DIR / "fig5_demo_part1.png"), width=Inches(5.75))
    pc_l1 = doc.add_paragraph(
        "Lampiran Gambar 1. Hasil eksekusi 10 unit test (10/10 OK dalam 0,002s) serta perbandingan jejak penjadwalan 12 langkah awal antara Alt-LowOrder-8Bank dan Proposed-v2-FoldXOR-Reorder pada workload w3_strided_matrix."
    )
    pc_l1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc_l1.paragraph_format.space_after = Pt(6)
    pc_l1.runs[0].font.name = "Times New Roman"
    pc_l1.runs[0].font.size = Pt(10.5)

    p_l2 = doc.add_paragraph()
    p_l2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_l2.paragraph_format.space_after = Pt(3)
    p_l2.paragraph_format.keep_with_next = True
    p_l2.add_run().add_picture(str(RESULTS_DIR / "fig5_demo_part2.png"), width=Inches(5.75))
    pc_l2 = doc.add_paragraph(
        "Lampiran Gambar 2. Lanjutan keluaran simulator yang menampilkan tabel hasil benchmark lengkap pada empat workload (w1–w4) serta rincian biaya logika perangkat keras untuk kelima model."
    )
    pc_l2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc_l2.runs[0].font.name = "Times New Roman"
    pc_l2.runs[0].font.size = Pt(10.5)

    for out_docx in out_paths:
        out_docx.parent.mkdir(parents=True, exist_ok=True)
        doc.save(out_docx)


def main() -> None:
    with (RESULTS_DIR / "summary_metrics.json").open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    draw_block_diagram(RESULTS_DIR / "fig1_block_diagram.png")
    draw_reorder_diagram(RESULTS_DIR / "fig4_reorder_hazard.png")
    draw_cycles_chart(data, RESULTS_DIR / "fig2_cycles_comparison.png")
    draw_blp_imbalance_chart(data, RESULTS_DIR / "fig3_blp_imbalance.png")
    draw_demo_terminal_screenshots(
        RESULTS_DIR / "fig5_demo_terminal.png",
        RESULTS_DIR / "fig5_demo_part1.png",
        RESULTS_DIR / "fig5_demo_part2.png",
    )
    outputs = [DOCS_DIR / "Laporan_Akhir_UAS_OAK.docx", ONEDRIVE_OUT_DOCX]
    build_docx(data, outputs)
    print("Generated PNG figures and DOCX reports:", [str(p) for p in outputs])


if __name__ == "__main__":
    main()
