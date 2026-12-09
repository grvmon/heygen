#!/usr/bin/env python3
"""5 owner-vetted VOX cutout mount presets (01 Double-Mat, 03 Polaroid Tape, 07 Offset Geo-Block, 08 Torn Deckle Edge, 12 Proof Badge)."""

from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
BG_DIR = SKILL_DIR / "assets" / "bg"
CUT_DIR = SKILL_DIR / "assets" / "cutouts"

MOUNT_SPECS = {
    "01-double-mat": {
        "num": "01",
        "name": "Double-Mat Gallery Card",
        "best_for": "Architectural renders, clean single properties, comparison heroes",
        "css": """
          .m01-wrap { position:relative; width:820px; height:680px; background:#FAF6EE; border:3px solid #2B2D31; border-radius:12px; padding:22px; box-shadow:0 20px 40px rgba(43,45,49,0.16); }
          .m01-inner { width:100%; height:100%; background:#FAFAFA; border:2px solid #2B2D31; border-radius:6px; display:flex; align-items:center; justify-content:center; overflow:hidden; }
          .m01-img { width:90%; height:90%; object-fit:contain; filter:drop-shadow(0 14px 20px rgba(43,45,49,0.22)); }""",
    },
    "03-polaroid-tape": {
        "num": "03",
        "name": "Rotated Polaroid + Masking Tape",
        "best_for": "Editorial human portraits, site evidence photos, archival slips",
        "css": """
          .m03-wrap { position:relative; width:760px; height:680px; background:#FAF6EE; border:3px solid #2B2D31; padding:26px 26px 68px; box-shadow:10px 14px 0 rgba(43,45,49,0.18); transform:rotate(-1.6deg); }
          .m03-tape { position:absolute; top:-18px; left:50%; transform:translateX(-50%) rotate(2.2deg); width:168px; height:36px; background:rgba(235,224,198,0.88); border:1px solid rgba(43,45,49,0.18); box-shadow:0 2px 5px rgba(43,45,49,0.14); z-index:20; }
          .m03-inner { width:100%; height:100%; background:#FAFAFA; border:1.5px solid #2B2D31; display:flex; align-items:center; justify-content:center; overflow:hidden; }
          .m03-img { width:92%; height:92%; object-fit:contain; }""",
    },
    "07-offset-geo-block": {
        "num": "07",
        "name": "Offset Terracotta Geo-Block",
        "best_for": "Scroll-stop Frame-0 hooks & stark figure-ground separation across all BGs",
        "css": """
          .m07-shell { position:relative; width:820px; height:690px; }
          .m07-back { position:absolute; left:28px; top:24px; width:792px; height:666px; background:#AE5032; border-radius:12px; }
          .m07-front { position:relative; width:792px; height:666px; background:#FAF6EE; border:3.5px solid #2B2D31; border-radius:12px; display:flex; align-items:center; justify-content:center; overflow:hidden; box-shadow:0 18px 34px rgba(43,45,49,0.20); }
          .m07-img { width:90%; height:90%; object-fit:contain; filter:drop-shadow(0 16px 22px rgba(43,45,49,0.24)); }""",
    },
    "08-torn-deckle": {
        "num": "08",
        "name": "Torn Collage Deckle Edge",
        "best_for": "Cutout exposé reveals, physical scrapbook moments, split sections",
        "css": """
          .m08-wrap { position:relative; width:820px; height:690px; filter:drop-shadow(0 18px 28px rgba(43,45,49,0.28)); }
          .m08-card { width:100%; height:100%; background:#FAF6EE; display:flex; align-items:center; justify-content:center; overflow:hidden; }
          .m08-img { width:88%; height:88%; object-fit:contain; }""",
    },
    "12-proof-badge": {
        "num": "12",
        "name": "Stacked Proof Card + Badge",
        "best_for": "Price shocks, hidden fee totals, CTA/verdict cards",
        "css": """
          .m12-wrap { position:relative; width:820px; height:680px; background:#FAF6EE; border:3.5px solid #2B2D31; border-radius:12px; box-shadow:10px 12px 0 #2B2D31; display:flex; align-items:center; justify-content:center; }
          .m12-badge { position:absolute; top:-22px; right:26px; background:#AE5032; color:#FFFFFF; border:2.5px solid #2B2D31; padding:10px 22px; font-family:'Josefin Sans', sans-serif; font-size:24px; font-weight:700; letter-spacing:2px; transform:rotate(-2.5deg); box-shadow:4px 5px 0 #2B2D31; z-index:20; }
          .m12-img { width:86%; height:86%; object-fit:contain; filter:drop-shadow(0 14px 20px rgba(43,45,49,0.24)); }""",
    },
}


def deckle_polygon_pct(seed: int = 5) -> str:
    """Return CSS polygon(...) percentage string tracing a jagged deckle paper perimeter."""
    pts = []
    for i in range(13):
        x = round(i * (100.0 / 12), 1)
        y = round(1.8 + 1.2 * math.sin((i + seed) * 2.1), 1)
        pts.append(f"{x}% {y}%")
    for i in range(1, 12):
        y = round(i * (100.0 / 12), 1)
        x = round(98.2 - 1.2 * math.cos((i + seed) * 2.3), 1)
        pts.append(f"{x}% {y}%")
    for i in range(12, -1, -1):
        x = round(i * (100.0 / 12), 1)
        y = round(98.2 - 1.2 * math.sin((i + seed) * 1.9), 1)
        pts.append(f"{x}% {y}%")
    for i in range(11, 0, -1):
        y = round(i * (100.0 / 12), 1)
        x = round(1.8 + 1.2 * math.cos((i + seed) * 2.5), 1)
        pts.append(f"{x}% {y}%")
    return f"polygon({', '.join(pts)})"


def mount_html(mount_id: str, img_src: str, badge_text: str = "VERIFIED DATA", tone_css: str = "") -> tuple[str, str]:
    """Return (css_str, html_str) wrapping img_src inside one of the 5 vetted VOX mounts."""
    if mount_id not in MOUNT_SPECS:
        raise ValueError(f"Unknown mount_id {mount_id!r}; choose from {sorted(MOUNT_SPECS)}")
    spec = MOUNT_SPECS[mount_id]
    img_style = f' style="{tone_css}"' if tone_css else ""
    if mount_id == "01-double-mat":
        return spec["css"], f'<div class="m01-wrap"><div class="m01-inner"><img class="m01-img" src="{img_src}"{img_style}/></div></div>'
    if mount_id == "03-polaroid-tape":
        return spec["css"], f'<div class="m03-wrap"><div class="m03-tape"></div><div class="m03-inner"><img class="m03-img" src="{img_src}"{img_style}/></div></div>'
    if mount_id == "07-offset-geo-block":
        return spec["css"], f'<div class="m07-shell"><div class="m07-back"></div><div class="m07-front"><img class="m07-img" src="{img_src}"{img_style}/></div></div>'
    if mount_id == "08-torn-deckle":
        poly = deckle_polygon_pct()
        return spec["css"], f'<div class="m08-wrap"><div class="m08-card" style="clip-path:{poly};"><img class="m08-img" src="{img_src}"{img_style}/></div></div>'
    return spec["css"], f'<div class="m12-wrap"><div class="m12-badge">{badge_text}</div><img class="m12-img" src="{img_src}"{img_style}/></div>'


def render_mounts_preview(out_dir: Path, cutout_path: Path | None = None, bg_path: Path | None = None) -> Path:
    """Render all 5 Cutout Mount Presets via Chromium into a 5x1 visual comparison sheet."""
    from PIL import Image, ImageDraw

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cut = (cutout_path or (CUT_DIR / "apartment_editorial.png")).resolve()
    bg = (bg_path or (BG_DIR / "bg-01_bg_05_skyline.jpg")).resolve()
    pp_dir = Path.home() / ".vox-collage-explainer" / "engine" / "node_modules" / "puppeteer-core"
    chrome_root = Path.home() / ".vox-collage-explainer" / "engine" / "node_modules" / ".remotion" / "chrome-headless-shell"
    chrome = next((str(p) for p in chrome_root.rglob("chrome-headless-shell") if os.access(p, os.X_OK)), "")
    if not chrome:
        raise FileNotFoundError("chrome-headless-shell not found; run vox.py setup")

    rendered: list[tuple[str, Path]] = []
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        items = []
        for mid in sorted(MOUNT_SPECS):
            css, body = mount_html(mid, cut.as_posix(), badge_text="+₹13.2L EXTRAS")
            hp, pp = td_p / f"{mid}.html", td_p / f"{mid}.png"
            hp.write_text(
                f"<!doctype html><html><head><meta charset='utf-8'><style>"
                f"*{{box-sizing:border-box;margin:0;padding:0;}}body{{width:1080px;height:1920px;overflow:hidden;position:relative;background:#FAF6EE;font-family:-apple-system,Arial,sans-serif;}}"
                f".bg{{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover;}}"
                f".hdr{{position:absolute;top:290px;left:72px;font-family:Georgia,serif;font-size:62px;font-weight:900;color:#2B2D31;}}"
                f".hdr em{{font-style:normal;color:#AE5032;}}"
                f".slot{{position:absolute;left:130px;top:520px;z-index:10;}}{css}</style></head>"
                f"<body><img class='bg' src='{bg.as_posix()}'/><div class='hdr'>MOUNT <em>#{MOUNT_SPECS[mid]['num']}</em></div><div class='slot'>{body}</div></body></html>",
                encoding="utf-8",
            )
            items.append((mid, str(hp), str(pp)))
            rendered.append((mid, pp))
        js = td_p / "snap_m.mjs"
        js.write_text(
            f"import {{ createRequire }} from 'node:module';\n"
            f"const require = createRequire('{pp_dir.as_posix()}/package.json');\n"
            f"const puppeteer = require('{pp_dir.as_posix()}');\n"
            f"const items = {json.dumps(items)};\n"
            f"const browser = await puppeteer.launch({{ executablePath: {json.dumps(chrome)}, headless: 'shell', args: ['--no-first-run', '--no-sandbox', '--allow-file-access-from-files'] }});\n"
            f"const page = await browser.newPage(); await page.setViewport({{ width: 1080, height: 1920, deviceScaleFactor: 0.5 }});\n"
            f"for (const [id, s, d] of items) {{ await page.goto('file://' + s, {{ waitUntil: 'load' }}); await page.screenshot({{ path: d }}); }}\n"
            f"await browser.close();\n"
        )
        subprocess.run(["node", str(js)], capture_output=True, text=True, check=True)
        tw, th, pad, hdr_h = 300, 533, 20, 62
        sheet = Image.new("RGB", (len(rendered) * tw + (len(rendered) + 1) * pad, hdr_h + th + 68), (43, 45, 49))
        d = ImageDraw.Draw(sheet)
        d.text((pad, 20), "acre&key 5 Approved VOX Cutout Mounts (01, 03, 07, 08, 12)", fill=(250, 246, 238))
        for i, (mid, pp) in enumerate(rendered):
            x = pad + i * (tw + pad)
            with Image.open(pp) as im:
                sheet.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x, hdr_h))
            d.text((x, hdr_h + th + 14), f"{MOUNT_SPECS[mid]['num']}. {MOUNT_SPECS[mid]['name']}"[:34], fill=(232, 141, 103))
        out_p = out / "cutout_mounts_5_sheet.jpg"
        sheet.save(out_p, "JPEG", quality=92)
        return out_p
