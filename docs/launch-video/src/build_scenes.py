"""Build the EcoTrace launch video as OpenMotion scenes (one HTML document + one paused GSAP timeline each).
Every product shot is a real screenshot captured while driving the real app; taps/cursor land on the recorded click points.
Usage: python build_scenes.py <workdir>   -> <workdir>/scenes/NN-name.html + scenes.json
"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
META = json.load(open(W / "shots" / "meta.json"))
OUT = W / "scenes"
OUT.mkdir(exist_ok=True)

PAPER, INK, CORAL, LIME = "#FBF6EC", "#1E1B3A", "#F2603C", "#C8F169"

ICON = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "user-x": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="17" x2="22" y1="8" y2="13"/><line x1="22" x2="17" y1="8" y2="13"/>',
    "badge-check": '<path d="M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76Z"/><path d="m9 12 2 2 4-4"/>',
    "radio": '<path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/><path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/><circle cx="12" cy="12" r="2"/><path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/><path d="M19.1 4.9C23 8.8 23 15.1 19.1 19"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
}


def icon(name, size, color="currentColor", sw=2.4):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


LOGO = ('<svg viewBox="0 0 64 64" width="100%" height="100%"><rect x="10" y="10" width="44" height="44" rx="12" transform="rotate(-8 32 32)" fill="#1E1B3A"/>'
        '<rect x="6" y="6" width="44" height="44" rx="12" transform="rotate(-8 28 28)" fill="#C8F169" stroke="#1E1B3A" stroke-width="5"/>'
        '<path d="M19 30l7 7 13-15" fill="none" stroke="#1E1B3A" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
CURSOR = ('<svg viewBox="0 0 24 24" width="44" height="44"><path d="M4.037 4.688a.495.495 0 0 1 .651-.651l16 6.5a.5.5 0 0 1-.063.947l-6.124 1.58a2 2 0 0 0-1.438 1.435'
          'l-1.579 6.126a.5.5 0 0 1-.947.063z" fill="#1E1B3A" stroke="#FBF6EC" stroke-width="1.6" stroke-linejoin="round"/></svg>')

BASE_CSS = """{{FONTS_CSS}}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%;height:100%;overflow:hidden;background:#000}
:root{--ink:#1E1B3A;--paper:#FBF6EC;--coral:#F2603C;--lime:#C8F169}
.frame{position:relative;width:{{W}}px;height:{{H}}px;overflow:hidden;font-family:'Body',sans-serif;-webkit-font-smoothing:antialiased}
.frame.paper{background:var(--paper);color:var(--ink)}
.frame.ink{background:var(--ink);color:var(--paper)}
.dots{position:absolute;left:-140px;top:-140px;width:2200px;height:1360px;background-image:radial-gradient(circle,currentColor 2.2px,transparent 2.8px);background-size:44px 44px;opacity:.12}
.abs{position:absolute}
.kicker{position:absolute;font-family:'Mono';font-weight:500;font-size:22px;letter-spacing:.14em;text-transform:uppercase;display:flex;align-items:center;gap:14px;white-space:nowrap}
.kicker i{width:14px;height:14px;background:var(--coral);display:block;border-radius:3px}
.h{position:absolute;font-family:'Display';font-weight:900;font-size:88px;line-height:1.02;letter-spacing:-.025em}
.sub{position:absolute;font-family:'Body';font-weight:400;font-size:34px;line-height:1.32}
.ink .sub{font-weight:300}
.hl{position:relative;display:inline-block;padding:0 .1em;margin:0 -.03em}
.hl .bg{position:absolute;left:0;right:0;top:.1em;bottom:.04em;background:var(--lime);transform-origin:0 50%;border-radius:8px}
.hl .tx{position:relative}
.ink .hl .tx{color:var(--ink)}
.tag{position:absolute;right:56px;bottom:40px;font-family:'Mono';font-weight:500;font-size:18px;letter-spacing:.12em;text-transform:uppercase;display:flex;gap:10px;align-items:center;opacity:.8}
.tag b{width:10px;height:10px;border-radius:50%;background:var(--coral);display:block}
.phone{position:absolute;padding:14px;border-radius:60px;background:var(--ink);box-shadow:16px 18px 0 rgba(30,27,58,.16)}
.ink .phone{background:#0c0a1f;box-shadow:0 0 0 3px rgba(251,246,236,.22),16px 18px 0 rgba(0,0,0,.35)}
.screen{position:relative;overflow:hidden;border-radius:46px;background:#fff}
.st{position:absolute;left:0;top:0;opacity:0}
.crop{position:absolute;overflow:hidden;background:#fff}
.sticker{border:3px solid var(--ink);border-radius:24px;box-shadow:12px 12px 0 var(--ink)}
.ink .sticker{border-color:var(--paper);box-shadow:12px 12px 0 rgba(0,0,0,.45)}
.browser{position:absolute;border-radius:18px;overflow:hidden;background:#fff;border:3px solid var(--ink);box-shadow:16px 18px 0 var(--ink)}
.chrome{height:46px;background:var(--ink);display:flex;align-items:center;gap:9px;padding:0 18px}
.chrome .d{width:12px;height:12px;border-radius:50%;background:rgba(251,246,236,.32)}
.chrome .url{margin-left:14px;font-family:'Mono';font-weight:500;font-size:17px;color:rgba(251,246,236,.85);background:rgba(251,246,236,.1);padding:5px 14px;border-radius:8px}
.view{position:relative;overflow:hidden}
.rv{position:absolute;overflow:hidden;opacity:0}
.rv img{position:absolute}
.rv .cover{position:absolute;background:#fff;transform-origin:100% 50%}
.touch{position:absolute;width:48px;height:48px;margin:-24px 0 0 -24px;border-radius:50%;background:rgba(30,27,58,.42);opacity:0;z-index:30}
.ring{position:absolute;width:70px;height:70px;margin:-35px 0 0 -35px;border-radius:50%;border:5px solid var(--coral);opacity:0;z-index:31}
.cursor{position:absolute;left:0;top:0;width:44px;height:44px;margin:-4px 0 0 -6px;z-index:40;opacity:0}
.box{position:absolute;border:5px solid var(--coral);border-radius:12px;opacity:0;z-index:25}
"""

# Shared timeline helpers (deterministic: every visual state is a function of timeline time).
HELPERS = r"""
const tl = gsap.timeline({ paused: true });
const $ = s => document.querySelector(s);
function mk(parent, cls, css) { const d = document.createElement('div'); d.className = cls; Object.assign(d.style, css || {}); parent.appendChild(d); return d; }
// switch a stack of real screenshots: only `id` visible from time t
function show(id, t) {
  const el = document.getElementById(id);
  el.parentElement.querySelectorAll(':scope > .st').forEach(g => tl.set(g, { opacity: g === el ? 1 : 0 }, t));
}
function hide(sel, t) { tl.set(sel, { opacity: 0 }, t); }
// finger tap inside a phone screen (screen-space px)
function tap(screen, x, y, t) {
  (window.__SFX = window.__SFX || []).push(['tap', t]);
  const d = mk(screen, 'touch', { left: x + 'px', top: y + 'px' }), r = mk(screen, 'ring', { left: x + 'px', top: y + 'px' });
  gsap.set(d, { opacity: 0, scale: 1.6 }); gsap.set(r, { opacity: 0, scale: 0.3 });
  tl.to(d, { keyframes: [{ opacity: 1, scale: 1, duration: 0.22, ease: 'power2.out' }, { opacity: 1, duration: 0.12 }, { opacity: 0, duration: 0.3, ease: 'power2.in' }] }, t - 0.24);
  tl.to(r, { keyframes: [{ opacity: 0.95, scale: 0.4, duration: 0.04, ease: 'none' }, { opacity: 0, scale: 1.5, duration: 0.6, ease: 'expo.out' }] }, t);
}
// desktop cursor in frame space
let cx = null, cy = null, cfirst = true;
function cursorTo(x, y, t, dur) {
  const c = $('#cursor');
  if (cfirst) { tl.fromTo(c, { x: x + 260, y: y + 220, opacity: 0 }, { x, y, opacity: 1, duration: dur, ease: 'power3.out' }, t); cfirst = false; }
  else tl.fromTo(c, { x: cx, y: cy }, { x, y, duration: dur, ease: 'power2.inOut', immediateRender: false }, t);
  cx = x; cy = y;
}
function click(t) {
  (window.__SFX = window.__SFX || []).push(['click', t]);
  const r = mk($('.frame'), 'ring', { left: cx + 'px', top: cy + 'px' });
  tl.fromTo('#cursor', { scale: 1 }, { scale: 0.8, duration: 0.09, ease: 'power2.in', immediateRender: false, transformOrigin: '10% 10%' }, t);
  tl.fromTo('#cursor', { scale: 0.8 }, { scale: 1, duration: 0.22, ease: 'back.out(2)', immediateRender: false }, t + 0.09);
  gsap.set(r, { opacity: 0, scale: 0.3 });
  tl.to(r, { keyframes: [{ opacity: 0.95, scale: 0.4, duration: 0.04, ease: 'none' }, { opacity: 0, scale: 1.4, duration: 0.6, ease: 'expo.out' }] }, t);
}
// "typing": reveal the real typed text from a later screenshot, left to right, behind a shrinking cover
function typeIn(id, t, dur, n) {
  tl.set('#' + id, { opacity: 1 }, t);
  tl.fromTo('#' + id + ' .cover', { scaleX: 1 }, { scaleX: 0, duration: dur, ease: 'steps(' + n + ')' }, t + 0.05);
}
function sweep(sel, t) {
  tl.fromTo(sel + ' .bg', { scaleX: 0 }, { scaleX: 1, duration: 0.55, ease: 'power3.out' }, t);
  // on dark scenes the highlighted words read in paper until the lime sweep arrives, then flip to ink
  if (document.querySelector('.frame.ink')) tl.fromTo(sel + ' .tx', { color: '#FBF6EC' }, { color: '#1E1B3A', duration: 0.25, ease: 'power1.out' }, t + 0.12);
}
"""


def hl(text):
    return f'<span class="hl"><span class="bg"></span><span class="tx">{text}</span></span>'


def asset(name):
    return "{{ASSET:assets/" + name + ".png}}"


class Shot:
    """A real screenshot stack shown through a crop window. css = page CSS px; k = display px per CSS px."""

    def __init__(self, vp_w, vp_h, crop, k):
        self.cx, self.cy, self.cw, self.ch = crop
        self.vw, self.vh, self.k = vp_w, vp_h, k

    @property
    def size(self):
        return round(self.cw * self.k), round(self.ch * self.k)

    def pt(self, x, y):   # css point -> px inside the crop window
        return round((x - self.cx) * self.k, 1), round((y - self.cy) * self.k, 1)

    def imgs(self, names, prefix):
        k = self.k
        return "".join(f'<img class="st" id="{prefix}-{n}" src="{asset(n)}" style="left:{-self.cx * k:.1f}px;top:{-self.cy * k:.1f}px;'
                       f'width:{self.vw * k:.1f}px;height:{self.vh * k:.1f}px" alt="">' for n in names)

    def reveal(self, rid, name, rect, pad=4):
        """Overlay showing `rect` (css l,t,w,h) of screenshot `name`; its inner text area is covered until typeIn()."""
        rect = (rect['l'], rect['t'], rect['w'], rect['h']) if isinstance(rect, dict) else rect
        l, t, w, h = rect
        k = self.k
        x, y = self.pt(l, t)
        return (f'<div class="rv" id="{rid}" style="left:{x}px;top:{y}px;width:{w * k:.1f}px;height:{h * k:.1f}px;z-index:5">'
                f'<img src="{asset(name)}" style="left:{-l * k:.1f}px;top:{-t * k:.1f}px;width:{self.vw * k:.1f}px;height:{self.vh * k:.1f}px" alt="">'
                f'<div class="cover" style="left:{pad * k + 10:.1f}px;top:{pad * k:.1f}px;right:{pad * k + 34:.1f}px;bottom:{pad * k:.1f}px"></div></div>')

    def patch(self, rid, name, rect):
        """Overlay of a region of a later screenshot (no cover) — for state changes such as a ticked checkbox."""
        rect = (rect['l'], rect['t'], rect['w'], rect['h']) if isinstance(rect, dict) else rect
        l, t, w, h = rect
        k = self.k
        x, y = self.pt(l, t)
        return (f'<div class="rv" id="{rid}" style="left:{x}px;top:{y}px;width:{w * k:.1f}px;height:{h * k:.1f}px;z-index:5">'
                f'<img src="{asset(name)}" style="left:{-l * k:.1f}px;top:{-t * k:.1f}px;width:{self.vw * k:.1f}px;height:{self.vh * k:.1f}px" alt=""></div>')


PH = (412, 892)   # phone viewport (CSS px)
DK = (1600, 900)  # desktop viewport (CSS px)


def phone(pid, x, y, s, names, extra=""):
    sh = Shot(PH[0], PH[1], (0, 0, PH[0], PH[1]), s)
    w, h = sh.size
    html = (f'<div class="phone" id="{pid}" data-om-id="{pid}" style="left:{x}px;top:{y}px">'
            f'<div class="screen" id="{pid}-screen" style="width:{w}px;height:{h}px">{sh.imgs(names, pid)}{extra}</div></div>')
    return html, sh


def browser(bid, x, y, shot, names, url, extra=""):
    w, h = shot.size
    return (f'<div class="browser" id="{bid}" data-om-id="{bid}" style="left:{x}px;top:{y}px;width:{w + 6}px">'
            f'<div class="chrome"><span class="d"></span><span class="d"></span><span class="d"></span><span class="url">{url}</span></div>'
            f'<div class="view" id="{bid}-view" style="width:{w}px;height:{h}px">{shot.imgs(names, bid)}{extra}</div></div>')


def browser_pt(x, y, shot, cssx, cssy):   # css point -> frame coords for a browser at (x, y)
    px, py = shot.pt(cssx, cssy)
    return round(x + 3 + px), round(y + 3 + 46 + py)


def click_pt(name):
    c = META[name]
    return c["x"], c["y"]


def scene(name, theme, dur, body, js, direction="warm editorial sticker — paper/ink, coral accent, lime highlighter"):
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"/>
<!-- direction: {direction} -->
<style>
{BASE_CSS}
</style></head><body>
<div class="frame {theme}" id="frame">
<div class="dots" id="dots"></div>
{body}
<div class="cursor" id="cursor" data-om-id="guide-cursor">{CURSOR}</div>
</div>
{{{{GSAP}}}}
<script>
{HELPERS}
tl.fromTo('#dots', {{ x: 0, y: 0 }}, {{ x: -44, y: -22, duration: {dur}, ease: 'sine.inOut' }}, 0);
{js}
tl.set({{}}, {{}}, {dur});
window.__SCENE_TIMELINE__ = tl;
window.__SCENE_DURATION__ = {dur};
</script>
</body></html>
"""
    return {"name": name, "durationSec": dur, "html": html}


S = []
TAG = '<div class="tag" id="tag"><b></b>Real product · local demo data</div>'
TAG_JS = "tl.fromTo('#tag', { opacity: 0 }, { opacity: 0.8, duration: 0.5, ease: 'power1.out' }, 1.2);"

# ---------------------------------------------------------------- 1 hook
S.append(scene("Hook: 66% keep old electronics", "paper", 7, f"""
<div class="kicker" style="left:130px;top:240px" id="k"><i></i>Jammu · household survey</div>
<div class="abs" id="big" data-om-id="hero-number" style="left:110px;top:330px;font-family:'Display';font-weight:900;font-size:400px;line-height:1;letter-spacing:-.05em"><span id="n">0</span>%</div>
<div class="h" id="txt" data-om-id="claim" style="left:1010px;top:420px;width:800px;font-size:70px;font-weight:600;line-height:1.12">of households we surveyed {hl('keep old electronics')} at home.</div>
<div class="abs" id="src" style="left:130px;top:850px;font-family:'Mono';font-weight:500;font-size:22px;opacity:.7">Source: EcoTrace survey · 50 of 76 households · Nov–Dec 2026</div>
""", """
const P = { v: 0 };
tl.fromTo('#k', { x: -30, opacity: 0 }, { x: 0, opacity: 1, duration: 0.5, ease: 'power3.out' }, 0.15);
tl.fromTo('#big', { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, ease: 'expo.out' }, 0.3);
tl.fromTo(P, { v: 0 }, { v: 66, duration: 1.5, ease: 'power2.out', onUpdate: () => { $('#n').textContent = Math.round(P.v); } }, 0.3);
tl.fromTo('#txt', { x: 70, opacity: 0 }, { x: 0, opacity: 1, duration: 0.8, ease: 'power3.out' }, 1.1);
sweep('#txt', 1.9);
tl.fromTo('#src', { opacity: 0 }, { opacity: 0.7, duration: 0.4, ease: 'power1.out' }, 2.5);
tl.fromTo('#big', { x: 0 }, { x: 14, duration: 4, ease: 'sine.inOut', immediateRender: false }, 2.6);
"""))

# ---------------------------------------------------------------- 2 problem
S.append(scene("Problem: stuck in drawers", "ink", 8, f"""
<div class="h" id="hd" style="left:120px;top:110px;width:1700px;font-size:96px">So it stays {hl('stuck in drawers.')}</div>
<div class="abs sticker" id="ca" data-om-id="stat-recycler" style="left:130px;top:380px;width:790px;background:var(--coral);color:var(--paper);padding:46px 52px">
  <div style="font-family:'Display';font-weight:900;font-size:190px;line-height:.9">5%</div>
  <div style="font-family:'Display';font-weight:600;font-size:46px;line-height:1.15;margin-top:22px">hand them to an authorised recycler.</div>
  <div style="font-family:'Mono';font-weight:500;font-size:20px;margin-top:22px;opacity:.85">EcoTrace survey · 4 of 76 households</div></div>
<div class="abs sticker" id="cb" data-om-id="stat-registered" style="left:1000px;top:420px;width:800px;background:var(--lime);color:var(--ink);padding:46px 52px">
  <div style="font-family:'Display';font-weight:900;font-size:190px;line-height:.9">0</div>
  <div style="font-family:'Display';font-weight:600;font-size:46px;line-height:1.15;margin-top:22px">CPCB-registered e-waste recyclers in Jammu &amp; Kashmir.</div>
  <div style="font-family:'Mono';font-weight:500;font-size:20px;margin-top:22px;opacity:.75">CPCB report to the NGT · 13 Nov 2025 (status 31 Oct 2025)</div></div>
""", """
tl.fromTo('#hd', { y: 50, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }, 0.2);
sweep('#hd', 0.85);
tl.fromTo('#ca', { scale: 1.25, rotation: -9, opacity: 0 }, { scale: 1, rotation: -2, opacity: 1, duration: 0.35, ease: 'power4.out' }, 1.6);
tl.fromTo('#cb', { x: 160, rotation: 8, opacity: 0 }, { x: 0, rotation: 2, opacity: 1, duration: 0.6, ease: 'back.out(1.5)' }, 3.0);
tl.fromTo('#ca', { y: 0 }, { y: -8, duration: 2.2, repeat: -1, yoyo: true, ease: 'sine.inOut', immediateRender: false }, 2.0);
tl.fromTo('#cb', { y: 0 }, { y: 8, duration: 2.6, repeat: -1, yoyo: true, ease: 'sine.inOut', immediateRender: false }, 3.6);
"""))

# ---------------------------------------------------------------- 3 reveal
ph3, _ = phone("land", 1560, 340, 0.92, ["ph_landing"])
S.append(scene("Reveal: EcoTrace", "paper", 6, f"""
<div class="kicker" style="left:160px;top:230px" id="k"><i></i>Introducing · Jammu pilot</div>
<div class="abs" id="logo" data-om-id="logo" style="left:150px;top:300px;width:230px;height:230px">{LOGO}</div>
<div class="abs" style="left:420px;top:280px;height:250px;overflow:hidden"><div id="wm" data-om-id="wordmark" style="font-family:'Display';font-weight:900;font-size:200px;line-height:1.2;letter-spacing:-.04em">EcoTrace</div></div>
<div class="h" id="t1" style="left:160px;top:600px;width:1250px;font-size:64px;font-weight:600">Doorstep e-waste pickup {hl('for Jammu.')}</div>
<div class="sub" id="t2" style="left:160px;top:710px;width:1200px;font-size:40px">Book in a minute. Track it all the way to the recycler.</div>
{ph3}
""", """
tl.fromTo('#k', { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.5, ease: 'power3.out' }, 0.15);
tl.fromTo('#logo', { rotation: -30, scale: 0.4, opacity: 0 }, { rotation: 0, scale: 1, opacity: 1, duration: 0.7, ease: 'back.out(1.7)' }, 0.3);
tl.fromTo('#wm', { yPercent: 100 }, { yPercent: 0, duration: 0.8, ease: 'expo.out' }, 0.55);
tl.fromTo('#t1', { y: 40, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: 'power3.out' }, 1.5);
sweep('#t1', 2.0);
tl.fromTo('#t2', { y: 30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: 'power3.out' }, 2.1);
gsap.set('#land-ph_landing', { opacity: 1 });
tl.fromTo('#land', { y: 420, rotation: 12 }, { y: 0, rotation: 6, duration: 1.2, ease: 'power3.out' }, 2.4);
tl.fromTo('#land', { y: 0 }, { y: -14, duration: 2.4, ease: 'sine.inOut', immediateRender: false }, 3.6);
"""))

# ---------------------------------------------------------------- 4 drop a pin (resident phone)
sh4 = Shot(PH[0], PH[1], (0, 0, PH[0], PH[1]), 0.92)
rv4 = sh4.reveal("rv-note", "bk1_note", META["bk1_note"]["rects"]["note"])
ph4, _ = phone("ph", 1210, 112, 0.92, ["bk1_map", "bk1_pin", "bk2_empty"], rv4)
pin, note, nxt = click_pt("pinClick"), click_pt("noteClick"), click_pt("next1")
S.append(scene("Book: drop a pin", "paper", 10, f"""
<div class="kicker" style="left:130px;top:250px" id="k"><i></i>01 · Resident books on their phone</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:310px;width:1000px;font-size:104px">Drop a pin.<br>{hl('No sign-up.')}</div>
<div class="sub" id="sb" style="left:130px;top:580px;width:820px">No name, no phone number. Just a pin, your items and a time slot.</div>
{ph4}
{TAG}
""", f"""
tl.fromTo('#k', {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 0.2);
tl.fromTo('#hd', {{ y: 60, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }}, 0.3);
sweep('#hd', 1.0);
tl.fromTo('#sb', {{ y: 30, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.6, ease: 'power3.out' }}, 1.3);
show('ph-bk1_map', 0);
tl.fromTo('#ph', {{ y: 760, rotation: 5 }}, {{ y: 0, rotation: 0, duration: 1.2, ease: 'power3.out' }}, 0.4);
const scr = $('#ph-screen');
tap(scr, {pin[0] * 0.92:.1f}, {pin[1] * 0.92:.1f}, 2.9); show('ph-bk1_pin', 3.0);
tap(scr, {note[0] * 0.92:.1f}, {note[1] * 0.92:.1f}, 4.5); typeIn('rv-note', 4.6, 1.6, 27);
tap(scr, {nxt[0] * 0.92:.1f}, {nxt[1] * 0.92:.1f}, 7.6); show('ph-bk2_empty', 7.75); hide('#rv-note', 7.75);
tl.fromTo('#ph', {{ y: 0 }}, {{ y: -10, duration: 2.2, ease: 'sine.inOut', immediateRender: false }}, 7.8);
{TAG_JS}
"""))

# ---------------------------------------------------------------- 5 count items (macro crop)
sh5 = Shot(PH[0], PH[1], (30, 122, 352, 300), 2.3)
w5, h5 = sh5.size
nums = "".join(f'<span class="cnt" id="c{i}" style="position:absolute;left:0;top:0;opacity:0">{i}</span>' for i in (0, 2, 3, 4))
taps5 = [("plus1a", 1.5), ("plus1b", 1.85), ("plus2", 3.0), ("plus3", 4.1)]
S.append(scene("Book: count the items", "paper", 7, f"""
<div class="crop sticker" id="cr" data-om-id="device-picker" style="left:120px;top:190px;width:{w5}px;height:{h5}px">{sh5.imgs(["bk2_empty", "bk2_a", "bk2_b", "bk2_filled"], "cr")}</div>
<div class="kicker" style="left:1080px;top:200px" id="k"><i></i>02 · What are you handing in?</div>
<div class="h" id="hd" style="left:1070px;top:260px;width:760px;font-size:84px">Count it in.<br>{hl('Tap +.')}</div>
<div class="abs" id="num" data-om-id="item-count" style="left:1080px;top:560px;width:400px;height:260px;font-family:'Display';font-weight:900;font-size:250px;line-height:1;color:var(--coral)">{nums}</div>
<div class="abs" id="nl" style="left:1340px;top:690px;font-family:'Mono';font-weight:500;font-size:24px;letter-spacing:.08em;text-transform:uppercase">items selected</div>
{TAG}
""", "\n".join([
    "tl.fromTo('#cr', { x: -120, opacity: 0, rotation: -3 }, { x: 0, opacity: 1, rotation: -1, duration: 0.8, ease: 'power3.out' }, 0.2);",
    "tl.fromTo('#k', { opacity: 0, x: 24 }, { opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }, 0.5);",
    "tl.fromTo('#hd', { y: 50, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: 'power4.out' }, 0.6);",
    "sweep('#hd', 1.1);",
    "tl.fromTo('#num', { scale: 0.6, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.4, ease: 'back.out(1.6)' }, 1.0);",
    "tl.fromTo('#nl', { opacity: 0 }, { opacity: 1, duration: 0.4, ease: 'power1.out' }, 1.2);",
    "show('cr-bk2_empty', 0); tl.set('#c0', { opacity: 1 }, 0);",
    "const crp = $('#cr');",
    *[f"tap(crp, {sh5.pt(*click_pt(n))[0]}, {sh5.pt(*click_pt(n))[1]}, {t});" for n, t in taps5],
    "show('cr-bk2_a', 1.95); tl.set('#c0', { opacity: 0 }, 1.95); tl.set('#c2', { opacity: 1 }, 1.95);",
    "show('cr-bk2_b', 3.1); tl.set('#c2', { opacity: 0 }, 3.1); tl.set('#c3', { opacity: 1 }, 3.1);",
    "show('cr-bk2_filled', 4.2); tl.set('#c3', { opacity: 0 }, 4.2); tl.set('#c4', { opacity: 1 }, 4.2);",
    *[f"tl.fromTo('#num', {{ scale: 1.18 }}, {{ scale: 1, duration: 0.3, ease: 'power3.out', immediateRender: false }}, {t});" for t in (1.95, 3.1, 4.2)],
    "tl.fromTo('#cr', { y: 0 }, { y: -8, duration: 2.4, ease: 'sine.inOut', immediateRender: false }, 4.5);",
    TAG_JS,
])))

# ---------------------------------------------------------------- 6 data wipe
sh6 = Shot(PH[0], PH[1], (30, 196, 352, 370), 2.15)
w6, h6 = sh6.size
S.append(scene("Book: slot + data wipe", "ink", 8, f"""
<div class="kicker" style="left:130px;top:250px" id="k"><i></i>03 · Time slot + data wipe</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:310px;width:860px;font-size:90px">Worried about your data?<br>{hl('Tick one box.')}</div>
<div class="sub" id="sb" style="left:130px;top:640px;width:800px">The crew wipes or destroys the storage, and the record shows the method.</div>
<div class="crop sticker" id="cr" data-om-id="wipe-card" style="left:1040px;top:{(1080 - h6) // 2}px;width:{w6}px;height:{h6}px">{sh6.imgs(["bk3_empty", "bk3_slot", "bk3_filled"], "cr")}</div>
{TAG}
""", "\n".join([
    "tl.fromTo('#k', { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }, 0.2);",
    "tl.fromTo('#hd', { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }, 0.3);",
    "tl.fromTo('#cr', { x: 220, opacity: 0, rotation: 4 }, { x: 0, opacity: 1, rotation: 1, duration: 0.9, ease: 'power3.out' }, 0.5);",
    "show('cr-bk3_empty', 0);",
    "const crp = $('#cr');",
    f"tap(crp, {sh6.pt(*click_pt('slotEvening'))[0]}, {sh6.pt(*click_pt('slotEvening'))[1]}, 2.0); show('cr-bk3_slot', 2.1);",
    f"tap(crp, {sh6.pt(*click_pt('ddClick'))[0]}, {sh6.pt(*click_pt('ddClick'))[1]}, 3.4); show('cr-bk3_filled', 3.5);",
    "sweep('#hd', 3.55);",
    "tl.fromTo('#sb', { y: 30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: 'power3.out' }, 4.3);",
    "tl.fromTo('#cr', { y: 0 }, { y: -8, duration: 2.6, ease: 'sine.inOut', immediateRender: false }, 4.6);",
    TAG_JS,
])))

# ---------------------------------------------------------------- 7 ops assigns a van
sh7 = Shot(DK[0], DK[1], (112, 180, 918, 330), 1.3)
bx7, by7 = 640, 120
row = META["ops_bookings"]["rects"]["row"]
rx, ry = sh7.pt(row["l"], row["t"])
box7 = f'<div class="box" id="rowbox" style="left:{rx + 2}px;top:{ry}px;width:{sh7.size[0] - 6}px;height:{row["h"] * 1.3:.0f}px"></div>'
br7 = browser("ops", bx7, by7, sh7, ["ops_bookings", "ops_assigned"], "ecotrace · /ops · Bookings", box7)
call7 = Shot(DK[0], DK[1], (528, 226, 470, 64), 1.9)
cw7, chh7 = call7.size
ph7, _ = phone("res", 110, 150, 0.84, ["trk_booked"])
ax, ay = browser_pt(bx7, by7, sh7, *click_pt("assignClick"))
S.append(scene("Ops: assign a van", "paper", 11, f"""
{ph7}
{br7}
<div class="crop sticker" id="call" data-om-id="status-callout" style="left:{bx7 + 330}px;top:{by7 + 470}px;width:{cw7}px;height:{chh7}px">{call7.imgs(["ops_assigned"], "call")}</div>
<div class="kicker" style="left:660px;top:770px" id="k"><i></i>04 · Ops console</div>
<div class="h" id="hd" data-om-id="headline" style="left:650px;top:822px;width:1250px;font-size:74px">The booking lands in ops. {hl('One click sends a van.')}</div>
{TAG.replace('Real product · local demo data', 'Real product · demo data')}
""", f"""
show('res-trk_booked', 0); show('ops-ops_bookings', 0); show('call-ops_assigned', 0);
tl.fromTo('#res', {{ x: -260, opacity: 0, rotation: -4 }}, {{ x: 0, opacity: 1, rotation: -2, duration: 0.9, ease: 'power3.out' }}, 0.2);
gsap.set('#ops', {{ transformOrigin: '50% 100%', transformPerspective: 1400 }});
tl.fromTo('#ops', {{ rotationX: 48, y: 160, opacity: 0 }}, {{ rotationX: 0, y: 0, opacity: 1, duration: 1.5, ease: 'power3.out' }}, 1.0);
tl.fromTo('#rowbox', {{ opacity: 0, scale: 1.04 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: 'power3.out' }}, 2.8);
tl.fromTo('#k', {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 2.6);
tl.fromTo('#hd', {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.6, ease: 'power4.out' }}, 2.8);
cursorTo({ax}, {ay}, 3.6, 0.9);
click(4.7);
show('ops-ops_assigned', 5.0);
sweep('#hd', 5.0);
tl.fromTo('#call', {{ y: 40, scale: 0.7, opacity: 0, rotation: -3 }}, {{ y: 0, scale: 1, opacity: 1, rotation: -1, duration: 0.5, ease: 'back.out(1.6)' }}, 5.4);
cursorTo({ax + 260}, {ay + 150}, 6.2, 0.8);
tl.fromTo('#rowbox', {{ opacity: 1 }}, {{ opacity: 0.35, duration: 0.8, repeat: -1, yoyo: true, ease: 'sine.inOut', immediateRender: false }}, 6.0);
{TAG_JS}
"""))

# ---------------------------------------------------------------- 8 driver shares GPS
ph8, _ = phone("drv", 250, 112, 0.92, ["drv_start", "drv_sharing"])
g = click_pt("gpsClick")
S.append(scene("Driver: phone becomes the tracker", "ink", 8, f"""
{ph8}
<div class="kicker" style="left:820px;top:260px" id="k"><i></i>05 · Driver app</div>
<div class="h" id="hd" data-om-id="headline" style="left:810px;top:320px;width:1000px;font-size:92px">The driver’s phone is the {hl('van tracker.')}</div>
<div class="sub" id="sb" style="left:820px;top:640px;width:900px">One tap shares GPS, and only with residents whose pickup is on that van.</div>
{TAG}
""", f"""
show('drv-drv_start', 0);
tl.fromTo('#drv', {{ y: 760, rotation: -5 }}, {{ y: 0, rotation: 0, duration: 1.1, ease: 'power3.out' }}, 0.2);
tl.fromTo('#k', {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 0.6);
tl.fromTo('#hd', {{ y: 50, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }}, 0.7);
tl.fromTo('#sb', {{ y: 30, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.6, ease: 'power3.out' }}, 1.5);
tap($('#drv-screen'), {g[0] * 0.92:.1f}, {g[1] * 0.92:.1f}, 2.8); show('drv-drv_sharing', 2.95);
sweep('#hd', 3.0);
tl.fromTo('#drv', {{ y: 0 }}, {{ y: -12, duration: 2.5, ease: 'sine.inOut', immediateRender: false }}, 3.4);
{TAG_JS}
"""))

# ---------------------------------------------------------------- 9 resident tracks the van
ph9, _ = phone("trk", 130, 112, 0.92, ["trk_van_top"])
eta = META["trk_van_top"]["rects"]["eta"]
sh9 = Shot(PH[0], PH[1], (eta["l"] - 4, eta["t"] - 4, 270, 46), 3.3)
w9, h9 = sh9.size
S.append(scene("Resident: live ETA", "paper", 8, f"""
{ph9}
<div class="kicker" style="left:720px;top:200px" id="k"><i></i>06 · Resident tracks the van</div>
<div class="h" id="hd" data-om-id="headline" style="left:710px;top:260px;width:1150px;font-size:96px">Follow the van. {hl('Live ETA.')}</div>
<div class="crop sticker" id="eta" data-om-id="eta-chip" style="left:720px;top:540px;width:{w9}px;height:{h9}px">{sh9.imgs(["trk_van_top"], "eta")}</div>
<div class="abs" id="ml" style="left:724px;top:{540 + h9 + 50}px;font-family:'Mono';font-weight:500;font-size:24px;letter-spacing:.04em;opacity:.75">Approximate · from the van’s GPS · the page updates by itself</div>
{TAG}
""", f"""
show('trk-trk_van_top', 0); show('eta-trk_van_top', 0);
tl.fromTo('#trk', {{ x: -300, opacity: 0, rotation: -4 }}, {{ x: 0, opacity: 1, rotation: -1.5, duration: 1.0, ease: 'power3.out' }}, 0.2);
tl.fromTo('#k', {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 0.6);
tl.fromTo('#hd', {{ y: 50, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }}, 0.7);
sweep('#hd', 1.4);
tl.fromTo('#eta', {{ x: -420, y: 80, scale: 0.35, opacity: 0 }}, {{ x: 0, y: 0, scale: 1, opacity: 1, duration: 0.8, ease: 'expo.out' }}, 2.0);
tl.fromTo('#ml', {{ opacity: 0 }}, {{ opacity: 0.75, duration: 0.5, ease: 'power1.out' }}, 2.9);
tl.fromTo('#eta', {{ rotation: 0 }}, {{ rotation: -1.5, duration: 1.6, repeat: -1, yoyo: true, ease: 'sine.inOut', immediateRender: false }}, 3.0);
{TAG_JS}
"""))

# ---------------------------------------------------------------- 10 collect at the door
sh10 = Shot(PH[0], PH[1], (0, 0, PH[0], PH[1]), 0.92)
rv10 = sh10.reveal("rv-kg", "drv_kg", META["drv_filled"]["rects"]["kg"])
ph10, _ = phone("dc", 1240, 112, 0.92, ["drv_stop", "drv_dialog", "drv_filled", "drv_done"], rv10)
btn = META["drv_stop"]["rects"]["btn"]
steps10 = [("4 devices checked against the booking", 2.3), ("3.4 kg on the hanging scale", 3.6),
           ("Wipe: factory reset with encryption-key erase", 5.0), ("Marked collected, record issued", 7.0)]
rows10 = "".join(f'<div class="abs" id="r{i}" style="left:130px;top:{560 + i * 92}px;display:flex;gap:22px;align-items:center;font-size:36px;font-weight:300">'
                 f'<span style="width:58px;height:58px;border-radius:50%;background:var(--lime);display:flex;align-items:center;justify-content:center">{icon("check", 34, INK, 3)}</span>{t}</div>'
                 for i, (t, _) in enumerate(steps10))
S.append(scene("Driver: collect + wipe", "ink", 11, f"""
<div class="kicker" style="left:130px;top:170px" id="k"><i></i>07 · At the door</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:230px;width:1050px;font-size:92px">Counted. Weighed. {hl('Wiped.')} Recorded.</div>
{rows10}
{ph10}
{TAG}
""", "\n".join([
    "show('dc-drv_stop', 0);",
    "tl.fromTo('#dc', { y: 760, rotation: 5 }, { y: 0, rotation: 0, duration: 1.1, ease: 'power3.out' }, 0.2);",
    "tl.fromTo('#k', { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }, 0.3);",
    "tl.fromTo('#hd', { y: 50, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }, 0.4);",
    "const s = $('#dc-screen');",
    f"tap(s, {(btn['l'] + btn['w'] / 2) * 0.92:.1f}, {(btn['t'] + btn['h'] / 2) * 0.92:.1f}, 1.7); show('dc-drv_dialog', 1.85);",
    f"tap(s, {click_pt('kgClick')[0] * 0.92:.1f}, {click_pt('kgClick')[1] * 0.92:.1f}, 3.0); typeIn('rv-kg', 3.1, 0.45, 3);",
    f"tap(s, {click_pt('wipeClick')[0] * 0.92:.1f}, {click_pt('wipeClick')[1] * 0.92:.1f}, 4.4); show('dc-drv_filled', 4.6); hide('#rv-kg', 4.6);",
    f"tap(s, {click_pt('okClick')[0] * 0.92:.1f}, {click_pt('okClick')[1] * 0.92:.1f}, 6.5); show('dc-drv_done', 6.7);",
    "sweep('#hd', 4.65);",
    *[f"tl.fromTo('#r{i}', {{ x: -50, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: 'power3.out' }}, {t});" for i, (_, t) in enumerate(steps10)],
    "tl.fromTo('#dc', { y: 0 }, { y: -10, duration: 2.4, ease: 'sine.inOut', immediateRender: false }, 7.2);",
    TAG_JS,
])))

# ---------------------------------------------------------------- 11 record + verify
sh11 = Shot(DK[0], DK[1], (425, 236, 750, 495), 1.3)
bx11, by11 = 800, 245
rv11 = sh11.reveal("rv-rec", "verify_typed", META["verify_typed"]["rects"]["input"])
br11 = browser("ver", bx11, by11, sh11, ["verify_empty", "verify_ok"], "ecotrace · /verify", rv11)
vi = browser_pt(bx11, by11, sh11, *click_pt("verifyInput"))
vb = browser_pt(bx11, by11, sh11, *click_pt("verifyBtn"))
PW = 500
S.append(scene("Proof: signed record + verify", "paper", 11, f"""
<div class="kicker" style="left:130px;top:90px" id="k"><i></i>08 · Proof for the resident</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:140px;width:1700px;font-size:80px">A signed record {hl('anyone can check.')}</div>
<div class="abs" id="pdf" data-om-id="pdf-record" style="left:130px;top:270px;width:{PW}px;height:{PW * 2339 / 1654:.0f}px;perspective:1600px">
  <img src="{asset('pdf_record')}" style="width:100%;height:100%;display:block;border:3px solid var(--ink);border-radius:10px;box-shadow:12px 12px 0 var(--ink)" alt=""></div>
{br11}
<div class="abs" id="ml" style="left:{bx11}px;top:{by11 + 49 + sh11.size[1] + 34}px;font-family:'Mono';font-weight:500;font-size:22px;letter-spacing:.04em;opacity:.75">Edited or invented record numbers fail verification.</div>
""", f"""
show('ver-verify_empty', 0);
gsap.set('#pdf', {{ transformPerspective: 1600, transformOrigin: '50% 100%' }});
tl.fromTo('#k', {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 0.15);
tl.fromTo('#hd', {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.6, ease: 'power4.out' }}, 0.25);
tl.fromTo('#pdf', {{ y: 260, rotationX: 30, rotation: -6, opacity: 0 }}, {{ y: 0, rotationX: 0, rotation: -2, opacity: 1, duration: 1.1, ease: 'power3.out' }}, 0.5);
tl.fromTo('#ver', {{ x: 300, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.9, ease: 'power3.out' }}, 1.4);
cursorTo({vi[0]}, {vi[1]}, 2.5, 0.8);
click(3.35);
typeIn('rv-rec', 3.5, 1.3, 18);
cursorTo({vb[0]}, {vb[1]}, 5.0, 0.6);
click(5.7);
show('ver-verify_ok', 6.0); hide('#rv-rec', 6.0);
sweep('#hd', 6.05);
cursorTo({vb[0] + 380}, {vb[1] + 330}, 6.4, 0.8);
tl.fromTo('#ml', {{ opacity: 0 }}, {{ opacity: 0.75, duration: 0.5, ease: 'power1.out' }}, 7.0);
tl.fromTo('#pdf', {{ y: 0 }}, {{ y: -10, duration: 2.5, ease: 'sine.inOut', immediateRender: false }}, 7.2);
"""))

# ---------------------------------------------------------------- 12 hand-over to recycler
sh12 = Shot(DK[0], DK[1], (112, 125, 1378, 640), 1.08)
bx12, by12 = 215, 235
r12 = META["ho_filled"]["rects"]
fld = lambda n: (META[n]["l"], META[n]["t"], META[n]["w"], META[n]["h"])
tick = lambda n: (META[n]["l"] - 6, META[n]["t"] - 6, 25, 25)
ov12 = (sh12.patch("tk2", "ho_filled", tick("hoTick2")) + sh12.patch("tk1", "ho_filled", tick("hoTick1"))
        + sh12.patch("sum", "ho_filled", (r12["sum"]["l"], r12["sum"]["t"] - 2, r12["sum"]["w"], r12["sum"]["h"] + 4))
        + sh12.reveal("rv-rec", "ho_filled", fld("hoRec")) + sh12.reveal("rv-reg", "ho_filled", fld("hoReg"))
        + sh12.patch("okb", "ho_filled", (r12["ok"]["l"] - 4, r12["ok"]["t"] - 4, r12["ok"]["w"] + 12, r12["ok"]["h"] + 12)))
br12 = browser("ho", bx12, by12, sh12, ["ho_list", "ho_done"], "ecotrace · /ops · Recycler hand-over", ov12)
P = {n: browser_pt(bx12, by12, sh12, *click_pt(n)) for n in ("hoTick2", "hoTick1", "hoRec", "hoReg", "hoOk")}
S.append(scene("Ops: hand-over manifest", "paper", 9.5, f"""
<div class="kicker" style="left:210px;top:70px" id="k"><i></i>09 · Recycler hand-over</div>
<div class="h" id="hd" data-om-id="headline" style="left:200px;top:118px;width:1600px;font-size:76px">Batched to the recycler, {hl('with a manifest.')}</div>
{br12}
{TAG.replace('Real product · local demo data', 'Real product · demo recycler')}
""", f"""
show('ho-ho_list', 0);
tl.fromTo('#k', {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 0.15);
tl.fromTo('#hd', {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.6, ease: 'power4.out' }}, 0.25);
gsap.set('#ho', {{ transformOrigin: '50% 0%', transformPerspective: 1600 }});
tl.fromTo('#ho', {{ rotationX: -30, y: -40, opacity: 0 }}, {{ rotationX: 0, y: 0, opacity: 1, duration: 1.2, ease: 'power3.out' }}, 0.5);
cursorTo({P['hoTick2'][0]}, {P['hoTick2'][1]}, 1.5, 0.8); click(2.35); tl.set('#tk2', {{ opacity: 1 }}, 2.4);
cursorTo({P['hoTick1'][0]}, {P['hoTick1'][1]}, 2.6, 0.5); click(3.15); tl.set('#tk1', {{ opacity: 1 }}, 3.2); tl.set('#sum', {{ opacity: 1 }}, 3.2);
cursorTo({P['hoRec'][0]}, {P['hoRec'][1]}, 3.45, 0.6); click(4.1); typeIn('rv-rec', 4.2, 1.0, 24);
cursorTo({P['hoReg'][0]}, {P['hoReg'][1]}, 5.3, 0.45); click(5.8); typeIn('rv-reg', 5.9, 0.4, 6);
tl.set('#okb', {{ opacity: 1 }}, 6.35);
cursorTo({P['hoOk'][0]}, {P['hoOk'][1]}, 6.45, 0.55); click(7.1);
show('ho-ho_done', 7.4); hide('#ho .rv', 7.4);
sweep('#hd', 7.45);
cursorTo({P['hoOk'][0] + 200}, {P['hoOk'][1] + 120}, 7.6, 0.7);
{TAG_JS}
"""))

# ---------------------------------------------------------------- 13 impact (ops overview)
ov = META["ops_overview2"]["rects"]
kp = Shot(DK[0], DK[1], (116, 128, 1368, 136), 1.25)
c1 = Shot(DK[0], DK[1], (ov["days"]["l"] - 4, ov["days"]["t"] - 4, ov["days"]["w"] + 8, ov["days"]["h"] + 8), 1.08)
c2 = Shot(DK[0], DK[1], (ov["cats"]["l"] - 4, ov["cats"]["t"] - 4, ov["cats"]["w"] + 8, ov["cats"]["h"] + 8), 1.08)
S.append(scene("Impact: ops overview", "ink", 9, f"""
<div class="kicker" style="left:130px;top:90px" id="k"><i></i>10 · Impact, live in the ops console</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:140px;width:1700px;font-size:92px">Every pickup {hl('adds up.')}</div>
<div class="crop sticker" id="kp" data-om-id="kpi-strip" style="left:{(1920 - kp.size[0]) // 2}px;top:300px;width:{kp.size[0]}px;height:{kp.size[1]}px">{kp.imgs(["ops_overview2"], "kp")}</div>
<div class="crop sticker" id="c1" data-om-id="chart-days" style="left:150px;top:540px;width:{c1.size[0]}px;height:{c1.size[1]}px">{c1.imgs(["ops_overview2"], "c1")}</div>
<div class="crop sticker" id="c2" data-om-id="chart-cats" style="left:1000px;top:560px;width:{c2.size[0]}px;height:{c2.size[1]}px">{c2.imgs(["ops_overview2"], "c2")}</div>
{TAG.replace('Real product · local demo data', 'Ops console · demo data')}
""", f"""
show('kp-ops_overview2', 0); show('c1-ops_overview2', 0); show('c2-ops_overview2', 0);
tl.fromTo('#k', {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }}, 0.15);
tl.fromTo('#hd', {{ y: 50, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }}, 0.25);
sweep('#hd', 0.9);
tl.fromTo('#kp', {{ y: 90, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.8, ease: 'expo.out' }}, 1.1);
tl.fromTo('#c1', {{ y: 120, rotation: -5, opacity: 0 }}, {{ y: 0, rotation: -1.5, opacity: 1, duration: 0.7, ease: 'power3.out' }}, 2.2);
tl.fromTo('#c2', {{ y: 120, rotation: 5, opacity: 0 }}, {{ y: 0, rotation: 1.5, opacity: 1, duration: 0.7, ease: 'power3.out' }}, 2.9);
tl.fromTo('#kp', {{ x: 0 }}, {{ x: -18, duration: 5, ease: 'sine.inOut', immediateRender: false }}, 2.0);
tl.fromTo('#c1', {{ y: 0 }}, {{ y: -8, duration: 2.6, repeat: -1, yoyo: true, ease: 'sine.inOut', immediateRender: false }}, 3.0);
{TAG_JS}
"""))

# ---------------------------------------------------------------- 14 trust
items14 = [("user-x", "No names. No phone numbers.", "A booking is a map pin, item counts and a time slot."),
           ("badge-check", "Signed records", "Edited or invented record numbers fail verification."),
           ("radio", "Live for everyone", "Residents, drivers and ops see changes as they happen."),
           ("database", "Backed up nightly", "Encrypted daily backups, kept for 35 days.")]
rows14 = "".join(f'<div class="abs" id="t{i}" style="left:1010px;top:{200 + i * 175}px;display:flex;gap:30px;align-items:flex-start;width:820px">'
                 f'<span style="flex:none;width:92px;height:92px;border-radius:24px;background:var(--ink);color:var(--lime);display:flex;align-items:center;justify-content:center">{icon(ic, 48)}</span>'
                 f'<span><span style="display:block;font-family:\'Display\';font-weight:600;font-size:46px;line-height:1.1">{a}</span>'
                 f'<span style="display:block;font-size:30px;line-height:1.3;margin-top:8px;opacity:.78">{b}</span></span></div>'
                 for i, (ic, a, b) in enumerate(items14))
S.append(scene("Trust: privacy + reliability", "paper", 8, f"""
<div class="kicker" style="left:130px;top:250px" id="k"><i></i>Privacy promise</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:310px;width:820px;font-size:92px">We can’t leak what we {hl('never collect.')}</div>
{rows14}
""", "\n".join([
    "tl.fromTo('#k', { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.45, ease: 'power3.out' }, 0.15);",
    "tl.fromTo('#hd', { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, ease: 'power4.out' }, 0.25);",
    "sweep('#hd', 0.95);",
    *[f"tl.fromTo('#t{i}', {{ x: 70, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.55, ease: 'power3.out' }}, {1.2 + i * 0.6:.1f});" for i in range(4)],
    "tl.fromTo('#t0 span:first-child', { rotation: -8 }, { rotation: 0, duration: 0.5, ease: 'back.out(2)' }, 1.2);",
])))

# ---------------------------------------------------------------- 15 CTA
ph15, _ = phone("cta", 1420, 150, 0.92, ["ph_landing"])
S.append(scene("CTA: book a free pickup", "paper", 8, f"""
<div class="abs" id="lg" style="left:130px;top:110px;display:flex;gap:18px;align-items:center;font-family:'Display';font-weight:900;font-size:52px"><span style="width:70px;height:70px;display:block">{LOGO}</span>EcoTrace</div>
<div class="h" id="hd" data-om-id="headline" style="left:120px;top:280px;width:1200px;font-size:112px">Old gadgets deserve a {hl('proper send-off.')}</div>
<div class="abs sticker" id="btn" data-om-id="cta" style="left:130px;top:690px;background:var(--coral);color:var(--paper);padding:26px 44px;display:flex;gap:20px;align-items:center;font-family:'Display';font-weight:900;font-size:52px">Book a free pickup {icon('arrow-right', 52, PAPER, 3)}</div>
<div class="abs" id="url" style="left:134px;top:850px;font-family:'Mono';font-weight:500;font-size:30px">d2b5ulnuosaf5h.cloudfront.net</div>
<div class="abs" id="ft" style="left:134px;top:900px;font-size:28px;opacity:.75">Free doorstep pickup · Jammu pilot</div>
{ph15}
""", """
show('cta-ph_landing', 0);
tl.fromTo('#lg', { y: -30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.5, ease: 'power3.out' }, 0.15);
tl.fromTo('#hd', { y: 70, opacity: 0 }, { y: 0, opacity: 1, duration: 0.8, ease: 'power4.out' }, 0.3);
sweep('#hd', 1.1);
tl.fromTo('#cta', { y: 700, rotation: 10 }, { y: 0, rotation: 5, duration: 1.2, ease: 'power3.out' }, 0.6);
tl.fromTo('#btn', { scale: 1.3, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.3, ease: 'power4.out' }, 1.8);
tl.fromTo('#url', { opacity: 0, x: -20 }, { opacity: 1, x: 0, duration: 0.5, ease: 'power3.out' }, 2.3);
tl.fromTo('#ft', { opacity: 0 }, { opacity: 0.75, duration: 0.5, ease: 'power1.out' }, 2.6);
tl.fromTo('#btn', { y: 0 }, { y: -6, duration: 0.9, repeat: 3, yoyo: true, ease: 'sine.inOut', immediateRender: false }, 3.2);
tl.fromTo(['#lg', '#hd', '#btn', '#url', '#ft'], { opacity: 1, y: 0 }, { opacity: 0, y: 30, duration: 0.5, stagger: 0.05, ease: 'power2.in', immediateRender: false }, 7.2);
tl.fromTo('#cta', { opacity: 1, y: 0 }, { opacity: 0, y: 60, duration: 0.5, ease: 'power2.in', immediateRender: false }, 7.25);
"""))

names = []
for i, s in enumerate(S, 1):
    fn = f"{i:02d}.html"
    (OUT / fn).write_text(s["html"], encoding="utf-8")
    names.append({"file": fn, "name": s["name"], "durationSec": s["durationSec"]})
json.dump(names, open(OUT / "scenes.json", "w"), indent=1)
print(len(S), "scenes,", sum(s["durationSec"] for s in S), "s total")
