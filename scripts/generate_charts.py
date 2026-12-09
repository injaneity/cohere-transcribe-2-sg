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
FONT_SANS = "Noto Sans, Liberation Sans, sans-serif"
FONT_MONO = "Geist Mono, Noto Mono, DejaVu Sans Mono, monospace"

# Zane's exact editorial palette (from interior / mypriors.com / Adam Holter pack)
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
SLATE = "#70737C"        # Secondary contender / 10B MERaLiON
PLUM = "#8C58A8"         # Contender #4
GATE = "#BC5450"         # Quiet budget / gate threshold line


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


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
    W, H = 1520, 860
    left_pad = 68
    axis_x = 505
    right_pad = 84
    plot_w = W - axis_x - right_pad
    max_val = 50.0
    header_y = 148
    rule_y = 170
    row_top = 188
    row_h = 68
    bar_h = 44

    # (model_name, mer, fill, is_bold, accent_val_color, note)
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
        f'<text x="{left_pad}" y="86" font-family="{FONT_SERIF}" font-size="44" font-weight="400" fill="{INK}">Singapore ASR · 8-Split Benchmark</text>',
        f'<text x="{W - right_pad}" y="82" text-anchor="end" font-family="{FONT_MONO}" font-size="14.5" font-weight="500" fill="{QUIET}">SG-ASR-582 · APACHE 2.0</text>',
        f'<text x="{left_pad}" y="{header_y}" font-family="{FONT_SANS}" font-size="19" font-weight="700" fill="{SECONDARY}">Model</text>',
        f'<text x="{axis_x}" y="{header_y}" font-family="{FONT_SANS}" font-size="19" font-weight="700" fill="{SECONDARY}">MER (%, 8-split verbatim average, lower is better)</text>',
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
        f'<text x="{left_pad}" y="{H - 36}" font-family="{FONT_MONO}" font-size="13.5" fill="{QUIET}">'
        'sg-asr-582 · IMDA NSC Parts 1-4, 5 dB noisy, SEAME code-switching, 92 real SG YouTube clips, EdAcc · blind 3-beam decode'
        '</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# CHART 2: Capability Breakdown (2B SG Terracotta vs 10B MERaLiON Slate vs Base)
# =============================================================================
def build_chart_2() -> str:
    W, H = 1520, 1020
    left_pad = 68
    axis_x = 395
    right_pad = 190
    plot_w = W - axis_x - right_pad
    max_val = 45.0
    header_y = 148
    rule_y = 170
    row_top = 188
    row_h = 76

    splits = [
        ("Clean Real SG Media (4 genres)", 12.05, 16.88, 11.46, "-4.83 pp", "win"),
        ("EdAcc (International Accents)", 15.00, 19.67, 15.30, "-4.67 pp", "win"),
        ("Pt 4 Mandarin Code-Switch", 15.19, 19.04, 33.22, "-3.85 pp", "win"),
        ("Pt 4 Code-Switching (All)", 21.91, 23.68, 32.94, "-1.77 pp", "win"),
        ("Pt 3 Conversational Singlish", 17.64, 18.85, 21.63, "-1.21 pp", "win"),
        ("SEAME Short (<4s) En-Zh", 20.09, 21.00, 40.64, "-0.91 pp", "win"),
        ("SEAME Code-Switching (All)", 25.41, 25.41, 34.39, " 0.00 pp", "tie"),
        ("Noisy Speech (5 dB SNR)", 8.08, 6.46, 17.41, "+1.62 pp", "loss"),
        ("Pt 2 Local SG Entities", 7.71, 4.27, 32.86, "+3.44 pp", "loss"),
    ]

    bottom_y = row_top + len(splits) * row_h + 10
    ticks = [0, 10, 20, 30, 40, 45]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="{left_pad}" y="86" font-family="{FONT_SERIF}" font-size="42" font-weight="400" fill="{INK}">Capability Breakdown · 2B SG vs 10B MERaLiON</text>',
        f'<text x="{W - 68}" y="82" text-anchor="end" font-family="{FONT_MONO}" font-size="14.5" font-weight="500" fill="{QUIET}">5x SMALLER · APACHE 2.0</text>',
        f'<text x="{left_pad}" y="{header_y}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">Evaluation Split</text>',
        f'<text x="{axis_x}" y="{header_y}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">MER (%, lower is better)</text>',
        f'<text x="{W - 68}" y="{header_y}" text-anchor="end" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">vs 10B</text>',
        f'<line x1="{left_pad}" y1="{rule_y}" x2="{W - 68}" y2="{rule_y}" stroke="{GRID}" stroke-width="1.4"/>',
    ]

    for t in ticks:
        tx = axis_x + (t / max_val) * plot_w
        stroke = SPINE if t == 0 else GRID
        sw = 1.8 if t == 0 else 1.1
        parts.append(f'<line x1="{tx:.1f}" y1="{rule_y}" x2="{tx:.1f}" y2="{bottom_y}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(
            f'<text x="{tx:.1f}" y="{bottom_y + 28}" text-anchor="middle" font-family="{FONT_MONO}" font-size="15" fill="{QUIET}">{t}%</text>'
        )

    for idx, (label, v_sg, v_mer, v_base, dstr, status) in enumerate(splits):
        ry = row_top + idx * row_h
        cy = ry + row_h / 2.0
        if idx > 0:
            parts.append(f'<line x1="{left_pad}" y1="{ry}" x2="{W - 68}" y2="{ry}" stroke="#ECEAE4" stroke-width="1"/>')

        parts.append(
            f'<text x="{left_pad}" y="{cy + 6:.1f}" font-family="{FONT_SANS}" font-size="19" font-weight="700" fill="{INK}">{esc(label)}</text>'
        )

        bh1, bh2, bh3 = 19, 14, 10
        y1 = cy - 25
        y2 = y1 + bh1 + 4
        y3 = y2 + bh2 + 3

        w1 = (v_sg / max_val) * plot_w
        w2 = (v_mer / max_val) * plot_w
        w3 = (v_base / max_val) * plot_w

        parts.append(rounded_right_bar(axis_x + 1, y1, w1, bh1, 3, HERO))
        parts.append(rounded_right_bar(axis_x + 1, y2, w2, bh2, 3, SLATE))
        parts.append(rounded_right_bar(axis_x + 1, y3, w3, bh3, 2.5, BAR_NEUTRAL))

        parts.append(f'<text x="{axis_x + w1 + 10:.1f}" y="{y1 + 14.5:.1f}" font-family="{FONT_MONO}" font-size="15" font-weight="700" fill="{HERO}">{v_sg:.2f}%</text>')
        parts.append(f'<text x="{axis_x + w2 + 10:.1f}" y="{y2 + 11.5:.1f}" font-family="{FONT_MONO}" font-size="13.5" fill="{SECONDARY}">{v_mer:.2f}%</text>')
        parts.append(f'<text x="{axis_x + w3 + 10:.1f}" y="{y3 + 9:.1f}" font-family="{FONT_MONO}" font-size="12" fill="{QUIET}">{v_base:.2f}%</text>')

        if status == "win":
            pbg, pfg = HERO_SOFT, HERO
        elif status == "tie":
            pbg, pfg = SHADE, SECONDARY
        else:
            pbg, pfg = SHADE, QUIET
        pill_w = 104
        pill_x = W - 68 - pill_w
        parts.append(f'<rect x="{pill_x}" y="{cy - 14.5:.1f}" width="{pill_w}" height="29" rx="14.5" fill="{pbg}"/>')
        parts.append(f'<text x="{pill_x + pill_w/2:.1f}" y="{cy + 5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" fill="{pfg}">{esc(dstr)}</text>')

    ly = H - 36
    parts.append(f'<rect x="{left_pad}" y="{ly - 12}" width="24" height="12" rx="2.5" fill="{HERO}"/>')
    parts.append(f'<text x="{left_pad + 34}" y="{ly - 1}" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{INK}">Cohere Transcribe 2 · SG (2B, promoted)</text>')
    parts.append(f'<rect x="{left_pad + 400}" y="{ly - 12}" width="24" height="12" rx="2.5" fill="{SLATE}"/>')
    parts.append(f'<text x="{left_pad + 434}" y="{ly - 1}" font-family="{FONT_SANS}" font-size="15.5" fill="{SECONDARY}">MERaLiON-2-10B-ASR (10B, NC)</text>')
    parts.append(f'<rect x="{left_pad + 710}" y="{ly - 12}" width="24" height="12" rx="2.5" fill="{BAR_NEUTRAL}"/>')
    parts.append(f'<text x="{left_pad + 744}" y="{ly - 1}" font-family="{FONT_SANS}" font-size="15.5" fill="{QUIET}">Cohere Transcribe 2 Base (2B, untuned)</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# CHART 3: Paired Bootstrap 95% CIs (Cohere CI layout × Zane Editorial Palette)
# =============================================================================
def build_chart_3() -> str:
    W, H = 1520, 930
    left_pad = 68
    axis_x = 468
    right_pad = 175
    plot_w = W - axis_x - right_pad
    x_min, x_max = -2.0, 10.0

    def map_x(v: float) -> float:
        return axis_x + ((v - x_min) / (x_max - x_min)) * plot_w

    zero_x = map_x(0.0)
    header_y = 148
    rule_y = 170
    row_top = 188
    row_h = 68
    bar_h = 40

    rows = [
        ("vs Cohere 2B Base (All-8)", 7.04, 5.88, 8.26, True),
        ("vs Qwen3-ASR-1.7B (All-8)", 6.28, 5.15, 7.43, True),
        ("vs MERaLiON 10B (Clean-4 Media)", 4.83, 3.47, 6.20, True),
        ("vs MERaLiON 10B (EdAcc OOD)", 4.67, 1.69, 7.18, True),
        ("vs MERaLiON 10B (Pt 4 Code-Switch)", 1.76, -0.17, 3.58, False),
        ("vs Stage 2 LoRA (All-8)", 1.65, 1.09, 2.23, True),
        ("vs MERaLiON 10B (Pt 3 Conversational)", 1.21, 0.06, 2.36, True),
        ("vs MERaLiON 10B (All-8 Hybrid)", 0.82, 0.12, 1.48, True),
        ("vs MERaLiON 10B (All-8 Verbatim)", 0.32, -0.37, 0.99, False),
    ]

    bottom_y = row_top + len(rows) * row_h + 10
    ticks = [-2, 0, 2, 4, 6, 8, 10]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="{left_pad}" y="86" font-family="{FONT_SERIF}" font-size="42" font-weight="400" fill="{INK}">Paired Bootstrap Gains · 95% CI</text>',
        f'<text x="{W - 68}" y="82" text-anchor="end" font-family="{FONT_MONO}" font-size="14.5" font-weight="500" fill="{QUIET}">B = 5,000 · STANDALONE 2B</text>',
        f'<text x="{left_pad}" y="{header_y}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">Comparison</text>',
        f'<text x="{axis_x}" y="{header_y}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{SECONDARY}">MER reduction by Cohere Transcribe 2 · SG (percentage points, right is better)</text>',
        f'<line x1="{left_pad}" y1="{rule_y}" x2="{W - right_pad}" y2="{rule_y}" stroke="{GRID}" stroke-width="1.4"/>',
    ]

    for t in ticks:
        tx = map_x(t)
        stroke = SPINE if t == 0 else GRID
        sw = 1.8 if t == 0 else 1.1
        parts.append(f'<line x1="{tx:.1f}" y1="{rule_y}" x2="{tx:.1f}" y2="{bottom_y}" stroke="{stroke}" stroke-width="{sw}"/>')
        sign = "+" if t > 0 else ""
        parts.append(
            f'<text x="{tx:.1f}" y="{bottom_y + 28}" text-anchor="middle" font-family="{FONT_MONO}" font-size="15" fill="{QUIET}">{sign}{t} pp</text>'
        )

    for idx, (label, imp, lo, hi, sig) in enumerate(rows):
        cy = row_top + idx * row_h + row_h / 2.0
        by = cy - bar_h / 2.0
        parts.append(f'<rect x="{axis_x}" y="{by:.1f}" width="{plot_w:.1f}" height="{bar_h}" rx="4" fill="{SHADE}"/>')

        bw = map_x(imp) - zero_x
        bar_col = HERO if sig else BAR_NEUTRAL
        parts.append(rounded_right_bar(zero_x, by, bw, bar_h, 4, bar_col))
        parts.append(f'<line x1="{zero_x:.1f}" y1="{by - 2:.1f}" x2="{zero_x:.1f}" y2="{by + bar_h + 2:.1f}" stroke="{SPINE}" stroke-width="1.8"/>')

        # 95% CI whisker
        x_lo = map_x(lo)
        x_hi = map_x(hi)
        parts.append(f'<line x1="{x_lo:.1f}" y1="{cy:.1f}" x2="{x_hi:.1f}" y2="{cy:.1f}" stroke="{INK}" stroke-width="2.0"/>')
        parts.append(f'<line x1="{x_lo:.1f}" y1="{cy - 8:.1f}" x2="{x_lo:.1f}" y2="{cy + 8:.1f}" stroke="{INK}" stroke-width="2.0"/>')
        parts.append(f'<line x1="{x_hi:.1f}" y1="{cy - 8:.1f}" x2="{x_hi:.1f}" y2="{cy + 8:.1f}" stroke="{INK}" stroke-width="2.0"/>')

        fw = "700" if sig else "400"
        lcol = INK if sig else SECONDARY
        parts.append(
            f'<text x="{left_pad}" y="{cy + 6.5:.1f}" font-family="{FONT_SANS}" font-size="19" font-weight="{fw}" fill="{lcol}">{esc(label)}</text>'
        )
        star = " *" if sig else ""
        rcol = HERO if sig else SECONDARY
        parts.append(
            f'<text x="{W - right_pad + 18}" y="{cy + 6.5:.1f}" font-family="{FONT_MONO}" font-size="17.5" font-weight="{"700" if sig else "400"}" fill="{rcol}">+{imp:.2f} pp{star}</text>'
        )

    parts.append(
        f'<text x="{left_pad}" y="{H - 32}" font-family="{FONT_MONO}" font-size="13.5" fill="{QUIET}">'
        '* 95% paired bootstrap interval excludes zero (within-split utterance resampling, B = 5,000) · standalone weights'
        '</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# CHART 4: Adam Holter / Zane Exact Pareto Frontier + Right-Hand Gate Strips
# =============================================================================
def build_chart_4() -> str:
    W, H = 1600, 900
    # Left Pareto plot
    px0, px1 = 96, 980
    py0, py1 = 132, 745
    pw = px1 - px0
    ph = py1 - py0

    # Log10 parameter scale: 0.35B to 13B
    x_min_b, x_max_b = 0.35, 13.0
    lx_min, lx_max = math.log10(x_min_b), math.log10(x_max_b)
    # Y-axis: 8-Split Verbatim Accuracy = 100 - MER (%) -> 65% to 87% ("Top-left is better")
    y_min, y_max = 65.0, 87.0

    def mx(params_b: float) -> float:
        return px0 + ((math.log10(params_b) - lx_min) / (lx_max - lx_min)) * pw

    def my(acc: float) -> float:
        return py1 - ((acc - y_min) / (y_max - y_min)) * ph

    # Frontier points (top-left = smaller model, higher accuracy):
    # 450M Nano SG: (0.45B, 100 - 18.91 = 81.09%)
    # 2B SG:        (2.0B,  100 - 16.42 = 83.58%)
    nano_x, nano_y = mx(0.45), my(81.09)
    b2_x, b2_y = mx(2.0), my(83.58)
    b2_hyb_y = my(84.39)  # 100 - 15.61
    mer_x, mer_y = mx(10.0), my(83.27)  # 100 - 16.73
    qwen_x, qwen_y = mx(1.7), my(77.30)  # 100 - 22.70

    # Trajectories (prior versions -> hollow dots!)
    nano_hist = [(0.45, 67.30, "Nano Base"), (0.45, 79.13, "R2 Nano")]
    b2_hist = [(2.0, 76.54, "2B Base"), (2.0, 78.04, "R0"), (2.0, 80.24, "R1"), (2.0, 81.93, "R2")]

    # Dominated region polygon (below/right of the Pareto step frontier)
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
        # Dominated region fill
        f'<polygon points="{dom_poly}" fill="{SHADE}"/>',
    ]

    # Gridlines
    for yv in [65, 70, 75, 80, 85]:
        yy = my(yv)
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="1.1"/>')
        parts.append(f'<text x="{px0 - 12}" y="{yy + 5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="14" fill="{QUIET}">{yv}%</text>')

    for xv, xlbl in [(0.45, "450M"), (1.0, "1B"), (2.0, "2B"), (5.0, "5B"), (10.0, "10B")]:
        xx = mx(xv)
        parts.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py1}" stroke="{GRID}" stroke-width="1.1"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 26}" text-anchor="middle" font-family="{FONT_MONO}" font-size="14" fill="{QUIET}">{xlbl}</text>')

    # Minimal L-spine axes
    parts.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py1}" stroke="{SPINE}" stroke-width="1.6"/>')
    parts.append(f'<line x1="{px0}" y1="{py1}" x2="{px1}" y2="{py1}" stroke="{SPINE}" stroke-width="1.6"/>')

    # Top-left cue (plain ASCII, zero Unicode arrows!)
    parts.append(f'<text x="{px0 + 18}" y="{py0 + 28}" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{SECONDARY}">Top-left is better (higher accuracy, smaller model)</text>')

    # Pareto frontier dashed vertical drop from Nano + solid step frontier in Terracotta
    parts.append(f'<line x1="{nano_x:.1f}" y1="{nano_y:.1f}" x2="{nano_x:.1f}" y2="{py1:.1f}" stroke="{HERO}" stroke-width="1.5" stroke-dasharray="6 5" opacity="0.75"/>')
    parts.append(
        f'<polyline points="{nano_x:.1f},{nano_y:.1f} {b2_x:.1f},{nano_y:.1f} {b2_x:.1f},{b2_y:.1f} {px1:.1f},{b2_y:.1f}" '
        f'fill="none" stroke="{HERO}" stroke-width="2.0"/>'
    )
    parts.append(f'<text x="{px1 - 8}" y="{b2_y - 10:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="14" font-weight="700" fill="{HERO}">Pareto frontier</text>')
    parts.append(f'<text x="{px1 - 12}" y="{my(77.0):.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">Dominated region</text>')

    # Vertical trajectory connectors for Nano & 2B
    parts.append(f'<line x1="{nano_x:.1f}" y1="{my(67.30):.1f}" x2="{nano_x:.1f}" y2="{nano_y:.1f}" stroke="{CONNECTOR}" stroke-width="1.8"/>')
    parts.append(f'<line x1="{b2_x:.1f}" y1="{my(76.54):.1f}" x2="{b2_x:.1f}" y2="{b2_y:.1f}" stroke="{CONNECTOR}" stroke-width="1.8"/>')

    # Hollow prior dots (Nano)
    for pb, acc, lbl in nano_hist:
        cx, cy = mx(pb), my(acc)
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{PAPER}" stroke="{QUIET}" stroke-width="1.8"/>')
        parts.append(f'<text x="{cx + 12:.1f}" y="{cy + 4.5:.1f}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(lbl)} ({100 - acc:.1f}% MER)</text>')

    # Hollow prior dots (2B)
    for pb, acc, lbl in b2_hist:
        cx, cy = mx(pb), my(acc)
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{PAPER}" stroke="{QUIET}" stroke-width="1.8"/>')
        ox = 12 if lbl in ("2B Base", "R1") else -12
        anchor = "start" if ox > 0 else "end"
        parts.append(f'<text x="{cx + ox:.1f}" y="{cy + 4.5:.1f}" text-anchor="{anchor}" font-family="{FONT_SANS}" font-size="13.5" fill="{QUIET}">{esc(lbl)}</text>')

    # Qwen3-ASR-1.7B dot (quiet slate)
    parts.append(f'<circle cx="{qwen_x:.1f}" cy="{qwen_y:.1f}" r="6" fill="{SLATE}"/>')
    parts.append(f'<text x="{qwen_x - 12:.1f}" y="{qwen_y - 4:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" fill="{SECONDARY}">Qwen3-ASR-1.7B</text>')
    parts.append(f'<text x="{qwen_x - 12:.1f}" y="{qwen_y + 15:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="13" fill="{QUIET}">22.70% MER · 1.7B</text>')

    # MERaLiON-2-10B dot (cool slate, dominated!)
    parts.append(f'<circle cx="{mer_x:.1f}" cy="{mer_y:.1f}" r="6.5" fill="{SLATE}"/>')
    parts.append(f'<text x="{mer_x - 14:.1f}" y="{mer_y + 24:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{INK}">MERaLiON-2-10B (NC)</text>')
    parts.append(f'<text x="{mer_x - 14:.1f}" y="{mer_y + 44:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="13.5" fill="{SECONDARY}">16.73% MER · 10B params</text>')

    # 450M Nano SG hero #2 (Cobalt) - both lines cleanly above the horizontal frontier
    parts.append(f'<circle cx="{nano_x:.1f}" cy="{nano_y:.1f}" r="8" fill="{COBALT}" stroke="{PAPER}" stroke-width="2.2"/>')
    parts.append(f'<text x="{nano_x + 14:.1f}" y="{nano_y - 31:.1f}" font-family="{FONT_SANS}" font-size="17" font-weight="700" fill="{COBALT}">Transcribe 2 Nano · SG</text>')
    parts.append(f'<text x="{nano_x + 14:.1f}" y="{nano_y - 11:.1f}" font-family="{FONT_MONO}" font-size="14" font-weight="700" fill="{SECONDARY}">18.91% MER · 450M</text>')

    # 2B SG Hero #1 (Burnt Terracotta) + Hybrid callout
    parts.append(f'<circle cx="{b2_x:.1f}" cy="{b2_y:.1f}" r="9" fill="{HERO}" stroke="{PAPER}" stroke-width="2.5"/>')
    parts.append(f'<text x="{b2_x + 14:.1f}" y="{b2_y - 34:.1f}" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" fill="{HERO}">Cohere Transcribe 2 · SG</text>')
    parts.append(f'<text x="{b2_x + 14:.1f}" y="{b2_y - 13:.1f}" font-family="{FONT_MONO}" font-size="14.5" font-weight="700" fill="{INK}">16.42% MER · 2B  (15.61% hybrid)</text>')

    # X-axis title
    parts.append(f'<text x="{(px0 + px1)/2:.1f}" y="{py1 + 60}" text-anchor="middle" font-family="{FONT_SANS}" font-size="16" fill="{SECONDARY}">Model Size (Parameters, log scale, smaller is faster)</text>')

    # =========================================================================
    # Right column: 3 Adam Holter zero-baseline horizontal strips
    # =========================================================================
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

    # Footnote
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
        ("02_split_breakdown", build_chart_2),
        ("03_paired_bootstrap_ci", build_chart_3),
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
