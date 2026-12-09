---
name: vox-collage-explainer
description: Turn any topic into a short Vox-style animated explainer video, end to end. Researches the topic, writes a fact-checked voiceover script, generates narration and collage images (B&W halftone or real-color `--color` cut-outs, `#E88D67` → `#9E3F23` terracotta gradient paint blocks, Titanium Frost `#FAFAFA` paper, `#2B2D31` Obsidian Black ink notes drawn with p5.brush, grid paper, newspaper clippings, ransom-note type, WCAG 7AAA `>= 7.0:1` text contrast), and renders a stop-motion MP4 with Remotion. Use whenever someone asks for a Vox-style video, explainer animation, collage/cut-out video, or animated reel/short about any subject.
---

# Vox-style collage explainer

The user gives a topic or says **"New Video"**. Every build follows a fail-closed guardrail pipeline—bad colors, jargon, blank frames, clipping audio, or missing gates block rendering and delivery automatically.

## 0. Mandatory Intake Lock: `"New Video"`, Recorded VO & Per-Scene BG Picker (NON-NEGOTIABLE)

- **Trigger (`"New Video"`):** Whenever the user types **"New Video"** (or starts any new reel/explainer), **STOP before researching, writing copy, generating assets, or touching audio**, and ask the user for BOTH:
  1. **Written VO** (exact spoken script text), AND
  2. **Recorded VO** (the user's recorded audio file).
- **Never Create Any VO Unasked:** You MUST **NOT** generate, synthesize, or create any TTS voiceover (`VOX say`, `flow_narrate`, Gemini TTS, ElevenLabs TTS) unless the user **explicitly asks you to create/generate VO**. `vox.py say` is code-locked behind `--user-requested-tts` and aborts otherwise.
- **Per-Scene Background Selection Gate:** After receiving the VO and splitting into scenes, run **`VOX bgs`** (and show the retained 20-item self-contained visual library from `references/bg_catalog.json` or run a **`VOX bakeoff`** style pass using ported `vox-director` templates) and **explicitly ask the user which background to use for EACH scene** before building scenes or rendering. Never auto-assign backgrounds silently or pull deleted/excluded BGs.

## The look (why it works)

It is a paper collage animated by hand. On a crisp Titanium Frost (`#FAFAFA`) or Warm Cream (`#FAF6EE`) board, a photo or engraving is cut out with a thin `#FAFAFA` sticker rim and a newspaper halftone dot screen, and mounted over an editorial terracotta block (`#E88D67` → `#9E3F23` in 16:9 explainers; locked solid `#AE5032` Matte Terracotta in 9:16 acre&key series). Obsidian Black (`#2B2D31`) ink notes/frames, hairline grid paper, and big serif headlines drive the hierarchy. Everything moves "on twos" (`steps(2)`/`steps(3)`), maintaining WCAG 7AAA (`>= 7.0:1`) contrast on readable copy. Never swap `#AE5032` out for off-brand peach/red in 9:16 series reels.

### Word-synced captions (`vox-ank` style)
Every video automatically generates word-synced captions rendered above the beats:
- **Chunking:** 3-word chunks grouped cleanly and aligned to word-level timestamps in `timing.json`.
- **Safe area:** Placed cleanly inside platform safe bounds (`bottom >= 60px` in 16:9; `bottom >= 320px` and `>= 450px` for high-caption 9:16 Instagram Reels, centered between `safe.left` and `width - safe.right`).
- **Typography & contrast:** Rendered in **Cormorant Garamond Bold (700)** (`~38px` in 16:9, `~44px` in 9:16) with `#2B2D31` Obsidian Black resting text and zero pill container box.
- **Highlighter wash:** The currently spoken word highlights with `linear-gradient(135deg, #E88D67, #9E3F23)` terracotta gradient fill, `#FFFFFF` text, and subtle ambient shadow.

The engine handles all of this; your job is the story, the pictures and where the notes point.

## Workflow

Paths below use `SKILL_DIR` for this skill's folder and `VOX` for `python3 "$SKILL_DIR/scripts/vox.py"`.

### 1. Set up (first run only)

Run `VOX doctor`. If anything is missing, run `VOX setup`. It installs the engine (Remotion, p5.brush, headless Chrome) and a Python venv into `~/.vox-collage-explainer` and takes about a minute. It needs Node 18+ and ffmpeg. If those are missing, install them (on macOS `brew install node ffmpeg`) and re-run.

### 2. Research the topic

Use web search to find how the thing actually works. Aim for 3–5 solid sources: primary papers, university or agency pages, reputable journalism. Pick **one** surprising, concrete mechanism or fact that fits in the time. A good explainer answers a question the viewer already half-wonders about ("why can't you tickle yourself?"). Save notes with links to `<project>/research.md`. Every claim in the script must trace to a source. If a fact is contested, either say so or pick a different fact.

### 3. Write the script (Humanizer Editorial Rules)

Write like a sharp, curious human journalist with dry wit—never like a textbook or corporate chatbot.

- **Banned AI Vocabulary:** NEVER use filler words or AI clichés: *"in today's world"*, *"delve into"*, *"testament"*, *"tapestry"*, *"pivotal"*, *"furthermore"*, *"it turns out"*, *"a closer look reveals"*, *"seamlessly"*, *"revolutionize"*, *"crucial role"*.
- **Sentence Tempo & Conversational Architecture:**
  1. **The Cold Hook (Beat 1):** Punchy, unexpected observation (3–6 words). Drop the viewer directly into a tangible scene.
  2. **The Mechanism / Tension (Beats 2–3):** Relatable, concrete facts. Use short, rhythmic sentences (one breath each). Avoid dry abstractions; show physical objects (a missing chicken, an inverted bowl, a tickled foot).
  3. **The Deadpan Payoff (Final Beat):** Contrast the serious documentary framing (`FIG. 01`, forensic charts, alibi audits) with absurd human or canine reality. The sentence lands squarely on the final ransom-note word.
- **Pacing Math:** About 2.6 spoken words per second: 10 s ≈ 25 words in 4 beats, 20 s ≈ 50 words in 6–7 beats, 30 s ≈ 75 words in 9–10 beats.
- **Sub-30s Reel Cap (9:16 Series):** Target `28.0s–29.95s` strictly under `30.00s` (so VO breathes cleanly without rushing; if a master sits around `30.2s`, apply a smooth `setpts=0.988*PTS` + `atempo=1.0121` post-render pass rather than compressing narration unnaturally).
- Show the user the script in one line before generating anything paid. Don't wait for approval unless they asked to review it.

### Tactile Foley, Hook & Soundscape
Every video layers tactile analog audio so the collage feels physically assembled on a desk:
- **0.00s Shutter Print-Jolt Hook (`sfx_shutter_snap`):** Open Scene 1 at `opacity: 1` (zero blank Frame 0) with a 3-frame `#2B2D31` / `#AE5032` ink registration flash (`0.04s–0.17s`) and inward-safe `steps(2)` jolt synced to `sfx_shutter_snap.mp3` (`0.00s`), followed cleanly by `#vo-main` (`0.12s`).
- **Tape Peels & Ruler Ticks (`sfx_tape`, `sfx_ruler_tick`):** Crisp adhesive pull-and-stick snaps or rhythmic drafting-ruler ticks during bar/chart growth.
- **Marker Strokes (`sfx_marker`):** Soft felt-pen drag sounds accompany handwritten circles and `#AE5032` underlines.
- **Paper Transitions (`sfx_sheet`, `sfx_slide`, `sfx_whoosh_paper`):** Cotton paper sliding friction triggers when sheets enter or wipe between scenes.
- **Pitched Stamp Triad (`sfx_stamp_low` → `sfx_stamp_mid` → `sfx_stamp_high`):** Escalating pitch stamps for A/B/C multi-card reveals, numeric chips, and tags (`sfx_slap` for photos).
- **Silence-Drop Tension Release (`sfx_reverse_rise` → Dead Stop):** Duck `bed-act13` cleanly into `sfx_reverse_rise.mp3` right before the key twist/catch scene so the hero statement lands in dead silence, then accent with real-world cues (`sfx_lock_deny`, `sfx_key_clink`, `sfx_cash_ding`, `sfx_ui_click`) and an ascending `sfx_chime_c` → `sfx_chime_e` → `sfx_chime_g` finale triad.
- **Second-by-Second Engagement Audio Playbook (10 Dedicated Retention Clips):**
  - `0.00s–0.40s` **Scroll-Stop Opener:** Anchor Frame 0 with `sfx_shutter_snap.mp3` (`0.00s`) + `sfx_press_thock.mp3` (tactile headline stamp `0.15–0.35s`) + `sfx_sub_drop_soft.mp3` (warm `<100Hz` phone-speaker hook anchor).
  - **Mid-Reel Pattern Interrupts (`every 2.0s–3.5s`):** Use `sfx_paper_tear.mp3` on big myth-bust transitions, `sfx_counter_tick_fast.mp3` during animated rupee/crore roll-ups, `sfx_ink_plip.mp3` for chart dots & map pins, `sfx_tension_pulse.mp3` under dilemma/cost reveals, and `sfx_red_cross.mp3` (crisp low-end thud — never harsh buzzers) on myth strikeouts.
  - **Reward & Loop Close (`last 2.5s`):** Land checkmarks/verdicts with C-major-tuned `sfx_confirm_pop.mp3` & `sfx_glint_bell.mp3`, then end with `sfx_loop_whoosh.mp3` in the final `0.30s` to bridge cleanly back into Scene 1 (`0.00s`) for re-watches.
- **Engagement Mix Lock & Anti-Fatigue Guardrails (`qc-hf` enforced):**
  - **VO-First Volume Hierarchy:** `#vo-main >= 0.85` (target `1.0`), music bed `<= 0.18` (target `0.10–0.12`), SFX strictly `0.14–0.78`.
  - **Anti-Fatigue & Anti-Boredom:** Never stack `>= 3` SFX inside `0.20s`, and never leave `> 3.60s` between consecutive non-bed SFX beats during active scenes.
- **1-to-1 SFX ↔ Visual Motion Sync (Mandatory):** Every single SFX cue (`sfx-01` → `sfx-N`) MUST have a matching, timestamp-aligned on-screen micro-motion (scale pop `1.04 → 1.0`, `clipPath` wipe, row highlight `#F5EBDD`, stamp slam `y: -6 → 0`, bar fill, or cursor click) at that exact local timestamp so sight and sound hit together. Never place an unmotivated SFX cue over a static frame.

- **0–3s Visual Hook Selection (`VOX hooks`):** Every new Reel selects 1 of the 10 high-retention `0.00s–3.00s` visual hooks (`references/visual-hooks.md` / `VOX hooks --list` / `VOX hooks --render hook-01-redaction`) paired with `>= 2` SFX triggers in the first `2.60s` and an open-loop `[ 01 / 03 ]` progress breadcrumb or teased payoff row so viewers watch past `20s`.

### 4. Storyboard

Create the project with `VOX new <project> --title "<title>"`, then write `<project>/storyboard.json`. Read `references/storyboard.md` now for the beat types, every field and a complete example. In short:

| beat type | use it for | centre of the frame |
|---|---|---|
| `subject` | the hook, a person or object doing the thing | a cut-out photo on a terracotta gradient block, title column on the right |
| `diagram` | how it works inside (anatomy, machine, map) | an engraving on a terracotta gradient disc, with ink arrows, circles and labels |
| `chart` | a signal, a trend, before/after numbers | graph paper with a terracotta highlight series and an ink series |
| `stat` | one striking number | ransom-note number on a terracotta gradient block, caption |
| `closer` | the payoff, usually last | a cut-out on terracotta gradient, beige sheet with headline + ransom word + source |

Each beat's `line` must be exactly its sentence of the script, in order, because timings come from matching those words. Cues like `"cue": "cerebellum"` fire when that word is spoken. Images are listed per beat and generated next.

### 5. Voiceover (User Recording First — Zero Auto-TTS)

- **Default:** Use the **user-supplied recorded VO** (`<project>/public/audio/vo.mp3` or `assets/vo.mp3`) and match storyboard/scene lines word-for-word to their **written VO**.
- **Explicit Override Only:** Never run `VOX say`, `flow_narrate`, Gemini TTS, or ElevenLabs TTS unless the user **explicitly asks** you to generate VO (`VOX say` requires `--user-requested-tts` and errors out otherwise).
- **Beat Alignment (`VOX join` / `VOX timing`):** When stitching user clips, keep `>= 0.50s` inter-beat gaps via `VOX join <project> clip1.mp3 clip2.mp3 ... --gaps 0.60 --trail 0.60`.

### 6. Images & Ported Style Bake-Off (`vox-director` Collage Engine)

Read `references/image-prompts.md` for prompt templates that cut out cleanly, or run **`VOX bakeoff <project> --scene "..." [--themes newsprint-editorial,acrekey-series,hybrid-3d-collage]`** to generate full-poster or editorial collage variations using the ported `vox-director` `collage_styles.py` engine (`gemini-nano-banana-2.1`). Typically you need 1–2 **photos** (`--kind photo`), 1 **engraving** (`--kind engraving`) and 1 **props** sheet (`--kind props`). Save cutouts to `<project>/work/src/<name>.png`.

For each image:
1. Run `VOX grid <image>` and **look at the `_grid.jpg`** to read source-pixel coordinates of key points (`face`, `hands`, diagram parts, arrow endpoints).
2. Cut it out:
   - `VOX cutout <project> <name> <image> --kind photo` (add `--wiggle x0,y0,x1,y1 --pivot px,py` for a rotating hand/limb).
   - Add `--color --halftone 0` (or `--color --halftone 0.08`) for warm real color instead of B&W archival halftone.
   - Add `--include-objects` when a subject appears next to props (bowls, plates, kibble) that Apple Vision foreground segmentation alone drops, and adjust `--min-frac` (`0.0005` to keep small props/crumbs, `0.01` to drop noise). Use `--edge 4` for tighter borders over terracotta discs, and `--shadow-lift 0.08` so dark wood or shadow detail doesn't crush to flat black.
   - `--kind engraving` for illustrations on plain paper; `--kind props --names a,b,c` for a multi-object sheet named left to right.
3. **Inspect `<project>/public/img/<name>.png` immediately** before moving on.
4. Put the points in the storyboard (source px from `_grid.jpg`).

### 7. Render and check

1. Run `VOX make <project> --draft` first (timing + layout + brush cache + half-res preview) and **inspect `<project>/out/contact.jpg`**: check for overlaps, cut-off hands/tags, stray cutout background, and beat sync.
2. Fix points/cues/pan/push in `storyboard.json` and run full `VOX make <project>`. (`VOX render` automatically runs pre-render `qc_scene()` + strict `<= 1.4×` HD gating + post-render `qc_frames()` 7AAA validation and blocks bad renders.)
    - Inspect **all 5 seam frames** around every scene cut (`review-seam-NN.jpg`) and full-resolution cutout PNGs before finalizing.
3. **Mandatory Fail-Closed Release Gate (`VOX gate` / `VOX qc`):**
    - For **HyperFrames 9:16 reels**, run **`VOX gate <project-dir> [--mp4 <path>]`** before any delivery or `git push`. It aborts non-zero unless ALL 5 layers pass (`npx hyperframes lint`, `npx hyperframes check --json` with 0 guardrail breaches, `VOX qc-hf` >= `9.5/10` with `#AE5032` + `allowed_hex` palette lock, 40-term jargon blocklist, word-count caps, rendered Frame-0 non-blank pixel check, and audio `volumedetect` gate), generates `renders/guardrail_proof.jpg`, and writes `GUARDRAIL_RECEIPT.json`.
    - Visually inspect `renders/guardrail_proof.jpg` (or `out/contact.jpg`) via `read_file` before delivering.

### 8. Deliver

Give the user:
- the final MP4 from `<project>/out/<slug>.mp4`;
- the script;
- 2–4 source links;
- a summary of generated assets (and approximate credit cost if using a paid connector like ElevenLabs — ~200 credits/voice take, ~190/image, ~430/reference edit, ~17/SFX; optional music bed asks first).

### 9. Post-Delivery Evolution (Self-Learning Loop)

Whenever the user corrects an output, requests a reusable visual/audio change, or `VOX qc` surfaces a new defect class:
1. **Log (`LEARNINGS.md`):** Add a new `L-0XX` entry with symptom, root cause, invariant, and enforcement tier.
2. **Graduate to Code:** Port reusable fixes from project `storyboard.json` into `layout.py` / `Video.tsx` / `vox.py qc` (promote new failure modes to `ERROR:` gates so they can never recur).
3. **Verify (`VOX selftest`):** Run `VOX selftest` and `npx tsc --noEmit` to confirm skill ↔ runtime engine parity, clean SFX audio, and 0 errors in both `16:9` and `9:16`.
4. **Publish:** Sync `~/.vox-collage-explainer/` via `VOX setup` and push updated skill files to git (`grvmon/heygen`).

## Guardrails & Mandatory QC

Follow these non-negotiable rules learned from production runs:

1. **Never upscale photo crops `> 1.4×`:** Generate a dedicated wide composition per beat rather than slicing a tiny corner crop out of one image (`VOX cutout` warns when `scale > 1.4×`).
2. **Always inspect cutouts via `read_file`:** Never trust an uninspected `VOX cutout` result. Use `--include-objects` whenever Apple Vision drops non-living props beside a subject.
3. **Protect beat splits (`>= 0.50s` gaps via `VOX join`):** When `whisper-cli` is absent, `by_silence()` picks the `N-1` longest silences. Internal dramatic pauses (`~0.35s`) will mis-split beats unless inter-beat gaps are clearly longer (`>= 0.50s`). Inspect `timing.json` after `VOX timing`.
4. **Enforce WCAG 7AAA (`>= 7.0:1`) strictly:**
   - Use ONLY `#FAFAFA` (Titanium Frost), `#2B2D31` (Obsidian Black), `#E4DAC6` (beige sheet), and `#E88D67` → `#9E3F23` (terracotta gradient). No yellow (`#F4C430`), no muted grey text (`color='muted'`), no dark backgrounds.
   - **Never place text directly on top of `#E88D67` → `#9E3F23` gradient fills** (`2.1:1–6.3:1` fails 7AAA). Gradient belongs only behind cutouts, on chart strokes, as `<Tag>`/`<Ransom>` borders/tabs, or as baseline underlines set well below descenders (`y + size * 1.18`). Use `pill: true` (`#FAFAFA` backing) over charts and dense grid marks.
5. **Camera stability & grid coordinates:** Read points from `_grid.jpg`, never guess. Set `push: 0.0`, `pan`, or `freeze_at` when sharp composition holds matter.
6. **HNI editorial restraint & pacing:**
   - Never repeat the same beat framing or "head-in-a-circle" composition across consecutive beats (`subject` -> `diagram` -> `chart`/`stat` -> `closer`).
   - Leave `"annotate": []` on `closer` when a costume, frame, or witness box already isolates the subject cleanly; leave `closer` `scribble` omitted (`false` by default) unless intentional.
   - Every prop must literally match the script noun (e.g., chicken drumstick for chicken case, not a generic femur) and clear all 60px frame margins.
   - Keep arrows, tags, and circles non-intersecting—extend arrows to within `15–20px` of their target and place diagram tags clear of disc borders.
7. **Mandatory `VOX qc` gate:** Never deliver before running `VOX make <project>` -> visually inspecting `contact.jpg` & full-res frames -> running `VOX qc <project>` cleanly with `0 errors`.
8. **Keep global edits clean:** Prefer `storyboard.json` or prompt fixes for one-off tweaks. Only edit `engine/` for reusable bugs, and run `VOX setup` afterward to sync `~/.vox-collage-explainer/engine/`.
9. **Platform Safe Areas (Hard `VOX qc` Error Gate):**
   - **16:9 (`1920×1080` YouTube / Desktop):** `safe = { left: 60, right: 60, top: 80, bottom: 120 }` → all text (`typed`, `tag`, `hand`, `clipping`, `num`) must stay inside `x ∈ [60, 1860]`, `y ∈ [80, 960]` to clear player bars and `vox-ank` captions.
   - **9:16 (`1080×1920` Meta Ads / Instagram Reels / Stories / TikTok / YouTube Shorts):** Enforce **`references/instagram-safe-zone-guardrails.md`**: mandatory Acre&Key Instagram margins **`top >= 250px`, `bottom >= 320px` (`>= 450px` when high captions sit below content), `left >= 60px`, `right >= 120px`**, `#ak-logo` completely inside `top >= 250px` and `right >= 120px`, zero aspect distortion (`16:9`/`4:5`/`1:1`/`9:16` recomposed per format, never stretched/cropped blindly), and **zero gold/flashy luxury colors** (`#C5A059`, `#D4AF37`, `#FFD700` banned). Keep cross-platform captions centered above the bottom rail (`y <= 1470` / `y <= 1248` for TikTok), and check animations at transitions.
   - **Check animation transitions (`--at-transitions`):** Validate safe-zone clearance at both rest AND entrance/exit tween bounds (`scale`/`x` overshoot + exit slides must stay inside horizontal safe bounds).
10. **Desktop & Mobile Minimum Font Sizes (Hard `VOX qc` Error Gate):**
   - **Titles / Headlines (`serif`):** `>= 48px` (`54–96px` typical; use Cormorant Garamond Bold 700, including `#FAFAFA` pill-backed `stat` numbers and `closer` cards instead of `Ransom` cutouts).
   - **Handwritten Notes (`hand`):** `>= 44px` (`48–64px` typical).
   - **Tags (`tag`):** `>= 24px`.
   - **Labels / X-Axis / Source (`typed` `elite`):** `>= 24px` in `16:9` and `>= 26px` in `9:16` (`>= 28px` preferred) so text stays legible at phone size (`390px` wide). *(Newspaper `clipping` body copy is exempted as decorative archival texture.)*
   - **`vox-ank` Captions:** `~38px` in `16:9`, `~41.5–44px` in `9:16`.
11. **Chart Label Z-Order:** In `beat_chart`, always emit `tag` and `label` pills after all `brush` layers so morphed strokes never cross over pill text.
12. **Arrow Routing & Obstacle Clearance (Hard `VOX qc` Error Gate):**
   - Never set `arrow_to` on an uncircled person/face point inside a cutout — arrows may only target **circled** elements (stopping at the outer rim), chart series points, or non-cutout targets.
   - Ensure chart `label` (`at`) and `clipping` boxes do not sit in the path of a `note` arrow.
   - `VOX qc` rejects any `_arrow` stroke that crosses non-source text/labels, crosses a `clipping`, targets an uncircled cutout interior, or slices across a cutout's head/face zone as an **`ERROR:`**.
13. **13-Year-Old Plain English & Mute-Scroll Hook Gate (Enforced by `VOX qc` & `VOX qc-hf`):**
   - **Zero Jargon Anywhere on Screen:** Audit **every** eyebrow, headline, chart header, bar label, card subtitle, checklist item, tag, and bio subline—not just chips—so a 13-year-old understands it in one glance. Ban realtor/finance jargon (`ALL-IN COST`, `COST AUDIT`, `BASE VS HANDOVER`, `FINANCED`, `UNDER-CONSTRUCTION`, `REGISTRATION`, `AMENITIES`, `FLOOR RISE`, `LIQUIDITY`, `ADVISORY`, `VETTING`, `VENEER`) and use plain everyday English (`THE REAL BILL`, `PRICE CHECK`, `TAG VS REAL BILL`, `PRICE TAG`, `FINAL BILL`, `BANK LOAN OK`, `POOL, GYM & EXTRAS`).
   - **Self-Contained Mute-Scroll Frame 0:** Opening eyebrow + headline must make full sense with audio muted (clear subject + clear conflict, zero ambiguous fragments like `Can’t Buy ₹1.50 Cr.` without saying *what*).
   - **0 Redundant Words:** Strip repeated words already clear from context.
14. **Harmonized Vertical Spacing & Logo-Corner Hygiene (`VOX qc-hf`):**
   - Never guess vertical alignment from CSS `top` alone. Measure rendered DOM bounding rects across `9:16` (`60..960 × 250..1470` Instagram Reels guardrail or `120..795 × 269..1248` cross-platform bar) for balanced rhythm (**Logo → Heading → Hero → Chips → Captions → Skyline**) with zero top-bunching or large dead gaps.
   - **Clean Top-Right Logo Zone:** In `9:16` reels with a persistent top-right `#ak-logo` (`x >= 560, y <= 380`), scene backgrounds must be pushed-back clean paper (`bg_*_clean.jpg`)—never let heavy diagonal terracotta tears or high-contrast dark cutouts cross under or collide with the logo.
   - **Tactile Props Only:** Never draw fake CSS gradient pushpins or cardboard triangles; use clean masking-tape strips (`rgba(235, 224, 198, 0.86)`) or high-res halftone paper cutouts.
15. **Opaque Cut Seams & Physical Paper Transitions (`references/transitions.md`, `T1`–`T7`):**
   - Never fade a scene out to `opacity: 0` before a cut, start primary elements at `opacity: 0` on frame `0`, use CSS `filter: blur()` dissolves, or use Keynote-style 3D corner folds — this causes audience drop-off, washed-out ghosting, and off-brand motion on `review-seam-NN.jpg`.
   - Choose transitions from `scripts/transition_kit.py` (`T1 sheet-wipe-left`, `T2 terra-swipe`, `T3 paper-split-tear`, `T4 sticker-slam-morph`, `T5 bracket-snap-zoom`, `T6 silence-snap`, `T7 loop-exit`) with `VOX transitions --qc`, mark full-bleed wipe overlays `bg-layer t-mask`, open every scene at `opacity: 1` with `steps(3)`/`steps(8)` transform snaps, keep backing slabs + tape + hero moving together cleanly, and never show a CTA shell with its action button (`Follow`) hidden.
16. **Zero AI-Slop Cutout Parity & Audio Track Separation:**
   - Reject flat/sterile CAD-like vectors next to textured ink engravings — normalize newsprint fiber grain, warm sepia-terracotta palette, hands/faces, and geometric integrity on every full-res cutout.
   - Time every stamp slam, peel, tick, and click SFX (`sfx_slap`, `sfx_type`, `sfx_slide`, `sfx_marker`, `sfx_scribble`) cleanly to VO transcript word timestamps with non-overlapping clip durations (`duplicate_audio_track` = `0`).
17. **Photorealistic Apartments & Humans Guardrail (`references/image-prompts.md` + `vox.py` `_check_cutout_realism`):**
   - **Apartments & Properties:** Use studio-isolated photorealistic architectural photography (Architectural Digest / Monocle aesthetic) on a seamless pure `#FFFFFF` backdrop (**zero sky, zero clouds, zero floor shadows**), graded to charcoal concrete (`#2B2D31`), warm burnt-terracotta/teak accents (`#AE5032`), warm interiors, and deep muted sage greenery (`VOX cutout ... --color --halftone 0.05 --edge 5 --tone photo-daylight`). Mount cleanly on approved BGs using one of the 5 vetted mounts (`01 Double-Mat`, `03 Rotated Polaroid Tape`, `07 Offset Terracotta Geo-Block`, `08 Torn Collage Deckle Edge`, `12 Stacked Proof Badge`).
   - **Humans (Buyers, Architects, Founders):** Use real waist-up editorial documentary portraits on a seamless `#FFFFFF` backdrop with understated linen/tailored wardrobe (`#2B2D31`, `#E4DAC6`, `#FAF6EE`, `#55555A`) isolated via `--color --halftone 0.04 --shadow-lift 0.04 --tone photo-daylight` (or `--tone mono-warm` on monochrome portraits so grey ink harmonizes on warm ivory BGs). Never generate 3D CGI/plastic skin, garish neon clothes, deformed hands/fingers, or cartoonish avatars.
   - **Automated Pixel Enforcement (`_check_cutout_realism`):** `cmd_cutout` & `qc-hf` reject sky-cyan bleed (`> 6%`), non-terracotta neon oversaturation (`> 6%` outside terracotta hues), and smooth cartoon/CGI vector blobs (`lap < 60`), locking `14:1+` contrast against `#FAF6EE`.
18. **Zero Full-Frame Video LUTs / Per-Cutout Harmony Only:**
   - **Never** apply a global color grade, sepia/yellow wash, cinema LUT, or heavy dark vignette over exported reels or light-cream backgrounds (`BG-01`..`BG-33` already satisfy `Lum 0.78–0.92` and H.264 banding freedom). Only harmonize **individual cutouts** via `VOX cutout --tone photo-daylight | mono-warm | editorial-ink` so pasted objects match paper warmth cleanly while keeping `#FAF6EE`/`#FAFAFA` 7AAA contrast untouched.

## Good judgment calls

- **Fewer, bigger ideas.** One mechanism per video. If the research is rich, save the rest for a follow-up rather than cramming it in.
- **Real copy only.** Clipping text, labels and numbers must be true and sourced. Never invent a statistic to fill a `stat` beat. Use one from the research, or pick another beat type.
- **People and likeness.** Generated "archival" people are fictional. Don't generate images of real, identifiable people or brand logos. For a real historical figure, use a genuine public-domain photo (ask before downloading), or show their work or objects instead.
- **Points come from looking.** Always read coordinates off the grid image rather than guessing. A circle that misses the face looks broken.
- **When something looks off,** prefer changing the storyboard over editing engine code. The beat layouts are tuned. If you do change the engine, the source is in `engine/`, and `VOX setup` copies it into place.

## Files

- `scripts/vox.py`: the CLI for everything above (`VOX -h`, incl. `bgs`, `bakeoff`, `hooks`, `transitions`, `qc-hf`, `gate`, `selftest`).
- `scripts/transition_kit.py` & `references/transitions.md`: 7 VOX-vetted physical screen transitions (`T1`–`T7`) + 3-pass anti-slop/pixel/safe-zone QC (`VOX transitions --qc`).
- `scripts/cutout_mounts.py`: reusable HTML/CSS/SVG mount builders for the 5 approved mounts (`01`, `03`, `07`, `08`, `12`) via `VOX mounts --list/--preview`.
- `scripts/collage_styles.py`: ported `vox-director` `STYLE_LIBRARY` (`acrekey-series`, `bengaluru-re`, `blueprint-radial`, `newsprint-editorial`, `hybrid-3d-collage`; zero banned gold/mustard) + `compose_collage_prompt()` + Gemini Nano Banana bake-off runner.
- `scripts/bg_studio.py`: procedural light-cream VOX background generator (`bengaluru-cadastre`, `drafting-halftone`, `blueprint-radial`, `torn-newsprint`) locked to `#FAF6EE`/`#AE5032` and validated by `_check_bg_color_family()`.
- `scripts/hook_templates.py` & `references/visual-hooks.md`: 15 high-retention (`0.00s–3.00s`) mute-safe IG 9:16 Visual Hooks (10 Classic + 5 bespoke Hero AV Hooks with photorealistic/human cutouts) + headless Chrome contact-sheet renderer (`VOX hooks --preview`).
- `assets/cutouts/`: bundled self-contained cutouts (`apartment_editorial.png`, `brass_key.png`, `human_advisor.png`) used by `hooks` & `transitions --qc`.
- `references/bg_catalog.json`: self-contained 20-item owner-approved background catalog (`BG-01`..`BG-33`, `Q=94` JPEGs in `assets/bg/`).
- `references/instagram-safe-zone-guardrails.md`: mandatory Acre&Key 4-format Instagram Creative Safe-Zone Guardrails (`9:16`, `4:5`, `1:1`, `16:9`) & 10-point Pre-Export Quality Checklist.
- `scripts/layout.py`: beat layouts, mapping storyboard to scene.
- `scripts/render_brush.mjs`: p5.brush layer renderer.
- `engine/`: the Remotion project that draws scenes.
- `references/storyboard.md`: the storyboard format with a full example (read before step 4).
- `references/image-prompts.md`: image prompt templates (read before step 6).
- `examples/tickle/`: a complete worked example (research, script, storyboard).
- `assets/sfx/`: paper, marker, typewriter and scribble sounds, cued automatically.
