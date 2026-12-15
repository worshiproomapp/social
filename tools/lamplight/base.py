"""The Room (lamplight-2): shared base for the opt-in family: sizes, safe boxes, palette, escaping, the one marked phrase,
the hand-drawn underline, and the page shell that loads fonts and exposes renderAt(t). Used only by posts in a RUNNING
experiment's lamplight arm (tools/build.py). Every frame from 0 s on is a complete, usable cover."""
import json, os, sys, shutil, subprocess, tempfile, zlib, html as H
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import render as R

VERSION = 'lamplight-2'
SIZES = {'tt': (1080, 1920), 'ig': (1080, 1920), 'pin': (1000, 1500)}
# safe boxes (left, top, right, bottom) for essential text
SAFE = {'tt': (90, 236, 930, 1500), 'ig': (96, 270, 940, 1500), 'pin': (70, 70, 930, 1430)}
COLORS = dict(night='#0F0E1E', text='#F4F0FB', muted='#C2BBD2', ivory='#FFF6E5', cream='#FFEFD9', gold='#FFDA99', gold2='#F3CD95',
              lav='#D2C1FF', dusk='#393240', dusk_ink='#F6EAE1', dusk_muted='#D3C3BF', dusk_date='#F0CE9F',
              cream_paper='#EEE5D0', cream_ink='#382F32', linen='#DFCDB3', grove='#243939')
SCENES = open(os.path.join(HERE, 'scenes.js')).read()


def esc(s): return H.escape(s, quote=True)


def mark(text, key, cls='mk'):
    """Wrap the one gold-marked phrase. key must be an exact substring of text."""
    if not key: return esc(text)
    i = text.find(key)
    if i < 0: raise ValueError(f'mark not found: {key!r} in {text[:60]!r}')
    return esc(text[:i]) + f'<span class={cls} id=mk>{esc(key)}</span>' + esc(text[i + len(key):])


def base_css(W, Hh):
    return R.fonts_css() + f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{Hh}px;overflow:hidden;background:{COLORS['night']}}}
body{{position:relative;font-family:WRInter;color:{COLORS['text']};-webkit-font-smoothing:antialiased}}
svg#scene{{position:absolute;inset:0;width:{W}px;height:{Hh}px}}
.grain{{position:absolute;inset:0;background:url({R.A('textures','grain-dark.webp')});opacity:.18;mix-blend-mode:overlay;pointer-events:none}}
.lbl{{font-family:WRInter;font-weight:600;text-transform:uppercase;letter-spacing:.18em;color:{COLORS['lav']}}}
.lbl.gold{{color:{COLORS['gold']}}}
.serif{{font-family:WRLora}}
.mk{{color:{COLORS['gold']}}}
.wm{{font-family:WRCaveat;font-weight:700;line-height:1;white-space:nowrap;color:{COLORS['text']}}}
.ref{{font-family:WRInter;font-weight:600;letter-spacing:.14em;text-transform:uppercase}}
"""


STROKE = 'M4,26 C40,18 90,14 140,17 S210,24 236,19'  # a hand-drawn underline (First Light), drawn in real pixels


def underline_js():
    return """
function underline(target, color, wpx){ // per line of the marked phrase, measured after fonts load
  const host=document.body, hb=host.getBoundingClientRect(), fs=parseFloat(getComputedStyle(target).fontSize);
  return [...target.getClientRects()].filter(r=>r.width>fs*0.9).map(r=>{
    const s=document.createElementNS('http://www.w3.org/2000/svg','svg'); const w=r.width+10, h=fs*.42;
    s.setAttribute('viewBox',`0 0 ${w} ${h}`); s.style.cssText=`position:absolute;left:${r.left-hb.left-5}px;top:${r.bottom-hb.top-fs*.18}px;width:${w}px;height:${h}px;overflow:visible`;
    const p=document.createElementNS('http://www.w3.org/2000/svg','path');
    p.setAttribute('d',`M3,${h*.62} C${w*.18},${h*.44} ${w*.42},${h*.36} ${w*.6},${h*.42} S${w*.9},${h*.6} ${w-3},${h*.46}`);
    p.setAttribute('fill','none'); p.setAttribute('stroke',color); p.setAttribute('stroke-width',wpx); p.setAttribute('stroke-linecap','round');
    p.setAttribute('pathLength','1'); p.style.strokeDasharray='1'; p.style.strokeDashoffset='1'; s.appendChild(p); host.appendChild(s); return p;});
}"""


def page(W, Hh, css, body, js, fonts=("500 40px WRLora", "italic 40px WRLora", "600 20px WRInter", "700 40px WRCaveat")):
    loads = ','.join(f"'{f}'" for f in fonts)
    return f"""<!doctype html><html><head><meta charset=utf-8><style>{base_css(W, Hh)}{css}</style></head>
<body><svg id=scene viewBox="0 0 {W} {Hh}" preserveAspectRatio="none"></svg>{body}<div class=grain></div>
<script>{SCENES}
{underline_js()}
const W={W},H={Hh}; const ease=x=>x<0?0:x>1?1:x*x*(3-2*x);
window.READY=false;
Promise.all([{loads}].map(f=>document.fonts.load(f))).then(()=>document.fonts.ready).then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))).then(()=>{{
{js}
window.READY=true; renderAt(0);}});
</script></body></html>"""
