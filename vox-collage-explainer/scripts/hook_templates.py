#!/usr/bin/env python3
"""10 high-retention (0.00s-3.00s) HyperFrames Visual Hook generators & visual sheet renderer."""

from __future__ import annotations

import html as html_lib
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
BG_DIR = SKILL_DIR / "assets" / "bg"
CUT_DIR = SKILL_DIR / "assets" / "cutouts"

HOOK_SPECS = {
    "hook-01-redaction": {
        "num": "01",
        "name": "Live Contract Redaction Rip",
        "goal": "Mute scroll-stop by exposing hidden contract loads under official print.",
        "eyebrow": "CLAUSE 01 · READ BEFORE SIGNING",
        "headline": "ZERO EXTRA FEES?",
        "sub": "LOOK UNDER THE FINE PRINT",
        "step_badge": "[ 01 / 03 ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.25, 0.62),
            ("sfx_marker.mp3", 0.15, 0.55, 0.45),
            ("sfx_paper_tear.mp3", 0.70, 0.40, 0.55),
            ("sfx_press_thock.mp3", 1.35, 0.25, 0.58),
        ],
        "body_html": """
          <div class="doc-card">
            <div class="tape-top"></div>
            <div class="doc-tag">AGREEMENT PAGE 14</div>
            <div class="doc-line">1. BASE HOME PRICE <span class="mono-r">₹1.50 CR</span></div>
            <div class="doc-line redact-wrap">
              <span>2. CLUB + FLOOR + EXTRAS</span>
              <span class="strike-bar" id="h1-strike"></span>
              <span class="terracotta-stamp" id="h1-stamp">+₹14.0L CASH</span>
            </div>
            <div class="doc-line blurred-row">3. HIDDEN CLAUSE #02 [SCENE 3]</div>
            <div class="doc-line blurred-row">4. FINAL BANK GAP [SCENE 4]</div>
          </div>""",
        "extra_css": """
          .doc-card { position:relative; width:840px; background:#FAFAFA; border:2px solid #2B2D31; padding:38px 34px 34px; box-shadow:10px 14px 0 rgba(43,45,49,0.16); transform:rotate(-0.6deg); }
          .doc-tag { display:inline-block; background:#2B2D31; color:#FAFAFA; font-size:18px; letter-spacing:2.4px; padding:7px 14px 5px; margin-bottom:22px; }
          .doc-line { font-family:'Cormorant Garamond', Georgia, serif; font-weight:700; font-size:34px; color:#2B2D31; padding:20px 18px; border-bottom:1.5px solid rgba(43,45,49,0.16); display:flex; justify-content:space-between; align-items:center; gap:12px; position:relative; }
          .mono-r { font-family:'Josefin Sans', sans-serif; font-size:26px; font-weight:600; }
          .redact-wrap { background:#E4DAC6; border:2px solid #AE5032; margin:12px 0; }
          .strike-bar { position:absolute; left:14px; right:260px; height:8px; background:#2B2D31; top:50%; transform:translateY(-50%) scaleX(1); transform-origin:left; }
          .terracotta-stamp { background:#AE5032; color:#FFFFFF; font-family:'Josefin Sans', sans-serif; font-size:21px; font-weight:700; letter-spacing:1.6px; padding:8px 14px 6px; border:2px solid #2B2D31; }
          .blurred-row { color:#2B2D31; opacity:0.42; font-size:26px; letter-spacing:1px; background:#FAF6EE; margin-top:8px; border:1.5px dashed rgba(43,45,49,0.28); }""",
        "gsap": """
          gsap.fromTo("#h1-strike", { scaleX: 0 }, { scaleX: 1, duration: 0.45 }, 0.15);
          gsap.fromTo("#h1-stamp", { scale: 1.24, y: -10 }, { scale: 1, y: 0, duration: 0.25 }, 0.70);""",
    },
    "hook-02-counter": {
        "num": "02",
        "name": "Kinetic ₹ Drain Counter",
        "goal": "Freeze scroll with fast live-ticking money math + shrinking scale bar.",
        "eyebrow": "IF YOUR BUDGET IS ₹1.50 CR",
        "headline": "WHAT YOU ACTUALLY GET",
        "sub": "WHERE ₹56 LAKH DISAPPEARS ↓",
        "step_badge": "[ 01 / 04 ]",
        "sfx": [
            ("sfx_sub_drop_soft.mp3", 0.00, 0.45, 0.65),
            ("sfx_counter_tick_fast.mp3", 0.15, 1.00, 0.48),
            ("sfx_stamp_high.mp3", 1.35, 0.30, 0.62),
        ],
        "body_html": """
          <div class="counter-panel">
            <div class="counter-lbl">ACTUAL HOME VALUE LEFT</div>
            <div class="counter-num" id="h2-val">₹94.0L</div>
            <div class="meter-track"><div class="meter-fill" id="h2-bar"></div></div>
            <div class="delta-badge">-₹56,00,000 LOST TO EXTRAS</div>
          </div>""",
        "extra_css": """
          .counter-panel { width:840px; background:#FAFAFA; border:2.5px solid #2B2D31; padding:44px 40px; box-shadow:10px 14px 0 rgba(43,45,49,0.18); text-align:center; }
          .counter-lbl { font-size:21px; letter-spacing:3px; color:#2B2D31; font-weight:600; margin-bottom:14px; }
          .counter-num { font-family:'Cormorant Garamond', Georgia, serif; font-size:126px; font-weight:700; line-height:0.95; color:#AE5032; font-variant-numeric:tabular-nums; margin-bottom:28px; }
          .meter-track { width:100%; height:34px; background:#E4DAC6; border:2px solid #2B2D31; padding:4px; margin-bottom:26px; }
          .meter-fill { width:63%; height:100%; background:#AE5032; transform-origin:left; }
          .delta-badge { display:inline-block; background:#2B2D31; color:#FAFAFA; font-size:22px; letter-spacing:2.2px; padding:12px 24px 10px; }""",
        "gsap": """
          gsap.fromTo("#h2-bar", { scaleX: 1.55 }, { scaleX: 1.0, duration: 1.15 }, 0.15);
          gsap.fromTo("#h2-val", { scale: 1.08 }, { scale: 1.0, duration: 0.25 }, 1.35);""",
    },
    "hook-03-split": {
        "num": "03",
        "name": "Forensic Tear-Apart Split",
        "goal": "Physical paper split separates two identical-looking ₹2 Cr buys.",
        "eyebrow": "SAME ₹2.00 CR PRICE TAG",
        "headline": "TWO COMPLETELY DIFFERENT FUTURES",
        "sub": "YEAR 7 VALUE LOCKED UNTIL FINALE",
        "step_badge": "[ SPLIT A / B ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.25, 0.62),
            ("sfx_paper_tear.mp3", 0.25, 0.40, 0.58),
            ("sfx_stamp_low.mp3", 0.95, 0.30, 0.56),
            ("sfx_stamp_mid.mp3", 1.35, 0.30, 0.56),
        ],
        "body_html": """
          <div class="split-stage">
            <div class="split-half left" id="h3-left">
              <div class="split-tag dark">OPTION A</div>
              <div class="split-big">NEW LAUNCH</div>
              <div class="split-year">YR 1: SAME EMI</div>
            </div>
            <div class="kraft-seam"></div>
            <div class="split-half right" id="h3-right">
              <div class="split-tag copper">OPTION B</div>
              <div class="split-big">READY HOME</div>
              <div class="split-year masked">YR 7: [AT 0:24]</div>
            </div>
          </div>""",
        "extra_css": """
          .split-stage { width:840px; display:flex; align-items:stretch; justify-content:space-between; gap:18px; position:relative; }
          .split-half { flex:1; background:#FAFAFA; border:2.5px solid #2B2D31; padding:34px 24px; text-align:center; box-shadow:8px 10px 0 rgba(43,45,49,0.16); }
          .split-half.left { transform:rotate(-1.2deg); }
          .split-half.right { transform:rotate(1.2deg); background:#FAF6EE; border-color:#AE5032; }
          .kraft-seam { width:18px; background:#E4DAC6; border-left:2px dashed #2B2D31; border-right:2px dashed #2B2D31; }
          .split-tag { display:inline-block; font-size:19px; letter-spacing:2px; padding:7px 14px 5px; margin-bottom:20px; color:#FAFAFA; }
          .split-tag.dark { background:#2B2D31; }
          .split-tag.copper { background:#AE5032; color:#FFFFFF; }
          .split-big { font-family:'Cormorant Garamond', Georgia, serif; font-weight:700; font-size:44px; color:#2B2D31; line-height:1.05; margin-bottom:22px; }
          .split-year { font-size:20px; font-weight:600; letter-spacing:1.8px; padding:10px 12px; background:#E9D9C5; color:#2B2D31; }
          .split-year.masked { background:#2B2D31; color:#FAFAFA; }""",
        "gsap": """
          gsap.fromTo("#h3-left", { x: 14 }, { x: 0, duration: 0.35 }, 0.25);
          gsap.fromTo("#h3-right", { x: -14 }, { x: 0, duration: 0.35 }, 0.25);""",
    },
    "hook-04-strikeout": {
        "num": "04",
        "name": "Brutal Ink X-Strikeout",
        "goal": "Destroy conventional buyer wisdom inside 0.3s with heavy terracotta X.",
        "eyebrow": "THE #1 BUYER MISTAKE",
        "headline": "STOP PICKING CHEAPEST SQ.FT",
        "sub": "3 HIDDEN TRAPS WAIT BELOW",
        "step_badge": "[ TRAP 01 / 03 ]",
        "sfx": [
            ("sfx_press_thock.mp3", 0.00, 0.25, 0.62),
            ("sfx_red_cross.mp3", 0.25, 0.35, 0.64),
            ("sfx_paper_tear.mp3", 0.85, 0.40, 0.54),
        ],
        "body_html": """
          <div class="myth-box">
            <div class="myth-kicker">WHAT BROCHURES SAY:</div>
            <div class="myth-copy">“LOWEST PRICE PER SQ.FT WINS”</div>
            <svg class="x-overlay" viewBox="0 0 600 220">
              <line x1="60" y1="26" x2="540" y2="194" stroke="#AE5032" stroke-width="18" stroke-linecap="round"/>
              <line x1="540" y1="26" x2="60" y2="194" stroke="#AE5032" stroke-width="18" stroke-linecap="round"/>
            </svg>
            <div class="truth-pill">FIX: CHECK CARPET BILL INSTEAD</div>
          </div>""",
        "extra_css": """
          .myth-box { width:840px; position:relative; background:#FAFAFA; border:2.5px solid #2B2D31; padding:44px 36px; text-align:center; box-shadow:10px 14px 0 rgba(43,45,49,0.18); }
          .myth-kicker { font-size:20px; letter-spacing:2.5px; color:#2B2D31; margin-bottom:14px; }
          .myth-copy { font-family:'Cormorant Garamond', Georgia, serif; font-weight:700; font-size:52px; color:#2B2D31; opacity:0.55; margin-bottom:26px; }
          .x-overlay { position:absolute; inset:18px 80px; width:calc(100% - 160px); height:200px; pointer-events:none; }
          .truth-pill { display:inline-block; background:#AE5032; color:#FFFFFF; font-size:22px; font-weight:700; letter-spacing:2px; padding:12px 24px 10px; border:2px solid #2B2D31; position:relative; z-index:2; }""",
        "gsap": """
          gsap.fromTo(".x-overlay", { scale: 1.18, opacity: 0.2 }, { scale: 1, opacity: 1, duration: 0.25 }, 0.25);""",
    },
    "hook-05-dossier": {
        "num": "05",
        "name": "3-Card Dossier Rapid Slam",
        "goal": "Optical momentum via 3 tilted proof cards slamming in 0.35s beats.",
        "eyebrow": "REAL BUYER BILL BREAKDOWN",
        "headline": "3 CHECKS THAT KILL BUDGETS",
        "sub": "CARD #4 REVEALED AT 0:22",
        "step_badge": "[ DOSSIER 1-3 ]",
        "sfx": [
            ("sfx_stamp_low.mp3", 0.00, 0.28, 0.56),
            ("sfx_stamp_mid.mp3", 0.35, 0.28, 0.58),
            ("sfx_stamp_high.mp3", 0.70, 0.28, 0.62),
            ("sfx_ruler_tick.mp3", 1.35, 0.40, 0.45),
        ],
        "body_html": """
          <div class="stack-cards">
            <div class="d-card c1"><span>01 · TAG PRICE</span><b>₹1.20 CR</b></div>
            <div class="d-card c2"><span>02 · TAX + PAPERS</span><b>+₹18.0 L</b></div>
            <div class="d-card c3"><span>03 · INTERIORS + CAR</span><b>+₹16.5 L</b></div>
            <div class="d-card c4"><span>04 · ? BANK REFUSES</span><b>LOCKED</b></div>
          </div>""",
        "extra_css": """
          .stack-cards { width:820px; display:flex; flex-direction:column; gap:14px; }
          .d-card { display:flex; justify-content:space-between; align-items:center; padding:20px 28px; border:2.5px solid #2B2D31; font-size:24px; letter-spacing:1.8px; font-weight:600; box-shadow:6px 8px 0 rgba(43,45,49,0.16); }
          .d-card b { font-family:'Cormorant Garamond', Georgia, serif; font-size:38px; }
          .c1 { background:#FAFAFA; color:#2B2D31; transform:rotate(-0.8deg); }
          .c2 { background:#FAF6EE; color:#2B2D31; transform:rotate(0.7deg); }
          .c3 { background:#AE5032; color:#FFFFFF; transform:rotate(-0.5deg); }
          .c4 { background:#2B2D31; color:#FAFAFA; border-style:dashed; }""",
        "gsap": """
          gsap.fromTo(".c2", { y: -14, scale: 1.04 }, { y: 0, scale: 1, duration: 0.22 }, 0.35);
          gsap.fromTo(".c3", { y: -14, scale: 1.04 }, { y: 0, scale: 1, duration: 0.22 }, 0.70);""",
    },
    "hook-06-blueprint": {
        "num": "06",
        "name": "Blueprint Square Pull-Back",
        "goal": "Architectural square shrinks inside wasted grid to visualize 38% loss.",
        "eyebrow": "BROCHURE VS FLOORPLAN",
        "headline": "WHERE DID 38% GO?",
        "sub": "PAID SPACE VS USABLE SPACE",
        "step_badge": "[ PLAN AUDIT ]",
        "sfx": [
            ("sfx_sub_drop_soft.mp3", 0.00, 0.40, 0.62),
            ("sfx_slide.mp3", 0.20, 0.45, 0.50),
            ("sfx_marker.mp3", 0.90, 0.45, 0.46),
            ("sfx_red_cross.mp3", 1.55, 0.30, 0.54),
        ],
        "body_html": """
          <div class="bp-outer">
            <div class="bp-label-out">YOU PAY FOR: 2,000 SQ.FT</div>
            <div class="bp-inner" id="h6-inner">
              <div class="bp-in-big">1,240</div>
              <div class="bp-in-sub">USABLE SQ.FT ONLY</div>
            </div>
          </div>""",
        "extra_css": """
          .bp-outer { width:560px; height:520px; margin:0 auto; background-color:#FAF6EE; background-image:linear-gradient(to right, rgba(43,45,49,0.09) 1px, transparent 1px), linear-gradient(to bottom, rgba(43,45,49,0.09) 1px, transparent 1px); background-size:28px 28px; border:3px dashed #2B2D31; padding:24px; display:flex; flex-direction:column; justify-content:space-between; align-items:center; }
          .bp-label-out { background:#2B2D31; color:#FAFAFA; font-size:20px; letter-spacing:2px; padding:8px 18px 6px; }
          .bp-inner { width:340px; height:320px; background:#AE5032; color:#FFFFFF; border:2.5px solid #2B2D31; display:flex; flex-direction:column; justify-content:center; align-items:center; box-shadow:8px 10px 0 rgba(43,45,49,0.22); }
          .bp-in-big { font-family:'Cormorant Garamond', Georgia, serif; font-size:92px; font-weight:700; line-height:0.95; }
          .bp-in-sub { font-size:19px; letter-spacing:2px; margin-top:8px; }""",
        "gsap": """
          gsap.fromTo(".bp-outer", { scale: 1.24 }, { scale: 1.0, duration: 0.55 }, 0.20);""",
    },
    "hook-07-loupe": {
        "num": "07",
        "name": "Forensics Loupe Spotlight",
        "goal": "Tactile inspection square isolates Point A flaw on a calm architectural plate.",
        "eyebrow": "69-POINT SITE CHECK",
        "headline": "SPOT THIS BEFORE PAYING",
        "sub": "MARKS A · B · C SAVED FOR SITE VISIT",
        "step_badge": "[ CHECK A / C ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.25, 0.62),
            ("sfx_tension_pulse.mp3", 0.25, 0.80, 0.50),
            ("sfx_ink_plip.mp3", 1.40, 0.25, 0.62),
        ],
        "body_html": """
          <div class="loupe-canvas">
            <div class="loupe-muted">QUIET TOWER FACADE SHEET</div>
            <div class="loupe-frame" id="h7-lens">
              <div class="loupe-hit">WATER SEAL FAIL · CHECK A</div>
            </div>
            <div class="pin-dot p-b">B</div>
            <div class="pin-dot p-c">C</div>
          </div>""",
        "extra_css": """
          .loupe-canvas { width:820px; height:420px; background:#E9D9C5; border:2px solid #2B2D31; position:relative; padding:26px; display:flex; align-items:center; justify-content:center; }
          .loupe-muted { font-family:'Cormorant Garamond', Georgia, serif; font-size:38px; color:rgba(43,45,49,0.28); font-weight:700; }
          .loupe-frame { position:absolute; left:70px; top:110px; width:430px; height:190px; background:#FAFAFA; border:4px solid #AE5032; box-shadow:10px 14px 0 rgba(43,45,49,0.22); display:flex; align-items:center; justify-content:center; }
          .loupe-hit { background:#AE5032; color:#FFFFFF; font-size:21px; font-weight:700; letter-spacing:2px; padding:10px 18px 8px; border:2px solid #2B2D31; }
          .pin-dot { position:absolute; width:48px; height:48px; border-radius:50%; background:#2B2D31; color:#FAFAFA; font-size:22px; font-weight:700; display:flex; align-items:center; justify-content:center; border:2px solid #FAFAFA; }
          .p-b { right:140px; top:90px; }
          .p-c { right:80px; bottom:70px; }""",
        "gsap": """
          gsap.fromTo("#h7-lens", { x: -24, scale: 1.06 }, { x: 0, scale: 1.0, duration: 0.70 }, 0.25);""",
    },
    "hook-08-domino": {
        "num": "08",
        "name": "Timeline Domino Crash",
        "goal": "Stepped year progression builds curiosity cleanly toward the taped future year.",
        "eyebrow": "BENGALURU METRO EFFECT",
        "headline": "PRICES JUMPED +64% HERE",
        "sub": "2027 PICK REVEALED AT 0:22",
        "step_badge": "[ 2019 → 2027 ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.25, 0.62),
            ("sfx_ruler_tick.mp3", 0.22, 0.85, 0.50),
            ("sfx_press_thock.mp3", 1.25, 0.25, 0.58),
            ("sfx_glint_bell.mp3", 1.75, 0.40, 0.60),
        ],
        "body_html": """
          <div class="tl-box">
            <div class="tl-row">
              <div class="tl-node"><span>2019</span><b>₹5,800</b></div>
              <div class="tl-node active"><span>2024</span><b>₹9,500</b></div>
              <div class="tl-node locked"><span>2027?</span><b>SCENE 4</b></div>
            </div>
            <div class="tl-bar" id="h8-bar"></div>
          </div>""",
        "extra_css": """
          .tl-box { width:840px; background:#FAFAFA; border:2.5px solid #2B2D31; padding:34px 30px; box-shadow:10px 14px 0 rgba(43,45,49,0.16); }
          .tl-row { display:flex; justify-content:space-between; gap:16px; margin-bottom:20px; }
          .tl-node { flex:1; border:2px solid #2B2D31; padding:20px 12px; text-align:center; background:#FAF6EE; }
          .tl-node span { display:block; font-size:20px; letter-spacing:2px; margin-bottom:8px; color:#2B2D31; }
          .tl-node b { font-family:'Cormorant Garamond', Georgia, serif; font-size:40px; color:#2B2D31; }
          .tl-node.active { background:#AE5032; }
          .tl-node.active span, .tl-node.active b { color:#FFFFFF; }
          .tl-node.locked { background:#2B2D31; }
          .tl-node.locked span, .tl-node.locked b { color:#FAFAFA; }
          .tl-bar { height:12px; width:68%; background:#AE5032; transform-origin:left; }""",
        "gsap": """
          gsap.fromTo("#h8-bar", { scaleX: 0.2 }, { scaleX: 1, duration: 0.90 }, 0.22);""",
    },
    "hook-09-receipt": {
        "num": "09",
        "name": "Live Ledger Receipt Unfurl",
        "goal": "Serrated paper receipt triggers instant bill-shock attention on mute.",
        "eyebrow": "FINAL PAPERWORK BILL",
        "headline": "LOOK AT LINE ITEM #4",
        "sub": "LINE #5 SHOWS HOW TO SAVE ₹9L",
        "step_badge": "[ RECEIPT 1-5 ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.25, 0.62),
            ("sfx_type.mp3", 0.15, 1.00, 0.45),
            ("sfx_press_thock.mp3", 1.65, 0.25, 0.60),
            ("sfx_confirm_pop.mp3", 2.10, 0.30, 0.56),
        ],
        "body_html": """
          <div class="rcpt-card">
            <div class="rcpt-head">FLAT COST LEDGER · BLR</div>
            <div class="rcpt-line"><span>01 · STAMP PAPER</span><b>₹7.50 L</b></div>
            <div class="rcpt-line"><span>02 · GST TAX</span><b>₹7.50 L</b></div>
            <div class="rcpt-line hi" id="h9-hi"><span>04 · CASH ONLY GAP</span><b>₹9.00 L</b></div>
            <div class="rcpt-line cut"><span>05 · HOW TO CUT THIS</span><b>WAIT ↓</b></div>
          </div>""",
        "extra_css": """
          .rcpt-card { width:780px; margin:0 auto; background:#FAFAFA; border:2.5px solid #2B2D31; padding:28px 34px; box-shadow:10px 14px 0 rgba(43,45,49,0.18); clip-path:polygon(0 0, 100% 0, 100% 97%, 95% 100%, 90% 97%, 85% 100%, 80% 97%, 75% 100%, 70% 97%, 65% 100%, 60% 97%, 55% 100%, 50% 97%, 45% 100%, 40% 97%, 35% 100%, 30% 97%, 25% 100%, 20% 97%, 15% 100%, 10% 97%, 5% 100%, 0 97%); }
          .rcpt-head { font-size:20px; letter-spacing:3px; border-bottom:2px dashed #2B2D31; padding-bottom:12px; margin-bottom:16px; color:#2B2D31; }
          .rcpt-line { display:flex; justify-content:space-between; align-items:center; padding:14px 12px; border-bottom:1px solid rgba(43,45,49,0.14); font-size:21px; color:#2B2D31; }
          .rcpt-line b { font-family:'Cormorant Garamond', Georgia, serif; font-size:34px; }
          .rcpt-line.hi { background:#AE5032; color:#FFFFFF; margin:8px -12px; padding:16px 24px; }
          .rcpt-line.cut { background:#E9D9C5; border-bottom:none; margin-top:8px; font-weight:700; }""",
        "gsap": """
          gsap.fromTo("#h9-hi", { scale: 1.05 }, { scale: 1.0, duration: 0.28 }, 1.65);""",
    },
    "hook-10-loop": {
        "num": "10",
        "name": "Seamless Loop Trap",
        "goal": "Mid-sentence arrival ties straight back to Finale 29.60s exit for replay loops.",
        "eyebrow": "BENGALURU HOME BUYER TRUTH",
        "headline": "…WHICH COSTS BUYERS ₹42 LAKHS.",
        "sub": "LOOPS BACK TO SECOND 29",
        "step_badge": "[ LOOP HOOK ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.25, 0.62),
            ("sfx_sub_drop_soft.mp3", 0.35, 0.40, 0.60),
            ("sfx_ink_plip.mp3", 1.30, 0.25, 0.58),
        ],
        "body_html": """
          <div class="loop-slab">
            <div class="loop-arrow">→ SENTENCE CONTINUED FROM END OF VIDEO</div>
            <div class="loop-stat" id="h10-num">-₹42,00,000</div>
            <div class="loop-rule" id="h10-rule"></div>
            <div class="loop-note">STAY TO SECOND 28 TO SEE THE START</div>
          </div>""",
        "extra_css": """
          .loop-slab { width:840px; background:#FAFAFA; border:2.5px solid #2B2D31; padding:38px 36px; box-shadow:10px 14px 0 rgba(43,45,49,0.18); text-align:left; }
          .loop-arrow { font-size:19px; letter-spacing:2.2px; color:#AE5032; font-weight:700; margin-bottom:14px; }
          .loop-stat { font-family:'Cormorant Garamond', Georgia, serif; font-size:108px; font-weight:700; color:#2B2D31; line-height:0.95; margin-bottom:18px; }
          .loop-rule { height:10px; width:100%; background:#AE5032; margin-bottom:18px; transform-origin:left; }
          .loop-note { display:inline-block; background:#2B2D31; color:#FAFAFA; font-size:20px; letter-spacing:2px; padding:10px 18px 8px; }""",
        "gsap": """
          gsap.fromTo("#h10-rule", { scaleX: 0.15 }, { scaleX: 1, duration: 0.45 }, 0.35);""",
    },
    "hero-01-shear": {
        "num": "H1",
        "name": "Hero: Architectural Shear",
        "goal": "Slice photorealistic apartment 38% open on 0.25s exposing usable sq.ft reality.",
        "eyebrow": "PAID 2,000 SQ.FT",
        "headline": "GOT 1,240.",
        "sub": "WHERE DID 760 SQ.FT GO? -> 0:08",
        "step_badge": "[ 01 / 03 ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.22, 0.68),
            ("sfx_sub_drop_soft.mp3", 0.00, 0.35, 0.54),
            ("sfx_paper_tear.mp3", 0.25, 0.42, 0.65),
            ("sfx_red_cross.mp3", 1.10, 0.35, 0.58),
            ("sfx_confirm_pop.mp3", 2.20, 0.24, 0.54),
        ],
        "custom_html": True,
        "body_html": f"""
          <img class="bg-img bg-layer" src="{(BG_DIR / 'bg-01_bg_05_skyline.jpg').as_posix()}" />
          <div id="ak-logo">acre&amp;key</div>
          <div class="crumb">[ 01 / 03 ]</div>
          <div id="s1-hdr" class="clip hero-hdr" data-start="0" data-duration="{{dur}}" data-track-index="1">PAID 2,000 SQ.FT.<br/><em>GOT 1,240.</em></div>
          <div class="clip geo-back" data-start="0" data-duration="{{dur}}" data-track-index="2"></div>
          <div class="clip gap-reveal" id="h1s-gap" data-start="0.25" data-duration="{{dur}}" data-track-index="3">
            <span>-38% MISSING AREA</span><span class="pill-r">1,240 REAL</span>
          </div>
          <div id="s1-stage" class="clip top-slice" data-start="0" data-duration="{{dur}}" data-track-index="4">
            <img src="{(CUT_DIR / 'apartment_editorial.png').as_posix()}" class="apt-top" />
          </div>
          <div class="clip bot-slice" id="h1s-bot" data-start="0" data-duration="{{dur}}" data-track-index="5">
            <img src="{(CUT_DIR / 'apartment_editorial.png').as_posix()}" class="apt-bot" />
          </div>
          <div class="clip br-tag" data-start="0" data-duration="{{dur}}" data-track-index="6">BROCHURE: 2,000 SQ.FT</div>
          <div class="clip tease-box" id="h1s-tease" data-start="2.0" data-duration="{{dur}}" data-track-index="7">WHERE DID 760 SQ.FT GO? &rarr; 0:08</div>""",
        "extra_css": """
          .bg-img { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
          .hero-hdr { position:absolute; top:342px; left:72px; right:128px; font-family:'Cormorant Garamond', Georgia, serif; font-weight:900; font-size:78px; line-height:0.96; color:#2B2D31; z-index:40; }
          .hero-hdr em { font-style:normal; color:#AE5032; }
          .geo-back { position:absolute; left:130px; top:605px; width:800px; height:760px; background:#AE5032; border-radius:12px; z-index:10; }
          .gap-reveal { position:absolute; left:96px; top:882px; width:800px; height:190px; background:#2B2D31; border:4px solid #FAF6EE; display:flex; align-items:center; justify-content:space-between; padding:0 34px; color:#FAF6EE; font-family:'Cormorant Garamond', Georgia, serif; font-size:40px; font-weight:900; z-index:18; }
          .pill-r { background:#AE5032; color:#FAF6EE; padding:10px 18px; font-family:'Josefin Sans', sans-serif; font-size:26px; font-weight:700; }
          .top-slice { position:absolute; left:96px; top:578px; width:800px; height:296px; background:#FAF6EE; border:3px solid #2B2D31; overflow:hidden; z-index:20; }
          .bot-slice { position:absolute; left:96px; top:874px; width:800px; height:310px; background:#FAF6EE; border:3px solid #2B2D31; border-top:8px dashed #AE5032; overflow:hidden; z-index:22; }
          .apt-top { width:760px; height:610px; object-fit:contain; margin:8px 0 0 20px; }
          .apt-bot { width:760px; height:610px; object-fit:contain; margin:-294px 0 0 20px; }
          .br-tag { position:absolute; left:92px; top:518px; background:#FAF6EE; border:3px solid #2B2D31; padding:8px 22px; font-size:28px; font-weight:700; color:#2B2D31; z-index:30; }
          .tease-box { position:absolute; left:72px; top:1400px; background:#2B2D31; color:#FAF6EE; padding:16px 26px; border:3px solid #FAF6EE; border-left:10px solid #AE5032; font-size:28px; font-weight:700; z-index:45; }""",
        "gsap": """
          gsap.to("#h1s-bot", { y: 220, rotation: -1.6, duration: 0.36, ease: "steps(4)" }, 0.25);""",
    },
    "hero-02-iceberg": {
        "num": "H2",
        "name": "Hero: Obsidian Cost Iceberg",
        "goal": "High-contrast cream tip vs deep obsidian dossier vault capped safely above IG UI.",
        "eyebrow": "PRICE TAG: ₹1.50 CR",
        "headline": "WHAT IS BELOW?",
        "sub": "REAL TOTAL: ₹1.89 CR",
        "step_badge": "[ ICEBERG CHECK ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.22, 0.64),
            ("sfx_press_thock.mp3", 0.08, 0.22, 0.56),
            ("sfx_sub_drop_soft.mp3", 0.45, 0.42, 0.62),
            ("sfx_stamp_low.mp3", 1.15, 0.28, 0.56),
            ("sfx_stamp_high.mp3", 2.20, 0.30, 0.62),
        ],
        "custom_html": True,
        "body_html": f"""
          <img class="bg-img bg-layer" src="{(BG_DIR / 'bg-01_bg_05_skyline.jpg').as_posix()}" />
          <div id="ak-logo">acre&amp;key</div>
          <div class="crumb">[ ICEBERG CHECK ]</div>
          <div id="s1-hdr" class="clip ice-hdr" data-start="0" data-duration="{{dur}}" data-track-index="1">TAG SAYS <em>₹1.50 CR.</em><br/>WHAT IS BELOW?</div>
          <div id="s1-stage" class="clip tip-wrap" data-start="0" data-duration="{{dur}}" data-track-index="2">
            <img src="{(CUT_DIR / 'apartment_editorial.png').as_posix()}" class="tip-img" />
          </div>
          <div class="bg-layer t-mask ice-vault">
            <div class="ice-sub">UNDER THE PRICE TAG — REAL CASH NEEDED</div>
            <div class="clip ice-row hi" data-start="0" data-duration="{{dur}}" data-track-index="3"><span>01. STAMP + TAX PAPERS</span><b>+₹11.2L</b></div>
            <div class="clip ice-row" data-start="0.45" data-duration="{{dur}}" data-track-index="4"><span>02. WOODWORK + APPLIANCES</span><b>+₹15.0L</b></div>
            <div class="clip ice-row" data-start="1.15" data-duration="{{dur}}" data-track-index="5"><span>03. FLOOR + CLUB EXTRAS</span><b>+₹12.8L</b></div>
            <div class="clip ice-row fin" id="h2-fin" data-start="1.85" data-duration="{{dur}}" data-track-index="6"><span>REAL TOTAL YOU PAY</span><b>₹1.89 CR</b></div>
          </div>""",
        "extra_css": """
          .bg-img { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
          .ice-hdr { position:absolute; top:342px; left:72px; width:540px; font-family:'Cormorant Garamond', Georgia, serif; font-weight:900; font-size:74px; line-height:0.96; color:#2B2D31; z-index:40; }
          .ice-hdr em { font-style:normal; color:#AE5032; }
          .tip-wrap { position:absolute; right:124px; top:375px; width:340px; height:340px; z-index:20; }
          .tip-img { width:100%; height:100%; object-fit:contain; }
          .ice-vault { position:absolute; left:0; right:0; top:735px; height:735px; background:#2B2D31; border-top:10px solid #AE5032; border-bottom:10px solid #AE5032; padding:34px 86px; display:flex; flex-direction:column; gap:18px; z-index:25; }
          .ice-sub { color:#E88D67; font-size:22px; font-weight:700; letter-spacing:2px; }
          .ice-row { width:860px; background:rgba(250,246,238,0.14); color:#FAF6EE; border:2px dashed rgba(232,141,103,0.45); padding:20px 28px; border-radius:8px; display:flex; justify-content:space-between; align-items:center; font-size:26px; font-weight:700; }
          .ice-row.hi { background:#FAF6EE; color:#2B2D31; border:2px solid #FAF6EE; }
          .ice-row.fin { background:#AE5032; color:#FFFFFF; border:2px solid #FAF6EE; }
          .ice-row b { font-family:'Cormorant Garamond', Georgia, serif; font-size:36px; }""",
        "gsap": """
          gsap.fromTo("#h2-fin", { scale: 0.94 }, { scale: 1.0, duration: 0.25 }, 1.85);""",
    },
    "hero-03-asymmetric": {
        "num": "H3",
        "name": "Hero: Asymmetric 30/70 Fight",
        "goal": "Unequal column contrast + vertical ₹56L caliper stops thumbs at 0.00s.",
        "eyebrow": "SAME ₹1.50 CR",
        "headline": "ONE WINNER.",
        "sub": "NO 5-YEAR RENT BURN",
        "step_badge": "[ A vs B ]",
        "sfx": [
            ("sfx_shutter_snap.mp3", 0.00, 0.22, 0.64),
            ("sfx_ruler_tick.mp3", 0.30, 0.30, 0.58),
            ("sfx_slap.mp3", 0.45, 0.22, 0.64),
            ("sfx_cash_ding.mp3", 1.35, 0.32, 0.58),
            ("sfx_tension_pulse.mp3", 2.00, 0.50, 0.48),
        ],
        "custom_html": True,
        "body_html": f"""
          <img class="bg-img bg-layer" src="{(BG_DIR / 'bg-21_bg_05_luxury_split.jpg').as_posix()}" />
          <div id="ak-logo">acre&amp;key</div>
          <div class="crumb">[ A vs B ]</div>
          <div id="s1-hdr" class="clip asym-hdr" data-start="0" data-duration="{{dur}}" data-track-index="1">SAME ₹1.50 CR.<br/><em>ONE WINNER.</em></div>
          <div class="clip ghost-drop" data-start="0" data-duration="{{dur}}" data-track-index="2">
            <span>LOST VALUE</span><b>-₹56L</b><small>STUCK IN WAIT</small>
          </div>
          <div id="s1-stage" class="clip col-a" data-start="0" data-duration="{{dur}}" data-track-index="3">
            <div><small>WAIT 5 YEARS</small><b>₹94L</b><p>REAL VALUE LEFT</p></div>
            <div class="tag-a">RENT + DELAY HIT</div>
          </div>
          <div class="clip col-b" data-start="0" data-duration="{{dur}}" data-track-index="4">
            <div class="badge-b">READY HOME OPTION</div>
            <div class="img-box"><img src="{(CUT_DIR / 'apartment_editorial.png').as_posix()}" /></div>
            <div class="win-b" id="h3s-win">+₹56L AHEAD</div>
          </div>
          <div class="clip caliper" id="h3s-cal" data-start="0.30" data-duration="{{dur}}" data-track-index="5">₹56 LAKH GAP</div>""",
        "extra_css": """
          .bg-img { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
          .asym-hdr { position:absolute; top:342px; left:72px; right:128px; font-family:'Cormorant Garamond', Georgia, serif; font-weight:900; font-size:74px; line-height:0.96; color:#2B2D31; z-index:40; }
          .asym-hdr em { font-style:normal; color:#AE5032; }
          .ghost-drop { position:absolute; left:72px; top:565px; width:270px; height:355px; border:4px dashed #AE5032; background:rgba(174,80,50,0.08); border-radius:12px 12px 0 0; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; z-index:18; }
          .ghost-drop span { font-size:21px; font-weight:700; color:#AE5032; }
          .ghost-drop b { font-size:44px; color:#AE5032; font-family:'Cormorant Garamond', Georgia, serif; margin:6px 0; }
          .ghost-drop small { font-size:19px; color:#2B2D31; font-weight:700; }
          .col-a { position:absolute; left:72px; top:920px; width:270px; height:500px; background:#E4DAC6; border:3px solid #2B2D31; border-radius:0 0 12px 12px; padding:24px; display:flex; flex-direction:column; justify-content:space-between; z-index:20; }
          .col-a b { display:block; font-size:52px; color:#2B2D31; font-family:'Cormorant Garamond', Georgia, serif; margin-top:8px; }
          .col-a small, .col-a p { font-size:20px; font-weight:700; color:#2B2D31; }
          .tag-a { background:#2B2D31; color:#FAF6EE; padding:10px 12px; font-size:19px; font-weight:700; }
          .col-b { position:absolute; left:436px; top:565px; width:516px; height:855px; background:#AE5032; border:4px solid #2B2D31; border-radius:14px; padding:28px; display:flex; flex-direction:column; justify-content:space-between; box-shadow:12px 14px 0 #2B2D31; z-index:25; }
          .badge-b { display:inline-block; align-self:flex-start; background:#2B2D31; color:#FAF6EE; padding:8px 16px; font-size:21px; font-weight:700; }
          .img-box { height:410px; background:#FAF6EE; border-radius:10px; display:flex; align-items:center; justify-content:center; border:3px solid #2B2D31; }
          .img-box img { width:88%; height:88%; object-fit:contain; }
          .win-b { background:#FAF6EE; color:#AE5032; padding:12px 22px; font-size:36px; font-weight:700; border-radius:8px; box-shadow:4px 6px 0 #2B2D31; }
          .caliper { position:absolute; left:368px; top:562px; width:44px; height:860px; background:#2B2D31; border-right:10px solid #AE5032; writing-mode:vertical-rl; color:#FAF6EE; font-size:22px; font-weight:700; letter-spacing:2px; display:flex; align-items:center; justify-content:center; z-index:35; }""",
        "gsap": """
          gsap.fromTo("#h3s-cal", { scaleY: 0.15, transformOrigin: "top" }, { scaleY: 1.0, duration: 0.30 }, 0.30);
          gsap.fromTo("#h3s-win", { scale: 1.12 }, { scale: 1.0, duration: 0.25 }, 1.35);""",
    },
    "hero-04-human-slash": {
        "num": "H4",
        "name": "Hero: Human Eye-Contact Slash",
        "goal": "Warm sepia portrait cutout pointing straight between slashed claim & cash stamp.",
        "eyebrow": "CLAUSE CHECK",
        "headline": "STOP BEFORE YOU SIGN",
        "sub": "3 LINES BUYERS MISS",
        "step_badge": "[ CLAUSE CHECK ]",
        "sfx": [
            ("sfx_tape.mp3", 0.00, 0.22, 0.55),
            ("sfx_shutter_snap.mp3", 0.02, 0.22, 0.64),
            ("sfx_red_cross.mp3", 0.45, 0.35, 0.66),
            ("sfx_stamp_high.mp3", 1.35, 0.30, 0.64),
            ("sfx_confirm_pop.mp3", 2.20, 0.22, 0.54),
        ],
        "custom_html": True,
        "body_html": f"""
          <img class="bg-img bg-layer" src="{(BG_DIR / 'bg_bengaluru-cadastre_9x16.jpg').as_posix()}" />
          <div id="ak-logo">acre&amp;key</div>
          <div class="crumb">[ CLAUSE CHECK ]</div>
          <div id="s1-hdr" class="clip hum-hdr" data-start="0" data-duration="{{dur}}" data-track-index="1">STOP BEFORE YOU<br/><em>SIGN</em> THAT PAPER</div>
          <div id="s1-stage" class="clip quote-slip" data-start="0" data-duration="{{dur}}" data-track-index="2">
            <div class="tape-strip"></div>
            <div class="q-lbl">WHAT SALES TOLD YOU:</div>
            <div class="q-txt">&ldquo;ZERO EXTRA COST.&rdquo;</div>
          </div>
          <svg class="clip slash-svg" id="h4s-x" width="450" height="220" viewBox="0 0 450 220" data-start="0.45" data-duration="{{dur}}" data-track-index="3">
            <line x1="20" y1="195" x2="430" y2="25" stroke="#AE5032" stroke-width="18" stroke-linecap="round"/>
            <line x1="24" y1="25" x2="426" y2="195" stroke="#AE5032" stroke-width="18" stroke-linecap="round"/>
          </svg>
          <img class="clip advisor-img" src="{(CUT_DIR / 'human_advisor.png').as_posix()}" data-start="0" data-duration="{{dur}}" data-track-index="4" />
          <div class="clip stamp-ok" id="h4s-st" data-start="1.35" data-duration="{{dur}}" data-track-index="5">
            <small>CHECK CLAUSE #4</small><b>+₹13.2L CASH</b>
          </div>""",
        "extra_css": """
          .bg-img { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
          .hum-hdr { position:absolute; top:342px; left:72px; right:128px; font-family:'Cormorant Garamond', Georgia, serif; font-weight:900; font-size:76px; line-height:0.96; color:#2B2D31; z-index:40; }
          .hum-hdr em { font-style:normal; color:#AE5032; }
          .quote-slip { position:absolute; left:72px; top:630px; width:450px; background:#FAF6EE; border:3.5px solid #2B2D31; padding:32px 26px; box-shadow:10px 12px 0 rgba(43,45,49,0.20); transform:rotate(-1.5deg); z-index:35; }
          .tape-strip { position:absolute; top:-18px; left:150px; width:150px; height:36px; background:rgba(235,224,198,0.88); border:1px solid rgba(43,45,49,0.2); }
          .q-lbl { font-size:20px; font-weight:700; color:#AE5032; letter-spacing:1.4px; }
          .q-txt { font-family:'Cormorant Garamond', Georgia, serif; font-size:46px; font-weight:700; color:#2B2D31; margin-top:10px; line-height:1.02; }
          .slash-svg { position:absolute; left:72px; top:625px; z-index:55; pointer-events:none; }
          .advisor-img { position:absolute; right:124px; bottom:330px; width:540px; height:760px; object-fit:contain; filter:sepia(0.18) contrast(1.06); z-index:30; }
          .stamp-ok { position:absolute; left:72px; top:1095px; width:390px; background:#2B2D31; color:#FAF6EE; padding:22px; border:4px solid #AE5032; box-shadow:10px 10px 0 #AE5032; transform:rotate(-2deg); z-index:58; }
          .stamp-ok small { display:block; color:#E88D67; font-size:20px; font-weight:700; letter-spacing:1.6px; }
          .stamp-ok b { display:block; font-family:'Cormorant Garamond', Georgia, serif; font-size:46px; margin-top:6px; }""",
        "gsap": """
          gsap.fromTo("#h4s-x", { scale: 1.25 }, { scale: 1.0, duration: 0.22 }, 0.45);
          gsap.fromTo("#h4s-st", { scale: 1.18, y: -12 }, { scale: 1.0, y: 0, duration: 0.24 }, 1.35);""",
    },
    "hero-05-shrink": {
        "num": "H5",
        "name": "Hero: Shrinking Skyline Meter",
        "goal": "Immediate Frame-0 conflict + shrinking apartment inside dashed paid footprint.",
        "eyebrow": "SHRINK CHECK",
        "headline": "PAID ₹1.50 CR. REAL VALUE: ??",
        "sub": "SAVE ₹14L OF THIS NEXT ->",
        "step_badge": "[ SHRINK CHECK ]",
        "sfx": [
            ("sfx_reverse_rise.mp3", 0.00, 0.35, 0.56),
            ("sfx_counter_tick_fast.mp3", 0.35, 0.70, 0.58),
            ("sfx_type.mp3", 0.50, 0.20, 0.48),
            ("sfx_sub_drop_soft.mp3", 1.35, 0.45, 0.68),
            ("sfx_glint_bell.mp3", 2.20, 0.30, 0.50),
        ],
        "custom_html": True,
        "body_html": f"""
          <img class="bg-img bg-layer" src="{(BG_DIR / 'bg-19_bg_04_ft_ledger.jpg').as_posix()}" />
          <div id="ak-logo">acre&amp;key</div>
          <div class="crumb">[ SHRINK CHECK ]</div>
          <div id="s1-hdr" class="clip shr-hdr" data-start="0" data-duration="{{dur}}" data-track-index="1">PAID ₹1.50 CR.<br/>REAL VALUE: <em id="h5s-num">₹1.08 CR</em></div>
          <div class="clip foot-box" data-start="0" data-duration="{{dur}}" data-track-index="2">
            <div class="foot-tag">PAID FOR: ₹1.50 CR</div>
            <div id="s1-stage" class="shr-apt" data-start="0" data-duration="{{dur}}" data-track-index="3">
              <img src="{(CUT_DIR / 'apartment_editorial.png').as_posix()}" id="h5s-img" />
            </div>
            <div class="fee-tag f1" id="h5s-f1">-₹18L TAX &amp; STAMP</div>
            <div class="fee-tag f2" id="h5s-f2">-₹15L INTERIORS</div>
            <div class="fee-tag f3" id="h5s-f3">-₹9L CLUB &amp; PARK</div>
          </div>
          <div class="clip shr-tease" data-start="2.0" data-duration="{{dur}}" data-track-index="4">SAVE ₹14L OF THIS NEXT &rarr;</div>""",
        "extra_css": """
          .bg-img { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
          .shr-hdr { position:absolute; top:342px; left:72px; right:128px; font-family:'Cormorant Garamond', Georgia, serif; font-weight:900; font-size:70px; line-height:0.96; color:#2B2D31; z-index:40; }
          .shr-hdr em { font-style:normal; color:#AE5032; }
          .foot-box { position:absolute; left:72px; top:585px; width:882px; height:780px; border:6px dashed #2B2D31; background:rgba(250,246,238,0.65); border-radius:14px; z-index:15; }
          .foot-tag { position:absolute; top:-22px; left:28px; background:#2B2D31; color:#FAF6EE; padding:6px 18px; font-size:21px; font-weight:700; }
          .shr-apt { position:absolute; left:24px; bottom:24px; width:720px; height:640px; transform-origin:bottom left; transform:scale(0.56); z-index:25; }
          .shr-apt img { width:100%; height:100%; object-fit:contain; }
          .fee-tag { position:absolute; right:34px; background:#AE5032; color:#FFFFFF; padding:16px 26px; font-size:30px; font-weight:700; border:3px solid #2B2D31; box-shadow:5px 6px 0 #2B2D31; z-index:35; }
          .f1 { top:42px; } .f2 { top:165px; } .f3 { top:288px; }
          .shr-tease { position:absolute; left:72px; top:1400px; background:#2B2D31; color:#FAF6EE; padding:16px 26px; font-size:28px; font-weight:700; border-left:10px solid #AE5032; z-index:50; }""",
        "gsap": """
          gsap.fromTo("#s1-stage", { scale: 0.92 }, { scale: 0.56, duration: 1.0, ease: "steps(4)" }, 0.35);
          gsap.fromTo(["#h5s-f1", "#h5s-f2", "#h5s-f3"], { x: 40 }, { x: 0, duration: 0.24, stagger: 0.30 }, 0.40);""",
    },
}


def render_hook_html(hook_id: str, duration: float = 3.0) -> str:
    """Return a compliant IG 9:16 scene HTML string for any of the 15 Visual Hooks (10 Classic + 5 Hero AV)."""
    if hook_id not in HOOK_SPECS:
        raise ValueError(f"Unknown hook_id {hook_id!r}; choose from {sorted(HOOK_SPECS)}")
    h = HOOK_SPECS[hook_id]
    if h.get("custom_html"):
        body_inner = h["body_html"].replace("{dur}", f"{duration:.2f}")
        return f"""<template>
  <style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  #root {{ width: 1080px; height: 1920px; position: relative; overflow: hidden; background-color: #FAF6EE; font-family: 'Josefin Sans', sans-serif; }}
  #ak-logo {{ position: absolute; top: 256px; right: 124px; background: #2B2D31; color: #FAFAFA; padding: 12px 24px 10px; font-size: 28px; letter-spacing: 2px; border-radius: 0; z-index: 50; }}
  .crumb {{ position: absolute; top: 262px; left: 72px; background: #FAFAFA; border: 2px solid #2B2D31; color: #2B2D31; font-size: 19px; font-weight: 700; letter-spacing: 2.2px; padding: 8px 16px 6px; z-index: 50; }}
  {h["extra_css"]}
  </style>
  <div id="root" data-composition-id="scene-01" data-hook-id="{hook_id}" data-start="0" data-duration="{duration:.2f}" data-width="1080" data-height="1920">
    {body_inner}
  </div>
  <script>
    const tl = gsap.timeline({{ defaults: {{ ease: "steps(2)", overwrite: "auto" }}, paused: true }});
    gsap.set(["#s1-hdr", "#s1-stage"], {{ opacity: 1 }});
    {h["gsap"]}
    window.__timelines = window.__timelines || {{}};
    window.__timelines["scene-01"] = tl;
  </script>
</template>
"""
    eyebrow = html_lib.escape(h["eyebrow"])
    headline = html_lib.escape(h["headline"])
    sub = html_lib.escape(h["sub"])
    badge = html_lib.escape(h["step_badge"])
    return f"""<template>
  <style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  #root {{ width: 1080px; height: 1920px; position: relative; overflow: hidden; background-color: #FAF6EE; background-image: linear-gradient(to right, rgba(43,45,49,0.05) 1px, transparent 1px), linear-gradient(to bottom, rgba(43,45,49,0.05) 1px, transparent 1px); background-size: 28px 28px; font-family: 'Josefin Sans', sans-serif; }}
  #ak-logo {{ position: absolute; top: 256px; right: 124px; background: #2B2D31; color: #FAFAFA; padding: 12px 24px 10px; font-size: 28px; letter-spacing: 2px; border-radius: 0; z-index: 40; }}
  .crumb {{ position: absolute; top: 262px; left: 72px; background: #FAFAFA; border: 2px solid #2B2D31; color: #2B2D31; font-size: 19px; font-weight: 700; letter-spacing: 2.2px; padding: 8px 16px 6px; z-index: 40; }}
  .ed-hdr {{ position: absolute; top: 365px; left: 72px; right: 128px; z-index: 28; }}
  .ed-eyebrow {{ display: inline-block; background: #2B2D31; color: #FAFAFA; font-size: 21px; font-weight: 600; letter-spacing: 2.5px; padding: 8px 18px 6px; margin-bottom: -4px; }}
  .ed-title-box {{ position: relative; background: #FAFAFA; border: 2px solid #2B2D31; color: #2B2D31; font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700; font-size: 48px; line-height: 1.06; padding: 16px 24px; box-shadow: 7px 9px 0 rgba(43,45,49,0.16); }}
  .tape-top {{ position: absolute; top: -16px; left: 50%; transform: translateX(-50%) rotate(1.5deg); width: 150px; height: 30px; background: rgba(235, 224, 198, 0.86); box-shadow: 0 2px 5px rgba(43,45,49,0.12); z-index: 30; }}
  .stage {{ position: absolute; top: 575px; left: 72px; right: 128px; display: flex; justify-content: center; align-items: center; z-index: 24; }}
  .sub-strip {{ position: absolute; top: 1245px; left: 72px; right: 128px; display: flex; justify-content: center; z-index: 28; }}
  .chip {{ background: #AE5032; color: #FFFFFF; font-size: 21px; font-weight: 600; letter-spacing: 2.2px; padding: 11px 22px 9px; border: 2px solid #2B2D31; box-shadow: 5px 6px 0 rgba(43,45,49,0.18); }}
  {h["extra_css"]}
  </style>
  <div id="root" data-composition-id="scene-01" data-hook-id="{hook_id}" data-start="0" data-duration="{duration:.2f}" data-width="1080" data-height="1920">
    <div id="ak-logo">acre&amp;key</div>
    <div class="crumb">{badge}</div>
    <div id="s1-hdr" class="clip ed-hdr" data-start="0" data-duration="{duration:.2f}" data-track-index="1">
      <div class="ed-eyebrow">{eyebrow}</div>
      <div class="ed-title-box">{headline}</div>
    </div>
    <div id="s1-stage" class="clip stage" data-start="0" data-duration="{duration:.2f}" data-track-index="2">
      {h["body_html"]}
    </div>
    <div id="s1-strip" class="clip sub-strip" data-start="0" data-duration="{duration:.2f}" data-track-index="3">
      <div class="chip">{sub}</div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ defaults: {{ ease: "steps(2)", overwrite: "auto" }}, paused: true }});
    gsap.set(["#s1-hdr", "#s1-stage", "#s1-strip"], {{ opacity: 1 }});
    {h["gsap"]}
    window.__timelines = window.__timelines || {{}};
    window.__timelines["scene-01"] = tl;
  </script>
</template>
"""


def _find_chrome() -> str:
    root = Path.home() / ".vox-collage-explainer" / "engine" / "node_modules" / ".remotion" / "chrome-headless-shell"
    for p in root.rglob("chrome-headless-shell"):
        if os.access(p, os.X_OK):
            return str(p)
    raise FileNotFoundError("chrome-headless-shell not found; run vox.py setup")


def render_hooks_sheet(out_dir: Path, hero_hook: str = "hero-01-shear") -> tuple[Path, Path]:
    """Render all 15 Visual Hooks (10 Classic + 5 Hero AV) in headless Chrome into a 5x3 visual proof sheet + 1 full-res sample."""
    from PIL import Image, ImageDraw

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    puppeteer_path = Path.home() / ".vox-collage-explainer" / "engine" / "node_modules" / "puppeteer-core"
    chrome = _find_chrome()

    rendered: list[tuple[str, Path]] = []
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        items = []
        for hid in sorted(HOOK_SPECS):
            html_body = render_hook_html(hid)
            html_body = html_body.replace("<template>", "").replace("</template>", "")
            page_p = td_p / f"{hid}.html"
            png_p = td_p / f"{hid}.png"
            page_p.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@700&family=Josefin+Sans:wght@600;700&display=swap'>"
                "</head><body style='margin:0;background:#FAF6EE;'>" + html_body + "</body></html>",
                encoding="utf-8",
            )
            items.append((hid, str(page_p), str(png_p)))
            rendered.append((hid, png_p))

        js_runner = td_p / "snap.mjs"
        js_runner.write_text(
            f"import {{ createRequire }} from 'node:module';\n"
            f"const require = createRequire('{puppeteer_path.as_posix()}/package.json');\n"
            f"const puppeteer = require('{puppeteer_path.as_posix()}');\n"
            f"const items = {json.dumps(items)};\n"
            f"const browser = await puppeteer.launch({{ executablePath: {json.dumps(chrome)}, headless: 'shell', args: ['--no-first-run', '--no-sandbox', '--allow-file-access-from-files'] }});\n"
            f"const page = await browser.newPage();\n"
            f"await page.setViewport({{ width: 1080, height: 1920, deviceScaleFactor: 1 }});\n"
            f"for (const [id, src, dst] of items) {{\n"
            f"  await page.goto('file://' + src, {{ waitUntil: 'load' }});\n"
            f"  await page.evaluate(() => new Promise(r => setTimeout(r, 80)));\n"
            f"  await page.screenshot({{ path: dst }});\n"
            f"}}\n"
            f"await browser.close();\n"
        )
        r = subprocess.run(["node", str(js_runner)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"headless Chrome snap failed: {r.stderr or r.stdout}")

        hero_src = next(p for hid, p in rendered if hid == hero_hook)
        hero_dst = out / f"sample_{hero_hook}.jpg"
        with Image.open(hero_src) as im:
            im.convert("RGB").save(hero_dst, quality=92, subsampling=0)

        cols = 5
        rows = (len(rendered) + cols - 1) // cols
        tw, th, pad, hdr_h = 270, 480, 18, 52
        sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, hdr_h + rows * (th + 36) + (rows + 1) * pad), (32, 34, 38))
        d = ImageDraw.Draw(sheet)
        d.rectangle([0, 0, sheet.width, hdr_h], fill=(43, 45, 49))
        d.text((pad, 18), f"acre&key {len(rendered)} High-Retention Visual Hooks (10 Classic + 5 Hero AV) | IG 9:16 Safe-Zone Locked", fill=(250, 250, 250))
        for idx, (hid, png_p) in enumerate(rendered):
            r_i, c_i = divmod(idx, cols)
            x = pad + c_i * (tw + pad)
            y = hdr_h + pad + r_i * (th + 36 + pad)
            with Image.open(png_p) as im:
                thumb = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))
            label = f"{HOOK_SPECS[hid]['num']}. {HOOK_SPECS[hid]['name']}".replace("₹", "Rs.")
            d.text((x, y + th + 10), label[:36], fill=(232, 224, 210))
        sheet_dst = out / f"visual_hooks_{len(rendered)}_sheet.jpg"
        sheet.save(sheet_dst, quality=92, subsampling=0)
        return sheet_dst, hero_dst
