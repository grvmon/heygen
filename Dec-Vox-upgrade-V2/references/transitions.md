# VOX Mixed-Media Screen Transitions (`T1`–`T7`)

Retention stops dropping when cuts feel **physical**, **audible**, and **anchored**. In `vox-collage-explainer`, scene cuts never fade flatly to transparent parchment—every transition moves opaque tactile paper, matte terracotta ink, registration brackets, or silence snaps on beat with VO.

## The 7 Approved Transitions

| ID | Key | Duration & Cadence | Visual Mechanic | Primary SFX Cue (Pre-Lap) | Best Retention Beat |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`T1`** | `sheet-wipe-left` | `0.36s` cubic snap | Incoming Scene `N+1` slides right → left as a seeded jagged `#FAF6EE` torn paper sheet (+`72px` leading apron clearing flush to zero edge sliver) while Scene `N` recedes (`scale 1.0→0.97`). | `sfx_whoosh_paper.mp3` (`-0.18s` pre-lap) | Chapter shifts (*Claim* → *Proof*) |
| **`T2`** | `terra-swipe` | `0.32s` quad whip | Dual ink ribbon (`28px #2B2D31` + `144px #AE5032` + `28px #FAF6EE`) whips left → right, uncovering opaque Scene `N+1` via `clip-path: inset(...)` behind the trailing obsidian trim. | `sfx_slide.mp3` + `sfx_press_thock.mp3` | Fast `15s–25s` counterpoint interrupt |
| **`T3`** | `paper-split-tear` | `0.34s` at `12fps` stepped | Outgoing Scene `N` tears horizontally along 2 seeded deckle paper seams into 3 tactile paper strips (`top ←`, `mid →`, `bot ←`) with cast shadows, revealing Scene `N+1` rising underneath. | `sfx_paper_tear.mp3` + `sfx_slap.mp3` | Exposing hidden clauses / breaking myths |
| **`T4`** | `sticker-slam-morph` | `0.25s` at `12fps` | Center `#F5F0E6` card frame stays locked; old cutout recedes (`scale 0.92`) while new sticker cutout drops top-down (`-42px→0px`) with crisp `#FAF6EE` border, header ink-wipes crisply (zero ghost fade), and stat badge snaps. | `sfx_ink_plip.mp3` + `sfx_confirm_pop.mp3` | Same-metric comparison (*Plan A* vs *Plan B*) |
| **`T5`** | `bracket-snap-zoom` | `0.36s` at `12fps` | Matte `#AE5032` crop brackets `[  ]` lock inside the hero `#mat-card`, stepping forward (`1.0→1.42`, zero CSS `blur()`) inside an `overflow: hidden` crop frame, hard-cutting onto Scene `N+1` settling (`1.22→1.00`). | `sfx_sub_drop_soft.mp3` + `sfx_ruler_tick.mp3` | Zooming into a detail / building → key / proof |
| **`T6`** | `silence-snap` | `0.40s` rise → `0.00s` cut | Music ducks under `sfx_reverse_rise.mp3`, drops to **`80ms` dead silence**, hits a crisp 2-frame `#2B2D31` punch slate (`1–3` words between `#AE5032` rules), and snaps straight into Scene `N+1`. | `sfx_reverse_rise.mp3` → `80ms` mute → `sfx_shutter_snap.mp3` | Big number / turning point shock |
| **`T7`** | `loop-exit` | `0.30s` exit → `0.00s` entry | Outro terracotta rule & summary card exit smoothly rightward at matched Y-height (`#mat-card` / rule level), handing exit velocity to Scene 1 (`0.00s`) entering from the left. | `sfx_loop_whoosh.mp3` | Seamless end-of-reel replay loop |

## Banned Transitions (Anti-Slop Gate)

`VOX qc-hf` & `VOX transitions --qc` reject:
- **Blank / Opacity Fades:** `opacity: 0` crossfades or dissolves between scenes (causes grey ghosting & blank cream frames).
- **CSS `blur()` Dissolves:** Soft web-app blur transitions (`filter: blur(...)`) that smear serif & stencil ink edges.
- **Glossy 3D Paper Curls / Keynote Turns:** Smooth triangular specular folds (`3D page turn`) that break tactile flat cut-paper collage aesthetics.
- **Same-Transition Repetition:** Never repeat the same wipe `3+` times in a row—alternate mechanics across `4–5` cuts (`e.g., T1 → T6 → T3 → T2 → T7`).

## IG 9:16 Safe Zone & Audio Mixing Rules

1. **Mask Exemption:** Full-bleed transition carriers (`sheet-wipe`, `terra-swipe` band, `paper-split` strips, `silence-snap` obsidian punch slate) MUST use class `bg-layer t-mask` so `cmd_gate` doesn't false-flag full-bleed wipe masks crossing edge pixels.
2. **Text & Hero Bounds:** Scene headlines, chips, and anchor cards start and land inside **`left >= 60, right <= 960, top >= 250, bottom <= 1470`** (with persistent `#ak-logo` at `top >= 250, right >= 120`).
3. **13yo Plain Copy:** Even punch-card text on `T6` stays pure plain English (`REAL BILL`, `HIDDEN EXTRAS`, `+₹13.2L EXTRA`)—zero realtor/finance jargon.
4. **Non-Overlapping Audio:** Put transition whooshes (`-0.18s` pre-lap) on their own `<audio data-track-index="2">` / `3` lane so they never collide with foreground SFX slams (`duplicate_audio_track = 0`).
