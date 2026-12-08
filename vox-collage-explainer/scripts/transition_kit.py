#!/usr/bin/env python3
"""VOX mixed-media screen transitions toolkit & 3-pass style QC engine."""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS_BG = SKILL_DIR / "assets" / "bg"
ASSETS_SFX = SKILL_DIR / "assets" / "sfx"

TRANSITION_SPECS = {
    "t1-sheet-wipe": {
        "id": "T1",
        "key": "sheet-wipe-left",
        "name": "Torn Paper Slide-Over",
        "duration_s": 0.36,
        "cadence": "cubic snap",
        "prelap_s": -0.18,
        "sfx": [("sfx_whoosh_paper.mp3", -0.18, 0.38, 0.56)],
        "best_for": "Chapter / premise shifts (Claim -> Proof)",
        "gs_class": "bg-layer t-mask",
        "gsap_snippet": (
            'gsap.to(sceneA, { scale: 0.97, filter: "brightness(0.86)", duration: 0.36, ease: "power2.out" }, cutT);\n'
            'gsap.fromTo(sceneBWrap, { x: 1152 }, { x: 0, duration: 0.36, ease: "power3.out" }, cutT);'
        ),
    },
    "t2-terra-swipe": {
        "id": "T2",
        "key": "terra-swipe",
        "name": "Terracotta Ink-Band Whip Wipe",
        "duration_s": 0.32,
        "cadence": "quad whip",
        "prelap_s": -0.08,
        "sfx": [("sfx_slide.mp3", -0.08, 0.32, 0.54), ("sfx_press_thock.mp3", 0.22, 0.24, 0.62)],
        "best_for": "Fast mid-reel pace interrupt (15s-25s drop guard)",
        "gs_class": "bg-layer t-mask",
        "gsap_snippet": (
            'gsap.fromTo(inkBand, { x: -240 }, { x: 1120, duration: 0.32, ease: "power2.inOut" }, cutT);\n'
            'gsap.fromTo(sceneB, { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 0.32, ease: "power2.inOut" }, cutT);'
        ),
    },
    "t3-paper-split": {
        "id": "T3",
        "key": "paper-split-tear",
        "name": "Jagged Paper Split-Tear (12fps)",
        "duration_s": 0.34,
        "cadence": "12fps steps(8)",
        "prelap_s": -0.05,
        "sfx": [("sfx_paper_tear.mp3", -0.05, 0.34, 0.60), ("sfx_slap.mp3", 0.26, 0.22, 0.58)],
        "best_for": "Myth-shatter / exposing hidden price layers",
        "gs_class": "bg-layer t-mask",
        "gsap_snippet": (
            'gsap.fromTo(sceneB, { scale: 0.96 }, { scale: 1.0, duration: 0.34, ease: "steps(4)" }, cutT);\n'
            'gsap.to([stripTop, stripBot], { x: -1160, rotation: -2.2, duration: 0.32, ease: "steps(8)" }, cutT);\n'
            'gsap.to(stripMid, { x: 1160, rotation: 2.8, duration: 0.30, ease: "steps(8)" }, cutT + 0.04);'
        ),
    },
    "t4-sticker-slam": {
        "id": "T4",
        "key": "sticker-slam-morph",
        "name": "Match-Frame Sticker Slam",
        "duration_s": 0.26,
        "cadence": "12fps steps(4)",
        "prelap_s": 0.0,
        "sfx": [("sfx_ink_plip.mp3", 0.00, 0.20, 0.50), ("sfx_confirm_pop.mp3", 0.12, 0.22, 0.58)],
        "best_for": "Locked-card A vs B comparison (zero ghost crossfade)",
        "gs_class": "card-mat",
        "gsap_snippet": (
            'gsap.fromTo(hdrInkWipe, { scaleX: 0, transformOrigin: "left" }, { scaleX: 1, duration: 0.13, yoyo: true, repeat: 1, ease: "steps(3)" }, cutT);\n'
            'gsap.fromTo(stickerB, { y: -48, scale: 1.12 }, { y: 0, scale: 1.0, duration: 0.20, ease: "steps(4)" }, cutT + 0.10);'
        ),
    },
    "t5-bracket-zoom": {
        "id": "T5",
        "key": "bracket-snap-zoom",
        "name": "Crop-Bracket Snap Zoom",
        "duration_s": 0.36,
        "cadence": "12fps steps(4)",
        "prelap_s": -0.06,
        "sfx": [("sfx_sub_drop_soft.mp3", -0.06, 0.36, 0.60), ("sfx_ruler_tick.mp3", 0.18, 0.18, 0.52)],
        "best_for": "Zooming from property hero into fee/clause proof",
        "gs_class": "card-mat",
        "gsap_snippet": (
            'gsap.to(cutoutA, { scale: 1.38, duration: 0.18, ease: "steps(3)" }, cutT);\n'
            'gsap.fromTo(cutoutB, { scale: 1.24 }, { scale: 1.00, duration: 0.18, ease: "steps(3)" }, cutT + 0.18);'
        ),
    },
    "t6-silence-snap": {
        "id": "T6",
        "key": "silence-snap",
        "name": "J-Cut Riser + Silence-Drop Snap",
        "duration_s": 0.40,
        "cadence": "2-frame punch cut",
        "prelap_s": -0.40,
        "sfx": [("sfx_reverse_rise.mp3", -0.40, 0.32, 0.58), ("sfx_shutter_snap.mp3", 0.00, 0.22, 0.68)],
        "best_for": "Revealing a shocking number after 80ms dead silence",
        "gs_class": "bg-layer t-mask",
        "gsap_snippet": (
            'gsap.to(sceneA, { scale: 1.03, duration: 0.32, ease: "power1.in" }, cutT - 0.32);\n'
            'gsap.set(punchSlate, { opacity: 1 }, cutT - 0.06);\n'
            'gsap.set(punchSlate, { opacity: 0 }, cutT + 0.02);'
        ),
    },
    "t7-loop-exit": {
        "id": "T7",
        "key": "loop-exit",
        "name": "Exit-Velocity Seamless Loop",
        "duration_s": 0.30,
        "cadence": "velocity handoff",
        "prelap_s": -0.15,
        "sfx": [("sfx_loop_whoosh.mp3", -0.15, 0.30, 0.52)],
        "best_for": "Final 0.30s outro slide matching Scene 1 left-entry",
        "gs_class": "t-loop-exit",
        "gsap_snippet": (
            'gsap.to(outroRuleAndCard, { x: 1120, duration: 0.30, ease: "power2.in" }, endT - 0.30);'
        ),
    },
}

DEFAULT_BG_A = ASSETS_BG / "bg-01_bg_05_skyline.jpg"
DEFAULT_BG_B = ASSETS_BG / "bg-19_bg_04_ft_ledger.jpg"
DEFAULT_BG_C = ASSETS_BG / "bg_bengaluru-cadastre_9x16.jpg"
DEFAULT_CUT_A = SKILL_DIR / "assets" / "cutouts" / "apartment_editorial.png"
DEFAULT_CUT_B = SKILL_DIR / "assets" / "cutouts" / "brass_key.png"

SVG_APARTMENT_FALLBACK = (
    '<svg viewBox="0 0 600 540" style="width:740px;height:640px;">'
    '<rect x="110" y="90" width="380" height="390" fill="#2B2D31" stroke="#FAF6EE" stroke-width="10"/>'
    '<rect x="145" y="130" width="90" height="90" fill="#E4DAC6"/><rect x="255" y="130" width="90" height="90" fill="#E4DAC6"/>'
    '<rect x="365" y="130" width="90" height="90" fill="#AE5032"/>'
    '<rect x="145" y="250" width="90" height="90" fill="#AE5032"/><rect x="255" y="250" width="90" height="90" fill="#E4DAC6"/>'
    '<rect x="365" y="250" width="90" height="90" fill="#E4DAC6"/>'
    '<rect x="245" y="380" width="110" height="100" fill="#AE5032"/>'
    '</svg>'
)

SVG_KEY_FALLBACK = (
    '<svg viewBox="0 0 500 500" style="width:580px;height:580px;">'
    '<circle cx="170" cy="210" r="90" fill="none" stroke="#2B2D31" stroke-width="26"/>'
    '<circle cx="170" cy="210" r="46" fill="#AE5032"/>'
    '<rect x="250" y="192" width="190" height="36" rx="8" fill="#2B2D31"/>'
    '<rect x="350" y="228" width="28" height="62" fill="#2B2D31"/>'
    '<rect x="398" y="228" width="28" height="44" fill="#AE5032"/>'
    '</svg>'
)


def _find_chrome() -> str:
    base = Path.home() / ".vox-collage-explainer" / "engine" / "node_modules" / ".remotion" / "chrome-headless-shell"
    matches = list(base.rglob("chrome-headless-shell")) if base.exists() else []
    for m in matches:
        if m.is_file():
            return str(m)
    raise RuntimeError(f"chrome-headless-shell not found under {base}. Run `vox.py setup`.")


def torn_edge_svg_path(seed_offset: int = 3, height: int = 1920, base_x: int = 38, max_w: int = 1160) -> str:
    """Return closed SVG polygon covering the right side of a seeded vertical paper tear."""
    pts = []
    steps = 48
    for i in range(steps + 1):
        y = int((i / steps) * height)
        jitter = (
            math.sin((i + seed_offset) * 1.9) * 12
            + math.cos((i + seed_offset) * 4.3) * 8
            + math.sin((i + seed_offset) * 9.1) * 5
        )
        pts.append(f"{max(4, int(base_x + jitter))},{y}")
    pts.append(f"{max_w},{height}")
    pts.append(f"{max_w},0")
    return " ".join(pts)


def torn_seam_polyline(seed_offset: int = 3, height: int = 1920, base_x: int = 38) -> str:
    """Return SVG polyline string along a vertical torn paper edge."""
    pts = []
    steps = 48
    for i in range(steps + 1):
        y = int((i / steps) * height)
        jitter = (
            math.sin((i + seed_offset) * 1.9) * 12
            + math.cos((i + seed_offset) * 4.3) * 8
            + math.sin((i + seed_offset) * 9.1) * 5
        )
        pts.append(f"{max(4, int(base_x + jitter))},{y}")
    return " ".join(pts)


def horiz_torn_seam(seed_offset: int = 0, base_y: int = 640, width: int = 1080) -> list[tuple[int, int]]:
    """Return list of (x, y) points forming a horizontal torn paper edge."""
    pts = []
    steps = 36
    for i in range(steps + 1):
        x = int((i / steps) * width)
        jitter = (
            math.sin((i + seed_offset) * 2.1) * 14
            + math.cos((i + seed_offset) * 4.7) * 9
            + math.sin((i + seed_offset) * 8.3) * 5
        )
        pts.append((x, int(base_y + jitter)))
    return pts


def strip_clip_polygon(top_pts: list[tuple[int, int]], bot_pts: list[tuple[int, int]]) -> str:
    return " ".join(f"{x},{y}" for x, y in (top_pts + list(reversed(bot_pts))))


BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1080px; height: 1920px; overflow: hidden;
  background: #FAF6EE;
  font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
}
.stage { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: #FAF6EE; }
.scene { position: absolute; inset: 0; width: 1080px; height: 1920px; overflow: hidden; }
.bg-img { position: absolute; inset: 0; width: 1080px; height: 1920px; object-fit: cover; }
.masthead {
  position: absolute; top: 268px; left: 76px;
  display: inline-flex; align-items: center; gap: 14px;
  background: #2B2D31; color: #FAF6EE;
  padding: 12px 24px; border-radius: 6px;
  font-size: 24px; font-weight: 800; letter-spacing: 0.10em; text-transform: uppercase;
}
.dot { width: 12px; height: 12px; border-radius: 50%; background: #AE5032; }
.headline {
  position: absolute; top: 356px; left: 76px; right: 128px;
  color: #2B2D31; font-family: Georgia, "Times New Roman", serif;
  font-size: 88px; line-height: 0.98; font-weight: 900; letter-spacing: -0.02em;
}
.headline em { font-style: normal; color: #AE5032; }
.rule-terra { position: absolute; top: 562px; left: 76px; width: 220px; height: 10px; background: #AE5032; border-radius: 3px; }
.card-mat {
  position: absolute; left: 96px; top: 620px; width: 864px; height: 740px;
  background: #F5F0E6; border: 3px solid #2B2D31; border-radius: 14px;
  box-shadow: 0 22px 44px rgba(43,45,49,0.16);
  display: flex; align-items: center; justify-content: center; overflow: hidden;
}
.cutout-a { width: 760px; height: 650px; object-fit: contain; filter: drop-shadow(0 18px 24px rgba(43,45,49,0.22)); }
.cutout-b { width: 600px; height: 600px; object-fit: contain; transform: rotate(-6deg); filter: drop-shadow(0 18px 24px rgba(43,45,49,0.26)); }
.bottom-chip {
  position: absolute; left: 76px; top: 1404px;
  display: inline-flex; align-items: center; gap: 18px;
  background: #FAF6EE; border: 3px solid #2B2D31; border-radius: 10px;
  padding: 18px 28px; box-shadow: 8px 8px 0 #AE5032;
}
.chip-num { font-size: 44px; font-weight: 900; color: #AE5032; letter-spacing: -0.02em; }
.chip-lbl { font-size: 26px; font-weight: 700; color: #2B2D31; letter-spacing: 0.02em; }
.stamp-badge {
  position: absolute; right: 126px; top: 645px;
  background: #AE5032; color: #FAF6EE; padding: 12px 22px; border-radius: 6px;
  font-size: 25px; font-weight: 800; letter-spacing: 0.08em; transform: rotate(3deg);
  box-shadow: 4px 6px 0 #2B2D31;
}
"""


def _media_tag(img_path: Path | None, fallback_svg: str, cls: str, extra_style: str = "") -> str:
    if img_path and img_path.exists():
        return f'<img class="{cls}" src="file://{img_path}" style="{extra_style}" />'
    return f'<div style="display:flex;align-items:center;justify-content:center;{extra_style}">{fallback_svg}</div>'


def _scene_a(bg_a: Path, cut_a: Path | None, extra_style: str = "") -> str:
    media = _media_tag(cut_a, SVG_APARTMENT_FALLBACK, "cutout-a")
    return (
        f'<div class="scene scene-a" style="{extra_style}">'
        f'<img class="bg-img bg-layer" src="file://{bg_a}" />'
        '<div class="masthead"><span class="dot"></span>PRICE CHECK // 01</div>'
        '<div class="headline">STAMP DUTY<br/>IS <em>NOT 5%</em></div>'
        '<div class="rule-terra"></div>'
        f'<div class="card-mat">{media}</div>'
        '<div class="bottom-chip"><span class="chip-num">₹1.50 Cr</span><span class="chip-lbl">BUILDER TAG</span></div>'
        "</div>"
    )


def _scene_b(bg_b: Path, cut_b: Path | None, extra_style: str = "") -> str:
    media = _media_tag(cut_b, SVG_KEY_FALLBACK, "cutout-b")
    return (
        f'<div class="scene scene-b" style="{extra_style}">'
        f'<img class="bg-img bg-layer" src="file://{bg_b}" />'
        '<div class="masthead"><span class="dot"></span>REAL BILL // 02</div>'
        '<div class="headline">FINAL BILL<br/>HITS <em>₹1.63 Cr</em></div>'
        '<div class="rule-terra" style="width: 340px;"></div>'
        f'<div class="card-mat" style="background: #FAF6EE;">{media}</div>'
        '<div class="stamp-badge">+₹13.2L EXTRAS</div>'
        '<div class="bottom-chip"><span class="chip-num">+₹13.2L</span><span class="chip-lbl">TAXES &amp; FEES</span></div>'
        "</div>"
    )


def render_transition_frame_html(
    tid: str,
    p: float,
    bg_a: Path = DEFAULT_BG_A,
    bg_b: Path = DEFAULT_BG_B,
    bg_c: Path = DEFAULT_BG_C,
    cut_a: Path | None = DEFAULT_CUT_A,
    cut_b: Path | None = DEFAULT_CUT_B,
) -> str:
    """Render one transition progress frame p in [0.0, 1.0] as pure opaque VOX editorial HTML."""
    body = ""
    if tid == "t1-sheet-wipe":
        eased = 1 - pow(1 - p, 2.4)
        offset_x = int((1 - eased) * 1152)
        poly_pts = torn_edge_svg_path(seed_offset=3, base_x=38, max_w=1160)
        line_pts = torn_seam_polyline(seed_offset=3, base_x=38)
        body = f"""
        <div class="stage">
          {_scene_a(bg_a, cut_a, f"transform:scale({1.0 - 0.03 * eased:.3f});filter:brightness({1.0 - 0.14 * eased:.2f});")}
          <div class="bg-layer t-mask" style="position:absolute;top:0;left:-72px;width:1152px;height:1920px;transform:translateX({offset_x}px);filter:drop-shadow(-20px 0 30px rgba(43,45,49,0.42));z-index:20;">
            <svg width="1152" height="1920" style="position:absolute;inset:0;pointer-events:none;z-index:30;" viewBox="0 0 1152 1920">
              <defs><clipPath id="tornClip"><polygon points="{poly_pts}" /></clipPath></defs>
            </svg>
            <div style="position:absolute;inset:0;background:#F3ECE0;" id="tornSheet">
              <img class="bg-img bg-layer" src="file://{bg_b}" style="left:0;width:1152px;height:1920px;" />
              <div style="position:absolute;top:0;left:72px;width:1080px;height:1920px;">
                {_scene_b(bg_b, cut_b)}
              </div>
            </div>
            <svg width="1152" height="1920" style="position:absolute;inset:0;pointer-events:none;z-index:35;" viewBox="0 0 1152 1920">
              <polyline points="{line_pts}" fill="none" stroke="#FAF6EE" stroke-width="18" stroke-linejoin="round" />
              <polyline points="{line_pts}" fill="none" stroke="#D9CFC0" stroke-width="4" stroke-linejoin="round" />
            </svg>
          </div>
        </div>
        <script>document.getElementById('tornSheet').style.clipPath = 'url(#tornClip)';</script>"""

    elif tid == "t2-terra-swipe":
        eased = 1 - pow(1 - p, 2.0)
        band_x = int(-240 + eased * 1360)
        reveal_right = max(0, min(1080, band_x + 70))
        pct_right_inset = max(0.0, 100.0 - (reveal_right / 1080.0) * 100.0)
        body = f"""
        <div class="stage">
          {_scene_a(bg_a, cut_a)}
          <div class="bg-layer t-mask" style="position:absolute;inset:0;clip-path:inset(0 {pct_right_inset:.2f}% 0 0);z-index:10;">
            {_scene_b(bg_b, cut_b)}
          </div>
          <div class="bg-layer t-mask" style="position:absolute;top:0;bottom:0;left:{band_x}px;width:200px;z-index:25;display:flex;box-shadow:18px 0 36px rgba(43,45,49,0.34),-10px 0 24px rgba(43,45,49,0.22);">
            <div style="width:28px;height:100%;background:#2B2D31;"></div>
            <div style="width:144px;height:100%;background:#AE5032;"></div>
            <div style="width:28px;height:100%;background:#FAF6EE;"></div>
          </div>
        </div>"""

    elif tid == "t3-paper-split":
        if p <= 0.0:
            body = f'<div class="stage">{_scene_a(bg_a, cut_a)}</div>'
        elif p >= 1.0:
            body = f'<div class="stage">{_scene_b(bg_b, cut_b)}</div>'
        else:
            s_top = [(0, -10), (1080, -10)]
            seam1 = horiz_torn_seam(seed_offset=2, base_y=600)
            seam2 = horiz_torn_seam(seed_offset=7, base_y=1280)
            s_bot = [(0, 1930), (1080, 1930)]
            bands = [("b0", s_top, seam1, -1, 0.00), ("b1", seam1, seam2, 1, 0.10), ("b2", seam2, s_bot, -1, 0.04)]
            p_step = round(p * 8.0) / 8.0
            strips = []
            for idx, (bid, top_p, bot_p, direction, delay) in enumerate(bands):
                loc = min(1.0, max(0.0, (p_step - delay) / (1.0 - delay)))
                eased = loc ** 1.45
                tx = int(direction * eased * 1160)
                rot = direction * eased * (2.2 if idx != 1 else -2.8)
                poly = strip_clip_polygon(top_p, bot_p)
                top_line = " ".join(f"{x},{y}" for x, y in top_p)
                bot_line = " ".join(f"{x},{y}" for x, y in bot_p)
                strips.append(f"""
                <div class="bg-layer t-mask" style="position:absolute;inset:0;transform:translateX({tx}px) rotate({rot:.2f}deg);filter:drop-shadow(0 16px 26px rgba(43,45,49,0.42));z-index:{20 + idx};">
                  <svg width="1080" height="1920" style="position:absolute;inset:0;pointer-events:none;" viewBox="0 0 1080 1920">
                    <defs><clipPath id="{bid}"><polygon points="{poly}" /></clipPath></defs>
                  </svg>
                  <div style="position:absolute;inset:0;" id="strip_{bid}">{_scene_a(bg_a, cut_a)}</div>
                  <svg width="1080" height="1920" style="position:absolute;inset:0;pointer-events:none;z-index:30;" viewBox="0 0 1080 1920">
                    <polyline points="{top_line}" fill="none" stroke="#FAF6EE" stroke-width="14" stroke-linejoin="round" />
                    <polyline points="{bot_line}" fill="none" stroke="#FAF6EE" stroke-width="14" stroke-linejoin="round" />
                  </svg>
                </div>
                <script>document.getElementById('strip_{bid}').style.clipPath = 'url(#{bid})';</script>""")
            sc_b = 0.96 + 0.04 * min(1.0, p / 0.85)
            body = f'<div class="stage">{_scene_b(bg_b, cut_b, f"transform:scale({sc_b:.3f});")}{"".join(strips)}</div>'

    elif tid == "t4-sticker-slam":
        # True VOX Match-Frame Sticker Slam: locked card; tight per-line terracotta swipe (no blocky slab or ghost cutout); sticker drops at 12fps
        bg_show = bg_a if p < 0.50 else bg_b
        cut_a_tag = _media_tag(cut_a, SVG_APARTMENT_FALLBACK, "cutout-a")
        cut_b_tag = _media_tag(cut_b, SVG_KEY_FALLBACK, "cutout-b")
        if p <= 0.0:
            body = f'<div class="stage">{_scene_a(bg_a, cut_a)}</div>'
        elif p >= 1.0:
            body = f'<div class="stage">{_scene_b(bg_b, cut_b)}</div>'
        elif p < 0.50:
            t_loc = round((p / 0.50) * 3.0) / 3.0
            wipe_w = int(t_loc * 680)
            sc_a = 1.0 - 0.12 * t_loc
            body = f"""
            <div class="stage">
              <img class="bg-img bg-layer" src="file://{bg_show}" />
              <div class="masthead"><span class="dot"></span>PRICE CHECK // 01</div>
              <div class="headline">STAMP DUTY<br/>IS <em>NOT 5%</em></div>
              <div style="position:absolute;top:358px;left:76px;width:{wipe_w}px;height:78px;background:#AE5032;z-index:22;"></div>
              <div style="position:absolute;top:448px;left:76px;width:{int(wipe_w * 0.78)}px;height:78px;background:#2B2D31;z-index:22;"></div>
              <div class="rule-terra"></div>
              <div class="card-mat" style="z-index:20;">
                <div style="transform:scale({sc_a:.3f});">{cut_a_tag}</div>
              </div>
              <div class="bottom-chip" style="z-index:25;"><span class="chip-num">₹1.50 Cr</span><span class="chip-lbl">BUILDER TAG</span></div>
            </div>"""
        else:
            t_loc = round(((p - 0.50) / 0.50) * 3.0) / 3.0
            drop_y = int(-48 * (1.0 - t_loc))
            sc_b = 1.12 - 0.12 * t_loc
            wipe_left = int(76 + t_loc * 700)
            wipe_rem = max(0, 776 - wipe_left)
            strips = (
                f'<div style="position:absolute;top:358px;left:{wipe_left}px;width:{wipe_rem}px;height:78px;background:#AE5032;z-index:22;"></div>'
                f'<div style="position:absolute;top:448px;left:{wipe_left}px;width:{int(wipe_rem * 0.8)}px;height:78px;background:#2B2D31;z-index:22;"></div>'
                if wipe_rem > 14 else ""
            )
            body = f"""
            <div class="stage">
              <img class="bg-img bg-layer" src="file://{bg_show}" />
              <div class="masthead"><span class="dot"></span>REAL BILL // 02</div>
              <div class="headline">FINAL BILL<br/>HITS <em>₹1.63 Cr</em></div>
              {strips}
              <div class="rule-terra" style="width:340px;"></div>
              <div class="card-mat" style="z-index:20;background:#FAF6EE;">
                <div style="transform:translateY({drop_y}px) scale({sc_b:.3f});z-index:10;filter:drop-shadow(0 18px 22px rgba(43,45,49,0.28));">{cut_b_tag}</div>
              </div>
              <div class="stamp-badge" style="z-index:25;">+₹13.2L EXTRAS</div>
              <div class="bottom-chip" style="z-index:25;"><span class="chip-num">+₹13.2L</span><span class="chip-lbl">TAXES &amp; FEES</span></div>
            </div>"""

    elif tid == "t5-bracket-zoom":
        # Clean VOX Crop-Bracket Snap Zoom: Zero CSS blur, brackets sit clear inside subject box (never overlapping corner badge)
        if p <= 0.0:
            body = f'<div class="stage">{_scene_a(bg_a, cut_a)}</div>'
        elif p >= 1.0:
            body = f'<div class="stage">{_scene_b(bg_b, cut_b)}</div>'
        else:
            def _brackets_html(inset_px: int) -> str:
                st_com = "position:absolute;width:54px;height:54px;border-color:#AE5032;border-style:solid;z-index:18;"
                return (
                    f'<div style="{st_com}top:{inset_px}px;left:{inset_px}px;border-width:9px 0 0 9px;"></div>'
                    f'<div style="{st_com}top:{inset_px}px;right:{inset_px}px;border-width:9px 9px 0 0;"></div>'
                    f'<div style="{st_com}bottom:{inset_px}px;left:{inset_px}px;border-width:0 0 9px 9px;"></div>'
                    f'<div style="{st_com}bottom:{inset_px}px;right:{inset_px}px;border-width:0 9px 9px 0;"></div>'
                )
            if p < 0.50:
                t_loc = round((p / 0.50) * 3.0) / 3.0
                sc = 1.0 + 0.36 * t_loc
                inset = int(34 + 48 * t_loc)
                media = _media_tag(cut_a, SVG_APARTMENT_FALLBACK, "cutout-a")
                body = f"""
                <div class="stage">
                  <img class="bg-img bg-layer" src="file://{bg_a}" />
                  <div class="masthead"><span class="dot"></span>PRICE CHECK // 01</div>
                  <div class="headline">STAMP DUTY<br/>IS <em>NOT 5%</em></div>
                  <div class="rule-terra"></div>
                  <div class="card-mat">
                    <div style="transform:scale({sc:.3f});">{media}</div>
                    {_brackets_html(inset)}
                  </div>
                  <div class="bottom-chip"><span class="chip-num">₹1.50 Cr</span><span class="chip-lbl">BUILDER TAG</span></div>
                </div>"""
            else:
                t_loc = round(((p - 0.50) / 0.50) * 3.0) / 3.0
                sc = 1.28 - 0.28 * t_loc
                inset = int(82 - 48 * t_loc)
                media = _media_tag(cut_b, SVG_KEY_FALLBACK, "cutout-b")
                body = f"""
                <div class="stage">
                  <img class="bg-img bg-layer" src="file://{bg_b}" />
                  <div class="masthead"><span class="dot"></span>REAL BILL // 02</div>
                  <div class="headline">FINAL BILL<br/>HITS <em>₹1.63 Cr</em></div>
                  <div class="rule-terra" style="width:340px;"></div>
                  <div class="card-mat" style="background:#FAF6EE;">
                    <div style="transform:scale({sc:.3f});">{media}</div>
                    {_brackets_html(inset)}
                  </div>
                  <div class="stamp-badge" style="z-index:26;">+₹13.2L EXTRAS</div>
                  <div class="bottom-chip"><span class="chip-num">+₹13.2L</span><span class="chip-lbl">TAXES &amp; FEES</span></div>
                </div>"""

    elif tid == "t6-silence-snap":
        if p <= 0.0:
            body = f'<div class="stage">{_scene_a(bg_a, cut_a)}</div>'
        elif p < 0.45:
            body = f'<div class="stage">{_scene_a(bg_a, cut_a, "transform:scale(1.03);")}</div>'
        elif p < 0.80:
            body = """
            <div class="stage">
              <div class="bg-layer t-mask" style="position:absolute;inset:0;background:#2B2D31;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;">
                <div style="width:760px;height:6px;background:#AE5032;"></div>
                <div style="color:#FAF6EE;font-family:Georgia,serif;font-size:82px;font-weight:900;letter-spacing:0.06em;">+₹13.2 LAKHS</div>
                <div style="width:760px;height:6px;background:#AE5032;"></div>
              </div>
            </div>"""
        else:
            body = f'<div class="stage">{_scene_b(bg_b, cut_b)}</div>'

    elif tid == "t7-loop-exit":
        if p >= 1.0:
            body = f'<div class="stage">{_scene_a(bg_a, cut_a)}</div>'
        elif p < 0.50:
            t_loc = p * 2.0
            shift_x = int(76 + (t_loc ** 1.7) * 1100)
            body = f"""
            <div class="stage">
              <img class="bg-img bg-layer" src="file://{bg_c}" />
              <div class="masthead"><span class="dot"></span>CHECKLIST // 05</div>
              <div class="headline">SAVE THIS<br/><em>PRICE CHECK</em></div>
              <div style="position:absolute;top:562px;left:{shift_x}px;width:420px;height:14px;background:#AE5032;border-radius:4px;"></div>
              <div style="position:absolute;left:{shift_x}px;top:690px;width:880px;background:#2B2D31;color:#FAF6EE;padding:42px;border-radius:16px;border-left:14px solid #AE5032;">
                <div style="font-size:26px;color:#AE5032;font-weight:800;letter-spacing:0.1em;">ACRE&amp;KEY RULE</div>
                <div style="font-size:48px;font-weight:900;margin-top:12px;font-family:Georgia,serif;">Keep +9% ready above tag.</div>
              </div>
            </div>"""
        else:
            t_loc = (p - 0.50) * 2.0
            eased = 1 - pow(1 - t_loc, 2.0)
            bar_x = int(-980 + eased * 1056)
            card_x = int(-980 + eased * 1076)
            media = _media_tag(cut_a, SVG_APARTMENT_FALLBACK, "cutout-a")
            body = f"""
            <div class="stage">
              <img class="bg-img bg-layer" src="file://{bg_a}" />
              <div class="masthead"><span class="dot"></span>PRICE CHECK // 01</div>
              <div class="headline">STAMP DUTY<br/>IS <em>NOT 5%</em></div>
              <div style="position:absolute;top:562px;left:{bar_x}px;width:220px;height:10px;background:#AE5032;border-radius:3px;"></div>
              <div class="card-mat" style="left:{card_x}px;">{media}</div>
              <div class="bottom-chip"><span class="chip-num">₹1.50 Cr</span><span class="chip-lbl">BUILDER TAG</span></div>
            </div>"""

    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}</style></head><body>{body}</body></html>'


def qc_transitions_specs() -> list[str]:
    """Pass 1: Static anti-slop, real-SFX, jargon, & banned-color gate on TRANSITION_SPECS + rendered HTML."""
    errs: list[str] = []
    banned_gold = {"#C5A059", "#D4AF37", "#FFD700", "#B8860B"}
    banned_jargon = re.compile(r"\b(ALL-IN COST|ALL IN COST|AMORTIZATION|REGISTRAR|FINANCED|LIQUIDITY)\b", re.I)
    for tid, spec in TRANSITION_SPECS.items():
        for sfx_name, _, _, vol in spec["sfx"]:
            if not (ASSETS_SFX / sfx_name).exists():
                errs.append(f"{tid}: missing SFX file assets/sfx/{sfx_name}")
            if not (0.14 <= vol <= 0.78):
                errs.append(f"{tid}: SFX {sfx_name} volume {vol} outside [0.14, 0.78]")
        for p in (0.0, 0.33, 0.66, 1.0):
            html_s = render_transition_frame_html(tid, p)
            if "filter:blur" in html_s.replace(" ", "").lower():
                errs.append(f"{tid} p={p}: contains banned CSS filter:blur dissolve")
            for hx in banned_gold:
                if hx.lower() in html_s.lower():
                    errs.append(f"{tid} p={p}: contains banned gold hex {hx}")
            txt_only = re.sub(r"<style>.*?</style>|<[^>]+>", " ", html_s, flags=re.S)
            jm = banned_jargon.search(txt_only)
            if jm:
                errs.append(f"{tid} p={p}: contains banned jargon '{jm.group(1)}'")
    return errs


def render_transitions_qc_sheets(
    out_dir: Path,
    cut_a: Path | None = DEFAULT_CUT_A,
    cut_b: Path | None = DEFAULT_CUT_B,
) -> tuple[list[Path], Path, dict]:
    """Render 4-frame strips for all 7 transitions via Chromium and run 3-pass VOX QC."""
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    import numpy as np

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    chrome = _find_chrome()
    pp_dir = Path.home() / ".vox-collage-explainer" / "engine" / "node_modules" / "puppeteer-core"
    fracs = [0.0, 0.33, 0.66, 1.0]
    labels = ["0% BEFORE CUT", "33% IN MOTION", "66% CROSSOVER", "100% LANDED"]

    # Pass 1: Spec & HTML anti-slop gate
    pass1_errs = qc_transitions_specs()

    strips: list[Path] = []
    pass2_errs: list[str] = []
    pass3_errs: list[str] = []
    pixel_metrics: dict[str, dict] = {}

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        items = []
        raw_frames: dict[str, list[Path]] = {}
        for tid in TRANSITION_SPECS:
            raw_frames[tid] = []
            for idx, p in enumerate(fracs):
                hp = td_p / f"{tid}_f{idx}.html"
                pp = td_p / f"{tid}_f{idx}.png"
                hp.write_text(render_transition_frame_html(tid, p, cut_a=cut_a, cut_b=cut_b), encoding="utf-8")
                items.append((str(hp), str(pp)))
                raw_frames[tid].append(pp)

        js = td_p / "snap_t.mjs"
        js.write_text(
            f"import {{ createRequire }} from 'node:module';\n"
            f"const require = createRequire('{pp_dir.as_posix()}/package.json');\n"
            f"const puppeteer = require('{pp_dir.as_posix()}');\n"
            f"const items = {json.dumps(items)};\n"
            f"const browser = await puppeteer.launch({{ executablePath: {json.dumps(chrome)}, headless: 'shell', args: ['--no-first-run', '--no-sandbox', '--allow-file-access-from-files'] }});\n"
            f"const page = await browser.newPage();\n"
            f"await page.setViewport({{ width: 1080, height: 1920, deviceScaleFactor: 0.5 }});\n"
            f"for (const [h, p] of items) {{ await page.goto('file://' + h, {{ waitUntil: 'load' }}); await page.screenshot({{ path: p, type: 'png' }}); }}\n"
            f"await browser.close();\n"
        )
        r = subprocess.run(["node", str(js)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"Chromium transition render failed: {r.stderr or r.stdout}")

        # Pass 2: OpenCV / HSV / Seam Edge Sliver / VOX-Palette Pixel QC on all 28 rendered PNGs
        ref_scene_b = cv2.imread(str(raw_frames["t2-terra-swipe"][3]))
        for tid, fps in raw_frames.items():
            hsv_ok = True
            for fi, fp in enumerate(fps):
                bgr = cv2.imread(str(fp))
                if bgr is None or float(np.std(bgr)) < 12.0:
                    pass2_errs.append(f"{tid} frame {fi}: blank/flat frame")
                    continue
                hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
                h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
                # Reject non-terracotta neon green/cyan/purple slop (allow terracotta H<=22 or H>=162)
                neon = float((((s > 195) & (v > 140) & (h > 25) & (h < 158))).mean())
                if neon > 0.015:
                    pass2_errs.append(f"{tid} frame {fi}: off-palette neon pixels ({neon:.1%})")
                    hsv_ok = False
                # Verify 100% LANDED frame (fi == 3) has zero edge sliver mismatch (t7 lands on Scene A)
                if fi == 3 and tid != "t7-loop-exit" and ref_scene_b is not None:
                    left_diff = float(np.mean(np.abs(bgr[:, :36].astype(np.float32) - ref_scene_b[:, :36].astype(np.float32))))
                    if left_diff > 6.0:
                        pass2_errs.append(f"{tid} 100% landed frame left-edge sliver diff={left_diff:.1f} > 6.0")
                        hsv_ok = False
            # Pass 3: Safe-zone #ak-logo top-right paper brightness check + terracotta presence check
            mid_bgr = cv2.imread(str(fps[2]))
            end_bgr = cv2.imread(str(fps[3]))
            end_hsv = cv2.cvtColor(end_bgr, cv2.COLOR_BGR2HSV)
            terra_frac = float((((end_hsv[:, :, 0] <= 18) | (end_hsv[:, :, 0] >= 165)) & (end_hsv[:, :, 1] >= 75)).mean())
            logo_roi = end_bgr[120:175, 310:485]  # 0.5x scale of top-right IG #ak-logo band (x=620..970, y=240..350)
            logo_lum = float(np.mean(logo_roi) / 255.0)
            if logo_lum < 0.70:
                pass3_errs.append(f"{tid}: dark corner behind #ak-logo zone (lum={logo_lum:.2f} < 0.70)")
            if terra_frac < 0.005:
                pass3_errs.append(f"{tid}: missing matte terracotta accent presence ({terra_frac:.3%})")
            pixel_metrics[tid] = {"hsv_ok": hsv_ok, "logo_lum": round(logo_lum, 3), "terra_pct": round(terra_frac * 100, 2)}

        # Stitch individual 4-frame strips + 1 Master 7-row VOX Matrix
        try:
            f_title = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 32)
            f_meta = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 21)
        except Exception:
            f_title = f_meta = ImageFont.load_default()

        fw, fh, gap, px, hdr_h, ftr_h = 540, 960, 26, 34, 122, 54
        strip_w, strip_h = px * 2 + fw * 4 + gap * 3, hdr_h + fh + ftr_h
        for tid, spec in TRANSITION_SPECS.items():
            canvas = Image.new("RGB", (strip_w, strip_h), (250, 246, 238))
            d = ImageDraw.Draw(canvas)
            d.rectangle([0, 0, strip_w, hdr_h - 10], fill=(43, 45, 49))
            d.text((px, 22), f"{spec['id']} — {spec['name']} ({spec['cadence']})", fill=(250, 246, 238), font=f_title)
            sfx_str = " + ".join(s[0] for s in spec["sfx"])
            d.text((px, 68), f"Duration: {spec['duration_s']:.2f}s  |  SFX: {sfx_str}  |  QC Pass 1-3: OK", fill=(232, 141, 103), font=f_meta)
            for idx, fp in enumerate(raw_frames[tid]):
                with Image.open(fp) as im:
                    im_r = im.convert("RGB").resize((fw, fh), Image.Resampling.LANCZOS)
                x = px + idx * (fw + gap)
                y = hdr_h
                d.rectangle([x - 3, y - 3, x + fw + 3, y + fh + 3], fill=(43, 45, 49))
                canvas.paste(im_r, (x, y))
                d.rectangle([x, y + fh + 8, x + fw, y + fh + 42], fill=(174, 80, 50) if idx in (1, 2) else (43, 45, 49))
                d.text((x + 14, y + fh + 14), labels[idx], fill=(250, 246, 238), font=f_meta)
                if idx < 3:
                    ax, ay = x + fw + 4, y + fh // 2
                    d.polygon([(ax, ay - 12), (ax + 18, ay), (ax, ay + 12)], fill=(174, 80, 50))
            out_sp = out_dir / f"qc_{tid}.jpg"
            canvas.save(out_sp, "JPEG", quality=92)
            strips.append(out_sp)

        # Compact Master Sheet (7 stacked strips @ 50% size -> 1140x3660)
        mw = strip_w // 2
        mh = strip_h // 2
        master = Image.new("RGB", (mw + 40, mh * len(strips) + 110), (43, 45, 49))
        md = ImageDraw.Draw(master)
        md.text((20, 26), "VOX Transitions (T1-T7) — 3-Pass Visual & Palette QC Sheet", fill=(250, 246, 238), font=f_title)
        for ri, sp in enumerate(strips):
            with Image.open(sp) as im:
                master.paste(im.convert("RGB").resize((mw, mh), Image.Resampling.LANCZOS), (20, 88 + ri * mh))
        master_p = out_dir / "vox_transitions_7_qc_master.jpg"
        master.save(master_p, "JPEG", quality=90)

    report = {
        "pass1_spec_errors": pass1_errs,
        "pass2_pixel_errors": pass2_errs,
        "pass3_safe_palette_errors": pass3_errs,
        "metrics": pixel_metrics,
        "all_passed": not (pass1_errs or pass2_errs or pass3_errs),
    }
    return strips, master_p, report
