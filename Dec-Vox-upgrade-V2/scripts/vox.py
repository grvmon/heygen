#!/usr/bin/env python3
"""vox.py - the Vox-style collage explainer pipeline.

  setup                      install the render engine + Python deps into ~/.vox-collage-explainer (once)
  doctor                     show what is installed / missing
  new <project> [--title T]  start a project folder (textures, sound effects, skeleton storyboard)
  grid <image> [--step 80]   write <image>_grid.jpg with pixel coordinates, for picking points
  cutout <project> <name> <image> --kind photo|engraving|props [...]
                             cut a generated image into a collage piece (see --help)
  say <project>              fallback voiceover with the OS text-to-speech (macOS `say`)
  join <project> C1 C2 ...   join beat voiceover clips with >=0.50s normalized pauses -> vo.mp3
  timing <project>           word timings for the voiceover, aligned to the storyboard lines
  build <project>            storyboard.json -> scene.json (layout, brush layers, sound cues)
  brush <project>            render the p5.brush layers that changed
  render <project> [--draft] render the video + final mp4 + contact sheet
  make <project> [--draft]   timing (if needed) + build + brush + render
  sheet <project> F1 F2 ...  contact sheet of specific frames from the last render
  qc <project>               audit scene.json geometry & rendered 1080p WCAG 7AAA contrast
"""
import os, sys, json, shutil, subprocess, hashlib, re, difflib, glob, argparse, platform, math
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get('VOX_HOME', Path.home() / '.vox-collage-explainer'))
VENV_PY = HOME / 'venv' / 'bin' / 'python3'
ENGINE = HOME / 'engine'

# Re-run inside the private venv (numpy, opencv, pillow) once setup has created it.
if VENV_PY.exists() and Path(sys.prefix).resolve() != (HOME / 'venv').resolve() and os.environ.get('VOX_NO_VENV') != '1':
    os.execv(str(VENV_PY), [str(VENV_PY), __file__] + sys.argv[1:])


def run(cmd, cwd=None, check=True, quiet=False, env=None):
    if not quiet: print('$', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, text=True,
                       stdout=subprocess.PIPE if quiet else None, stderr=subprocess.STDOUT if quiet else None)
    if check and r.returncode != 0:
        raise SystemExit(f'command failed ({r.returncode}): {" ".join(str(c) for c in cmd)}\n{r.stdout or ""}')
    return r


def which(*names):
    for n in names:
        p = shutil.which(n)
        if p: return p
    return None


def load_jsonc(path):
    """JSON that may contain // comments (outside strings), as in the reference examples."""
    src, out, i, in_str = Path(path).read_text(), [], 0, False
    while i < len(src):
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == '\\': out.append(src[i + 1]); i += 1
            elif ch == '"': in_str = False
        elif ch == '"':
            in_str = True; out.append(ch)
        elif src.startswith('//', i):
            while i < len(src) and src[i] != '\n': i += 1
            continue
        else:
            out.append(ch)
        i += 1
    try:
        return json.loads(''.join(out))
    except json.JSONDecodeError as e:
        raise SystemExit(f'{path}: invalid JSON - {e}')


# ================================================================= setup

def file_hash(*paths):
    h = hashlib.sha1()
    for p in paths:
        for f in sorted(Path(p).rglob('*')) if Path(p).is_dir() else [Path(p)]:
            if f.is_file() and 'node_modules' not in f.parts: h.update(f.read_bytes())
    return h.hexdigest()[:12]


def cmd_setup(a):
    missing = [n for n in ('node', 'npm', 'npx', 'ffmpeg', 'ffprobe') if not which(n)]
    if missing:
        hint = 'brew install node ffmpeg' if platform.system() == 'Darwin' else 'sudo apt-get install -y nodejs npm ffmpeg'
        raise SystemExit(f'Missing: {", ".join(missing)}. Install them first, e.g.  {hint}')
    v = run(['node', '-v'], quiet=True).stdout.strip()
    if int(v.lstrip('v').split('.')[0]) < 18: raise SystemExit(f'Node {v} is too old; need 18+')
    HOME.mkdir(parents=True, exist_ok=True)

    # 1. Python deps in a private venv
    if not VENV_PY.exists():
        run([sys.executable, '-m', 'venv', HOME / 'venv'])
    run([VENV_PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'numpy', 'opencv-python-headless', 'pillow'])

    # 2. Render engine (Remotion + p5.brush). node_modules is reused across skill updates.
    ENGINE.mkdir(exist_ok=True)
    for item in (SKILL / 'engine').iterdir():
        dst = ENGINE / item.name
        if item.is_dir():
            shutil.copytree(item, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dst)
    lock = file_hash(ENGINE / 'package-lock.json')
    stamp = ENGINE / 'node_modules' / '.vox-lock'
    if not stamp.exists() or stamp.read_text() != lock:
        run(['npm', 'ci', '--no-audit', '--no-fund', '--loglevel=error'], cwd=ENGINE)
        stamp.write_text(lock)
    run(['npx', 'remotion', 'browser', 'ensure'], cwd=ENGINE)

    # 3. Apple Vision subject masks on macOS (better cut-outs); other systems fall back to a colour key.
    if platform.system() == 'Darwin' and which('swiftc'):
        (HOME / 'bin').mkdir(exist_ok=True)
        out = HOME / 'bin' / 'subject_mask'
        if not out.exists() or out.stat().st_mtime < (SKILL / 'scripts' / 'subject_mask.swift').stat().st_mtime:
            r = run(['swiftc', '-O', SKILL / 'scripts' / 'subject_mask.swift', '-o', out], check=False, quiet=True)
            if r.returncode: print('note: could not build the Vision cut-out tool; using the colour-key fallback')
    # 4. Shared textures, generated once (inside the venv, which has numpy/opencv)
    run([VENV_PY, __file__, '_tex'], env={**os.environ, 'VOX_NO_VENV': '1'})
    print('\nsetup complete:', HOME)
    cmd_doctor(a)


def cmd_doctor(a):
    rows = [
        ('node', which('node')), ('ffmpeg', which('ffmpeg')),
        ('python venv', VENV_PY if VENV_PY.exists() else None),
        ('engine', ENGINE if (ENGINE / 'node_modules').exists() else None),
        ('headless chrome', next(iter(glob.glob(str(ENGINE / 'node_modules/.remotion/chrome-headless-shell/**/chrome-headless-shell*'), recursive=True)), None)),
        ('vision cut-outs (macOS)', HOME / 'bin' / 'subject_mask' if (HOME / 'bin' / 'subject_mask').exists() else None),
        ('whisper word timings', whisper() and whisper()[0]),
    ]
    for k, v in rows: print(f'  {"ok " if v else "-- "} {k:26s} {v or "missing"}')
    if not (ENGINE / 'node_modules').exists(): print('\nRun: python3 scripts/vox.py setup')


# ================================================================= textures

def make_textures(out):
    import numpy as np, cv2
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'paper.jpg').exists() and (out / 'specks.jpg').exists(): return
    rng = np.random.default_rng(7); h, w = 1280, 1920
    # paper: soft cloudy tone + fibres + creases + grain (grayscale; used with multiply)
    low = cv2.resize(rng.normal(0, 1, (h // 80, w // 80)), (w, h), interpolation=cv2.INTER_CUBIC)
    mid = cv2.GaussianBlur(rng.normal(0, 1, (h, w)), (0, 0), 9); mid /= mid.std()
    g = 0.9 + 0.01 * low / low.std() + 0.006 * mid          # keep the cloudiness faint; it reads as camo when strong
    fib = np.zeros((h, w), np.float32)
    for _ in range(9000):
        x, y = rng.integers(0, w), rng.integers(0, h); a = rng.uniform(0, np.pi); l = rng.uniform(4, 22)
        cv2.line(fib, (int(x), int(y)), (int(x + np.cos(a) * l), int(y + np.sin(a) * l)), float(rng.choice([-1, 1]) * rng.uniform(0.2, 1)), 1)
    g += 0.018 * cv2.GaussianBlur(fib, (0, 0), 0.7)
    cr = np.zeros((h, w), np.float32)
    for _ in range(5):
        p0 = rng.integers(0, [w, h]); p1 = rng.integers(0, [w, h])
        cv2.line(cr, tuple(int(v) for v in p0), tuple(int(v) for v in p1), 1.0, 2)
    g -= 0.03 * cv2.GaussianBlur(cr, (0, 0), 2.5)
    g += rng.normal(0, 0.012, (h, w))
    cv2.imwrite(str(out / 'paper.jpg'), (np.clip(g, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    # specks: dust, grit and a few hairs on white
    s = np.ones((h, w), np.float32)
    for _ in range(1400):
        x, y = rng.integers(0, w), rng.integers(0, h)
        cv2.circle(s, (int(x), int(y)), int(rng.choice([0, 1, 1, 2, 3])), float(rng.uniform(0.15, 0.7)), -1)
    for _ in range(70):
        pts = [rng.integers(0, [w, h])]
        for _ in range(6): pts.append(pts[-1] + rng.integers(-14, 15, 2))
        cv2.polylines(s, [np.array(pts, np.int32)], False, float(rng.uniform(0.3, 0.7)), 1)
    s = cv2.GaussianBlur(s, (0, 0), 0.6)
    cv2.imwrite(str(out / 'specks.jpg'), (np.clip(s, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])


# ================================================================= projects

def proj(p):
    p = Path(p).resolve()
    if not (p / 'storyboard.json').exists() and not (p / 'public').exists():
        raise SystemExit(f'{p} is not a project (run: vox.py new {p})')
    return p


def cmd_new(a):
    p = Path(a.project).resolve()
    for d in ('public/img', 'public/brush', 'public/audio', 'public/tex', 'work/src', 'work/grids', 'out'):
        (p / d).mkdir(parents=True, exist_ok=True)
    make_textures(HOME / 'tex')
    for t in ('paper.jpg', 'specks.jpg'): shutil.copy2(HOME / 'tex' / t, p / 'public/tex' / t)
    for f in (SKILL / 'assets' / 'sfx').glob('*.mp3'): shutil.copy2(f, p / 'public/audio' / f.name)
    sb = p / 'storyboard.json'
    if not sb.exists():
        sb.write_text(json.dumps({'title': a.title or p.name, 'source': '', 'voice': 'audio/vo.mp3', 'beats': []}, indent=2))
    print('project ready:', p)


def cmd_grid(a):
    from PIL import Image, ImageDraw
    src = Path(a.image); im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im); st = a.step
    for x in range(0, im.width, st):
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 0) if x % (st * 4) == 0 else (255, 150, 150), width=1)
        d.text((x + 2, 2), str(x), fill=(255, 0, 0))
    for y in range(0, im.height, st):
        d.line([(0, y), (im.width, y)], fill=(0, 0, 255) if y % (st * 4) == 0 else (150, 150, 255), width=1)
        d.text((2, y + 2), str(y), fill=(0, 0, 255))
    out = src.with_name(src.stem + '_grid.jpg'); im.save(out, quality=85); print(out)


# ================================================================= cut-outs

def vision_masks(path):
    """Apple Vision foreground instances -> list of uint8 masks (full image size). None if unavailable."""
    import cv2
    tool = HOME / 'bin' / 'subject_mask'
    if not tool.exists(): return None
    tmp = HOME / 'tmp'; tmp.mkdir(exist_ok=True)
    for f in tmp.glob('vm_*'): f.unlink()
    r = run([tool, path, tmp / 'vm'], check=False, quiet=True)
    if r.returncode: return None
    img = cv2.imread(str(path)); h, w = img.shape[:2]
    masks = [cv2.resize(cv2.imread(str(f), 0), (w, h)) for f in sorted(tmp.glob('vm_inst*.png'))]
    return masks or None


def key_mask(img, tol=None):
    """Colour-key fallback: everything that is not connected to the border background."""
    import numpy as np, cv2
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    border = np.concatenate([lab[:4].reshape(-1, 3), lab[-4:].reshape(-1, 3), lab[:, :4].reshape(-1, 3), lab[:, -4:].reshape(-1, 3)])
    med = np.median(border, 0); d = np.linalg.norm(lab - med, axis=2)
    bd = np.linalg.norm(border - med, axis=1)
    thr = tol or max(12.0, float(np.percentile(bd, 80)) * 1.6 + 6)
    bg = (d < thr).astype(np.uint8)
    n, lab_, st, _ = cv2.connectedComponentsWithStats(bg, connectivity=4)
    edge = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]]))) - {0}
    m = np.where(np.isin(lab_, list(edge)), 0, 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return fill_holes(m)


def fill_holes(m):
    import numpy as np, cv2
    ff = m.copy(); h, w = m.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, pad, (0, 0), 255)
    return m | cv2.bitwise_not(ff)


def halftone(g, pitch=5.0, mix=0.32, contrast=1.25, seed=11):
    """A 45-degree dot screen mixed into the continuous tone, like newspaper print."""
    import numpy as np, cv2
    rng = np.random.default_rng(seed)
    g = np.clip((g - 0.5) * contrast + 0.5, 0, 1)
    h, w = g.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x + y) / np.sqrt(2); v = (x - y) / np.sqrt(2)
    s = (np.cos(2 * np.pi * u / pitch) + np.cos(2 * np.pi * v / pitch)) / 4 + 0.5
    dots = cv2.GaussianBlur((g > s).astype(np.float32), (0, 0), 0.55)
    out = (1 - mix) * g + mix * dots + rng.normal(0, 0.025, g.shape).astype(np.float32)
    return np.clip(out, 0, 1)


def row_bg_mask(img, tol=14.0):
    """2D studio-sweep LAB difference mask: handles lighting gradients/vignettes while keeping props."""
    import numpy as np, cv2
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    bw, bh = max(6, min(24, w // 32)), max(4, min(14, h // 48))
    row_ref = np.median(np.concatenate([lab[:, :bw], lab[:, -bw:]], axis=1), axis=1)
    xs = np.linspace(-1, 1, w, dtype=np.float32)
    top_res = np.median(lab[:bh, :], axis=0) - np.median(row_ref[:bh], axis=0)
    t_fit = np.stack([np.polyval(np.polyfit(xs, top_res[:, c], 2), xs) for c in range(3)], axis=1)
    edge_bot_l = float(np.median(lab[-bh:, :bw, 0]))
    edge_bot_r = float(np.median(lab[-bh:, -bw:, 0]))
    mid_bot_l = float(np.median(lab[-bh:, max(0, w // 2 - 40):min(w, w // 2 + 40), 0]))
    if abs(mid_bot_l - 0.5 * (edge_bot_l + edge_bot_r)) < 22.0:
        bot_res = np.median(lab[-bh:, :], axis=0) - np.median(row_ref[-bh:], axis=0)
        b_fit = np.stack([np.polyval(np.polyfit(xs, bot_res[:, c], 2), xs) for c in range(3)], axis=1)
        alpha = (np.arange(h, dtype=np.float32) / max(1, h - 1))[:, None, None]
        bg = row_ref[:, None, :] + t_fit[None, :, :] * (1.0 - alpha) + b_fit[None, :, :] * alpha
    else:
        bg = row_ref[:, None, :] + t_fit[None, :, :]
    delta = lab - bg
    dL = delta[:, :, 0]
    dc = np.hypot(delta[:, :, 1], delta[:, :, 2])
    sh_tol = max(38.0, tol * 2.8)
    is_fg = (dc > max(8.0, tol * 0.6)) | (dL > tol) | (dL < -sh_tol)
    m = is_fg.astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab_c, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))
    for q in range(1, n):
        x0, y0, cw, ch, area = st[q]
        touches_side = (x0 <= 2 or x0 + cw >= w - 2)
        if float(dc[lab_c == q].mean()) < 7.0 and (touches_side or (area < 0.004 * m.size and float(dL[lab_c == q].mean()) > -35)):
            m[lab_c == q] = 0
    return fill_holes(m)


def prep_tone(resized, color=False, ht_mix=0.0, contrast=1.25, shadow_lift=0.0, tone='none'):
    """BGR crop at final px -> float32 tone (H,W gray or H,W,3 BGR) in [0,1]. Light paper-harmony presets only; never heavy cinema LUTs."""
    import numpy as np, cv2
    g = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    if shadow_lift > 0:
        g = np.clip(g + shadow_lift * (1.0 - g) ** 2, 0, 1)
    ht = halftone(g, contrast=contrast, mix=ht_mix) if ht_mix > 0 else g
    if not color:
        if tone == 'mono-warm':
            # Warm sepia ivory ink harmony matching #FAF6EE rag paper
            out = np.dstack([np.clip(ht * 0.90, 0, 1), np.clip(ht * 0.96, 0, 1), np.clip(ht * 1.02, 0, 1)])
            return out.astype(np.float32)
        return ht
    bgr = resized.astype(np.float32) / 255
    if shadow_lift > 0:
        bgr = np.clip(bgr + shadow_lift * (1.0 - bgr) ** 2, 0, 1)
    res = np.clip(bgr + (ht - g)[:, :, None], 0, 1) if ht_mix > 0 else bgr
    if tone in ('photo-daylight', 'editorial-ink'):
        # Subtle warm-daylight + crisp #2B2D31 ink curve (R+3%, B-5%, slight micro-contrast)
        c_gain = 1.05 if tone == 'photo-daylight' else 1.08
        res = np.clip((res - 0.5) * c_gain + 0.5, 0, 1)
        res[:, :, 0] = np.clip(res[:, :, 0] * 0.95, 0, 1)  # B
        res[:, :, 2] = np.clip(res[:, :, 2] * 1.03, 0, 1)  # R
    elif tone == 'mono-warm':
        gray_3 = np.repeat(cv2.cvtColor((res * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)[:, :, None] / 255.0, 3, axis=2)
        gray_3[:, :, 0] *= 0.90; gray_3[:, :, 1] *= 0.96; gray_3[:, :, 2] = np.clip(gray_3[:, :, 2] * 1.02, 0, 1)
        res = np.clip(gray_3, 0, 1)
    return res


def make_cut(tone, mask, edge=7, min_frac=0.002):
    """tone (gray H,W or BGR H,W,3) + mask at final px -> (BGRA with a #FAFAFA sticker edge, crop box)."""
    import numpy as np, cv2
    m = (mask > 127).astype(np.uint8) * 255
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = [q for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > min_frac * m.size]
    m = np.isin(lab, keep).astype(np.uint8) * 255
    if not m.any(): raise SystemExit('cut-out mask is empty - try --kind engraving, or a plainer background')
    border = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1, 2 * edge + 1))) if edge else m
    border = cv2.GaussianBlur(border, (3, 3), 0)
    col = np.zeros(tone.shape[:2] + (3,), np.float32); col[:] = (250 / 255, 250 / 255, 250 / 255)
    inside = cv2.GaussianBlur(m, (3, 3), 0).astype(np.float32)[:, :, None] / 255
    fg = np.dstack([tone] * 3) if tone.ndim == 2 else tone
    col = col * (1 - inside) + fg * inside
    rgba = np.dstack([(np.clip(col, 0, 1) * 255).astype(np.uint8), border])
    ys, xs = np.where(border > 0); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    return rgba[y0:y1 + 1, x0:x1 + 1], (int(x0), int(y0), int(x1 - x0 + 1), int(y1 - y0 + 1))


def cmd_cutout(a):
    import numpy as np, cv2
    p = proj(a.project); src = Path(a.image).resolve()
    img = cv2.imread(str(src))
    if img is None: raise SystemExit(f'cannot read {src}')
    H0, W0 = img.shape[:2]
    meta_path = p / 'cutouts.json'
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}

    def save(name, rgba, entry):
        out_cut = p / 'public/img' / f'{name}.png'
        cv2.imwrite(str(out_cut), rgba)
        c_errs, c_mt = _check_cutout_realism(out_cut)
        for ce in c_errs:
            print(f'ERROR [realism guardrail] {name}: {ce}')
        if c_errs:
            raise SystemExit(f'cutout "{name}" blocked by photorealistic guardrail: {"; ".join(c_errs)}')
        if a.color: entry['color'] = True
        meta[name] = dict(file=f'{name}.png', w=int(rgba.shape[1]), h=int(rgba.shape[0]), src=str(src), src_w=W0, src_h=H0, kind=a.kind, **entry)
        print(f'cut-out "{name}": {rgba.shape[1]}x{rgba.shape[0]} px (sky={c_mt.get("sky_pct", 0):.1f}% lap={c_mt.get("lap", 0):.0f})')

    if a.kind == 'photo':
        vm = vision_masks(src)
        m = np.maximum.reduce(vm) if vm else key_mask(img, tol=a.tol)
        if a.include_objects:
            m = np.maximum(m, row_bg_mask(img, tol=a.tol or 14.0))
        ys, xs = np.where(m > 127)
        S = (a.height or 900) / (ys.max() - ys.min() + 1)
        if S > 1.4: print(f'warning: upscaling "{a.name}" by {S:.2f}x (> 1.4x) may look soft at 1080p')
        size = (round(W0 * S), round(H0 * S))
        rs = cv2.resize(img, size, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        ms = cv2.resize(m, size, interpolation=cv2.INTER_LINEAR)
        edge = a.edge if a.edge is not None else 7
        tone_mode = getattr(a, 'tone', 'none')
        rgba, (x0, y0, w, h) = make_cut(prep_tone(rs, a.color, a.halftone, shadow_lift=a.shadow_lift, tone=tone_mode), ms, edge=edge, min_frac=a.min_frac)
        entry = dict(scale=S, ox=x0, oy=y0, touches_bottom=bool(ys.max() >= H0 - 3))
        if a.wiggle:
            bx0, by0, bx1, by1 = [int(v) for v in a.wiggle.split(',')]
            px, py = [float(v) for v in a.pivot.split(',')] if a.pivot else (bx0, (by0 + by1) / 2)
            crop = img[by0:by1, bx0:bx1]
            cp = HOME / 'tmp' / 'wiggle_crop.png'; (HOME / 'tmp').mkdir(exist_ok=True)
            cv2.imwrite(str(cp), cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
            wv = vision_masks(cp)
            sub = np.zeros((H0, W0), np.uint8)
            if wv:
                sub[by0:by1, bx0:bx1] = cv2.resize(np.maximum.reduce(wv), (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA)
            else:
                print('note: no Vision tool - the wiggle piece is the subject inside the box')
                sub[by0:by1, bx0:bx1] = m[by0:by1, bx0:bx1]
            subs = cv2.resize(sub, size, interpolation=cv2.INTER_LINEAR)
            wr, (wx, wy, ww, wh) = make_cut(prep_tone(rs, a.color, a.halftone, contrast=1.32, shadow_lift=a.shadow_lift, tone=tone_mode), subs, edge=max(1, edge - 1), min_frac=a.min_frac)
            cv2.imwrite(str(p / 'public/img' / f'{a.name}_wiggle.png'), wr)
            entry['wiggle'] = dict(file=f'{a.name}_wiggle.png', x=wx - x0, y=wy - y0, w=ww, h=wh, pivot=[px * S - x0, py * S - y0])
        save(a.name, rgba, entry)

    elif a.kind == 'engraving':
        m = key_mask(img, tol=a.tol or 22)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
        m = fill_holes(m)
        ys, xs = np.where(m > 127)
        S = (a.height or 680) / (ys.max() - ys.min() + 1)
        if S > 1.4: print(f'warning: upscaling "{a.name}" by {S:.2f}x (> 1.4x) may look soft at 1080p')
        size = (round(W0 * S), round(H0 * S))
        rs = cv2.resize(img, size, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        tone = rs.astype(np.float32) / 255 if a.color else cv2.cvtColor(rs, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        tone = np.clip((tone - 0.1) / 0.86, 0, 1)
        rgba, (x0, y0, w, h) = make_cut(tone, cv2.resize(m, size), edge=a.edge if a.edge is not None else 6, min_frac=a.min_frac)
        save(a.name, rgba, dict(scale=S, ox=x0, oy=y0, touches_bottom=False))

    elif a.kind == 'props':
        names = [n.strip() for n in (a.names or '').split(',') if n.strip()]
        vm = vision_masks(src)
        if a.include_objects:
            base = np.maximum.reduce(vm) if vm else np.zeros((H0, W0), np.uint8)
            comb = np.maximum(base, row_bg_mask(img, tol=a.tol or 14.0))
            n, lab, st, _ = cv2.connectedComponentsWithStats(comb)
            vm = [np.where(lab == q, 255, 0).astype(np.uint8) for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > max(a.min_frac, 0.002) * comb.size]
        elif not vm:
            m = key_mask(img, tol=a.tol)
            n, lab, st, _ = cv2.connectedComponentsWithStats(m)
            vm = [np.where(lab == q, 255, 0).astype(np.uint8) for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > 0.004 * m.size]
        vm = sorted(vm, key=lambda mk: np.where(mk > 127)[1].mean())
        if names and len(names) != len(vm):
            print(f'warning: found {len(vm)} objects but got {len(names)} names')
        for q, mk in enumerate(vm):
            name = names[q] if q < len(names) else f'prop{q + 1}'
            ys, xs = np.where(mk > 127)
            S = (a.height or 520) / max(ys.max() - ys.min() + 1, (xs.max() - xs.min() + 1) * 0.8)
            if S > 1.4: print(f'warning: upscaling "{name}" by {S:.2f}x (> 1.4x) may look soft at 1080p')
            size = (round(W0 * S), round(H0 * S))
            rs = cv2.resize(img, size, interpolation=cv2.INTER_AREA if S < 1 else cv2.INTER_CUBIC)
            rgba, (x0, y0, w, h) = make_cut(prep_tone(rs, a.color, min(a.halftone, 0.25), shadow_lift=a.shadow_lift, tone=getattr(a, 'tone', 'none')), cv2.resize(mk, size), edge=a.edge if a.edge is not None else 5, min_frac=a.min_frac)
            save(name, rgba, dict(scale=S, ox=x0, oy=y0, touches_bottom=False))
    meta_path.write_text(json.dumps(meta, indent=1))


# ================================================================= voice + timing

def cmd_say(a):
    if not getattr(a, 'user_requested_tts', False):
        raise SystemExit(
            'BLOCKED: Never generate or synthesize VO automatically. Ask the user for their written VO script '
            'and recorded VO audio file first; only pass --user-requested-tts when the user explicitly requests TTS.'
        )
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    text = ' '.join(b['line'] for b in sb['beats'])
    if not which('say'): raise SystemExit('no OS text-to-speech found; generate the voiceover with a TTS tool instead')
    aiff = p / 'work' / 'vo.aiff'
    run(['say', '-v', a.voice, '-r', str(a.rate), '-o', aiff, text])
    run(['ffmpeg', '-v', 'error', '-y', '-i', aiff, '-ar', '44100', '-b:a', '192k', p / 'public/audio/vo.mp3'])


def whisper():
    if os.environ.get('VOX_NO_WHISPER') == '1': return None
    exe = which('whisper-cli', 'whisper-cpp')
    if not exe: return None
    model = os.environ.get('VOX_WHISPER_MODEL')
    if not model:
        cands = glob.glob(str(Path.home() / '.cache/whisper*/ggml-*.bin')) + glob.glob('/opt/homebrew/share/whisper*/ggml-*.bin')
        pref = ['large-v3-turbo', 'medium', 'small', 'base', 'tiny']
        cands.sort(key=lambda c: next((i for i, k in enumerate(pref) if k in c), 9))
        model = cands[0] if cands else None
    return (exe, model) if model else None


def norm(w):
    return re.sub(r"[^a-z0-9%$]", '', w.lower().replace('’', "'"))


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], quiet=True).stdout.strip())


def cmd_timing(a):
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    audio = p / 'public' / sb.get('voice', 'audio/vo.mp3')
    if not audio.exists(): raise SystemExit(f'no voiceover at {audio}')
    lines = [b['line'] for b in sb['beats']]
    script = [w for ln in lines for w in ln.split()]
    dur = duration(audio)
    wav = p / 'work' / 'vo16k.wav'
    run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-ar', '16000', '-ac', '1', wav])
    times, method = None, None
    wh = whisper()
    if wh:
        exe, model = wh
        r = run([exe, '-m', model, '-f', wav, '-ml', '1', '-sow', '-oj', '-of', p / 'work' / 'vo_words'], check=False, quiet=True)
        jf = p / 'work' / 'vo_words.json'
        if r.returncode == 0 and jf.exists():
            toks = [(norm(t['text']), t['offsets']['from'] / 1000, t['offsets']['to'] / 1000)
                    for t in json.loads(jf.read_text())['transcription'] if norm(t['text'])]
            times = align(script, toks); method = 'whisper'
    if times is None:
        times = by_silence(lines, wav, dur); method = 'silence'
    words = [dict(w=w, s=round(s, 3), e=round(e, 3)) for w, (s, e) in zip(script, times)]
    (p / 'timing.json').write_text(json.dumps(dict(duration=dur, method=method, words=words), indent=1))
    print(f'timing: {len(words)} words over {dur:.2f}s ({method})')


def align(script, toks):
    """Give every script word a time from the transcript; unmatched words are interpolated."""
    a = [norm(w) for w in script]; b = [t[0] for t in toks]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    t = [None] * len(a)
    for blk in sm.get_matching_blocks():
        for q in range(blk.size): t[blk.a + q] = (toks[blk.b + q][1], toks[blk.b + q][2])
    known = [q for q, v in enumerate(t) if v]
    if not known: return None
    for q in range(len(t)):
        if t[q]: continue
        lo = max([k for k in known if k < q], default=None); hi = min([k for k in known if k > q], default=None)
        if lo is None: t[q] = (t[hi][0], t[hi][0])
        elif hi is None: t[q] = (t[lo][1], t[lo][1])
        else:
            f = (q - lo) / (hi - lo); s = t[lo][1] + (t[hi][0] - t[lo][1]) * f; t[q] = (s, s + 0.05)
    return t


def detect_silences(wav, dur):
    """Return list of (start, end) silences in wav using ffmpeg silencedetect."""
    r = run(['ffmpeg', '-v', 'info', '-i', wav, '-af', 'silencedetect=n=-35dB:d=0.15', '-f', 'null', '-'], quiet=True, check=False)
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stdout)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stdout)]
    return list(zip(st, en + [dur] * (len(st) - len(en))))


def cmd_join(a):
    """Normalize per-beat voiceover clips and join them with explicit silent gaps."""
    p = proj(a.project)
    inputs = [Path(f).resolve() for f in a.inputs]
    if len(inputs) < 2: raise SystemExit('join needs at least 2 input audio files')
    for f in inputs:
        if not f.exists(): raise SystemExit(f'missing audio file: {f}')
    raw_gaps = [float(x) for x in a.gaps.split(',') if x.strip()]
    n_gaps = len(inputs) - 1
    if len(raw_gaps) == 1: gaps = [raw_gaps[0]] * n_gaps
    elif len(raw_gaps) == n_gaps: gaps = raw_gaps
    else: raise SystemExit(f'expected 1 or {n_gaps} gap values in --gaps, got {len(raw_gaps)}')
    if any(g < 0.50 for g in gaps):
        print('warning: inter-beat gap < 0.50s can collide with internal pauses during silence timing')

    min_gap = min(gaps)
    durs = [duration(f) for f in inputs]
    for i, (f, d) in enumerate(zip(inputs, durs)):
        inner = [b - s for s, b in detect_silences(f, d) if s > 0.08 and b < d - 0.08]
        if inner and max(inner) >= 0.75 * min_gap:
            print(f'warning: clip {i + 1} ({f.name}) has internal pause {max(inner):.2f}s >= 75% of min gap {min_gap:.2f}s')

    cmd = ['ffmpeg', '-v', 'error', '-y']
    for f in inputs: cmd += ['-i', str(f)]
    fc, seq = [], []
    for i in range(len(inputs)):
        fc.append(f'[{i}:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=mono,loudnorm=I=-16:TP=-1.5:LRA=11[c{i}]')
        seq.append(f'[c{i}]')
        if i < n_gaps:
            fc.append(f'anullsrc=r=48000:cl=mono:d={gaps[i]:.3f}[g{i}]')
            seq.append(f'[g{i}]')
    if a.trail > 0:
        fc.append(f'anullsrc=r=48000:cl=mono:d={a.trail:.3f}[gt]')
        seq.append('[gt]')
    fc.append(f'{"".join(seq)}concat=n={len(seq)}:v=0:a=1[out]')
    out = p / 'public' / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    enc = ['-c:a', 'pcm_s16le'] if out.suffix.lower() == '.wav' else ['-c:a', 'libmp3lame', '-b:a', '192k']
    run(cmd + ['-filter_complex', ';'.join(fc), '-map', '[out]', '-ar', '48000'] + enc + [out])
    t = 0.0
    for i, d in enumerate(durs):
        g = gaps[i] if i < n_gaps else a.trail
        print(f'  clip {i + 1}: {t:.2f}s-{t + d:.2f}s ({d:.2f}s) + {g:.2f}s gap')
        t += d + g
    print(f'joined {len(inputs)} clips -> {out} ({duration(out):.2f}s)')


def by_silence(lines, wav, dur):
    """No transcriber: put beat boundaries on the longest pauses, spread words by length inside each beat."""
    sil = detect_silences(wav, dur)
    speech0 = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    speech1 = sil[-1][0] if sil and sil[-1][1] >= dur - 0.05 else dur
    n_gaps = max(0, len(lines) - 1)
    ranked = sorted([s for s in sil if s[0] > speech0 + 0.1 and s[1] < speech1 - 0.1], key=lambda s: s[0] - s[1])
    inner = sorted(ranked[:n_gaps])
    if len(inner) == n_gaps:
        if n_gaps and len(ranked) > n_gaps:
            min_inter = min(b - a for a, b in ranked[:n_gaps])
            max_internal = max(b - a for a, b in ranked[n_gaps:])
            if max_internal >= 0.75 * min_inter:
                print(f'warning: internal speech pause ({max_internal:.2f}s) is close to shortest beat gap ({min_inter:.2f}s); check timing.json or use `vox.py join`')
        spans = []; t0 = speech0
        for s in inner: spans.append((t0, s[0])); t0 = s[1]
        spans.append((t0, speech1))
    else:
        if n_gaps: print(f'warning: found only {len(ranked)} silence gaps for {n_gaps} beat boundaries - falling back to character-length timing')
        tot = sum(len(ln) for ln in lines); spans = []; t0 = speech0
        for ln in lines:
            t1 = t0 + (speech1 - speech0) * len(ln) / tot; spans.append((t0, t1)); t0 = t1
    out = []
    for ln, (a, b) in zip(lines, spans):
        ws = ln.split(); tot = sum(len(w) + 1 for w in ws); t = a
        for w in ws:
            d = (b - a) * (len(w) + 1) / tot; out.append((t, t + d * 0.9)); t += d
    return out


# ================================================================= build / brush / render

def cmd_build(a):
    sys.path.insert(0, str(SKILL / 'scripts'))
    import layout
    p = proj(a.project)
    sb = load_jsonc(p / 'storyboard.json')
    cat_path = SKILL / 'references' / 'bg_catalog.json'
    if cat_path.exists():
        cat = {b['id']: b for b in json.loads(cat_path.read_text()).get('backgrounds', [])}
        for beat in sb.get('beats', []):
            bg_id = beat.get('bg')
            if bg_id and bg_id in cat:
                src = Path(cat[bg_id]['path'])
                if src.exists():
                    dst = p / 'public' / 'bg' / cat[bg_id]['file']
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                        shutil.copy2(src, dst)
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    if not (p / 'timing.json').exists(): cmd_timing(a)
    timing = json.loads((p / 'timing.json').read_text())
    scene, warn = layout.build_scene(sb, cut, timing)
    (p / 'scene.json').write_text(json.dumps(scene))
    for w in warn: print('warning:', w)
    print(f'scene: {len(scene["beats"])} beats, {scene["duration"] / 30:.1f}s, {len(scene["layers"])} brush layers')


def unmix(p, lid, color, gradient=None):
    """Brush render on white -> transparent PNG: alpha = how far each pixel moved from white toward the ink."""
    import numpy as np
    from PIL import Image
    ink = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    for seed in (1, 2, 3):
        px = np.array(Image.open(p / 'public/brush' / f'{lid}_{seed}.png').convert('RGB'), np.float32)
        d = 255 - ink; wgt = d / d.sum()
        al = np.clip(((255 - px) / np.maximum(d, 1) * wgt).sum(-1), 0, 1)
        if ink.mean() < 80: al = np.clip(al * 1.8, 0, 1)        # translucent brush stamps -> solid felt-pen black
        if gradient and len(gradient) == 2:
            c0 = np.array([int(gradient[0][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
            c1 = np.array([int(gradient[1][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
            h, w = px.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            t = (xx + yy) / max(1.0, float((w - 1) + (h - 1)))
            rgb = c0[None, None, :] * (1.0 - t[:, :, None]) + c1[None, None, :] * t[:, :, None]
        else:
            rgb = np.broadcast_to(ink, px.shape)
        out = np.dstack([np.clip(rgb, 0, 255), al * 255]).astype(np.uint8)
        Image.fromarray(out).save(p / 'public/brush' / f'a_{lid}_{seed}.png')
        (p / 'public/brush' / f'{lid}_{seed}.png').unlink()


def cmd_brush(a):
    p = proj(a.project)
    scene = json.loads((p / 'scene.json').read_text())
    hp = p / 'public/brush/.hashes.json'
    old = json.loads(hp.read_text()) if hp.exists() else {}
    new, todo = {}, []
    for l in scene['layers']:
        key = hashlib.sha1(json.dumps({k: v for k, v in l.items() if k not in ('x', 'y', 'reveal')}, sort_keys=True).encode()).hexdigest()
        new[l['id']] = key
        if old.get(l['id']) != key or not all((p / 'public/brush' / f'a_{l["id"]}_{s}.png').exists() for s in (1, 2, 3)):
            todo.append(l)
    if todo:
        print(f'brush: rendering {len(todo)} of {len(scene["layers"])} layers')
        run(['node', SKILL / 'scripts' / 'render_brush.mjs', ENGINE, p] + [l['id'] for l in todo])
        for l in todo: unmix(p, l['id'], l['color'], l.get('gradient'))
    else:
        print('brush: all layers up to date')
    hp.write_text(json.dumps(new))


def cmd_render(a):
    p = proj(a.project)
    if not (ENGINE / 'node_modules').exists(): raise SystemExit('engine not installed - run: vox.py setup')
    scene = json.loads((p / 'scene.json').read_text())
    sb = load_jsonc(p / 'storyboard.json')
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    pre_errs, pre_warns = qc_scene(p, scene, sb, cut)
    if not a.draft:
        for k, m in cut.items():
            if m.get('scale', 1.0) > 1.4:
                pre_errs.append(f'strict HD gate: cutout "{k}" upscaled {m["scale"]:.2f}x (> 1.4x)')
    for w in pre_warns: print('warning:', w)
    if pre_errs:
        for e in pre_errs: print('ERROR:', e)
        raise SystemExit(f'BLOCKED before render: {len(pre_errs)} QC error(s) fixed first')
    raw = p / 'out' / ('draft_raw.mp4' if a.draft else 'raw.mp4')
    cmd = ['npx', 'remotion', 'render', 'src/index.ts', 'Main', raw, f'--props={p / "scene.json"}', f'--public-dir={p / "public"}',
           f'--concurrency={max(2, (os.cpu_count() or 4) - 2)}', '--log=error']
    if a.draft: cmd.append('--scale=0.5')
    run(cmd, cwd=ENGINE)
    slug = re.sub(r'[^a-z0-9]+', '-', sb.get('title', p.name).lower()).strip('-') or 'video'
    final = p / 'out' / (f'{slug}_draft.mp4' if a.draft else f'{slug}.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-c:v', 'libx264', '-preset', 'veryfast' if a.draft else 'slow', '-crf', '16',
         '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
         '-shortest', '-movflags', '+faststart', final])
    raw.unlink()
    frames = []
    for b in scene['beats']:
        frames += [b['start'] + int((b['end'] - b['start']) * 0.45), b['end'] - 4]
    contact(final, sorted(set(min(f, scene['duration'] - 1) for f in frames)), p / 'out' / 'contact.jpg')
    if not a.draft:
        fe, fw, _ = qc_frames(p, scene, final)
        for w in fw: print('warning:', w)
        if fe:
            for e in fe: print('ERROR:', e)
            raise SystemExit(f'BLOCKED post-render: {len(fe)} 7AAA contrast error(s)')
    print('\nvideo:', final, '\ncontact sheet:', p / 'out' / 'contact.jpg')


def contact(video, frames, out, cols=2):
    sel = '+'.join(f'eq(n\\,{f})' for f in frames)
    rows = (len(frames) + cols - 1) // cols
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f"select='{sel}',scale=960:-1,tile={cols}x{rows}", '-frames:v', '1',
         '-fps_mode', 'vfr', out])


def cmd_sheet(a):
    p = proj(a.project)
    vids = sorted((p / 'out').glob('*.mp4'), key=lambda f: f.stat().st_mtime)
    if not vids: raise SystemExit('nothing rendered yet')
    contact(vids[-1], [int(f) for f in a.frames], p / 'out' / 'frames.jpg'); print(p / 'out' / 'frames.jpg')


def _tokens_cfg():
    """Load references/tokens.json safely with hardened defaults."""
    tok_p = SKILL / 'references' / 'tokens.json'
    if tok_p.exists():
        try:
            return json.loads(tok_p.read_text())
        except Exception:
            pass
    return {}


def _banned_jargon():
    """Return compiled plain-English jargon blocklist patterns from tokens.json."""
    default = [
        'ALL-IN COST', 'ALL-IN', 'COST AUDIT', 'BASE VS HANDOVER', 'HANDOVER',
        'FINANCED', 'UNDER-CONSTRUCTION', 'REGISTRATION', 'AMENITIES',
        'FLOOR RISE', 'LIQUIDITY', 'ADVISORY', 'VETTING', 'VENEER',
        'AMORTIZATION', 'SUBVENTION', 'DISBURSEMENT', 'CORPUS',
        'CARPET AREA', 'SUPER BUILT-UP', 'LOADING FACTOR', 'COLLATERAL',
        'APPRECIATION', 'CAGR', 'ESCROW', 'INDEMNITY', 'MODALITY',
        'CONCESSION', 'EQUITY DILUTION', 'POSSESSION DELAY', 'DELVE INTO',
        'DELVE', 'TESTAMENT', 'TAPESTRY', 'PIVOTAL', 'FURTHERMORE',
        'SEAMLESSLY', 'REVOLUTIONIZE', 'CRUCIAL ROLE', "IN TODAY'S WORLD",
    ]
    words = _tokens_cfg().get('banned_jargon') or default
    return [(w, re.compile(r'(?<![A-Z0-9])' + re.escape(w.upper()) + r'(?![A-Z0-9])')) for w in words]


def find_jargon(text):
    """Return list of banned jargon phrases present in visible UI copy."""
    up = re.sub(r'\s+', ' ', (text or '').upper()).strip()
    if not up:
        return []
    return [raw for raw, pat in _banned_jargon() if pat.search(up)]


def _rel_lum(bgr_u8):
    """BGR uint8 array -> WCAG 2.1 relative luminance array in [0,1]."""
    import numpy as np
    c = bgr_u8[:, :, ::-1].astype(np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[:, :, 0] + 0.7152 * lin[:, :, 1] + 0.0722 * lin[:, :, 2]


def _text_box(el, beat_dur):
    """Estimate (x0, y0, x1, y1, from_f, text_label) for a text/stat element."""
    t = el.get('t')
    if t == 'tag':
        txt = el.get('text', ''); sz = el.get('size', 24)
        w = max(80, len(txt) * sz * 0.72 + 30); h = sz * 1.45 + 12
        return el['x'], el['y'], el['x'] + w, el['y'] + h, el.get('at', 0), txt
    if t == 'typed':
        lns = el.get('lines') or []
        txt = ' / '.join(ln.get('text', '') for ln in lns)
        sz = el.get('size', 36); lh = el.get('lh', 1.12)
        max_len = max((len(ln.get('text', '')) for ln in lns), default=1)
        cw = 0.62 if el.get('font') == 'elite' else 0.56
        w = max(40, max_len * sz * cw); h = max(sz * 1.2, len(lns) * sz * lh)
        x0 = el['x'] - w / 2 if el.get('align') == 'center' else el['x']
        f0 = min((ln.get('at', 0) for ln in lns), default=0)
        return x0, el['y'], x0 + w, el['y'] + h, f0, txt
    if t == 'hand':
        txt = el.get('text', ''); sz = el.get('size', 48)
        lines = txt.split('\n')
        mw = max((len(l) for l in lines), default=1)
        return el['x'], el['y'], el['x'] + max(40, mw * sz * 0.52), el['y'] + sz * 1.15 * len(lines), el.get('from', 0), txt
    if t == 'ransom':
        txt = el.get('text', ''); sz = el.get('size', 90)
        w = max(60, len(txt) * sz * 0.85); h = sz * 1.3
        x0 = el['x'] - w / 2 if el.get('align') == 'center' else el['x']
        return x0, el['y'], x0 + w, el['y'] + h, el.get('at', 0), txt
    if t == 'num':
        txt = f"{el.get('prefix', '')}{el.get('to', 0)}{el.get('suffix', '')}"; sz = el.get('size', 110)
        return el['x'], el['y'], el['x'] + max(80, len(txt) * sz * 0.68), el['y'] + sz * 1.15, el.get('from', 0), txt
    return None


def _ig_default_safe(W, H, sb=None):
    """Return canonical Instagram / platform safe-zone exclusions for (W, H)."""
    if (W, H) in ((1080, 1350), (1080, 1080)):
        return {'left': 50, 'right': 50, 'top': 50, 'bottom': 50}
    if (W, H) == (1080, 1920) or H > W:
        return {'left': 60, 'right': 120, 'top': 250, 'bottom': 320}
    if isinstance(sb, dict) and sb.get('platform') == 'instagram':
        return {'left': 100, 'right': 100, 'top': 60, 'bottom': 60}
    return {'left': 60, 'right': 60, 'top': 80, 'bottom': 120}


def qc_scene(p, scene, sb, cut):
    """Validate scene.json geometry, assets, overlaps, safe area, and font floors -> (errors, warnings)."""
    errs, warns = [], []
    W, H = scene.get('width', 1920), scene.get('height', 1080)
    if (W, H) not in ((1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080)):
        warns.append(f'non-standard Instagram/video dimensions {W}x{H}')
    portrait = H > W
    default_safe = _ig_default_safe(W, H, sb)
    safe = scene.get('safe') or default_safe
    sx0, sy0 = safe.get('left', default_safe['left']), safe.get('top', default_safe['top'])
    sx1, sy1 = W - safe.get('right', default_safe['right']), H - safe.get('bottom', default_safe['bottom'])
    if sx0 < default_safe['left'] or safe.get('right', 0) < default_safe['right'] or sy0 < default_safe['top'] or safe.get('bottom', 0) < default_safe['bottom']:
        errs.append(f'safe area {safe} is narrower than platform minimum {default_safe}')
    caps_cfg = scene.get('captions')
    cap_y0 = (sy1 - 66) if (portrait and isinstance(caps_cfg, dict) and caps_cfg.get('style', 'vox-highlighter') != 'none') else None
    vo = p / 'public' / sb.get('voice', 'audio/vo.mp3')
    if not vo.exists(): errs.append(f'missing voiceover: {vo}')
    for k, m in cut.items():
        if not (p / 'public/img' / m['file']).exists(): errs.append(f'missing cutout: {m["file"]}')
        if m.get('scale', 1.0) > 1.4:
            msg = f'cutout "{k}" upscaled {m["scale"]:.2f}x (> 1.4x)'
            (errs if getattr(cut, '_strict', False) else warns).append(msg)
    for lyr in scene.get('layers', []):
        for s in (1, 2, 3):
            if not (p / 'public/brush' / f'a_{lyr["id"]}_{s}.png').exists():
                errs.append(f'missing brush asset: a_{lyr["id"]}_{s}.png')
    layers_by_id = {lyr['id']: lyr for lyr in scene.get('layers', []) if 'id' in lyr}
    beats = scene.get('beats', [])
    for bi, b in enumerate(beats):
        dur = b['end'] - b['start']
        if dur < 30: errs.append(f'beat {bi + 1} duration is {dur} frames (< 1.0s)')
        elif dur < 45: warns.append(f'beat {bi + 1} is brief ({dur} frames = {dur / 30:.2f}s)')
        if bi + 1 < len(beats) and beats[bi + 1]['start'] != b['end']:
            warns.append(f'beat {bi + 1} ends at {b["end"]} but beat {bi + 2} starts at {beats[bi + 1]["start"]}')
        boxes, cutouts, clippings, circle_pts, arrow_ids = [], [], [], [], []
        cam_s = 1.0 + b.get('push', 0.03)
        pan_x, pan_y = (b.get('pan') or [0, 0])
        for in_cam, el in [(True, e) for e in b.get('elements', [])] + [(False, e) for e in b.get('top', [])]:
            if el.get('t') in ('cutout', 'img'):
                ex, ey, ew, eh = el['x'], el['y'], el.get('w', 0), el.get('h', 0)
                if ex + ew <= 0 or ex >= W or ey + eh <= 0 or ey >= H:
                    errs.append(f'beat {bi + 1} cutout "{el.get("src")}" completely outside frame')
                elif el.get('at', 0) > 5 and (ey + eh > H - 25 or ex + ew > W - 15):
                    warns.append(f'beat {bi + 1} prop "{el.get("src")}" sits tight against frame edge ({int(ex + ew)},{int(ey + eh)})')
                if el.get('t') == 'cutout':
                    cutouts.append((ex, ey, ew, eh))
                    if cap_y0 and ey + eh > cap_y0 + 6:
                        errs.append(f'beat {bi + 1} cutout "{el.get("src")}" overlaps reserved caption band (y={int(ey + eh)} > {cap_y0 + 6})')
                continue
            if el.get('t') == 'clipping':
                clippings.append((el['x'], el['y'], el.get('w', 0), el.get('h', 0)))
                if cap_y0 and el['y'] + el.get('h', 0) > cap_y0:
                    errs.append(f'beat {bi + 1} clipping overlaps reserved caption band (y={int(el["y"] + el.get("h", 0))} > {cap_y0})')
                continue
            if el.get('t') == 'brush' and el.get('id'):
                lid = el['id']
                lyr = layers_by_id.get(lid, {})
                lx, ly = lyr.get('x', 0), lyr.get('y', 0)
                if '_circle' in lid:
                    for st in lyr.get('strokes', []):
                        circle_pts.extend((pt[0] + lx, pt[1] + ly) for pt in st)
                elif lid.endswith('_arrow'):
                    arrow_ids.append(lid)
                continue
            if el.get('t') in ('typed', 'tag', 'hand', 'ransom'):
                txt_chk = ' '.join(ln.get('text', '') for ln in el.get('lines', [])) if el.get('t') == 'typed' else el.get('text', '')
                bad_j = find_jargon(txt_chk)
                if bad_j:
                    errs.append(f'beat {bi + 1} jargon breaks 13yo readability ({", ".join(bad_j)}): "{txt_chk[:32]}"')
            tb = _text_box(el, dur)
            if not tb: continue
            x0, y0, x1, y1, f0, label = tb
            if x0 < sx0 - 2 or x1 > sx1 + 2 or y0 < sy0 - 2 or y1 > sy1 + 2:
                errs.append(f'beat {bi + 1} text outside safe area [{sx0}..{sx1}, {sy0}..{sy1}] ({int(x0)},{int(y0)}..{int(x1)},{int(y1)}): "{label[:32]}"')
            elif cap_y0 and y1 > cap_y0:
                errs.append(f'beat {bi + 1} text overlaps reserved caption band (y={int(y1)} > {cap_y0}): "{label[:32]}"')
            elif in_cam:
                et_fg = el.get('t') in ('hand', 'tag')
                eff_s = cam_s + ((cam_s - 1.0) * 0.072 if et_fg else 0.0)
                eff_px = pan_x * (1.16 if et_fg else 1.0)
                eff_py = pan_y * (1.16 if et_fg else 1.0)
                ex0 = W / 2 + (x0 - W / 2) * eff_s + eff_px
                ex1 = W / 2 + (x1 - W / 2) * eff_s + eff_px
                ey0 = H / 2 + (y0 - H / 2) * eff_s + eff_py
                ey1 = H / 2 + (y1 - H / 2) * eff_s + eff_py
                if ex0 < sx0 - 2 or ex1 > sx1 + 2 or ey0 < sy0 - 2 or ey1 > sy1 + 2:
                    errs.append(f'beat {bi + 1} text drifts outside safe area after camera push/pan [{sx0}..{sx1}, {sy0}..{sy1}] ({int(ex0)},{int(ey0)}..{int(ex1)},{int(ey1)}): "{label[:32]}"')
                elif cap_y0 and ey1 > cap_y0:
                    errs.append(f'beat {bi + 1} text drifts into reserved caption band (y={int(ey1)} > {cap_y0}): "{label[:32]}"')
            et = el.get('t')
            sz = el.get('size', 36)
            if et == 'tag' and sz < 24:
                errs.append(f'beat {bi + 1} tag "{label[:24]}" font {sz}px < 24px minimum')
            elif et == 'hand' and sz < 44:
                errs.append(f'beat {bi + 1} hand "{label[:24]}" font {sz}px < 44px minimum')
            elif et == 'typed':
                fnt = el.get('font', 'serif')
                min_sz = (26 if portrait else 24) if fnt == 'elite' else 48
                if sz < min_sz:
                    errs.append(f'beat {bi + 1} typed ({fnt}) "{label[:24]}" font {sz}px < {min_sz}px minimum')
            boxes.append((x0, y0, x1, y1, f0, label))
        for i in range(len(boxes)):
            ax0, ay0, ax1, ay1, _, alab = boxes[i]
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1, _, blab = boxes[j]
                ox, oy = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
                if ox > 8 and oy > 8:
                    warns.append(f'beat {bi + 1} potential text overlap ({int(ox)}x{int(oy)}px): "{alab[:20]}" vs "{blab[:20]}"')
        for aid in arrow_ids:
            lyr = layers_by_id.get(aid, {})
            lx, ly = lyr.get('x', 0), lyr.get('y', 0)
            strokes = lyr.get('strokes', [])
            if not strokes or len(strokes[0]) < 2: continue
            shaft = [(pt[0] + lx, pt[1] + ly) for pt in strokes[0]]
            samples = []
            for si in range(len(shaft) - 1):
                p0, p1 = shaft[si], shaft[si + 1]
                steps = max(6, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 12))
                for k in range(steps + 1):
                    t_s = k / steps
                    samples.append((p0[0] + (p1[0] - p0[0]) * t_s, p0[1] + (p1[1] - p0[1]) * t_s))
            sx_pt, sy_pt = shaft[0]
            ex_pt, ey_pt = shaft[-1]
            # 1. Arrow vs non-source text/label boxes
            for bx0, by0, bx1, by1, _, blab in boxes:
                # Ignore the source note box if arrow starts within 60px of it
                dx_src = max(bx0 - sx_pt, 0, sx_pt - bx1)
                dy_src = max(by0 - sy_pt, 0, sy_pt - by1)
                if math.hypot(dx_src, dy_src) < 60:
                    continue
                if any(bx0 - 2 <= px <= bx1 + 2 and by0 - 2 <= py <= by1 + 2 for px, py in samples[max(1, len(samples) // 6):]):
                    errs.append(f'beat {bi + 1} arrow crosses text/label "{blab[:24]}"')
            # 2. Arrow vs clipping boxes
            for cx, cy, cw, ch in clippings:
                if any(cx + 4 <= px <= cx + cw - 4 and cy + 4 <= py <= cy + ch - 4 for px, py in samples):
                    errs.append(f'beat {bi + 1} arrow crosses clipping')
            # 3. Arrow vs uncircled cutout interior / face zone
            min_cdist = min((math.hypot(ex_pt - cp[0], ey_pt - cp[1]) for cp in circle_pts), default=1e9)
            mid_samples = samples[max(1, int(len(samples) * 0.15)):max(2, int(len(samples) * 0.85))]
            for ux, uy, uw, uh in cutouts:
                if min_cdist > 55:
                    if (ux + 0.12 * uw < ex_pt < ux + 0.88 * uw) and (uy + 0.08 * uh < ey_pt < uy + 0.72 * uh):
                        errs.append(f'beat {bi + 1} arrow targets uncircled cutout interior ({int(ex_pt)},{int(ey_pt)})')
                    elif any((ux + 0.10 * uw < px < ux + 0.90 * uw) and (uy + 0.05 * uh < py < uy + 0.62 * uh) for px, py in mid_samples):
                        errs.append(f'beat {bi + 1} arrow crosses uncircled cutout subject/face zone')
                elif ey_pt > uy + 0.42 * uh and any((ux + 0.15 * uw < px < ux + 0.85 * uw) and (uy + 0.05 * uh < py < uy + 0.35 * uh) for px, py in mid_samples):
                    errs.append(f'beat {bi + 1} arrow crosses cutout head/face zone above target circle')

    # validate word-synced captions if present
    captions = scene.get('captions')
    if isinstance(captions, dict):
        c_words = captions.get('words', [])
        for wi, w in enumerate(c_words):
            if w.get('s', 0) > w.get('e', 0):
                errs.append(f'caption word "{w.get("w")}" start > end')

    return errs, warns


def _check_element_contrast(L, x0, y0, x1, y1, kind, is_draft):
    """Measure worst-case local foreground-vs-halo WCAG contrast inside rendered ROI -> float | None."""
    import numpy as np, cv2
    H, W = L.shape
    rx0, ry0 = max(0, int(x0)), max(0, int(y0))
    rx1, ry1 = min(W, int(x1)), min(H, int(y1))
    if rx1 - rx0 < 12 or ry1 - ry0 < 8: return None
    roi = L[ry0:ry1, rx0:rx1]
    if kind == 'ransom':
        p10, p90 = float(np.percentile(roi, 10)), float(np.percentile(roi, 90))
        return (p90 + 0.05) / (p10 + 0.05)
    dark_thr = 0.25 if is_draft else 0.14
    ink = (roi < dark_thr).astype(np.uint8)
    if int(ink.sum()) < (8 if is_draft else 20): return None
    dil4 = cv2.dilate(ink, np.ones((7, 7), np.uint8)) > 0
    dil1 = cv2.dilate(ink, np.ones((3, 3), np.uint8)) > 0
    halo = dil4 & (~dil1) & (roi >= dark_thr)
    if int(halo.sum()) < 12: return None
    l_fg = float(np.percentile(roi[ink > 0], 25))
    l_bg = float(np.median(roi[halo]))
    return (max(l_fg, l_bg) + 0.05) / (min(l_fg, l_bg) + 0.05)


def qc_frames(p, scene, vid):
    """Sample rendered frames per beat and verify WCAG 7AAA (>= 7.0:1) text contrast."""
    import tempfile, cv2
    errs, warns, checked = [], [], []
    beats = scene.get('beats', [])
    dur_total = max(1, scene.get('duration', 1))
    picks = []
    for bi, b in enumerate(beats):
        s, e = b['start'], b['end']
        for fi in (s + int((e - s) * 0.55), max(s + 1, e - 5)):
            picks.append(min(fi, dur_total - 1))
    picks = sorted(set(picks))
    if not picks: return errs, warns, checked

    with tempfile.TemporaryDirectory() as td:
        sel = '+'.join(f'eq(n\\,{f})' for f in picks)
        run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-vf', f"select='{sel}'", '-fps_mode', 'vfr', Path(td) / 'f_%04d.png'])
        imgs = sorted(Path(td).glob('f_*.png'))
        if len(imgs) != len(picks):
            warns.append(f'frame extraction mismatch: requested {len(picks)}, got {len(imgs)}')
        W_s, H_s = scene.get('width', 1920), scene.get('height', 1080)
        for fi, img_p in zip(picks, imgs):
            im = cv2.imread(str(img_p))
            if im is None: continue
            H_f, W_f = im.shape[:2]
            sx, sy = W_f / W_s, H_f / H_s
            is_draft = W_f < 1400
            L = _rel_lum(im)
            bi = next((idx for idx, b in enumerate(beats) if b['start'] <= fi < b['end']), None)
            if bi is None: continue
            b = beats[bi]; local_f = fi - b['start']; bdur = max(1, b['end'] - b['start'])
            step = min(local_f - (local_f % 2), b.get('freeze_at', 10**9))
            t = min(1.0, step / bdur)
            cam_s = 1.0 + b.get('push', 0.03) * t
            pan = b.get('pan') or [0, 0]
            px, py = pan[0] * t, pan[1] * t

            def scan(els, apply_cam):
                for el in els:
                    tb = _text_box(el, bdur)
                    if not tb: continue
                    x0, y0, x1, y1, f0, label = tb
                    if local_f < f0 + (4 if el.get('t') == 'hand' else 2): continue
                    pad = 18
                    if apply_cam:
                        x0 = W_s / 2 + (x0 - W_s / 2) * cam_s + px
                        x1 = W_s / 2 + (x1 - W_s / 2) * cam_s + px
                        y0 = H_s / 2 + (y0 - H_s / 2) * cam_s + py
                        y1 = H_s / 2 + (y1 - H_s / 2) * cam_s + py
                    cr = _check_element_contrast(L, (x0 - pad) * sx, (y0 - pad) * sy, (x1 + pad) * sx, (y1 + pad) * sy, el['t'], is_draft)
                    if cr is None: continue
                    checked.append((bi + 1, fi, el['t'], label[:28], cr))
                    if cr < 7.0:
                        msg = f'beat {bi + 1} f{fi} {el["t"]} "{label[:24]}" contrast {cr:.2f}:1 (< 7.0:1 7AAA)'
                        (warns if is_draft else errs).append(msg)

            scan(b.get('elements', []), True)
            scan(b.get('top', []), False)
    return errs, warns, checked


def cmd_qc(a):
    p = proj(a.project)
    sb = load_jsonc(p / 'storyboard.json')
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    sc_path = p / 'scene.json'
    if not sc_path.exists(): raise SystemExit('missing scene.json - run `vox.py build` first')
    scene = json.loads(sc_path.read_text())
    errs, warns = qc_scene(p, scene, sb, cut)
    if getattr(a, 'strict', False):
        for k, m in cut.items():
            if m.get('scale', 1.0) > 1.4:
                errs.append(f'strict HD gate: cutout "{k}" upscaled {m["scale"]:.2f}x (> 1.4x)')
    vids = sorted((p / 'out').glob('*.mp4'), key=lambda f: f.stat().st_mtime)
    full = [v for v in vids if not v.name.endswith('_draft.mp4')]
    vid = (vids[-1] if a.draft else (full[-1] if full else vids[-1])) if vids else None
    checked = []
    if vid:
        fe, fw, checked = qc_frames(p, scene, vid)
        errs += fe; warns += fw
        print(f'qc video: {vid.name} (sampled {len(checked)} text element checks)')
        if checked:
            worst = min(checked, key=lambda c: c[4])
            print(f'qc 7AAA min measured: {worst[4]:.2f}:1 (beat {worst[0]} f{worst[1]} {worst[2]} "{worst[3]}")')
    else:
        warns.append('no rendered mp4 in out/ yet; skipped frame 7AAA contrast check')
    for w in warns: print('warning:', w)
    for e in errs: print('ERROR:', e)
    print(f'QC summary: {len(errs)} errors, {len(warns)} warnings')
    if errs: raise SystemExit(1)


def _strip_visible_text(html_src):
    """Extract visible inner text from a scene HTML string (excluding style/script/comments)."""
    import html as html_lib
    cleaned = re.sub(r'<!--.*?-->', ' ', html_src, flags=re.S)
    cleaned = re.sub(r'<style[^>]*>.*?</style>', ' ', cleaned, flags=re.S | re.I)
    cleaned = re.sub(r'<script[^>]*>.*?</script>', ' ', cleaned, flags=re.S | re.I)
    cleaned = re.sub(r'<[^>]+>', ' ', cleaned)
    return re.sub(r'\s+', ' ', html_lib.unescape(cleaned)).strip()


def _check_cutout_realism(img_path):
    """Audit foreground cutout PNG against Photorealistic Apartment & Humans Guardrail -> (errs, metrics)."""
    import cv2, numpy as np
    im = cv2.imread(str(img_path), cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim < 3 or im.shape[2] < 4:
        return [], {}
    mask = im[:, :, 3] > 200
    if int(mask.sum()) < 200:
        return [], {}
    tok = _tokens_cfg().get('photorealistic_guardrails') or {}
    max_sky = float(tok.get('max_sky_cyan_frac', 0.06))
    max_neon = float(tok.get('max_offbrand_neon_frac', 0.06))
    min_lap = float(tok.get('min_texture_laplacian_var', 60.0))
    bgr = im[:, :, :3]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1] / 255.0, hsv[:, :, 2] / 255.0
    sky = float(((h[mask] >= 85) & (h[mask] <= 118) & (s[mask] > 0.35) & (v[mask] > 0.60)).mean())
    off_neon = float(((s[mask] > 0.78) & (v[mask] > 0.50) & (h[mask] >= 32) & (h[mask] <= 160)).mean())
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    lap = float(cv2.Laplacian(gray, cv2.CV_32F)[mask].var())
    errs = []
    if sky > max_sky:
        errs.append(f'sky/cyan backdrop bleed ({sky:.1%} > {max_sky:.0%}) — isolate on seamless #FFFFFF with zero sky')
    if off_neon > max_neon:
        errs.append(f'garish non-terracotta neon colors ({off_neon:.1%} > {max_neon:.0%}) — keep muted luxury palette')
    if lap < min_lap:
        errs.append(f'flat cartoon/CGI texture slop (lap={lap:.1f} < {min_lap:.0f}) — use photorealistic photo or engraved linework')
    return errs, {'sky_pct': round(sky * 100.0, 2), 'neon_pct': round(off_neon * 100.0, 2), 'lap': round(lap, 1)}


def _check_bg_color_family(img_path, fast=False):
    """Audit upper-70% paper surface against acre&key warm-cream luxury family -> (errs, metrics)."""
    import cv2, numpy as np
    im = cv2.imread(str(img_path), cv2.IMREAD_REDUCED_COLOR_4 if fast else cv2.IMREAD_COLOR)
    if im is None:
        return [f'unreadable BG image: {img_path}'], {}
    arr = im[:, :, ::-1].astype(np.float32) / 255.0
    paper = arr[:max(1, int(arr.shape[0] * 0.70)), :, :]
    mr, mg, mb = [float(paper[:, :, c].mean() * 255.0) for c in range(3)]
    lum = _rel_lum((paper[:, :, ::-1] * 255.0).astype(np.uint8))
    mean_lum = float(lum.mean())
    mx = paper.max(axis=2); mn = paper.min(axis=2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0.0).mean() * 100.0)
    pink_ratio = (mr - mg) / max(1.0, (mg - mb))
    errs = []
    if mean_lum < 0.76:
        errs.append(f'paper too dark/murky (lum={mean_lum:.2f} < 0.76 light-side floor)')
    if not (mr >= mg - 0.5 and mg >= mb - 0.5):
        errs.append(f'cool/off-warm cast (RGB={mr:.0f},{mg:.0f},{mb:.0f}, need R>=G>=B)')
    if pink_ratio > 1.20:
        errs.append(f'pink-salmon hue drift (ratio={pink_ratio:.2f} > 1.20)')
    if sat > 22.0:
        errs.append(f'paper saturation too high ({sat:.1f}% > 22%)')
    return errs, {'lum': round(mean_lum, 3), 'rgb': (round(mr, 1), round(mg, 1), round(mb, 1)), 'pink_ratio': round(pink_ratio, 2), 'sat': round(sat, 1)}


def _hidden_logo_time(idx_src):
    """Return global time when #ak-logo is hidden via gsap/tl.set, or None."""
    m = re.search(r'tl\.set\(\s*["\']#ak-logo["\']\s*,\s*\{\s*opacity\s*:\s*0\s*\}\s*,\s*([\d.]+)\s*\)', idx_src)
    return float(m.group(1)) if m else None


def _qc_hf_dir(proj_dir, mp4_path=None, max_duration=30.0):
    """Audit a HyperFrames 9:16 HTML reel directory + optional rendered MP4 -> (errs, warns, info)."""
    import html as html_lib, tempfile
    import cv2, numpy as np
    p = Path(proj_dir).resolve()
    tok = _tokens_cfg()
    allowed_hex = {h.upper() for h in (tok.get('allowed_hex') or [])}
    caps = tok.get('copy_caps') or {'tag_max_words': 5, 'eyebrow_max_words': 6, 'headline_max_words': 8, 'min_font_px_9x16': 16}
    errs, warns, info = [], [], {'checks_passed': 0, 'checks_total': 8}
    idx_p = p / 'index.html'
    if not idx_p.exists():
        return [f'missing index.html in {p}'], warns, info
    idx_src = idx_p.read_text(encoding='utf-8')
    scenes = sorted((p / 'compositions').glob('scene-*.html'))
    if not scenes:
        errs.append('no compositions/scene-*.html files found')

    scene_starts = {}
    for hm in re.finditer(r'data-composition-src=["\'][^"\']*?(scene-\d+\.html)["\'][^>]*data-start=["\']([\d.]+)["\']', idx_src):
        scene_starts[hm.group(1)] = float(hm.group(2))
    logo_hide_t = _hidden_logo_time(idx_src)

    # 1. Persistent logo presence, IG safe-zone logo box, canvas dims, series #AE5032 lock, approved hex, & no-gold check
    has_ak_logo = 'id="ak-logo"' in idx_src or "id='ak-logo'" in idx_src
    banned_gold = {h.upper() for h in (tok.get('banned_gold_hex') or ['#C5A059', '#D4AF37', '#FFD700', '#E6BE8A', '#F4C430'])}
    dw_m = re.search(r'data-width=["\'](\d+)["\']', idx_src)
    dh_m = re.search(r'data-height=["\'](\d+)["\']', idx_src)
    cw, ch = (int(dw_m.group(1)), int(dh_m.group(1))) if (dw_m and dh_m) else (1080, 1920)
    if (cw, ch) not in ((1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080)):
        errs.append(f'index.html: unsupported canvas {cw}x{ch} (must be 9:16/4:5/1:1/16:9)')
    ig_sf = _ig_default_safe(cw, ch, {'platform': 'instagram'})
    if has_ak_logo:
        for logo_blk in re.findall(r'#ak-logo\s*\{([^}]+)\}', idx_src):
            lt_m = re.search(r'(?<![-\w])top\s*:\s*(\d+)px', logo_blk)
            lr_m = re.search(r'(?<![-\w])right\s*:\s*(\d+)px', logo_blk)
            ll_m = re.search(r'(?<![-\w])left\s*:\s*(\d+)px', logo_blk)
            if lt_m and int(lt_m.group(1)) < ig_sf['top']:
                errs.append(f'index.html: #ak-logo top {lt_m.group(1)}px < {ig_sf["top"]}px Instagram top safe-zone')
            if lr_m and int(lr_m.group(1)) < ig_sf['right']:
                errs.append(f'index.html: #ak-logo right {lr_m.group(1)}px < {ig_sf["right"]}px Instagram action-rail safe-zone')
            if ll_m and int(ll_m.group(1)) < ig_sf['left']:
                errs.append(f'index.html: #ak-logo left {ll_m.group(1)}px < {ig_sf["left"]}px Instagram left safe-zone')
    all_css_src = idx_src + '\n' + '\n'.join(sp.read_text(encoding='utf-8') for sp in scenes)
    pal_ok = True
    if has_ak_logo and '#AE5032' not in all_css_src.upper():
        errs.append('9:16 series missing locked Matte Terracotta (#AE5032)')
        pal_ok = False
    if allowed_hex and has_ak_logo:
        for sp in [idx_p] + scenes:
            src_sp = sp.read_text(encoding='utf-8')
            style_chunks = re.findall(r'<style[^>]*>(.*?)</style>', src_sp, flags=re.S | re.I) + re.findall(r'style\s*=\s*["\']([^"\']+)["\']', src_sp, flags=re.I)
            found_hex = {hx.upper() for chunk in style_chunks for hx in re.findall(r'#[0-9a-fA-F]{6}\b', chunk)}
            gold_hits = sorted(found_hex & banned_gold)
            if gold_hits:
                errs.append(f'{sp.name}: banned gold/flashy hex {gold_hits} (IG Safe-Zone Guardrail Section 6)')
                pal_ok = False
            bad_hex = sorted(found_hex - allowed_hex - banned_gold)
            if bad_hex:
                errs.append(f'{sp.name}: unapproved off-palette hex {bad_hex}')
                pal_ok = False
    if pal_ok:
        info['checks_passed'] += 1

    # 2. Scene readability, copy density caps, min font floor, Frame-0 opacity, fake CSS pin ban, safe margins, asset paths, logo BG check
    read_ok = hook_ok = prop_ok = logo_ok = True
    min_fpx = caps.get('min_font_px_9x16', 16)
    for sp in scenes:
        sc_src = sp.read_text(encoding='utf-8')
        vis_txt = _strip_visible_text(sc_src)
        bad_j = find_jargon(vis_txt)
        if bad_j:
            errs.append(f'{sp.name}: jargon breaks 13yo readability ({", ".join(bad_j)})')
            read_ok = False
        # Copy density limits on eyebrows, headlines, and tags/chips
        for cls_name, limit_k in (('ed-eyebrow', 'eyebrow_max_words'), ('ed-title-box', 'headline_max_words'), ('pin-tag', 'tag_max_words'), ('chip', 'tag_max_words'), ('paper-tag', 'tag_max_words'), ('stamp-tag', 'tag_max_words'), ('keys-tag', 'tag_max_words')):
            max_w = caps.get(limit_k, 8)
            for cm in re.finditer(rf'class=["\'][^"\']*\b{re.escape(cls_name)}\b[^"\']*["\'][^>]*>(.*?)</div>', sc_src, flags=re.S):
                plain = re.sub(r'<[^>]+>', ' ', cm.group(1))
                plain = re.sub(r'^[→+\-✗✓]+\s*', '', html_lib.unescape(plain)).strip()
                wc = len([w for w in plain.split() if re.search(r'[A-Za-z0-9]', w)])
                if wc > max_w:
                    warns.append(f'{sp.name}: .{cls_name} "{plain[:28]}" has {wc} words (> {max_w} target)')
        # Minimum font-size floor
        for fm in re.finditer(r'font-size\s*:\s*(\d+)px', sc_src, flags=re.I):
            if int(fm.group(1)) < min_fpx:
                errs.append(f'{sp.name}: font-size {fm.group(1)}px < {min_fpx}px minimum')
                read_ok = False
        if re.search(r'\.(?:pin|pushpin|cardboard)[^{]*\{[^}]*radial-gradient', sc_src, flags=re.I | re.S):
            errs.append(f'{sp.name}: fake CSS radial-gradient pin/cardboard detected (use masking tape or halftone cutout)')
            prop_ok = False
        if re.search(r'filter\s*:\s*[^;]*blur\(', sc_src, flags=re.I):
            errs.append(f'{sp.name}: banned CSS filter:blur dissolve detected (use tactile VOX T1-T7 transitions instead)')
            hook_ok = False
        if has_ak_logo:
            blocks = [m.group(1) for m in re.finditer(r'\.(?:ed-hdr|stage|sub-strip|audit-card|abc-grid|total-strip|check-card)\s*\{([^}]+)\}', sc_src)]
            blocks += [m.group(1) for m in re.finditer(r'class=["\'][^"\']*\bclip\b[^"\']*["\'][^>]*style=["\']([^"\']+)["\']', sc_src)]
            for blk in blocks:
                lm = re.search(r'(?<![-\w])left\s*:\s*(\d+)px', blk)
                rm = re.search(r'(?<![-\w])right\s*:\s*(\d+)px', blk)
                tm = re.search(r'(?<![-\w])top\s*:\s*(\d+)px', blk)
                if lm and int(lm.group(1)) < ig_sf['left']:
                    errs.append(f'{sp.name}: container left {lm.group(1)}px < {ig_sf["left"]}px IG guardrail')
                    prop_ok = False
                if rm and int(rm.group(1)) < ig_sf['right']:
                    errs.append(f'{sp.name}: container right {rm.group(1)}px < {ig_sf["right"]}px IG guardrail')
                    prop_ok = False
                if tm and int(tm.group(1)) < ig_sf['top']:
                    errs.append(f'{sp.name}: container top {tm.group(1)}px < {ig_sf["top"]}px IG guardrail')
                    prop_ok = False
        for img_m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', sc_src):
            src_rel = img_m.group(1)
            img_p = (p / src_rel) if (p / src_rel).exists() else (sp.parent / src_rel).resolve()
            if not img_p.exists():
                errs.append(f'{sp.name}: missing image asset {src_rel}')
                prop_ok = False
            elif 'bg-layer' not in sc_src[max(0, img_m.start() - 80):img_m.end() + 80] and src_rel.lower().endswith('.png'):
                re_errs, _ = _check_cutout_realism(img_p)
                for re_msg in re_errs:
                    errs.append(f'{sp.name}: {src_rel} fails photorealistic cutout guardrail ({re_msg})')
                    prop_ok = False
        if sp.name == 'scene-01.html':
            if re.search(r'gsap\.set\([^)]*(?:#s1-hdr|\.mat-wrap|\.ed-hdr|\.stage|#hook-card|#hero-card|#hero-title|#hook-title)[^)]*opacity\s*:\s*0\b', sc_src):
                errs.append('scene-01.html: Frame-0 header or hero mat starts at opacity: 0 (blank hook risk)')
                hook_ok = False
        for bg_m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', sc_src):
            src_rel = bg_m.group(1)
            bg_p = (p / src_rel) if (p / src_rel).exists() else (sp.parent / src_rel).resolve()
            if 'bg-layer' in sc_src[max(0, bg_m.start() - 80):bg_m.end() + 80] and bg_p.exists() and has_ak_logo:
                fam_errs, _ = _check_bg_color_family(bg_p)
                for fe in fam_errs:
                    errs.append(f'{sp.name}: {src_rel} fails warm-cream color family ({fe})')
                    pal_ok = False
        sc_t0 = scene_starts.get(sp.name, 0.0)
        logo_visible = has_ak_logo and (logo_hide_t is None or sc_t0 < logo_hide_t - 0.05)
        if logo_visible:
            bg_m = re.search(r'<img[^>]+class=["\'][^"\']*bg-layer[^"\']*["\'][^>]+src=["\']([^"\']+)["\']', sc_src)
            if not bg_m:
                bg_m = re.search(r'<img[^>]+src=["\']([^"\']+)["\'][^>]+class=["\'][^"\']*bg-layer', sc_src)
            if bg_m:
                bg_corner_p = (p / bg_m.group(1)) if (p / bg_m.group(1)).exists() else (sp.parent / bg_m.group(1)).resolve()
            if bg_m and bg_corner_p.exists():
                im = cv2.imread(str(bg_corner_p))
                if im is not None:
                    im_r = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_AREA)
                    roi = _rel_lum(im_r[240:345, 620:960])
                    dark_frac = float((roi < 0.55).mean())
                    mean_l = float(roi.mean())
                    if mean_l < 0.72 or dark_frac > 0.10:
                        errs.append(f'{sp.name}: cluttered/dark BG behind #ak-logo corner (mean_lum={mean_l:.2f}, dark={dark_frac:.1%})')
                        logo_ok = False

    if read_ok: info['checks_passed'] += 1
    if prop_ok: info['checks_passed'] += 1
    if logo_ok: info['checks_passed'] += 1

    # 3. Audio existence (incl. recorded VO), 0.00s opener hook, VO-first mix lock, density/gap guardrails, & track separation
    tracks, sfx_starts, has_0s_sfx, audio_ok, has_vo, vo_end = {}, [], False, True, False, 0.0
    for m in re.finditer(r'<audio\b([^>]+)>', idx_src, flags=re.I):
        attrs = dict(re.findall(r'([\w-]+)\s*=\s*"([^"]*)"', m.group(1)))
        src_rel = attrs.get('src', '')
        if src_rel and not (p / src_rel).exists():
            errs.append(f'missing audio asset {src_rel}')
            audio_ok = False
        tid = attrs.get('data-track-index', '0')
        st = float(attrs.get('data-start', 0.0))
        dur = float(attrs.get('data-duration', 0.0))
        try:
            vol = float(attrs.get('data-volume', 1.0))
        except ValueError:
            vol = 1.0
        aid = attrs.get('id', '?')
        is_vo = ('vo' in aid.lower() or 'vo.mp3' in src_rel)
        is_bed = ('bed' in aid.lower() or aid.startswith('music'))
        is_sfx = (not is_vo and not is_bed)
        if is_vo:
            has_vo = True
            vo_end = max(vo_end, st + dur)
            if vol < 0.85:
                errs.append(f'VO track {aid} volume {vol:.2f} < 0.85 (VO-first mix lock)')
                audio_ok = False
        elif is_bed:
            if vol > 0.18:
                errs.append(f'music bed {aid} volume {vol:.2f} > 0.18 (drowns VO)')
                audio_ok = False
        else:
            sfx_starts.append((st, aid))
            if st <= 0.02:
                has_0s_sfx = True
            if vol < 0.14 or vol > 0.78:
                errs.append(f'SFX {aid} volume {vol:.2f} outside [0.14, 0.78] ceiling')
                audio_ok = False
        tracks.setdefault(tid, []).append((st, st + dur, aid))
    if scenes and not has_vo:
        warns.append('no narration #vo-main clip registered in index.html')
    if not has_0s_sfx and scenes:
        warns.append('no 0.00s opening SFX hook found (recommended: sfx_shutter_snap at 0.00s)')
    sfx_starts.sort()
    for i in range(len(sfx_starts) - 2):
        if sfx_starts[i + 2][0] - sfx_starts[i][0] <= 0.20:
            warns.append(f'audio fatigue risk: >=3 SFX within 200ms near {sfx_starts[i][0]:.2f}s ({sfx_starts[i][1]}, {sfx_starts[i + 1][1]}, {sfx_starts[i + 2][1]})')
            break
    for (t0, id0), (t1, id1) in zip(sfx_starts, sfx_starts[1:]):
        if t1 - t0 > 3.60:
            warns.append(f'attention drop risk: {t1 - t0:.2f}s (>3.60s) without SFX cue between {id0} ({t0:.2f}s) and {id1} ({t1:.2f}s)')
    if len(sfx_starts) >= 2 and vo_end > 0 and (vo_end - sfx_starts[-1][0]) > 3.60:
        warns.append(f'attention drop risk: {vo_end - sfx_starts[-1][0]:.2f}s (>3.60s) tail without closing SFX after {sfx_starts[-1][1]}')
    if sfx_starts and sum(1 for t, _ in sfx_starts if t <= 2.60) < 2:
        warns.append('weak 0-3s audio hook: <2 SFX triggers in first 2.60s (scroll-stop risk)')
    s1_p = p / 'compositions' / 'scene-01.html'
    if s1_p.exists():
        s1_txt = s1_p.read_text(encoding='utf-8')
        if not re.search(r'(?:gsap\.|@keyframes|transition\s*:|requestAnimationFrame|document\.getElementById)', s1_txt):
            warns.append('static 0-3s scene-01.html: no motion/tween keywords found (scroll-stop risk)')
    if hook_ok: info['checks_passed'] += 1
    for tid, segs in tracks.items():
        segs.sort()
        for (s0, e0, id0), (s1, e1, id1) in zip(segs, segs[1:]):
            if e0 - s1 > 0.015:
                errs.append(f'audio track {tid} overlap ({id0} ends {e0:.2f}s > {id1} starts {s1:.2f}s)')
                audio_ok = False
    if audio_ok: info['checks_passed'] += 1

    # 4. MP4 ffprobe + rendered Frame-0 non-blank pixel check + volumedetect loudness gate
    cand_mp4 = Path(mp4_path) if mp4_path else next(iter(sorted((p / 'renders').glob('*.mp4'))), None)
    mp4_ok = pixel_audio_ok = True
    if cand_mp4 and cand_mp4.exists():
        pr = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate',
                  '-show_entries', 'format=duration,size', '-of', 'json', cand_mp4], check=False, quiet=True)
        if pr.returncode != 0:
            errs.append(f'ffprobe failed on {cand_mp4.name}')
            mp4_ok = pixel_audio_ok = False
        else:
            meta = json.loads(pr.stdout or '{}')
            vstreams = [s for s in meta.get('streams', []) if s.get('width')]
            astreams = [s for s in meta.get('streams', []) if not s.get('width') and s.get('codec_name')]
            dur_s = float((meta.get('format') or {}).get('duration', 0.0))
            info['duration'] = dur_s
            info['mp4'] = str(cand_mp4)
            if not vstreams or vstreams[0].get('width') != 1080 or vstreams[0].get('height') != 1920:
                errs.append(f'{cand_mp4.name}: expected 1080x1920, got {vstreams[:1]}')
                mp4_ok = False
            elif vstreams[0].get('codec_name') != 'h264':
                warns.append(f'{cand_mp4.name}: codec {vstreams[0].get("codec_name")} != h264')
            if not astreams or astreams[0].get('codec_name') != 'aac':
                errs.append(f'{cand_mp4.name}: missing aac audio stream')
                mp4_ok = pixel_audio_ok = False
            if dur_s <= 0 or dur_s >= max_duration:
                errs.append(f'{cand_mp4.name}: duration {dur_s:.2f}s violates strict < {max_duration:.1f}s Reels limit')
                mp4_ok = False
            # Rendered Frame-0 non-blank check + rendered volumedetect
            with tempfile.TemporaryDirectory() as td:
                f0 = Path(td) / 'f0.png'
                run(['ffmpeg', '-v', 'error', '-y', '-i', cand_mp4, '-frames:v', '1', f0], check=False, quiet=True)
                if f0.exists():
                    im0 = cv2.imread(str(f0))
                    if im0 is None or float(np.std(im0)) < 10.0:
                        errs.append(f'{cand_mp4.name}: rendered Frame 0 is blank/flat (std < 10.0)')
                        pixel_audio_ok = False
            vd = subprocess.run(['ffmpeg', '-v', 'info', '-i', str(cand_mp4), '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True)
            m_mean = re.search(r'mean_volume:\s*([-\d.]+)\s*dB', vd.stderr or '')
            m_max = re.search(r'max_volume:\s*([-\d.]+)\s*dB', vd.stderr or '')
            if m_mean and float(m_mean.group(1)) < -45.0:
                errs.append(f'{cand_mp4.name}: rendered audio near-silent (mean_volume {m_mean.group(1)} dB)')
                pixel_audio_ok = False
            if m_max and float(m_max.group(1)) > 0.0:
                errs.append(f'{cand_mp4.name}: rendered audio clipping (max_volume {m_max.group(1)} dB)')
                pixel_audio_ok = False
    elif mp4_path:
        errs.append(f'specified mp4 not found: {mp4_path}')
        mp4_ok = pixel_audio_ok = False
    else:
        mp4_ok = pixel_audio_ok = False
    if mp4_ok: info['checks_passed'] += 1
    if pixel_audio_ok: info['checks_passed'] += 1
    info['score'] = round(max(0.0, 10.0 * (info['checks_passed'] / info['checks_total']) - 0.5 * len(warns)), 2)
    return errs, warns, info


def cmd_qc_hf(a):
    """Run automated Day-5+ HyperFrames reel quality gate."""
    errs, warns, info = _qc_hf_dir(a.dir, a.mp4, getattr(a, 'max_duration', 30.0))
    for w in warns: print('warning:', w)
    for e in errs: print('ERROR:', e)
    if info.get('mp4'): print('mp4:', info['mp4'], f'({info.get("duration", 0):.2f}s)')
    print(f'qc-hf summary: {len(errs)} errors, {len(warns)} warnings | score: {info.get("score", 0):.1f}/10 ({info.get("checks_passed", 0)}/{info.get("checks_total", 8)} gates)')
    if errs: raise SystemExit(1)


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fp:
        for blk in iter(lambda: fp.read(65536), b''):
            h.update(blk)
    return h.hexdigest()


def cmd_gate(a):
    """Fail-closed publish gate: hyperframes lint + check + VOX qc-hf + proof strip + GUARDRAIL_RECEIPT.json."""
    import time
    p = Path(a.dir).resolve()
    mp4_p = Path(a.mp4).resolve() if a.mp4 else next(iter(sorted((p / 'renders').glob('*.mp4'))), None)
    if not mp4_p or not mp4_p.exists():
        raise SystemExit(f'BLOCKED [gate]: missing rendered MP4 ({mp4_p})')
    # 1. HyperFrames lint
    lr = subprocess.run(['npx', 'hyperframes', 'lint'], cwd=p, capture_output=True, text=True)
    if lr.returncode != 0:
        print(lr.stdout); print(lr.stderr)
        raise SystemExit('BLOCKED [gate]: npx hyperframes lint failed')
    # 2. HyperFrames check --json
    cr = subprocess.run(['npx', 'hyperframes', 'check', '--json'], cwd=p, capture_output=True, text=True)
    if cr.returncode != 0:
        print(cr.stderr)
        raise SystemExit('BLOCKED [gate]: npx hyperframes check failed')
    chk = json.loads(cr.stdout)
    if not chk.get('ok', False):
        raise SystemExit(f'BLOCKED [gate]: hyperframes check ok=False')
    if chk.get('runtimeErrors') or chk.get('audioErrors'):
        raise SystemExit(f'BLOCKED [gate]: runtimeErrors={len(chk.get("runtimeErrors", []))} audioErrors={len(chk.get("audioErrors", []))}')
    idx_src_g = (p / 'index.html').read_text(encoding='utf-8') if (p / 'index.html').exists() else ''
    dw_g = re.search(r'data-width=["\'](\d+)["\']', idx_src_g)
    dh_g = re.search(r'data-height=["\'](\d+)["\']', idx_src_g)
    gw, gh = (int(dw_g.group(1)), int(dh_g.group(1))) if (dw_g and dh_g) else (1080, 1920)
    gs = _ig_default_safe(gw, gh, {'platform': 'instagram'})
    for f in chk.get('frames', []):
        for el in f.get('elements', []):
            r = el.get('rect', {})
            if r and (r.get('left', 999) < gs['left'] or r.get('right', 0) > gw - gs['right'] or r.get('top', 999) < gs['top'] or r.get('bottom', 0) > gh - gs['bottom']):
                if el.get('id') not in ('root',) and 'bg-layer' not in el.get('className', ''):
                    raise SystemExit(f'BLOCKED [gate]: Instagram guardrail breach ({gw}x{gh} safe={gs}) at t={f.get("time")} ({el.get("id")}: {r})')
    # 3. VOX qc-hf
    errs, warns, info = _qc_hf_dir(p, mp4_p, getattr(a, 'max_duration', 30.0))
    for w in warns: print('warning:', w)
    for e in errs: print('ERROR:', e)
    if errs or warns or info.get('score', 0) < 9.5:
        raise SystemExit(f'BLOCKED [gate]: qc-hf failed (errors={len(errs)}, warnings={len(warns)}, score={info.get("score", 0)}/10 < 9.5)')
    # 4. Timestamped 6-frame guardrail proof strip
    proof_p = p / 'renders' / 'guardrail_proof.jpg'
    proof_p.parent.mkdir(parents=True, exist_ok=True)
    dur_s = info['duration']
    stamps = [0.0, 0.12, round(dur_s * 0.22, 2), round(dur_s * 0.45, 2), round(dur_s * 0.72, 2), round(max(0.5, dur_s - 0.8), 2)]
    sel = '+'.join(f'lt(prev_pts*TB,{t})*gte(pts*TB,{t})' if t > 0 else 'eq(n\\,0)' for t in stamps)
    run(['ffmpeg', '-v', 'error', '-y', '-i', mp4_p, '-vf', f"select='{sel}',scale=300:534,tile=6x1", '-frames:v', '1', '-q:v', '3', proof_p])
    # 5. Cryptographic guardrail receipt
    receipt = {
        'status': 'PASS',
        'verified_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'score': info['score'],
        'gates_passed': f'{info["checks_passed"]}/{info["checks_total"]}',
        'duration_s': round(dur_s, 3),
        'mp4': str(mp4_p),
        'mp4_sha256': _sha256_file(mp4_p),
        'proof_strip': str(proof_p),
        'files_sha256': {
            rel: _sha256_file(p / rel)
            for rel in ['index.html'] + [f'compositions/{sp.name}' for sp in sorted((p / 'compositions').glob('scene-*.html'))]
            if (p / rel).exists()
        },
    }
    rec_p = p / 'GUARDRAIL_RECEIPT.json'
    rec_p.write_text(json.dumps(receipt, indent=2) + '\n')
    print(f'GATE PASS: score={receipt["score"]}/10 | receipt={rec_p} | proof={proof_p}')


def cmd_bgs(a):
    """List the self-contained 20-item owner-approved VOX background catalog (optionally --qc check color family)."""
    cat_p = SKILL / 'references' / 'bg_catalog.json'
    if not cat_p.exists():
        raise SystemExit(f'missing bg catalog: {cat_p}')
    cat = json.loads(cat_p.read_text())
    if getattr(a, 'json', False):
        print(json.dumps(cat, indent=2))
        return
    qc_mode = getattr(a, 'qc', False)
    qc_errs = 0
    print(f'Approved VOX Backgrounds ({len(cat.get("backgrounds", []))}):')
    for bg in cat.get('backgrounds', []):
        bp = Path(bg['path']) if Path(bg['path']).exists() else (SKILL / 'assets' / 'bg' / bg['file'])
        ok = 'OK' if bp.exists() else 'MISSING'
        extra = ''
        if qc_mode and bp.exists():
            fe, mt = _check_bg_color_family(bp, fast=True)
            extra = f' | Lum={mt.get("lum", 0):.2f} Pink={mt.get("pink_ratio", 0):.2f}' + (f' [FAIL: {", ".join(fe)}]' if fe else ' [FAMILY PASS]')
            if fe: qc_errs += 1
        print(f"  {bg['id']:6s} | {bg['size']:9s} | {bg['name']:32s} | {bg['best_for']} [{ok}]{extra}")
    if qc_mode and qc_errs:
        raise SystemExit(f'bgs --qc failed on {qc_errs} background(s)')


def cmd_bakeoff(a):
    """Generate style-bakeoff prompts and (if GEMINI_API_KEY set) Nano Banana poster variations."""
    sys.path.insert(0, str(SKILL / 'scripts'))
    import collage_styles
    out_dir = Path(a.dir).resolve() / 'style-bakeoff'
    themes = tuple(t.strip() for t in a.themes.split(',') if t.strip())
    res = collage_styles.run_bakeoff(
        out_dir, scene=a.scene, title_en=a.title or '', themes=themes,
        aspect=a.aspect, bg=a.bg, resolution=a.res, model=a.model, dry_run=a.dry_run,
    )
    print(f'bakeoff prompts saved -> {out_dir / "bakeoff_prompts.json"} ({len(res["prompts"])} themes, {len(res["files"])} images)')


def cmd_gen_bg(a):
    """Generate procedural light-cream VOX backgrounds from consolidated skill recipes and run color-family QC."""
    sys.path.insert(0, str(SKILL / 'scripts'))
    import bg_studio
    from PIL import Image, ImageDraw
    dims = {'9:16': (1080, 1920), '4:5': (1080, 1350), '1:1': (1080, 1080), '16:9': (1920, 1080)}
    W, H = dims[a.aspect]
    out_dir = Path(a.dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    presets = bg_studio.PRESETS if a.preset == 'all' else (a.preset,)
    paths = []
    for i, pr in enumerate(presets):
        dest = out_dir / f'bg_{pr}_{a.aspect.replace(":", "x")}.jpg'
        bg_studio.generate_bg(pr, dest, width=W, height=H, seed=42 + i * 11)
        fe, mt = _check_bg_color_family(dest)
        print(f'generated {dest.name} | Lum={mt.get("lum", 0):.2f} Pink={mt.get("pink_ratio", 0):.2f}' + (f' [FAIL: {fe}]' if fe else ' [FAMILY PASS]'))
        if fe:
            raise SystemExit(f'gen-bg failed color-family QC: {fe}')
        paths.append((pr, dest))
    if len(paths) >= 2:
        cw, ch, pad, hdr_h = 300, int(300 * H / W) + 52, 18, 44
        sheet = Image.new('RGB', (len(paths) * cw + (len(paths) + 1) * pad, hdr_h + ch + pad * 2), (28, 30, 34))
        d = ImageDraw.Draw(sheet)
        d.rectangle([0, 0, sheet.width, hdr_h], fill=(43, 45, 49))
        d.text((pad, 14), f'Generated Light-Cream VOX BGs ({a.aspect} {W}x{H}) — Preview for Approval', fill=(250, 250, 250))
        th = ch - 52
        for idx, (pr, p_img) in enumerate(paths):
            x0 = pad + idx * (cw + pad)
            y0 = hdr_h + pad
            d.rectangle([x0, y0, x0 + cw, y0 + ch], fill=(43, 45, 49), outline=(174, 80, 50), width=2)
            with Image.open(p_img) as im:
                sheet.paste(im.convert('RGB').resize((cw - 8, th), Image.Resampling.LANCZOS), (x0 + 4, y0 + 4))
            d.text((x0 + 10, y0 + th + 14), pr, fill=(250, 250, 250))
        sp = out_dir / f'gen_bg_preview_{a.aspect.replace(":", "x")}.jpg'
        sheet.save(sp, quality=92)
        print('preview sheet:', sp)


def cmd_hooks(a):
    """List, preview (5x2 Chrome contact sheet), or render 1 of the 10 High-Retention Visual Hooks."""
    sys.path.insert(0, str(SKILL / 'scripts'))
    import hook_templates
    if getattr(a, 'list', False) or (not getattr(a, 'preview', None) and not getattr(a, 'render', None)):
        print(f'acre&key 10 High-Retention Visual Hooks (0.00s-3.00s):')
        for hid in sorted(hook_templates.HOOK_SPECS):
            h = hook_templates.HOOK_SPECS[hid]
            print(f'  {hid:20s} | {h["name"]:30s} | {h["goal"]}')
        return
    if getattr(a, 'render', None):
        html_out = hook_templates.render_hook_html(a.render)
        out_p = Path(a.out).resolve() if getattr(a, 'out', None) else (Path.cwd() / f'{a.render}.html')
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(html_out, encoding='utf-8')
        print(f'rendered hook starter -> {out_p}')
    if getattr(a, 'preview', None):
        sheet_p, hero_p = hook_templates.render_hooks_sheet(Path(a.preview).resolve(), hero_hook=getattr(a, 'hero', 'hook-01-redaction'))
        print(f'visual hooks sheet -> {sheet_p} | hero sample -> {hero_p}')


def cmd_transitions(a):
    """List, render preview strips, or run 3-pass VOX style QC on all 7 screen transitions."""
    sys.path.insert(0, str(SKILL / 'scripts'))
    import transition_kit
    if getattr(a, 'list', False) or not getattr(a, 'qc', None):
        print('VOX Mixed-Media Screen Transitions (T1-T7):')
        for tid, spec in transition_kit.TRANSITION_SPECS.items():
            print(f"  {spec['id']} | {tid:18s} | {spec['duration_s']:.2f}s ({spec['cadence']:15s}) | {spec['name']} -> {spec['best_for']}")
    if getattr(a, 'qc', None):
        ca = Path(a.cutout_a).resolve() if getattr(a, 'cutout_a', None) else transition_kit.DEFAULT_CUT_A
        cb = Path(a.cutout_b).resolve() if getattr(a, 'cutout_b', None) else transition_kit.DEFAULT_CUT_B
        strips, master_p, rep = transition_kit.render_transitions_qc_sheets(Path(a.qc).resolve(), cut_a=ca, cut_b=cb)
        print(f'rendered {len(strips)} strips + master -> {master_p}')
        print(f"QC Pass 1 (Specs/Anti-Slop): {len(rep['pass1_spec_errors'])} errors")
        print(f"QC Pass 2 (Pixel/Edge Sliver): {len(rep['pass2_pixel_errors'])} errors")
        print(f"QC Pass 3 (Safe/Palette): {len(rep['pass3_safe_palette_errors'])} errors")
        for tid, mt in rep['metrics'].items():
            print(f"  {tid:18s} | hsv_ok={mt['hsv_ok']} | logo_lum={mt['logo_lum']:.3f} | terra={mt['terra_pct']:.2f}%")
        all_e = rep['pass1_spec_errors'] + rep['pass2_pixel_errors'] + rep['pass3_safe_palette_errors']
        for err in all_e:
            print('ERROR:', err)
        if not rep['all_passed']:
            raise SystemExit(f'transitions --qc FAILED ({len(all_e)} errors)')
        print('VOX Transitions 3-Pass QC: PASS (0 errors across all 7 transitions)')


def cmd_mounts(a):
    """List or render the 5 approved VOX cutout mounts (01, 03, 07, 08, 12)."""
    sys.path.insert(0, str(SKILL / 'scripts'))
    import cutout_mounts
    if getattr(a, 'list', False) or not getattr(a, 'preview', None):
        print('Approved VOX Cutout Mounts (5):')
        for mid, sp in sorted(cutout_mounts.MOUNT_SPECS.items()):
            print(f"  {sp['num']} | {mid:20s} | {sp['name']:32s} | {sp['best_for']}")
    if getattr(a, 'preview', None):
        cut = Path(a.cutout).resolve() if getattr(a, 'cutout', None) else None
        out_p = cutout_mounts.render_mounts_preview(Path(a.preview).resolve(), cutout_path=cut)
        print(f'cutout mounts sheet -> {out_p}')


def cmd_make(a):
    p = proj(a.project)
    sb = p / 'storyboard.json'; tm = p / 'timing.json'
    audio = p / 'public' / load_jsonc(sb).get('voice', 'audio/vo.mp3')
    if a.retime or not tm.exists() or tm.stat().st_mtime < max(audio.stat().st_mtime, sb.stat().st_mtime):
        cmd_timing(a)
    cmd_build(a); cmd_brush(a); cmd_render(a)


def cmd_selftest(a):
    """Verify skill <-> runtime engine parity, clean SFX audio, and 16:9 + 9:16 layout/QC invariants."""
    errs = []
    # 1. Skill docs & learnings exist
    for doc in ('SKILL.md', 'LEARNINGS.md'):
        if not (SKILL / doc).exists():
            errs.append(f'missing {doc} in {SKILL}')
    # 2. Engine source parity
    for rel in ('src/Video.tsx', 'src/Root.tsx', 'src/kit.tsx', 'src/index.ts'):
        s, r = SKILL / 'engine' / rel, ENGINE / rel
        if not r.exists():
            errs.append(f'runtime engine missing {rel} (run `vox.py setup`)')
        elif s.read_bytes() != r.read_bytes():
            errs.append(f'engine drift on {rel}: skill != ~/.vox-collage-explainer/engine (run `vox.py setup`)')
    # 3. SFX sanity (no banned room hum or squeak, valid audio, required suite present, no clipping)
    sfx_dir = SKILL / 'assets/sfx'
    required_sfx = (
        'sfx_shutter_snap.mp3', 'sfx_ruler_tick.mp3', 'sfx_stamp_low.mp3',
        'sfx_stamp_mid.mp3', 'sfx_stamp_high.mp3', 'sfx_reverse_rise.mp3',
        'sfx_key_clink.mp3', 'sfx_chime_c.mp3', 'sfx_chime_e.mp3', 'sfx_chime_g.mp3',
        'sfx_marker.mp3', 'sfx_scribble.mp3', 'sfx_sheet.mp3', 'sfx_slap.mp3',
        'sfx_slide.mp3', 'sfx_tape.mp3', 'sfx_type.mp3',
        'sfx_press_thock.mp3', 'sfx_sub_drop_soft.mp3', 'sfx_ink_plip.mp3',
        'sfx_confirm_pop.mp3', 'sfx_glint_bell.mp3', 'sfx_counter_tick_fast.mp3',
        'sfx_paper_tear.mp3', 'sfx_tension_pulse.mp3', 'sfx_red_cross.mp3',
        'sfx_loop_whoosh.mp3',
    )
    for req in required_sfx:
        if not (sfx_dir / req).exists():
            errs.append(f'missing required SFX clip: {req}')
    for bad in ('sfx_room.mp3', 'sfx_squeak.mp3'):
        if (sfx_dir / bad).exists():
            errs.append(f'banned noisy SFX present: {bad}')
    sfx_cache_p = HOME / 'tmp' / 'sfx_qc_cache.json'
    sfx_cache = json.loads(sfx_cache_p.read_text()) if sfx_cache_p.exists() else {}
    cache_dirty = False
    to_check = []
    for f in sorted(sfx_dir.glob('*.mp3')):
        st = f.stat()
        sig = f'{st.st_size}:{int(st.st_mtime_ns)}'
        cached = sfx_cache.get(f.name)
        if cached and cached.get('sig') == sig:
            if not cached.get('ok', False):
                errs.append(cached.get('err', f'corrupt/clipping SFX {f.name}'))
        else:
            to_check.append((f, sig))
    if to_check:
        from concurrent.futures import ThreadPoolExecutor
        def _probe_sfx(item):
            fp, sig = item
            r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(fp), '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True)
            if r.returncode != 0:
                return fp.name, {'sig': sig, 'ok': False, 'err': f'corrupt SFX {fp.name}'}
            m_max = re.search(r'max_volume:\s*([-\d.]+)\s*dB', r.stderr or '')
            if m_max and float(m_max.group(1)) > 0.0:
                return fp.name, {'sig': sig, 'ok': False, 'err': f'clipping SFX {fp.name}: max_volume {m_max.group(1)} dB > 0.0 dB'}
            return fp.name, {'sig': sig, 'ok': True}
        with ThreadPoolExecutor(max_workers=6) as ex:
            for name, res in ex.map(_probe_sfx, to_check):
                sfx_cache[name] = res
                cache_dirty = True
                if not res['ok']:
                    errs.append(res['err'])
    if cache_dirty:
        sfx_cache_p.parent.mkdir(parents=True, exist_ok=True)
        sfx_cache_p.write_text(json.dumps(sfx_cache, indent=2))
    # 4. Dual-format layout regression on example storyboard
    ex = SKILL / 'examples/tickle/storyboard.json'
    if ex.exists():
        import layout
        sb0 = json.loads(ex.read_text())
        cut0 = {}
        for b in sb0['beats']:
            for key in ('subject', 'image', 'prop'):
                nm = b.get(key)
                if nm and nm not in cut0:
                    cut0[nm] = {'file': f'{nm}.png', 'w': 800, 'h': 900 if key == 'subject' else 700, 'scale': 1.0, 'ox': 0, 'oy': 0, 'touches_bottom': key == 'subject'}
        words = []
        t = 0.0
        for b in sb0['beats']:
            for w in b['line'].split():
                words.append({'w': w, 's': t, 'e': t + 0.25}); t += 0.3
            t += 0.65
        tm0 = {'duration': t, 'words': words}
        for fmt in ('16:9', '9:16'):
            sb_f = dict(sb0)
            if fmt == '9:16': sb_f['format'] = '9:16'
            sc_f, warns = layout.build_scene(sb_f, cut0, tm0)
            # Check safe area & font floors on generated elements
            W, H = sc_f['width'], sc_f['height']
            sf = sc_f['safe']
            for bi, b in enumerate(sc_f['beats']):
                for el in b['elements']:
                    tb = _text_box(el, b['end'] - b['start'])
                    if not tb: continue
                    x0, y0, x1, y1, _, lab = tb
                    if x0 < sf['left'] - 2 or x1 > W - sf['right'] + 2 or y0 < sf['top'] - 2 or y1 > H - sf['bottom'] + 2:
                        errs.append(f'selftest [{fmt}] beat {bi + 1} safe-area fail: "{lab[:24]}"')
    # 5. Arrow-routing guardrail regression check (uncircled cutout interior, text crossing, clipping crossing)
    dummy_sb = {'voice': 'audio/vo.mp3', 'beats': [{'type': 'subject', 'line': 'test'}]}
    dummy_scene = {
        'width': 1920, 'height': 1080,
        'layers': [{'id': 'b0_note_arrow', 'x': 0, 'y': 0, 'strokes': [[[200, 200], [500, 350], [800, 450]]]}],
        'beats': [{'start': 0, 'end': 60, 'elements': [
            {'t': 'cutout', 'src': 'x.png', 'x': 400, 'y': 200, 'w': 600, 'h': 700},
            {'t': 'clipping', 'x': 450, 'y': 300, 'w': 200, 'h': 200},
            {'t': 'typed', 'x': 470, 'y': 320, 'size': 48, 'lines': [{'text': 'Blocking Label', 'at': 0}]},
            {'t': 'brush', 'id': 'b0_note_arrow', 'from': 10, 'to': 20},
        ], 'top': []}],
    }
    a_errs, _ = qc_scene(SKILL, dummy_scene, dummy_sb, {})
    for expected in ('arrow targets uncircled cutout interior', 'arrow crosses text/label', 'arrow crosses clipping'):
        if not any(expected in e for e in a_errs):
            errs.append(f'selftest arrow guardrail missed: {expected}')
    # 6. 13-year-old readability jargon gate + HyperFrames audit gate regression check
    j_sb = {'voice': 'audio/vo.mp3', 'beats': [{'type': 'subject', 'line': 'test'}]}
    j_scene = {'width': 1080, 'height': 1920, 'layers': [], 'beats': [{'start': 0, 'end': 60, 'elements': [
        {'t': 'tag', 'x': 140, 'y': 300, 'size': 28, 'text': 'TRUE ALL-IN COST'}
    ], 'top': []}]}
    j_errs, _ = qc_scene(SKILL, j_scene, j_sb, {})
    if not any('jargon breaks 13yo readability' in e for e in j_errs):
        errs.append('selftest readability guardrail missed: ALL-IN COST')
    # 7. Zero unsolicited VO lock check
    say_test = subprocess.run([sys.executable, __file__, 'say', 'dummy'], capture_output=True, text=True)
    if say_test.returncode == 0 or 'BLOCKED' not in (say_test.stderr + say_test.stdout):
        errs.append('selftest VO intake lock failed: cmd_say allowed without --user-requested-tts')
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td); (tp / 'compositions').mkdir()
        (tp / 'index.html').write_text(
            '<div id="ak-logo">acre&amp;key</div>'
            '<audio id="a1" data-start="0.00" data-duration="1.00" data-track-index="3"></audio>'
            '<audio id="a2" data-start="0.50" data-duration="0.50" data-track-index="3"></audio>'
        )
        (tp / 'compositions/scene-01.html').write_text(
            '<style>.pin{background:radial-gradient(#fff,#000)}.ed-hdr{left:12px;font-size:11px;}.x{color:#FF00FF}</style>'
            '<div>AMORTIZATION · FINANCED</div>'
            '<script>gsap.set("#s1-hdr", { opacity: 0 });</script>'
        )
        hf_errs, _, _ = _qc_hf_dir(tp)
        for exp in ('missing locked Matte Terracotta (#AE5032)', 'unapproved off-palette hex', 'jargon breaks 13yo readability', 'font-size 11px', 'radial-gradient', 'container left 12px', 'Frame-0 header or hero mat', 'audio track 3 overlap'):
            if not any(exp in e for e in hf_errs):
                errs.append(f'selftest qc-hf missed: {exp}')
    # 8. Curated 20-BG catalog & ported style-bakeoff engine verification
    cat_p = SKILL / 'references' / 'bg_catalog.json'
    if not cat_p.exists():
        errs.append('missing references/bg_catalog.json')
    else:
        bgs = json.loads(cat_p.read_text()).get('backgrounds', [])
        if len(bgs) != 20:
            errs.append(f'expected 20 curated backgrounds in bg_catalog.json, got {len(bgs)}')
        for bg in bgs:
            if not Path(bg['path']).exists():
                errs.append(f'curated BG file missing on disk: {bg["id"]} -> {bg["path"]}')
    sys.path.insert(0, str(SKILL / 'scripts'))
    import collage_styles
    p_test = collage_styles.compose_collage_prompt('Apartment facade + price sticker', title_en='HIDDEN FEES', style='newsprint-editorial')
    if 'HIDDEN FEES' not in p_test or 'halftone' not in p_test.lower():
        errs.append('collage_styles compose_collage_prompt check failed')
    with tempfile.TemporaryDirectory() as bd:
        import cv2, numpy as np
        b_res = collage_styles.run_bakeoff(Path(bd), 'Bengaluru home audit', dry_run=True)
        if not (Path(bd) / 'bakeoff_prompts.json').exists() or len(b_res['prompts']) < 3:
            errs.append('collage_styles run_bakeoff dry_run check failed')
        # 9. Automated color-family guardrail regression check
        murky_p = Path(bd) / 'murky.jpg'
        pink_p = Path(bd) / 'pink.jpg'
        cream_p = Path(bd) / 'cream.jpg'
        cv2.imwrite(str(murky_p), np.full((100, 100, 3), 130, dtype=np.uint8))  # dark grey BGR
        cv2.imwrite(str(pink_p), np.full((100, 100, 3), (220, 218, 245), dtype=np.uint8))  # pink BGR
        cv2.imwrite(str(cream_p), np.full((100, 100, 3), (225, 240, 248), dtype=np.uint8))  # warm cream BGR
        me, _ = _check_bg_color_family(murky_p)
        pe, _ = _check_bg_color_family(pink_p)
        ce, _ = _check_bg_color_family(cream_p)
        if not any('light-side floor' in x for x in me):
            errs.append('selftest color-family missed murky/dark paper')
        if not any('pink-salmon hue drift' in x for x in pe):
            errs.append('selftest color-family missed pink hue drift')
        if ce:
            errs.append(f'selftest color-family false-failed clean warm cream: {ce}')
        # 10. IG Safe-Zone 4-format, logo box, no-gold, & bg_studio generator check
        for fw, fh, exp_top in ((1080, 1350, 50), (1080, 1080, 50), (1080, 1920, 250)):
            bad_ig_scene = {'width': fw, 'height': fh, 'safe': {'left': 10, 'right': 10, 'top': 10, 'bottom': 10}, 'layers': [], 'beats': []}
            ie, _ = qc_scene(SKILL, bad_ig_scene, {'voice': 'audio/vo.mp3'}, {})
            if not any('narrower than platform minimum' in x for x in ie):
                errs.append(f'selftest IG safe-zone missed narrow margins for {fw}x{fh}')
        gold_dir = Path(bd) / 'gold_logo_test'
        (gold_dir / 'compositions').mkdir(parents=True)
        (gold_dir / 'index.html').write_text(
            '<style>#ak-logo { top: 180px; right: 40px; }</style>'
            '<div id="ak-logo">acre&amp;key</div>'
        )
        (gold_dir / 'compositions/scene-01.html').write_text(
            '<style>.g{color:#C5A059}</style><div>CLEAN TEXT</div>'
        )
        ge, _, _ = _qc_hf_dir(gold_dir)
        for exp in ('#ak-logo top 180px < 250px', '#ak-logo right 40px < 120px', 'banned gold/flashy hex'):
            if not any(exp in x for x in ge):
                errs.append(f'selftest IG guardrail missed: {exp}')
        ok_4x5_dir = Path(bd) / 'ok_4x5_test'
        (ok_4x5_dir / 'compositions').mkdir(parents=True)
        (ok_4x5_dir / 'index.html').write_text(
            '<div id="root" data-width="1080" data-height="1350"></div>'
            '<style>#ak-logo { top: 60px; right: 60px; color: #AE5032; }</style>'
            '<div id="ak-logo">acre&amp;key</div>'
        )
        (ok_4x5_dir / 'compositions/scene-01.html').write_text('<div>4:5 FORMAT TEST</div>')
        e_4x5, _, _ = _qc_hf_dir(ok_4x5_dir)
        if any('#ak-logo' in x for x in e_4x5):
            errs.append(f'selftest 4:5 multi-format false-failed #ak-logo: {e_4x5}')
        sys.path.insert(0, str(SKILL / 'scripts'))
        import bg_studio
        for pr in bg_studio.PRESETS:
            gp = Path(bd) / f'{pr}.jpg'
            bg_studio.generate_bg(pr, gp, width=360, height=640)
            gfe, _ = _check_bg_color_family(gp, fast=True)
            if gfe:
                errs.append(f'bg_studio preset {pr} failed color-family QC: {gfe}')
        # 11. Engagement Audio Mix Lock, Anti-Fatigue Density Cap, & Attention-Gap Check
        audio_dir = Path(bd) / 'audio_mix_test'
        (audio_dir / 'compositions').mkdir(parents=True)
        (audio_dir / 'compositions/scene-01.html').write_text('<div>HOOK TEXT</div>')
        (audio_dir / 'index.html').write_text(
            '<audio id="vo-main" data-track-index="0" data-start="0.00" data-duration="5.00" data-volume="1.0"></audio>'
            '<audio id="bed-loud" data-track-index="1" data-start="0.00" data-duration="5.00" data-volume="0.35"></audio>'
            '<audio id="sfx-1" data-track-index="2" data-start="0.00" data-duration="0.20" data-volume="0.50"></audio>'
            '<audio id="sfx-2" data-track-index="3" data-start="0.08" data-duration="0.20" data-volume="0.50"></audio>'
            '<audio id="sfx-3" data-track-index="4" data-start="0.15" data-duration="0.20" data-volume="0.50"></audio>'
            '<audio id="sfx-4" data-track-index="5" data-start="4.20" data-duration="0.20" data-volume="0.50"></audio>'
        )
        ae, aw, _ = _qc_hf_dir(audio_dir)
        if not any('drowns VO' in x for x in ae):
            errs.append('selftest audio lock missed overloaded music bed > 0.18')
        if not any('audio fatigue risk' in x for x in aw):
            errs.append('selftest audio guardrail missed >=3 SFX within 200ms')
        if not any('attention drop risk' in x for x in aw):
            errs.append('selftest audio guardrail missed >3.60s gap without SFX')
        # 12. 15 High-Retention Visual Hooks (10 Classic + 5 Hero AV) validation + 0-3s single-SFX opener detection
        import hook_templates
        if len(hook_templates.HOOK_SPECS) != 15:
            errs.append(f'expected 15 HOOK_SPECS (10 classic + 5 hero AV), got {len(hook_templates.HOOK_SPECS)}')
        for hid in sorted(hook_templates.HOOK_SPECS):
            hdir = Path(bd) / f'hook_chk_{hid}'
            (hdir / 'compositions').mkdir(parents=True)
            (hdir / 'index.html').write_text('<div id="root" data-width="1080" data-height="1920"><div id="ak-logo">acre&amp;key</div></div>')
            (hdir / 'compositions/scene-01.html').write_text(hook_templates.render_hook_html(hid))
            he, hw, _ = _qc_hf_dir(hdir)
            for h_err in he:
                if 'missing matte terracotta' in h_err.lower() or 'off-palette' in h_err.lower() or 'jargon' in h_err.lower() or 'gold' in h_err.lower() or 'blank hook' in h_err.lower():
                    errs.append(f'visual hook {hid} failed QC: {h_err}')
        weak_dir = Path(bd) / 'weak_hook_test'
        (weak_dir / 'compositions').mkdir(parents=True)
        (weak_dir / 'compositions/scene-01.html').write_text('<div>STATIC POSTER</div>')
        (weak_dir / 'index.html').write_text('<audio id="vo-main" data-start="0.00" data-duration="4.00" data-volume="1.0"></audio><audio id="sfx-1" data-start="0.00" data-duration="0.20" data-volume="0.6"></audio>')
        _, ww, _ = _qc_hf_dir(weak_dir)
        if not any('weak 0-3s audio hook' in x for x in ww) or not any('static 0-3s scene-01.html' in x for x in ww):
            errs.append('selftest 0-3s hook density check missed weak opener')
        # 13. Photorealistic Apartment & Humans Guardrail check (sky-cyan bleed, neon slop, flat cartoon blob)
        bad_neon = Path(bd) / 'bad_neon_cutout.png'
        neon_rgba = np.full((120, 120, 4), (40, 255, 80, 255), dtype=np.uint8)  # electric neon green
        cv2.imwrite(str(bad_neon), neon_rgba)
        ne, _ = _check_cutout_realism(bad_neon)
        if not any('garish non-terracotta neon' in x for x in ne):
            errs.append('selftest photorealistic guardrail missed bright lime neon slop')
        bad_sky = Path(bd) / 'bad_sky_cutout.png'
        sky_rgba = np.full((120, 120, 4), (255, 220, 40, 255), dtype=np.uint8)  # flat sky-cyan cartoon slab
        cv2.imwrite(str(bad_sky), sky_rgba)
        se, _ = _check_cutout_realism(bad_sky)
        for exp in ('sky/cyan backdrop bleed', 'flat cartoon/CGI texture slop'):
            if not any(exp in x for x in se):
                errs.append(f'selftest photorealistic guardrail missed: {exp}')
        good_cut = Path(bd) / 'good_real_cutout.png'
        rng_c = np.random.default_rng(9)
        real_bgr = rng_c.integers(32, 95, (120, 120, 3), dtype=np.uint8)  # textured dark concrete
        real_bgr[:, 40:80] = rng_c.integers([42, 70, 155], [58, 90, 190], (120, 40, 3), dtype=np.uint8)  # terracotta accent louvers
        real_rgba = np.dstack([real_bgr, np.full((120, 120, 1), 255, dtype=np.uint8)])
        cv2.imwrite(str(good_cut), real_rgba)
        ge_c, _ = _check_cutout_realism(good_cut)
        if ge_c:
            errs.append(f'selftest photorealistic guardrail false-failed clean building texture: {ge_c}')
        # 14. 7 VOX Screen Transitions spec & anti-slop HTML check
        import transition_kit
        if len(transition_kit.TRANSITION_SPECS) != 7:
            errs.append(f'expected 7 TRANSITION_SPECS, got {len(transition_kit.TRANSITION_SPECS)}')
        t_errs = transition_kit.qc_transitions_specs()
        errs.extend(f'selftest transition_kit: {x}' for x in t_errs)
        # 15. Per-cutout paper-harmony --tone preset check (photo-daylight / mono-warm)
        sample_bgr = np.full((60, 60, 3), 120, dtype=np.uint8)
        pw = prep_tone(sample_bgr, color=True, tone='photo-daylight')
        mw = prep_tone(sample_bgr, color=False, tone='mono-warm')
        if pw.ndim != 3 or float(pw[:, :, 2].mean()) <= float(pw[:, :, 0].mean()):
            errs.append('selftest prep_tone photo-daylight warm channel balance failed')
        if mw.ndim != 3 or float(mw[:, :, 2].mean()) <= float(mw[:, :, 0].mean()):
            errs.append('selftest prep_tone mono-warm warm ivory balance failed')
        # 16. 5 Approved Cutout Mounts code validation
        import cutout_mounts
        if len(cutout_mounts.MOUNT_SPECS) != 5:
            errs.append(f'expected 5 MOUNT_SPECS, got {len(cutout_mounts.MOUNT_SPECS)}')
        for mid in sorted(cutout_mounts.MOUNT_SPECS):
            m_css, m_html = cutout_mounts.mount_html(mid, 'dummy.png')
            if not m_css or '<img' not in m_html:
                errs.append(f'cutout_mounts {mid} returned empty css/html')
    for e in errs: print('ERROR:', e)
    print(f'selftest: {"PASS (0 errors)" if not errs else f"FAIL ({len(errs)} errors)"}')
    if errs: raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('setup'); sp.add_parser('doctor'); sp.add_parser('_tex'); sp.add_parser('selftest')
    s = sp.add_parser('new'); s.add_argument('project'); s.add_argument('--title')
    s = sp.add_parser('grid'); s.add_argument('image'); s.add_argument('--step', type=int, default=80)
    s = sp.add_parser('cutout', help='cut a generated image into a collage piece')
    s.add_argument('project'); s.add_argument('name'); s.add_argument('image')
    s.add_argument('--kind', choices=['photo', 'engraving', 'props'], default='photo')
    s.add_argument('--height', type=int, help='cut-out height in px (photo 900, engraving 680, props 520)')
    s.add_argument('--names', help='props: comma-separated names, left to right')
    s.add_argument('--halftone', type=float, default=0.32, help='0 = no newspaper dot screen')
    s.add_argument('--tol', type=float, help='engraving: paper-key tolerance (default 22)')
    s.add_argument('--wiggle', help='photo: x0,y0,x1,y1 box (source px) cut as a separate piece that wiggles, e.g. a hand')
    s.add_argument('--pivot', help='photo: px,py (source px) the wiggle piece rotates around, e.g. the wrist')
    s.add_argument('--color', action='store_true', help='preserve real photo color instead of B&W grayscale')
    s.add_argument('--include-objects', action='store_true', help='union Apple Vision mask with row-wise LAB background subtraction to keep bowls/props/crumbs')
    s.add_argument('--min-frac', type=float, default=0.002, help='minimum component area fraction (default 0.002)')
    s.add_argument('--edge', type=int, help='sticker border width in px (default 7 photo, 6 engraving, 5 props)')
    s.add_argument('--shadow-lift', type=float, default=0.0, help='lift deep shadows 0..0.15 to preserve dark wood/metal detail')
    s.add_argument('--tone', choices=['none', 'photo-daylight', 'mono-warm', 'editorial-ink'], default='none', help='subtle paper-harmony warmth on cutout without full-frame LUT')
    s = sp.add_parser('say'); s.add_argument('project'); s.add_argument('--voice', default='Daniel'); s.add_argument('--rate', type=int, default=175); s.add_argument('--user-requested-tts', action='store_true')
    s = sp.add_parser('join'); s.add_argument('project'); s.add_argument('inputs', nargs='+')
    s.add_argument('--gaps', default='0.60', help='comma-separated gap seconds between clips, or single value (default 0.60)')
    s.add_argument('--trail', type=float, default=0.60, help='trailing silence seconds (default 0.60)')
    s.add_argument('--out', default='audio/vo.mp3', help='output path under public/ (default audio/vo.mp3)')
    for n in ('timing', 'build', 'brush'):
        s = sp.add_parser(n); s.add_argument('project')
    for n in ('render', 'make', 'qc'):
        s = sp.add_parser(n); s.add_argument('project'); s.add_argument('--draft', action='store_true')
        if n == 'make': s.add_argument('--retime', action='store_true')
        if n == 'qc': s.add_argument('--strict', action='store_true')
    s = sp.add_parser('qc-hf'); s.add_argument('dir'); s.add_argument('--mp4'); s.add_argument('--max-duration', type=float, default=30.0)
    s = sp.add_parser('gate'); s.add_argument('dir'); s.add_argument('--mp4'); s.add_argument('--max-duration', type=float, default=30.0)
    s = sp.add_parser('bgs'); s.add_argument('--json', action='store_true'); s.add_argument('--qc', action='store_true')
    s = sp.add_parser('gen-bg'); s.add_argument('dir'); s.add_argument('--preset', default='all', choices=['all', 'bengaluru-cadastre', 'drafting-halftone', 'blueprint-radial', 'torn-newsprint']); s.add_argument('--aspect', default='9:16', choices=['9:16', '4:5', '1:1', '16:9'])
    s = sp.add_parser('bakeoff'); s.add_argument('dir'); s.add_argument('--scene', required=True); s.add_argument('--title', default=''); s.add_argument('--themes', default='newsprint-editorial,acrekey-series,hybrid-3d-collage'); s.add_argument('--aspect', default='9:16'); s.add_argument('--bg', default='warm cream paper'); s.add_argument('--res', default='2K'); s.add_argument('--model', default='gemini-nano-banana-2.1'); s.add_argument('--dry-run', action='store_true')
    s = sp.add_parser('hooks'); s.add_argument('--list', action='store_true'); s.add_argument('--preview'); s.add_argument('--hero', default='hero-01-shear'); s.add_argument('--render'); s.add_argument('--out')
    s = sp.add_parser('transitions'); s.add_argument('--list', action='store_true'); s.add_argument('--qc'); s.add_argument('--cutout-a'); s.add_argument('--cutout-b')
    s = sp.add_parser('mounts'); s.add_argument('--list', action='store_true'); s.add_argument('--preview'); s.add_argument('--cutout')
    s = sp.add_parser('sheet'); s.add_argument('project'); s.add_argument('frames', nargs='+')
    a = ap.parse_args()
    {'setup': cmd_setup, 'doctor': cmd_doctor, '_tex': lambda a: make_textures(HOME / 'tex'), 'selftest': cmd_selftest, 'new': cmd_new, 'grid': cmd_grid, 'cutout': cmd_cutout, 'say': cmd_say,
     'join': cmd_join, 'timing': cmd_timing, 'build': cmd_build, 'brush': cmd_brush, 'render': cmd_render, 'make': cmd_make, 'sheet': cmd_sheet, 'qc': cmd_qc, 'qc-hf': cmd_qc_hf, 'gate': cmd_gate, 'bgs': cmd_bgs, 'gen-bg': cmd_gen_bg, 'bakeoff': cmd_bakeoff, 'hooks': cmd_hooks, 'transitions': cmd_transitions, 'mounts': cmd_mounts}[a.cmd](a)


if __name__ == '__main__':
    main()
