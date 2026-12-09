#!/usr/bin/env python3
"""Generate Singapore ASR announcement charts in Zane's editorial palette (warm alabaster + terracotta + cobalt)."""

import math
import os
from pathlib import Path

ROOT = Path(__file__).parent
os.environ.setdefault("FONTCONFIG_FILE", str(ROOT / "fonts.conf"))

import cairosvg  # noqa: E402

OUT = ROOT / "charts"
OUT.mkdir(parents=True, exist_ok=True)

FONT_SERIF = "Noto Serif, DejaVu Serif, serif"
FONT_SANS = "Noto Sans, Noto Sans Tamil, Droid Sans Fallback, Liberation Sans, sans-serif"
FONT_MONO = "Geist Mono, Noto Mono, DejaVu Sans Mono, monospace"

# Zane's exact editorial palette (warm alabaster paper + burnt terracotta hero + cobalt contender)
PAPER = "#F8F7F4"        # Warm alabaster paper
SHADE = "#F0EEE7"        # Dominated / secondary surface
INK = "#18181B"          # Primary text
SECONDARY = "#565860"    # Secondary labels
QUIET = "#92949A"        # Quiet ticks / prior baselines
GRID = "#E2E0DA"         # Hairline gridlines
SPINE = "#B6B4AE"        # Minimal L-spine axis
BAR_NEUTRAL = "#D4D2CA"  # Unified non-winning bars
CONNECTOR = "#D6D4CE"    # Trajectory connectors
DASH_REF = "#9A9892"     # Dashed reference line

HERO = "#C8562E"         # Hero / Winner: Burnt Terracotta (2B SG)
HERO_SOFT = "#F3E4DE"    # Soft terracotta pill tint
COBALT = "#346CCC"       # Contender #2: Crisp Editorial Cobalt (450M Nano SG)
COBALT_SOFT = "#E4ECF8"  # Soft cobalt tint
SLATE = "#70737C"        # 10B MERaLiON reference
GATE = "#BC5450"         # Quiet budget / gate threshold line


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def rich_script_svg(text: str) -> str:
    """Wrap CJK and Tamil spans with explicit font families so CairoSVG renders every script crisply."""
    out = []
    buf = []
    cur_mode = "latin"

    def flush():
        if not buf:
            return
        s = esc("".join(buf))
        if cur_mode == "cjk":
            out.append(f'<tspan font-family="Droid Sans Fallback">{s}</tspan>')
        elif cur_mode == "tamil":
            out.append(f'<tspan font-family="Noto Sans Tamil">{s}</tspan>')
        else:
            out.append(s)
        buf.clear()

    for ch in text:
        if "\u4e00" <= ch <= "\u9fff":
            m = "cjk"
        elif "\u0b80" <= ch <= "\u0bff":
            m = "tamil"
        else:
            m = "latin"
        if m != cur_mode:
            flush()
            cur_mode = m
        buf.append(ch)
    flush()
    return "".join(out)


def rounded_right_bar(x: float, y: float, w: float, h: float, r: float, fill: str, opacity: float = 1.0) -> str:
    if w <= 0:
        return ""
    r = min(r, w / 2.0, h / 2.0)
    d = (
        f"M {x:.1f} {y:.1f} "
        f"L {x + w - r:.1f} {y:.1f} "
        f"Q {x + w:.1f} {y:.1f} {x + w:.1f} {y + r:.1f} "
        f"L {x + w:.1f} {y + h - r:.1f} "
        f"Q {x + w:.1f} {y + h:.1f} {x + w - r:.1f} {y + h:.1f} "
        f"L {x:.1f} {y + h:.1f} Z"
    )
    op = f' opacity="{opacity}"' if opacity < 1.0 else ""
    return f'<path d="{d}" fill="{fill}"{op}/>'


# =============================================================================
# CHART 1: Singapore ASR Benchmark Leaderboard (Cohere layout × Zane palette)
# =============================================================================
def build_chart_1() -> str:
    W, H = 1520, 880
    left_pad = 68
    axis_x = 505
    right_pad = 84
    plot_w = W - axis_x - right_pad
    max_val = 50.0
    header_y = 166
    rule_y = 188
    row_top = 206
    row_h = 68
    bar_h = 44

    rows = [
        ("Cohere Transcribe 2 · SG (2B)", 16.42, HERO, True, HERO, "15.61% hybrid · 16.37% w/ lexicon"),
        ("MERaLiON-2-10B-ASR (10B, NC)", 16.73, BAR_NEUTRAL, False, SECONDARY, "16.43% hybrid · non-commercial"),
        ("Cohere Transcribe 2 Nano · SG (450M)", 18.91, COBALT, True, COBALT, "18.01% hybrid · 18.84% w/ lexicon"),
        ("Alibaba Qwen3-ASR-1.7B", 22.70, BAR_NEUTRAL, False, SECONDARY, ""),
        ("Cohere Transcribe 2 Base (2B)", 23.46, BAR_NEUTRAL, False, SECONDARY, ""),
        ("Cohere Transcribe 2 Nano Base (450M)", 32.70, BAR_NEUTRAL, False, SECONDARY, ""),
        ("OpenAI Whisper large-v3-turbo", 46.88, BAR_NEUTRAL, False, SECONDARY, ""),
    ]

    bottom_y = row_top + len(rows) * row_h + 10
    ticks = [0, 10, 20, 30, 40, 50]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="{left_pad}" y="78" font-family="{FONT_SERIF}" font-size="42" font-weight="400" fill="{INK}">Singapore ASR · 8-Split Benchmark</text>',
        f'<text x="{left_pad}" y="114" font-family="{FONT_SANS}" font-size="17.5" fill="{SECONDARY}">Fine-tuned 2B Apache 2.0 outperforms 10B MERaLiON overall — 450M Nano beats Qwen3-1.7B and untuned 2B Base</text>',
        f'<text x="{W - right_pad}" y="74" text-anchor="end" font-family="{FONT_MONO}" font-size="14.5" font-weight="500" fill="{QUIET}">SG-ASR-582 · APACHE 2.0</text>',
        f'<text x="{left_pad}" y="{header_y}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">Model</text>',
        f'<text x="{axis_x}" y="{header_y}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">MER (%, 8-split verbatim average, lower is better)</text>',
        f'<line x1="{left_pad}" y1="{rule_y}" x2="{W - right_pad}" y2="{rule_y}" stroke="{GRID}" stroke-width="1.4"/>',
    ]

    for t in ticks:
        tx = axis_x + (t / max_val) * plot_w
        stroke = SPINE if t == 0 else GRID
        sw = 1.8 if t == 0 else 1.1
        parts.append(f'<line x1="{tx:.1f}" y1="{rule_y}" x2="{tx:.1f}" y2="{bottom_y}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(
            f'<text x="{tx:.1f}" y="{bottom_y + 28}" text-anchor="middle" font-family="{FONT_MONO}" font-size="15.5" fill="{QUIET}">{t}%</text>'
        )

    for idx, (name, val, fill, is_bold, val_col, note) in enumerate(rows):
        cy = row_top + idx * row_h + row_h / 2.0
        by = cy - bar_h / 2.0
        bw = (val / max_val) * plot_w
        fw = "700" if is_bold else "400"
        name_col = INK if is_bold else SECONDARY
        parts.append(
            f'<text x="{left_pad}" y="{cy + 7:.1f}" font-family="{FONT_SANS}" font-size="20.5" font-weight="{fw}" fill="{name_col}">{esc(name)}</text>'
        )
        parts.append(rounded_right_bar(axis_x + 1, by, bw, bar_h, 4, fill))
        val_x = axis_x + bw + 16
        parts.append(
            f'<text x="{val_x:.1f}" y="{cy + 7:.1f}" font-family="{FONT_MONO}" font-size="20" font-weight="{"700" if is_bold else "400"}" fill="{val_col}">{val:.2f}%</text>'
        )
        if note:
            parts.append(
                f'<text x="{val_x + 92:.1f}" y="{cy + 6.5:.1f}" font-family="{FONT_MONO}" font-size="14" fill="{QUIET}">({esc(note)})</text>'
            )

    parts.append(
        f'<text x="{left_pad}" y="{H - 34}" font-family="{FONT_MONO}" font-size="13.5" fill="{QUIET}">'
        'sg-asr-582 · IMDA NSC Parts 1-4, 5 dB noisy, SEAME code-switching, 92 real SG YouTube clips, EdAcc · blind 3-beam decode'
        '</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# CHART 2: Singlish & Multilingual CS — Unlocking Malay & Tamil vs 10B MERaLiON
# =============================================================================
def build_chart_2() -> str:
    W, H = 1520, 960
    left_pad = 68
    axis_x = 455
    right_pad = 195
    plot_w = W - axis_x - right_pad
    max_val = 45.0
    header_y = 166
    rule_y = 188
    row_top = 204
    row_h = 84

    # (title, tag_or_sub, is_unsupported_in_base, v_sg, v_mer, v_base, delta_vs_10b, status)
    rows = [
        ("Singlish Conversational", "IMDA NSC Part 3 (60 clips)", False, 17.64, 18.85, 21.63, "-1.21 pp", "win"),
        ("Mandarin-English Code-Switch", "IMDA NSC Part 4 Mandarin (22 clips)", False, 15.19, 19.04, 33.22, "-3.85 pp", "win"),
        ("Short (<4s) En-Zh Code-Switch", "SEAME OOD short clips (25 clips)", False, 20.09, 21.00, 40.64, "-0.91 pp", "win"),
        ("Malay / Hokkien Code-Switch", "NOT IN COHERE BASE · Part 4 (30 clips)", True, 23.91, 24.68, 31.21, "-0.77 pp", "win"),
        ("Tamil-English Code-Switch", "NOT IN COHERE BASE · 0 Tamil BPE (8 clips)", True, 34.82, 34.49, 39.44, "+0.33 pp", "tie"),
        ("Real Singapore Media (Clean-4)", "Street interviews, podcasts, Singlish talk", False, 12.05, 16.88, 11.46, "-4.83 pp", "win"),
        ("International Accents (EdAcc)", "OOD accent preservation anchor (60 clips)", False, 15.00, 19.67, 15.30, "-4.67 pp", "win"),
    ]

    bottom_y = row_top + len(rows) * row_h + 8
    ticks = [0, 10, 20, 30, 40, 45]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="{left_pad}" y="76" font-family="{FONT_SERIF}" font-size="40" font-weight="400" fill="{INK}">Singlish &amp; Code-Switching · Unlocking Malay and Tamil</text>',
        f'<text x="{left_pad}" y="112" font-family="{FONT_SANS}" font-size="17" fill="{SECONDARY}">Base Cohere 2.0 does not support Malay or Tamil. Fine-tuning beats 10B MERaLiON on Singlish, Mandarin, Malay, and real media — and matches 10B on Tamil.</text>',
        f'<text x="{W - 68}" y="72" text-anchor="end" font-family="{FONT_MONO}" font-size="14" font-weight="500" fill="{QUIET}">2B vs 10B MERaLiON</text>',
        f'<text x="{left_pad}" y="{header_y}" font-family="{FONT_SANS}" font-size="18" font-weight="700" fill="{SECONDARY}">Language / Capability</text>',
        f'<text x="{axis_x}" y="{header_y}" font-family="{FONT_SANS}" font-size="18" font-weight="700" fill="{SECONDARY}">MER (%, lower is better)</text>',
        f'<text x="{W - 68}" y="{header_y}" text-anchor="end" font-family="{FONT_SANS}" font-size="18" font-weight="700" fill="{SECONDARY}">vs 10B</text>',
        f'<line x1="{left_pad}" y1="{rule_y}" x2="{W - 68}" y2="{rule_y}" stroke="{GRID}" stroke-width="1.4"/>',
    ]

    # Subtle tinted band behind the two newly-unlocked languages (Malay & Tamil)
    band_y = row_top + 3 * row_h
    parts.append(f'<rect x="{left_pad - 14}" y="{band_y}" width="{W - 2 * left_pad + 28}" height="{2 * row_h}" rx="6" fill="{SHADE}" opacity="0.65"/>')

    for t in ticks:
        tx = axis_x + (t / max_val) * plot_w
        stroke = SPINE if t == 0 else GRID
        sw = 1.8 if t == 0 else 1.1
        parts.append(f'<line x1="{tx:.1f}" y1="{rule_y}" x2="{tx:.1f}" y2="{bottom_y}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(
            f'<text x="{tx:.1f}" y="{bottom_y + 26}" text-anchor="middle" font-family="{FONT_MONO}" font-size="14.5" fill="{QUIET}">{t}%</text>'
        )

    for idx, (title, sub, is_new, v_sg, v_mer, v_base, dstr, status) in enumerate(rows):
        ry = row_top + idx * row_h
        cy = ry + row_h / 2.0
        if idx > 0 and idx not in (3, 5):
            parts.append(f'<line x1="{left_pad}" y1="{ry}" x2="{W - 68}" y2="{ry}" stroke="#ECEAE4" stroke-width="1"/>')

        parts.append(f'<text x="{left_pad}" y="{cy - 3:.1f}" font-family="{FONT_SANS}" font-size="19" font-weight="700" fill="{INK}">{esc(title)}</text>')
        if is_new:
            parts.append(f'<text x="{left_pad}" y="{cy + 18:.1f}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="{HERO}">{esc(sub)}</text>')
        else:
            parts.append(f'<text x="{left_pad}" y="{cy + 18:.1f}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(sub)}</text>')

        bh1, bh2, bh3 = 20, 15, 11
        y1 = cy - 27
        y2 = y1 + bh1 + 4
        y3 = y2 + bh2 + 3

        w1 = (v_sg / max_val) * plot_w
        w2 = (v_mer / max_val) * plot_w
        w3 = (v_base / max_val) * plot_w

        parts.append(rounded_right_bar(axis_x + 1, y1, w1, bh1, 3, HERO))
        parts.append(rounded_right_bar(axis_x + 1, y2, w2, bh2, 3, SLATE))
        parts.append(rounded_right_bar(axis_x + 1, y3, w3, bh3, 2.5, BAR_NEUTRAL))

        parts.append(f'<text x="{axis_x + w1 + 10:.1f}" y="{y1 + 15:.1f}" font-family="{FONT_MONO}" font-size="15" font-weight="700" fill="{HERO}">{v_sg:.2f}%</text>')
        parts.append(f'<text x="{axis_x + w2 + 10:.1f}" y="{y2 + 12:.1f}" font-family="{FONT_MONO}" font-size="13.5" fill="{SECONDARY}">{v_mer:.2f}%</text>')
        parts.append(f'<text x="{axis_x + w3 + 10:.1f}" y="{y3 + 9.5:.1f}" font-family="{FONT_MONO}" font-size="12" fill="{QUIET}">{v_base:.2f}%</text>')

        if status == "win":
            pbg, pfg = HERO_SOFT, HERO
        else:
            pbg, pfg = "#E6E4DC", SECONDARY
        pill_w = 104
        pill_x = W - 68 - pill_w
        parts.append(f'<rect x="{pill_x}" y="{cy - 14.5:.1f}" width="{pill_w}" height="29" rx="14.5" fill="{pbg}"/>')
        parts.append(f'<text x="{pill_x + pill_w/2:.1f}" y="{cy + 5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" fill="{pfg}">{esc(dstr)}</text>')

    # Legend + footnote
    ly = H - 62
    parts.append(f'<rect x="{left_pad}" y="{ly - 12}" width="24" height="12" rx="2.5" fill="{HERO}"/>')
    parts.append(f'<text x="{left_pad + 34}" y="{ly - 1}" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{INK}">Cohere Transcribe 2 · SG (2B, Apache 2.0)</text>')
    parts.append(f'<rect x="{left_pad + 410}" y="{ly - 12}" width="24" height="12" rx="2.5" fill="{SLATE}"/>')
    parts.append(f'<text x="{left_pad + 444}" y="{ly - 1}" font-family="{FONT_SANS}" font-size="15.5" fill="{SECONDARY}">MERaLiON-2-10B-ASR (10B, NC)</text>')
    parts.append(f'<rect x="{left_pad + 725}" y="{ly - 12}" width="24" height="12" rx="2.5" fill="{BAR_NEUTRAL}"/>')
    parts.append(f'<text x="{left_pad + 759}" y="{ly - 1}" font-family="{FONT_SANS}" font-size="15.5" fill="{QUIET}">Cohere Transcribe 2 Base (untuned)</text>')

    parts.append(
        f'<text x="{left_pad}" y="{H - 26}" font-family="{FONT_MONO}" font-size="13" fill="{QUIET}">'
        'Tamil 34.82% uses the bundled 1.7 ms SG lexicon (35.31% standalone) · Malay/Hokkien row groups Latin-script Part 4 code-switching clips'
        '</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# CHART 3: Singlish Fluency — Particle/Entity Recall + Real Before/After Clips
# =============================================================================
def build_chart_3() -> str:
    W, H = 1600, 960
    left_pad = 68

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="{left_pad}" y="76" font-family="{FONT_SERIF}" font-size="40" font-weight="400" fill="{INK}">Singlish Fluency · Particles, Entities &amp; Real Transcripts</text>',
        f'<text x="{left_pad}" y="112" font-family="{FONT_SANS}" font-size="17" fill="{SECONDARY}">From erasing Singlish and hallucinating Malay/Tamil to beating 10B MERaLiON on particle recall — verified on frozen eval clips</text>',
        f'<text x="{W - 68}" y="72" text-anchor="end" font-family="{FONT_MONO}" font-size="14" font-weight="500" fill="{QUIET}">BEFORE vs AFTER</text>',
        f'<line x1="{left_pad}" y1="138" x2="{W - 68}" y2="138" stroke="{GRID}" stroke-width="1.4"/>',
    ]

    # -------------------------------------------------------------------------
    # LEFT PANEL: Recall Metrics (higher is better!)
    # -------------------------------------------------------------------------
    lx0 = left_pad
    bar_x = 128
    bar_max_w = 505
    parts.append(f'<text x="{lx0}" y="176" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{INK}">Singlish &amp; Local Entity Recall</text>')
    parts.append(f'<text x="{bar_x + bar_max_w}" y="176" text-anchor="end" font-family="{FONT_SANS}" font-size="14" fill="{QUIET}">higher is better (%)</text>')

    recall_groups = [
        (
            "Singlish Particles · Conversational (Pt 3)",
            "lah, leh, lor, hor, sia, walao",
            [("2B SG", 69.7, HERO, True), ("MERaLiON 10B", 62.8, SLATE, False), ("2B Base", 44.8, BAR_NEUTRAL, False)],
            "+6.9 pp vs 10B",
        ),
        (
            "Singlish Particles · Code-Switching (Pt 4)",
            "particles inside En-Zh / En-Ms / En-Ta speech",
            [("2B SG", 71.7, HERO, True), ("MERaLiON 10B", 70.8, SLATE, False), ("2B Base", 30.5, BAR_NEUTRAL, False)],
            "+0.9 pp vs 10B",
        ),
        (
            "Singapore Local Entities (Pt 2)",
            "roads, HDB estates, temples, local names",
            [("2B SG", 87.1, HERO, True), ("MERaLiON 10B", 88.2, SLATE, False), ("2B Base", 41.9, BAR_NEUTRAL, False)],
            "+45.2 pp vs Base",
        ),
    ]

    gy = 216
    for title, sub, bars, badge in recall_groups:
        parts.append(f'<text x="{lx0}" y="{gy}" font-family="{FONT_SANS}" font-size="17" font-weight="700" fill="{INK}">{esc(title)}</text>')
        parts.append(f'<text x="{lx0}" y="{gy + 20}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(sub)}</text>')
        # Badge right-aligned
        bw_p = len(badge) * 8.4 + 22
        parts.append(f'<rect x="{bar_x + bar_max_w - bw_p:.1f}" y="{gy - 16}" width="{bw_p:.1f}" height="24" rx="12" fill="{HERO_SOFT}"/>')
        parts.append(f'<text x="{bar_x + bar_max_w - bw_p/2:.1f}" y="{gy + 0.5}" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="{HERO}">{esc(badge)}</text>')

        s_top = gy + 36
        s_row = 36
        s_bh = 24
        s_bot = s_top + len(bars) * s_row
        # Subtle grid at 50% and 100%
        for tick in (50, 100):
            tx = bar_x + (tick / 100.0) * (bar_max_w - 68)
            parts.append(f'<line x1="{tx:.1f}" y1="{s_top - 4}" x2="{tx:.1f}" y2="{s_bot}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<line x1="{bar_x}" y1="{s_top - 4}" x2="{bar_x}" y2="{s_bot}" stroke="{SPINE}" stroke-width="1.5"/>')

        for j, (mname, val, col, bold) in enumerate(bars):
            cy = s_top + j * s_row + s_row / 2.0
            by = cy - s_bh / 2.0
            bw = (val / 100.0) * (bar_max_w - 68)
            parts.append(f'<text x="{bar_x - 10}" y="{cy + 5:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="13.5" font-weight="{"700" if bold else "400"}" fill="{INK if bold else SECONDARY}">{esc(mname)}</text>')
            parts.append(rounded_right_bar(bar_x + 1, by, bw, s_bh, 3, col))
            parts.append(f'<text x="{bar_x + bw + 10:.1f}" y="{cy + 5:.1f}" font-family="{FONT_MONO}" font-size="14" font-weight="{"700" if bold else "400"}" fill="{col if bold else SECONDARY}">{val:.1f}%</text>')

        gy += 210

    # Vertical divider between left recall panel and right transcript examples
    div_x = 690
    parts.append(f'<line x1="{div_x}" y1="158" x2="{div_x}" y2="875" stroke="{GRID}" stroke-width="1.4"/>')

    # -------------------------------------------------------------------------
    # RIGHT PANEL: 4 Real Unedited Eval Transcripts (Base 2B -> 2B SG)
    # -------------------------------------------------------------------------
    rx = 728
    card_w = W - rx - 68
    parts.append(f'<text x="{rx}" y="176" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{INK}">Real Eval Transcripts · Before vs After Fine-Tuning</text>')

    examples = [
        (
            "SINGLISH PARTICLES · Pt 3 Conversational",
            "2B SG catches 'lah' & 'why sia' — both Base and 10B MERaLiON missed 'why sia'",
            "2B Base",
            '"Yeah. But okay, we never ... talk very little already. Why is that?"',
            "2B SG",
            '"Ya, but okay, lah we never ... talk very little already. Why sia"',
        ),
        (
            "SHORT MANDARIN-ENGLISH (<4s) · SEAME OOD (2.0s)",
            "Base hallucinated pure English · 2B SG scores 0 errors",
            "2B Base",
            '"So I select YBN."',
            "2B SG",
            '"在 Suntec 外面, just"   (Reference: 在 suntec 外面 just)',
        ),
        (
            "MALAY-SINGLISH · Pt 4 (UNSUPPORTED IN COHERE BASE)",
            "Base mangled Bahasa Melayu into gibberish · 2B SG beats 10B MERaLiON overall",
            "2B Base",
            '"...like Colombia MC ... like Dulu Kalawatan Apagikaj MC."',
            "2B SG",
            '"...tu lah ... kalau ambil MC ... dulu kalau tak nak pergi kerja, pergi MC."',
        ),
        (
            "TAMIL-ENGLISH · Pt 4 (UNSUPPORTED · 0 TAMIL BPE TOKENS)",
            "Base dropped all Tamil speech · 2B SG recovers native script (beats 10B on this clip)",
            "2B Base",
            '"You know why? I was announcing that. That was wonderful..."  [Tamil dropped]',
            "2B SG",
            '"ah நீங்க, சொல்லிலே, நான் என்னோட, இதுல... You know why I was the announcer."',
        ),
    ]

    cy = 198
    card_h = 158
    gap = 14
    for tag, note, l1, t1, l2, t2 in examples:
        is_new = "UNSUPPORTED" in tag
        c_fill = SHADE if is_new else "#F4F2EC"
        c_stroke = "#DFD8CE" if is_new else GRID
        parts.append(f'<rect x="{rx}" y="{cy}" width="{card_w}" height="{card_h}" rx="7" fill="{c_fill}" stroke="{c_stroke}" stroke-width="1.1"/>')
        # Header row inside card
        parts.append(f'<text x="{rx + 18}" y="{cy + 26}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="{HERO if is_new else SECONDARY}">{esc(tag)}</text>')
        parts.append(f'<text x="{rx + 18}" y="{cy + 47}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(note)}</text>')

        # Base line
        parts.append(f'<rect x="{rx + 18}" y="{cy + 64}" width="72" height="22" rx="4" fill="{BAR_NEUTRAL}"/>')
        parts.append(f'<text x="{rx + 54}" y="{cy + 79.5}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{SECONDARY}">{esc(l1)}</text>')
        parts.append(f'<text x="{rx + 102}" y="{cy + 80}" font-family="{FONT_SANS}" font-size="14.5" fill="{SECONDARY}">{rich_script_svg(t1)}</text>')

        # 2B SG line
        parts.append(f'<rect x="{rx + 18}" y="{cy + 104}" width="72" height="22" rx="4" fill="{HERO}"/>')
        parts.append(f'<text x="{rx + 54}" y="{cy + 119.5}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{PAPER}">{esc(l2)}</text>')
        parts.append(f'<text x="{rx + 102}" y="{cy + 120}" font-family="{FONT_SANS}" font-size="14.8" font-weight="700" fill="{INK}">{rich_script_svg(t2)}</text>')

        cy += card_h + gap

    parts.append(
        f'<text x="{left_pad}" y="{H - 30}" font-family="{FONT_MONO}" font-size="13.5" fill="{QUIET}">'
        'All four examples are real, unedited predictions from the frozen 582-clip eval suite (sg_conversational_0048, seame_sg_cs_0030, sg_code_switching_0051, sg_code_switching_0015)'
        '</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# CHART 4: Adam Holter / Zane Exact Pareto Frontier + Right-Hand Gate Strips
# =============================================================================
def build_chart_4() -> str:
    W, H = 1600, 900
    px0, px1 = 96, 980
    py0, py1 = 132, 745
    pw = px1 - px0
    ph = py1 - py0

    x_min_b, x_max_b = 0.35, 13.0
    lx_min, lx_max = math.log10(x_min_b), math.log10(x_max_b)
    y_min, y_max = 65.0, 87.0

    def mx(params_b: float) -> float:
        return px0 + ((math.log10(params_b) - lx_min) / (lx_max - lx_min)) * pw

    def my(acc: float) -> float:
        return py1 - ((acc - y_min) / (y_max - y_min)) * ph

    nano_x, nano_y = mx(0.45), my(81.09)
    b2_x, b2_y = mx(2.0), my(83.58)
    mer_x, mer_y = mx(10.0), my(83.27)
    qwen_x, qwen_y = mx(1.7), my(77.30)

    nano_hist = [(0.45, 67.30, "Nano Base"), (0.45, 79.13, "R2 Nano")]
    b2_hist = [(2.0, 76.54, "2B Base"), (2.0, 78.04, "R0"), (2.0, 80.24, "R1"), (2.0, 81.93, "R2")]

    dom_poly = (
        f"{nano_x:.1f},{py1:.1f} "
        f"{nano_x:.1f},{nano_y:.1f} "
        f"{b2_x:.1f},{nano_y:.1f} "
        f"{b2_x:.1f},{b2_y:.1f} "
        f"{px1:.1f},{b2_y:.1f} "
        f"{px1:.1f},{py1:.1f}"
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="68" y="64" font-family="{FONT_SERIF}" font-size="34" font-weight="400" fill="{INK}">Pareto Frontier · Accuracy vs Model Size</text>',
        f'<text x="{px0}" y="114" font-family="{FONT_SANS}" font-size="16" fill="{SECONDARY}">8-Split Verbatim Accuracy (100 - MER, %)</text>',
        f'<polygon points="{dom_poly}" fill="{SHADE}"/>',
    ]

    for yv in [65, 70, 75, 80, 85]:
        yy = my(yv)
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="1.1"/>')
        parts.append(f'<text x="{px0 - 12}" y="{yy + 5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="14" fill="{QUIET}">{yv}%</text>')

    for xv, xlbl in [(0.45, "450M"), (1.0, "1B"), (2.0, "2B"), (5.0, "5B"), (10.0, "10B")]:
        xx = mx(xv)
        parts.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py1}" stroke="{GRID}" stroke-width="1.1"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 26}" text-anchor="middle" font-family="{FONT_MONO}" font-size="14" fill="{QUIET}">{xlbl}</text>')

    parts.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py1}" stroke="{SPINE}" stroke-width="1.6"/>')
    parts.append(f'<line x1="{px0}" y1="{py1}" x2="{px1}" y2="{py1}" stroke="{SPINE}" stroke-width="1.6"/>')
    parts.append(f'<text x="{px0 + 18}" y="{py0 + 28}" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{SECONDARY}">Top-left is better (higher accuracy, smaller model)</text>')

    parts.append(f'<line x1="{nano_x:.1f}" y1="{nano_y:.1f}" x2="{nano_x:.1f}" y2="{py1:.1f}" stroke="{HERO}" stroke-width="1.5" stroke-dasharray="6 5" opacity="0.75"/>')
    parts.append(
        f'<polyline points="{nano_x:.1f},{nano_y:.1f} {b2_x:.1f},{nano_y:.1f} {b2_x:.1f},{b2_y:.1f} {px1:.1f},{b2_y:.1f}" '
        f'fill="none" stroke="{HERO}" stroke-width="2.0"/>'
    )
    parts.append(f'<text x="{px1 - 8}" y="{b2_y - 10:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="14" font-weight="700" fill="{HERO}">Pareto frontier</text>')
    parts.append(f'<text x="{px1 - 12}" y="{my(77.0):.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">Dominated region</text>')

    parts.append(f'<line x1="{nano_x:.1f}" y1="{my(67.30):.1f}" x2="{nano_x:.1f}" y2="{nano_y:.1f}" stroke="{CONNECTOR}" stroke-width="1.8"/>')
    parts.append(f'<line x1="{b2_x:.1f}" y1="{my(76.54):.1f}" x2="{b2_x:.1f}" y2="{b2_y:.1f}" stroke="{CONNECTOR}" stroke-width="1.8"/>')

    for pb, acc, lbl in nano_hist:
        cx, cy = mx(pb), my(acc)
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{PAPER}" stroke="{QUIET}" stroke-width="1.8"/>')
        parts.append(f'<text x="{cx + 12:.1f}" y="{cy + 4.5:.1f}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(lbl)} ({100 - acc:.1f}% MER)</text>')

    for pb, acc, lbl in b2_hist:
        cx, cy = mx(pb), my(acc)
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{PAPER}" stroke="{QUIET}" stroke-width="1.8"/>')
        ox = 12 if lbl in ("2B Base", "R1") else -12
        anchor = "start" if ox > 0 else "end"
        parts.append(f'<text x="{cx + ox:.1f}" y="{cy + 4.5:.1f}" text-anchor="{anchor}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(lbl)}</text>')

    parts.append(f'<circle cx="{qwen_x:.1f}" cy="{qwen_y:.1f}" r="6" fill="{SLATE}"/>')
    parts.append(f'<text x="{qwen_x - 12:.1f}" y="{qwen_y - 4:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" fill="{SECONDARY}">Qwen3-ASR-1.7B</text>')
    parts.append(f'<text x="{qwen_x - 12:.1f}" y="{qwen_y + 15:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="13" fill="{QUIET}">22.70% MER · 1.7B</text>')

    parts.append(f'<circle cx="{mer_x:.1f}" cy="{mer_y:.1f}" r="6.5" fill="{SLATE}"/>')
    parts.append(f'<text x="{mer_x - 14:.1f}" y="{mer_y + 24:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{INK}">MERaLiON-2-10B (NC)</text>')
    parts.append(f'<text x="{mer_x - 14:.1f}" y="{mer_y + 44:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="13.5" fill="{SECONDARY}">16.73% MER · 10B params</text>')

    parts.append(f'<circle cx="{nano_x:.1f}" cy="{nano_y:.1f}" r="8" fill="{COBALT}" stroke="{PAPER}" stroke-width="2.2"/>')
    parts.append(f'<text x="{nano_x + 14:.1f}" y="{nano_y - 31:.1f}" font-family="{FONT_SANS}" font-size="17" font-weight="700" fill="{COBALT}">Transcribe 2 Nano · SG</text>')
    parts.append(f'<text x="{nano_x + 14:.1f}" y="{nano_y - 11:.1f}" font-family="{FONT_MONO}" font-size="14" font-weight="700" fill="{SECONDARY}">18.91% MER · 450M</text>')

    parts.append(f'<circle cx="{b2_x:.1f}" cy="{b2_y:.1f}" r="9" fill="{HERO}" stroke="{PAPER}" stroke-width="2.5"/>')
    parts.append(f'<text x="{b2_x + 14:.1f}" y="{b2_y - 34:.1f}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{HERO}">Cohere Transcribe 2 · SG</text>')
    parts.append(f'<text x="{b2_x + 14:.1f}" y="{b2_y - 13:.1f}" font-family="{FONT_MONO}" font-size="14.5" font-weight="700" fill="{INK}">16.42% MER · 2B  (15.61% hybrid)</text>')

    parts.append(f'<text x="{(px0 + px1)/2:.1f}" y="{py1 + 60}" text-anchor="middle" font-family="{FONT_SANS}" font-size="16" fill="{SECONDARY}">Model Size (Parameters, log scale, smaller is faster)</text>')

    rx_lbl = 1045
    rx0 = 1175
    rx_w = 340
    strips = [
        (
            "Clean Real SG Media (4 genres)",
            "lower is better",
            20.0,
            13.5,
            "13.5% gate",
            [("2B SG", 12.05, HERO, True), ("Nano SG", 12.74, COBALT, True), ("MERaLiON 10B", 16.88, BAR_NEUTRAL, False)],
            "%",
        ),
        (
            "EdAcc International Accents",
            "lower is better",
            22.0,
            15.5,
            "15.5% gate",
            [("2B SG", 15.00, HERO, True), ("Nano SG", 15.52, COBALT, True), ("MERaLiON 10B", 19.67, BAR_NEUTRAL, False)],
            "%",
        ),
        (
            "Hallucination Rate (582 clips)",
            "lower is better",
            0.70,
            None,
            "",
            [("2B SG", 0.17, HERO, True), ("Nano SG", 0.34, COBALT, True), ("MERaLiON 10B", 0.52, BAR_NEUTRAL, False)],
            "%",
        ),
    ]

    strip_tops = [125, 355, 585]
    for st_y, (title, sub, smax, gate_v, gate_lbl, items, unit) in zip(strip_tops, strips):
        parts.append(f'<text x="{rx_lbl}" y="{st_y}" font-family="{FONT_SANS}" font-size="17" font-weight="700" fill="{INK}">{esc(title)}</text>')
        parts.append(f'<text x="{rx0 + rx_w}" y="{st_y}" text-anchor="end" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(sub)}</text>')

        s_top = st_y + 22
        s_row_h = 38
        s_bar_h = 24
        s_bot = s_top + len(items) * s_row_h + 6

        parts.append(f'<line x1="{rx0}" y1="{s_top - 4}" x2="{rx0}" y2="{s_bot}" stroke="{SPINE}" stroke-width="1.5"/>')

        if gate_v is not None:
            gx = rx0 + (gate_v / smax) * rx_w
            parts.append(f'<line x1="{gx:.1f}" y1="{s_top - 4}" x2="{gx:.1f}" y2="{s_bot + 4}" stroke="{GATE}" stroke-width="1.4" stroke-dasharray="4 4"/>')
            parts.append(f'<text x="{gx:.1f}" y="{s_bot + 20}" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" fill="{GATE}">{esc(gate_lbl)}</text>')

        for j, (mname, mval, mcol, mbold) in enumerate(items):
            cy = s_top + j * s_row_h + s_row_h / 2.0
            by = cy - s_bar_h / 2.0
            bw = (mval / smax) * rx_w
            parts.append(
                f'<text x="{rx0 - 12}" y="{cy + 5:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="15" font-weight="{"700" if mbold else "400"}" fill="{INK if mbold else SECONDARY}">{esc(mname)}</text>'
            )
            parts.append(rounded_right_bar(rx0 + 1, by, bw, s_bar_h, 3, mcol))
            vcol = mcol if mbold else SECONDARY
            val_txt = f"{mval:.2f}{unit}"
            vx = rx0 + bw + 10
            parts.append(f'<rect x="{vx - 3:.1f}" y="{cy - 10:.1f}" width="{len(val_txt) * 9.2 + 6:.1f}" height="20" rx="3" fill="{PAPER}" opacity="0.92"/>')
            parts.append(
                f'<text x="{vx:.1f}" y="{cy + 5:.1f}" font-family="{FONT_MONO}" font-size="14.5" font-weight="{"700" if mbold else "400"}" fill="{vcol}">{val_txt}</text>'
            )

    parts.append(
        f'<text x="68" y="{H - 32}" font-family="{FONT_MONO}" font-size="13.5" fill="{QUIET}">'
        'sg-asr-582 · ~$11 final 2B recipe (~$2.60 Nano, ~$25 total R&amp;D on Modal) · hollow dots show prior training rounds'
        '</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    charts = [
        ("01_sg_asr_leaderboard", build_chart_1),
        ("02_singlish_multilingual", build_chart_2),
        ("03_singlish_fluency_examples", build_chart_3),
        ("04_pareto_frontier", build_chart_4),
    ]
    for name, fn in charts:
        svg = fn()
        svg_path = OUT / f"{name}.svg"
        png_path = OUT / f"{name}.png"
        svg_path.write_text(svg, encoding="utf-8")
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(png_path), scale=2.0)
        print(f"Wrote {png_path} ({png_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
