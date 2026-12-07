#!/usr/bin/env python3
"""Collage style presets & bake-off prompt engine ported from vox-director into vox-collage-explainer."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path

COLLAGE_MECHANICS = (
    "Clearly layered hand-cut paper cut-outs with visible torn and scissor-cut edges, tape "
    "corners and soft real paper drop shadows, on a bold flat {bg} paper background. Halftone "
    "print dots, newspaper-clipping scraps, paper-stencil shapes, aged paper texture, slight "
    "print misregistration, scattered geometric paper accents (triangles, circles, zigzags, "
    "washi tape). Figures are PRINTED / illustrated cut-outs, NOT CGI, NOT a 3D render — keep "
    "print grain and paper imperfections. High-contrast, punchy, tactile, hand-assembled."
)

STYLE_LIBRARY = {
    "american-retro": (
        "Vintage 1950s-60s American advertising and pulp-magazine paper collage: bold flat "
        "retro colors, mid-century engraved and illustrated cut-out figures, Americana printed imagery."
    ),
    "modern-flat": (
        "Clean modern flat 2D illustrated collage in the Vox explainer motion-graphic style: "
        "bold flat-color illustration cut-outs, confident shapes, limited contemporary palette, crisp infographic layout."
    ),
    "zine": (
        "Gritty punk zine / ransom-note collage: torn newspaper and magazine scraps, cut-out "
        "mismatched headline letters, high-contrast halftone, black-and-white with one spot color."
    ),
    "photo-collage": (
        "Cinematic documentary photo-collage: real black-and-white archival photographs cut out "
        "and layered with soft drop shadows, one restrained accent color, museum-like monochrome print."
    ),
    "chinese-ink": (
        "Mixed-media collage of ink woodblock-print cut-out figures, aged rice-paper and archival clippings."
    ),
    "newsprint-editorial": (
        "Vintage newsprint editorial collage in the style of a mid-century front-page news "
        "feature: bold cut-out illustrations laid over a broadsheet newspaper page, heavy halftone "
        "print dots, aged newsprint texture with slight ink misregistration, tactile editorial energy."
    ),
    "gilded-deco": (
        "Vintage luxury editorial paper collage: aged cream paper with visible grain, champagne-gold "
        "paper accents, thin geometric line frames, torn newspaper clippings, fine halftone dots, museum calm."
    ),
    "hybrid-3d-collage": (
        "Editorial mixed-media paper collage featuring tactile 3D stylized miniature cutouts cleanly "
        "die-cut with thick cream-white torn paper borders and crisp real drop shadows, layered over "
        "flat hand-cut newsprint clippings, halftone Ben-Day dots, washi tape corners, and bold flat cardstock."
    ),
}

THEME_PRESETS = {
    "newsprint-editorial": {
        "idiom": "newsprint-editorial",
        "palette": "cream white, deep terracotta/crimson, mustard yellow, charcoal black",
        "type_style": "bold condensed newsprint headlines, all-caps",
        "finish": "aged paper, heavy halftone dots, high contrast, slight print misregistration",
        "mood": "energetic, tactile, cinematic editorial",
    },
    "hybrid-3d-collage": {
        "idiom": "hybrid-3d-collage",
        "palette": "warm mustard, deep crimson, teal, charcoal, cream newsprint",
        "type_style": "bold condensed newsprint tabloid headline, all-caps",
        "finish": "aged paper grain, halftone print dots, crisp die-cut sticker edges, subtle drop shadows",
        "mood": "playful, tactile, punchy editorial",
    },
    "acrekey-series": {
        "idiom": "newsprint-editorial",
        "palette": "warm cream #FAF6EE, charcoal #2B2D31, matte terracotta #AE5032, titanium frost #FAFAFA",
        "type_style": "editorial high-contrast serif headlines & clean geometric uppercase eyebrow tags",
        "finish": "matte cotton paper tooth, subtle archival halftone dots, translucent masking tape",
        "mood": "restrained urban data journalism",
    },
    "bengaluru-re": {
        "idiom": "newsprint-editorial",
        "palette": "titanium frost #FAFAFA, warm cream #FAF6EE, charcoal #2B2D31, matte terracotta #AE5032, sand #E9D9C5",
        "type_style": "editorial serif headlines + architectural monospace coordinate ticks",
        "finish": "subtle Bengaluru cadastre plot lines, fine drafting ticks, matte cotton tooth",
        "mood": "architectural investigative urban report",
    },
    "blueprint-radial": {
        "idiom": "modern-flat",
        "palette": "warm cream #FAF6EE, obsidian #2B2D31, matte terracotta #AE5032",
        "type_style": "editorial serif headlines paired with crisp geometric tabular labels",
        "finish": "fine 28px drafting grid fading radially into smooth paper margins, subtle terracotta arc",
        "mood": "clean architectural blueprint minimal",
    },
    "american-retro": {
        "idiom": "american-retro",
        "palette": "bold retro primaries — terracotta red, mustard, teal, cream",
        "type_style": "bold wood-type / heavy slab, all-caps",
        "finish": "heavy halftone dots, aged newsprint, slight misregistration",
        "mood": "nostalgic, punchy",
    },
    "swiss-modern": {
        "idiom": "modern-flat",
        "palette": "two-color + one terracotta red accent, generous paper negative space",
        "type_style": "clean geometric grotesque caps",
        "finish": "clean flat, very subtle paper grain",
        "mood": "precise, confident",
    },
    "punk-zine": {
        "idiom": "zine",
        "palette": "black & white + one spot terracotta color",
        "type_style": "ransom-note cut-out mismatched letters",
        "finish": "photocopy grain, heavy misregistration",
        "mood": "urgent, rebellious",
    },
    "gilded-deco": {
        "idiom": "gilded-deco",
        "palette": "aged cream, champagne gold, charcoal black, muted deep gold",
        "type_style": "elegant high-contrast didone serif, wide letter-spacing",
        "finish": "gold foil, aged paper grain, fine halftone, slight misregistration",
        "mood": "luxurious, calm, vintage editorial",
    },
}

DEFAULT_STYLE = "newsprint-editorial"


def resolve_theme(name: str):
    """Return theme preset dict or None."""
    return THEME_PRESETS.get(name)


def compose_collage_prompt(
    scene: str,
    title_en: str = "",
    title_cn: str = "",
    bg: str = "warm cream paper",
    aspect: str = "9:16",
    with_title: bool = True,
    style: str = DEFAULT_STYLE,
    palette: str | None = None,
    type_style: str | None = None,
    finish: str | None = None,
) -> str:
    """Compose a tactile Vox paper-collage poster or bake-off prompt (ported from vox-director)."""
    preset = resolve_theme(style) or {}
    idiom_key = preset.get("idiom", style)
    idiom = STYLE_LIBRARY.get(idiom_key, style)
    pal_val = palette or preset.get("palette")
    ts_val = type_style or preset.get("type_style")
    fin_val = finish or preset.get("finish")
    pal = f" Palette: {pal_val}." if pal_val else ""
    fin = f" Print finish: {fin_val}." if fin_val else ""
    block = f"{idiom}{pal} {COLLAGE_MECHANICS.format(bg=bg)}{fin}"
    if with_title and title_en:
        ts = f" in {ts_val}" if ts_val else ""
        title = (
            f" Include a torn-paper banner with a big bold cut-out English headline "
            f"'{title_en}'{ts} and a small paper sticker seal. Keep the headline crisp and legible."
        )
    elif title_cn:
        title = f" Include title cartouche '{title_cn}' and subtitle '{title_en}'."
    else:
        title = " Clean open negative space with no baked-in text, letters, or watermarks."
    return f"{block} SCENE (as layered paper cut-outs): {scene}.{title} Aspect ratio {aspect}."


def run_bakeoff(
    out_dir: Path,
    scene: str,
    title_en: str = "",
    themes: tuple[str, ...] = ("newsprint-editorial", "acrekey-series", "hybrid-3d-collage"),
    aspect: str = "9:16",
    bg: str = "warm cream paper",
    resolution: str = "2K",
    model: str = "gemini-nano-banana-2.1",
    dry_run: bool = False,
) -> dict:
    """Write bakeoff prompts and optionally generate Gemini Nano Banana preview JPEGs."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    prompts = {t: compose_collage_prompt(scene, title_en=title_en, bg=bg, aspect=aspect, with_title=bool(title_en), style=t) for t in themes}
    manifest = {"model": model, "aspect": aspect, "resolution": resolution, "prompts": prompts, "files": {}}
    if dry_run or not os.environ.get("GEMINI_API_KEY"):
        (out / "bakeoff_prompts.json").write_text(json.dumps(manifest, indent=2) + "\n")
        return manifest

    from google import genai
    client = genai.Client()
    for t, prompt in prompts.items():
        interaction = client.interactions.create(
            model=model,
            input=prompt,
            response_format={"type": "image", "aspect_ratio": aspect, "image_size": resolution, "mime_type": "image/jpeg"},
        )
        out_img = getattr(interaction, "output_image", None)
        data = getattr(out_img, "data", None) if out_img else None
        if not data:
            for step in getattr(interaction, "steps", []) or []:
                for item in getattr(step, "content", []) or []:
                    if getattr(item, "type", None) == "image" and getattr(item, "data", None):
                        data = item.data
                        break
        if isinstance(data, str):
            data = base64.b64decode(data)
        if data:
            dest = out / f"{t}.jpg"
            dest.write_bytes(data)
            manifest["files"][t] = str(dest)
    (out / "bakeoff_prompts.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest
