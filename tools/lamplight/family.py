"""The Room, version lamplight-2: the templates. Opt-in: used only by a RUNNING experiment's lamplight arm (content/lamplight.md).

Principles:
- Every frame is a complete read. No word fades; motion guides one action (a fine line travels under the phrase to
  reread, a writing line extends as the invitation, snow or rain falls, a window glows). The opening state is the
  final state, so the loop seam is invisible and a paused frame is a full cover.
- Copy budget: about 18-30 essential words per 10-12 s video, timed (tools/lamplight/readtime.py).
- The window belongs to the story: props from the moment (an empty chair and a cup gone cold, keys and a lit
  kitchen before an appointment, a worn bookmark beside a path at dawn), plus weather, season and distance.
- Direction C's editorial type leads; Direction B's Dusk notebook is reserved for the Reflect series.
Templates: tonight (A prayer for tonight), keep (Keep a line), back (Back to the page), reflect (One sentence before
bed), send (Words to send, HELD), and the pins: pin_plan (a plan's first rows), pin_steps, pin_prayer, pin_choose.
"""
import json
from .base import *

FAMILY = 'lamplight'


def P(spec, place, k, d=None):
    v = (spec.get(place) or {}).get(k)
    return v if v is not None else spec.get(k, d)


def arch_box(spec, place, default):
    W, Hh = SIZES[place]
    a = dict(default); a.update(P(spec, place, 'arch', {}) or {})
    w, h = a['w'], a['h']; x = a.get('x', (W - w) // 2); y = a['y']
    return x, y, w, h


def roomjs(box, spec, place):
    x, y, w, h = box
    if spec.get('noarch'):  # the large-type comparison: the same wall and light, no window
        return ("const svg=document.getElementById('scene'); const O={props:[]}; const defs=el('defs',{},svg);"
                "el('rect',{x:0,y:0,width:W,height:H,fill:lin(defs,[[0,'#14122A'],[.5,'#100E21'],[1,'#0C0B19']])},svg);"
                "el('ellipse',{cx:W*.5,cy:H*.18,rx:W*.8,ry:H*.25,fill:rad(defs,[[0,'#FFDA99',.08],[1,'#FFDA99',0]])},svg);"
                "const S={}; const steam=null;\n")
    o = dict(seed=spec.get('seed', 7), time=spec.get('time', 'dusk'), kind=spec.get('scene', 'lake'), horizon=spec.get('horizon', .64),
             props=spec.get('props', []), weather=spec.get('weather'), houses=spec.get('houses'), trees=spec.get('trees'), moonX=spec.get('moonX'))
    o = {k: v for k, v in o.items() if v is not None}
    return (f"const svg=document.getElementById('scene'); const O={json.dumps(o)}; const S=room(svg,W,H,{{x:{x},y:{y},w:{w},h:{h}}},O);\n"
            f"const D2=el('defs',{{}},svg); props2(svg,D2,{{x:{x},y:{y},w:{w},h:{h}}},S.sill,O,W,H);\n"
            "const steam=O._cup?el('path',{fill:'none',stroke:'#F4F0FB','stroke-width':3,'stroke-linecap':'round',opacity:.18},svg):null;\n")


def tick(box, T):
    x, y, w, h = box
    return f"""const w=2*Math.PI*t/{T};
  (S.shimmer||[]).forEach(s=>{{const k=.5+.5*Math.sin(w*s.sp+s.ph); s.el.setAttribute('opacity',(s.a*(.3+.7*k)).toFixed(3)); s.el.setAttribute('x',(s.x-s.len/2+Math.sin(w+s.ph)*s.dx).toFixed(1));}});
  if(S.mist) S.mist.setAttribute('cx',({x}+{w}*.5+Math.sin(w)*22).toFixed(1));
  if(S.rays) S.rays.setAttribute('opacity',(.7+.3*Math.sin(w)).toFixed(3));
  weatherTick(S,t,{T});
  if(steam) steam.setAttribute('d',steamPath(O._cup[0],O._cup[1],t,{T}));"""


def travel_js(T, start=.5, dur=1.3, out=.7, color=None):
    """A fine line travels under the marked phrase once, holds through the read, and retracts before the loop."""
    c = color or COLORS['gold']
    return f"""const mkEl=document.getElementById('mk'); const ULS=mkEl?underline(mkEl,'{c}',4.5):[];
function travel(t){{ const n=ULS.length||1; ULS.forEach((p,i)=>{{const a={start}+i*{dur}/n; const draw=ease((t-a)/({dur}/n)), back=ease((t-({T}-{out}))/{out});
  p.style.strokeDashoffset=(1-draw+back).toFixed(3);}}); }}"""


def wm(place, B):
    L = SAFE[place][0]
    return f".wmw{{position:absolute;left:{L + 6}px;top:{B - 58}px;font-size:{46 if place != 'pin' else 40}px;opacity:.88}}"


def fit(block, body, limit, start, minimum, step=2):
    return f"""const _b=document.querySelector('{block}'), _bd=document.querySelector('{body}'); let f={start};
while(_b.getBoundingClientRect().bottom>{limit} && f>{minimum}){{f-=2; _bd.style.fontSize=f+'px';}} window.FIT=f;"""


# ---------------- tonight: A prayer for tonight ----------------
def tonight(spec, place):
    T = spec.get('seconds', 11)
    W, Hh = SIZES[place]; L, Tp, Rr, B = SAFE[place]
    box = arch_box(spec, place, {'w': 600 if place == 'tt' else 720, 'h': 400 if place == 'tt' else 360, 'y': 250 if place == 'tt' else 270})
    fs = P(spec, place, 'fs', 50); top = box[1] + box[3] + 66
    peak = spec.get('peak')
    css = f"""
#txt{{position:absolute;left:{L + 6}px;width:{Rr - L - 12}px;top:{top}px}}
.lbl{{font-size:27px;display:block}}
.moment{{font-family:WRLora;font-weight:500;font-size:{P(spec, place, 'mfs', 68)}px;line-height:1.1;letter-spacing:-.03em;color:{COLORS['ivory']};margin-top:16px;text-wrap:balance}}
.body{{font-family:WRLora;font-size:{fs}px;line-height:1.34;color:{COLORS['text']};margin-top:26px;letter-spacing:-.01em;text-wrap:pretty}}
.peak{{font-family:WRLora;font-weight:500;font-size:{P(spec, place, 'pfs', 80)}px;line-height:1.08;letter-spacing:-.03em;color:{COLORS['ivory']};margin-top:30px}}
.peak .mk{{color:{COLORS['ivory']}}}
.keep{{margin-top:34px;border-top:1.5px solid rgba(255,218,153,.26);padding-top:22px}}
.keep .q{{font-family:WRLora;font-style:italic;font-size:{P(spec, place, 'qfs', 40)}px;line-height:1.32;color:{COLORS['text']};display:block;text-wrap:pretty}}
.keep .ref{{display:block;margin-top:12px;font-size:25px;color:{COLORS['gold']}}}
{wm(place, B)}"""
    moment = P(spec, place, 'moment')
    if peak:
        body_html = f"<p class=body>{esc(spec['body'])}</p><p class=peak><span class=mk id=mk>{esc(peak)}</span></p>"
    else:
        body_html = f"<p class=body>{mark(spec['body'], spec.get('mark'))}</p>"
    html = f"""<div id=txt><span class=lbl>{esc(P(spec, place, 'label'))}</span>{f'<p class=moment>{esc(moment)}</p>' if moment else ''}
{body_html}<div class=keep><span class=q>{esc(spec['scripture'])}</span><span class=ref>{esc(spec['ref'])}</span></div></div><span class="wm wmw">Worship Room</span>"""
    js = roomjs(box, spec, place) + fit('#txt', '.body', B - 80, fs, 40) + travel_js(T) + f"""
window.renderAt=function(t){{ {tick(box, T)} travel(t); }};"""
    return page(W, Hh, css, html, js)


# ---------------- keep: Keep a line ----------------
def keep(spec, place):
    T = spec.get('seconds', 10)
    W, Hh = SIZES[place]; L, Tp, Rr, B = SAFE[place]
    side = place == 'ig'
    box = arch_box(spec, place, {'w': 470, 'h': 400, 'y': 250} if not side else {'w': 380, 'h': 470, 'y': 282, 'x': L + 6})
    vfs = P(spec, place, 'vfs', 88)
    top = box[1] + box[3] + 76 if not side else box[1] + box[3] + 70
    css = f"""
#txt{{position:absolute;left:{L + 6}px;width:{Rr - L - 12}px;top:{top}px}}
.lbl{{font-size:27px;display:block}}
.verse{{font-family:WRLora;font-size:{vfs}px;line-height:1.14;letter-spacing:-.025em;color:{COLORS['ivory']};margin-top:22px;text-wrap:balance}}
.verse .mk{{color:{COLORS['ivory']}}}
.ref{{display:block;margin-top:28px;font-size:28px;color:{COLORS['gold']}}}
.how{{font-family:WRLora;font-style:italic;font-size:38px;line-height:1.35;color:{COLORS['muted']};margin-top:30px;max-width:820px;text-wrap:balance}}
#side{{position:absolute;left:{box[0] + box[2] + 44}px;width:{Rr - box[0] - box[2] - 50}px;top:{box[1] + 40}px}}
#side .lbl{{margin-bottom:16px}} #side .moment{{font-family:WRLora;font-weight:500;font-size:52px;line-height:1.12;letter-spacing:-.025em;color:{COLORS['ivory']};text-wrap:balance}}
{wm(place, B)}"""
    lbl = esc(P(spec, place, 'label')); mom = P(spec, place, 'moment')
    head = f"<div id=side><span class=lbl>{lbl}</span><p class=moment>{esc(mom)}</p></div>" if side else ''
    html = f"""{head}<div id=txt>{'' if side else f'<span class=lbl>{lbl}</span>'}<p class=verse>{mark(spec['verse'], spec.get('mark'))}</p><span class=ref>{esc(spec['ref'])}</span>
<p class=how>{esc(P(spec, place, 'how'))}</p></div><span class="wm wmw">Worship Room</span>"""
    js = roomjs(box, spec, place) + fit('#txt', '.verse', B - 80, vfs, 56) + travel_js(T, start=.6, dur=1.6, color=COLORS['gold']) + f"""
window.renderAt=function(t){{ {tick(box, T)} travel(t); }};"""
    return page(W, Hh, css, html, js)


# ---------------- back: Back to the page (text first, the window below) ----------------
def back(spec, place):
    T = spec.get('seconds', 11)
    W, Hh = SIZES[place]; L, Tp, Rr, B = SAFE[place]
    box = arch_box(spec, place, {'w': 620, 'h': 360, 'y': 900})
    css = f"""
#c{{position:absolute;left:{L + 6}px;width:{Rr - L - 12}px;top:{Tp + 30}px}}
.lbl{{font-size:27px;display:block}}
h1{{font-family:WRLora;font-weight:500;font-size:{P(spec, place, 'hfs', 124)}px;line-height:1;letter-spacing:-.04em;color:{COLORS['ivory']};margin-top:18px}}
h1 em{{font-style:italic;color:{COLORS['gold']}}}
.line{{font-family:WRLora;font-size:52px;line-height:1.26;color:{COLORS['text']};margin-top:30px;letter-spacing:-.012em;text-wrap:pretty}}
.next{{margin-top:34px;display:grid;grid-template-columns:auto 1fr;column-gap:20px;align-items:baseline;border-top:1.5px solid rgba(255,218,153,.26);padding-top:22px}}
.next .k{{font-size:23px;color:{COLORS['gold']}}}
.next .v{{font-family:WRLora;font-style:italic;font-size:44px;line-height:1.28;color:{COLORS['ivory']}}}
.next .v .mk{{color:{COLORS['ivory']}}}
{wm(place, B)}"""
    head = esc(P(spec, place, 'head')); he = P(spec, place, 'head_em')
    if he: head = head.replace(esc(he), f"<em>{esc(he)}</em>")
    html = f"""<div id=c><span class=lbl>{esc(P(spec, place, 'label'))}</span><h1>{head}</h1><p class=line>{esc(spec['line'])}</p>
<div class=next><span class='lbl k'>{esc(spec.get('next_label', 'Next'))}</span><span class=v>{mark(spec['next'], spec.get('mark'))}</span></div></div><span class="wm wmw">Worship Room</span>"""
    js = roomjs(box, spec, place) + f"""
const c=document.getElementById('c'); const lim={box[1] - 70}; let f=52; while(c.getBoundingClientRect().bottom>lim && f>42){{f-=2; c.querySelector('.line').style.fontSize=f+'px';}} window.FIT=f;
""" + travel_js(T, start=.7, dur=1.4) + f"""
window.renderAt=function(t){{ {tick(box, T)} travel(t); }};"""
    return page(W, Hh, css, html, js)


# ---------------- reflect: One sentence before bed (the Dusk notebook) ----------------
def reflect(spec, place):
    T = spec.get('seconds', 11)
    W, Hh = SIZES[place]; L, Tp, Rr, B = SAFE[place]
    box = arch_box(spec, place, {'w': 270, 'h': 270, 'y': Tp + 6, 'x': L + 6 if place == 'tt' else Rr - 276})
    px0, pw = 66, W - 132; py0 = box[1] + box[3] + 58; ph = P(spec, place, 'page_h', B - 70 - py0)
    lblx = box[0] + box[2] + 36 if place == 'tt' else L + 6
    lblw = (Rr - box[0] - box[2] - 40) if place == 'tt' else box[0] - L - 40
    big = P(spec, place, 'big'); bfs = P(spec, place, 'bfs', 84)
    css = f"""
.lblw{{position:absolute;left:{lblx}px;top:{box[1] + 26}px;width:{lblw}px}}
.lblw .lbl{{font-size:27px;display:block}}
.lblw h1{{font-family:WRLora;font-weight:500;font-size:{P(spec, place, 'hfs', 58)}px;line-height:1.08;letter-spacing:-.03em;color:{COLORS['ivory']};margin-top:14px;text-wrap:balance}}
#pg{{position:absolute;left:{px0}px;top:{py0}px;width:{pw}px;height:{ph}px;border-radius:14px;background:#393240;box-shadow:0 36px 80px rgba(0,0,0,.55);transform:rotate(-.8deg);overflow:hidden}}
#pg:before{{content:'';position:absolute;inset:0;background:url({R.A('textures', 'grain-paper.webp')});opacity:.2;mix-blend-mode:overlay}}
.rules{{position:absolute;left:58px;right:48px;top:0;bottom:0;background:repeating-linear-gradient(180deg,transparent 0,transparent 86px,rgba(246,234,225,.09) 86px,rgba(246,234,225,.09) 88px);background-position:0 50px}}
.stitch{{position:absolute;left:30px;top:26px;bottom:26px;border-left:2px dashed rgba(240,206,159,.22)}}
.ribbon{{position:absolute;top:-6px;right:106px;width:22px;height:230px;background:linear-gradient(90deg,#8E3B36,#B5544A 45%,#8E3B36);clip-path:polygon(0 0,100% 0,100% 100%,50% 88%,0 100%)}}
#in{{position:absolute;left:74px;right:120px;top:70px;color:#F6EAE1}}
.date{{font-family:WRInter;font-weight:600;letter-spacing:.18em;text-transform:uppercase;font-size:24px;color:#F0CE9F;opacity:.9}}
.big{{font-family:WRLora;font-style:{P(spec, place, 'bstyle', 'italic')};font-size:{bfs}px;line-height:1.16;letter-spacing:-.02em;color:{P(spec, place, 'bcolor', '#F0CE9F')};margin-top:30px;text-wrap:balance}}
.wline{{height:3px;background:#F0CE9F;opacity:.6;border-radius:2px;width:0;margin-top:26px}}
.blank{{height:2px;background:rgba(246,234,225,.0);margin-top:80px}}
.small{{font-family:WRLora;font-style:italic;font-size:{P(spec, place, 'sfs', 38)}px;line-height:1.34;color:#D3C3BF;margin-top:44px;text-wrap:pretty}}
.keep{{position:absolute;left:74px;right:220px;bottom:48px;font-family:WRLora;font-style:italic;font-size:34px;line-height:1.32;color:#F6EAE1}}
.keep .ref{{display:block;font-style:normal;margin-top:8px;font-size:23px;color:#F0CE9F}}
{wm(place, B)}"""
    html = f"""<div class=lblw><span class=lbl>{esc(P(spec, place, 'label'))}</span><h1>{esc(P(spec, place, 'head'))}</h1></div>
<div id=pg><div class=rules></div><div class=stitch></div><div class=ribbon></div><svg id=pgart width={pw} height={ph} style="position:absolute;inset:0"></svg>
<div id=in><span class=date>{esc(P(spec, place, 'date', ''))}</span><p class=big>{esc(big)}</p><div class=wline id=wl></div>
<p class=small>{esc(P(spec, place, 'small', ''))}</p></div>
{f"<div class=keep>{esc(spec['scripture'])}<span class=ref>{esc(spec['ref'])}</span></div>" if spec.get('scripture') else ''}</div><span class="wm wmw">Worship Room</span>"""
    js = roomjs(box, spec, place) + f"""
sprig(document.getElementById('pgart'),{pw - 118},{ph - 36},1.0,-26,{spec.get('seed', 7)});
const wl=document.getElementById('wl'); const full=document.getElementById('in').getBoundingClientRect().width-10;
const _in=document.getElementById('in'), _kp=document.querySelector('.keep'); let f={bfs};
while(_kp && _in.getBoundingClientRect().bottom>_kp.getBoundingClientRect().top-30 && f>56){{f-=2; document.querySelector('.big').style.fontSize=f+'px';}} window.FIT=f;
window.renderAt=function(t){{ {tick(box, T)}
  // the empty line is the invitation: a short stub at frame 0, it extends across the page, then returns before the loop
  const k=ease((t-.4)/2.6)*(1-ease((t-({T}-.9))/.9)); wl.style.width=(full*(.18+.82*k)).toFixed(1)+'px';
}};"""
    return page(W, Hh, css, html, js)


# ---------------- send: Words to send (HELD for the sendable experiment) ----------------
def send(spec, place):
    T = spec.get('seconds', 11)
    W, Hh = SIZES[place]; L, Tp, Rr, B = SAFE[place]
    box = arch_box(spec, place, {'w': 780, 'h': 380, 'y': 270})
    top = box[1] + box[3] + 66
    css = f"""
#txt{{position:absolute;left:{L + 6}px;width:{Rr - L - 12}px;top:{top}px}}
.lbl{{font-size:27px;display:block}}
.for{{font-family:WRLora;font-weight:500;font-size:66px;line-height:1.1;letter-spacing:-.028em;color:{COLORS['ivory']};margin-top:14px;text-wrap:balance}}
.bless{{font-family:WRLora;font-size:50px;line-height:1.36;color:{COLORS['text']};margin-top:30px;text-wrap:pretty}}
.bless .mk{{color:{COLORS['gold']}}}
.ref{{display:block;margin-top:22px;font-size:26px;color:{COLORS['gold']}}}
{wm(place, B)}"""
    html = f"""<div id=txt><span class=lbl>{esc(P(spec, place, 'label'))}</span><p class=for>{esc(P(spec, place, 'moment'))}</p>
<p class=bless>{mark(spec['body'], spec.get('mark'))}</p><span class=ref>{esc(spec['ref'])}</span></div><span class="wm wmw">Worship Room</span>"""
    js = roomjs(box, spec, place) + fit('#txt', '.bless', B - 80, 50, 40) + travel_js(T, start=.8, dur=1.2) + f"""
window.renderAt=function(t){{ {tick(box, T)} travel(t); }};"""
    return page(W, Hh, css, html, js)


# ---------------- Pinterest: light paper, the whole useful thing at 1000x1500 ----------------
PAPERS = {'cream': ('#EEE5D0', '#2E2629', '#5A4D49', '#7A4E14'), 'linen': ('#E6D7C0', '#2E2629', '#54453B', '#764B12')}


def pin_shell(spec, inner_css, inner_html, arch=True):
    W, Hh = SIZES['pin']; p = spec.get('pin', {})
    pc = PAPERS[p.get('paper', 'cream')]
    aw, ah = p.get('aw', 230), p.get('ah', 214); ax, ay = W - 78 - aw - 6, 96
    hw = (ax - 78 - 30) if arch else (W - 156)
    css = f"""
html,body{{background:{pc[0]}}}
#paper{{position:absolute;inset:0;background:{pc[0]}}}
#paper:before{{content:'';position:absolute;inset:0;background:url({R.A('textures', 'grain-paper.webp')});opacity:.45;mix-blend-mode:multiply}}
.grain{{display:none}} svg#scene{{z-index:1}}
#pin{{position:absolute;left:78px;right:78px;top:96px;bottom:66px;z-index:2;color:{pc[1]}}}
.lbl{{color:{pc[3]};font-size:23px;display:block}}
h1{{font-family:WRLora;font-weight:500;font-size:{p.get('hfs', 78)}px;line-height:1.04;letter-spacing:-.03em;margin-top:18px;width:{hw}px;text-wrap:balance}}
h1 em{{font-style:italic;color:{pc[3]}}}
.sub{{font-family:WRLora;font-style:italic;font-size:{p.get('sfs', 36)}px;line-height:1.34;color:{pc[2]};margin-top:18px;width:{hw}px;text-wrap:pretty}}
.foot{{position:absolute;left:0;right:0;bottom:0;display:flex;justify-content:space-between;align-items:flex-end;border-top:1.5px solid rgba(46,38,41,.2);padding-top:16px}}
.foot .go{{font-family:WRInter;font-size:24px;line-height:1.35;color:{pc[2]}}} .foot .go b{{color:{pc[1]};font-weight:600}}
.foot .wm{{color:#2A2240;font-size:42px}}
{inner_css}"""
    head = esc(p['head']); he = p.get('head_em')
    if he: head = head.replace(esc(he), f"<em>{esc(he)}</em>")
    html = f"""<div id=paper></div><div id=pin><span class=lbl>{esc(p['label'])}</span><h1>{head}</h1>{f"<p class=sub>{esc(p['sub'])}</p>" if p.get('sub') else ''}
{inner_html}<div class=foot><span class=go>{esc(p.get('go_note', 'Free guide at worshiproom.com'))}<br><b>{esc(spec['go_deeper'])}</b></span><span class=wm>Worship Room</span></div></div>"""
    o = dict(seed=spec.get('seed', 7), time=spec.get('time', 'dawn'), kind=spec.get('scene', 'path'), horizon=spec.get('horizon', .62), props=[], weather=spec.get('weather'))
    o = {k: v for k, v in o.items() if v is not None}
    js = (f"""const svg=document.getElementById('scene'); const O={json.dumps(o)};
const defs=el('defs',{{}},svg); const clip=el('clipPath',{{id:'pa'}},defs); el('path',{{d:archPath({ax},{ay},{aw},{ah})}},clip);
el('path',{{d:archPath({ax - 10},{ay - 10},{aw + 20},{ah + 12}),fill:'#2A2240',opacity:.92}},svg);
const vg=el('g',{{'clip-path':'url(#pa)'}},svg); const S=landscape(vg,defs,{{x:{ax},y:{ay},w:{aw},h:{ah}}},O); weatherTick(S,0,10);
el('rect',{{x:{ax - 22},y:{ay + ah},width:{aw + 44},height:12,rx:3,fill:'#2A2240'}},svg);""" if arch else "")
    guard = """
const _foot=document.querySelector('.foot'); const _sh=[...document.querySelectorAll('#pin .d,#pin .dd,#pin .f,#pin .note,#pin .sub,#pin .q,#pin .pr,#pin .row')];
const _last=()=>Math.max(...[...document.querySelectorAll('#pin > *:not(.foot)')].map(e=>e.getBoundingClientRect().bottom)); let _k=0;
while(_last()>_foot.getBoundingClientRect().top-18 && _k<14){ _sh.forEach(e=>{const fs=parseFloat(getComputedStyle(e).fontSize); e.style.fontSize=(fs*.97)+'px';}); _k++; }
window.FIT=_k; window.OVERLAP=_last()>_foot.getBoundingClientRect().top-18;"""
    return W, Hh, css, html, js + guard + "\nwindow.renderAt=function(t){};"


def pin_plan(spec):
    p = spec['pin']; pc = PAPERS[p.get('paper', 'cream')]
    cols = p['cols']; rows = p['rows']; hi = p.get('highlight', [])
    tmpl = p.get('grid', '84px 1fr 1.25fr 40px')
    rh = ''.join(f"<div class='row{' hi' if i in hi else ''}{' gap' if r[0] == '…' else ''}'>" + ''.join(f"<span class=c{j}>{esc(v)}</span>" for j, v in enumerate(r)) + ("<span class=box></span>" if r[0] != '…' else '<span></span>') + "</div>" for i, r in enumerate(rows))
    hdr = "<div class='row h'>" + ''.join(f"<span>{esc(c)}</span>" for c in cols) + "<span></span></div>"
    css = f""".tbl{{margin-top:{p.get('tbl_top', 40)}px;border-top:1.5px solid rgba(46,38,41,.25)}}
.row{{display:grid;grid-template-columns:{tmpl};align-items:center;column-gap:16px;padding:{p.get('rpad', 17)}px 0;border-bottom:1px solid rgba(46,38,41,.14);font-family:WRLora;font-size:{p.get('rfs', 39)}px;color:{pc[1]}}}
.row .c0{{font-family:WRInter;font-weight:600;font-size:23px;letter-spacing:.1em;color:{pc[3]}}}
.row .box{{width:30px;height:30px;border:2px solid rgba(46,38,41,.5);border-radius:6px}}
.row.h{{font-family:WRInter;font-weight:600;font-size:19px;letter-spacing:.14em;text-transform:uppercase;color:{pc[2]};padding:10px 0}}
.row.hi{{background:rgba(255,218,153,.38);margin:0 -14px;padding-left:14px;padding-right:14px;border-radius:8px;border-bottom-color:transparent}}
.row.hi span:not(.c0){{font-weight:500}}
.row.gap{{padding:6px 0;color:{pc[2]};font-size:30px}}
.note{{margin-top:{p.get('note_top', 30)}px;font-family:WRLora;font-style:italic;font-size:{p.get('nfs', 34)}px;line-height:1.34;color:{pc[2]};text-wrap:pretty}}
.note b{{font-style:normal;font-weight:500;color:{pc[1]}}}"""
    notes = ''.join(f"<p class=note>{esc(n)}</p>" for n in p.get('notes', []))
    return page(*pin_shell(spec, css, f"<div class=tbl>{hdr}{rh}</div>{notes}"))


def pin_steps(spec):
    p = spec['pin']; pc = PAPERS[p.get('paper', 'cream')]
    css = f""".sample{{margin-top:34px;background:#FBF6EA;border-radius:14px;box-shadow:0 10px 26px rgba(46,38,41,.14);padding:30px 40px 34px;transform:rotate(-.6deg)}}
.sample .k{{font-family:WRInter;font-weight:600;font-size:20px;letter-spacing:.16em;text-transform:uppercase;color:{pc[3]}}}
.sample .s{{font-family:WRLora;font-style:italic;font-size:{p.get('ssfs', 74)}px;line-height:1.12;color:#2A2240;margin-top:10px}}
.sample .ln{{height:2px;background:rgba(46,38,41,.28);margin-top:30px}} .sample .ln+.ln{{margin-top:44px}}
.stp{{display:grid;grid-template-columns:62px 1fr;column-gap:20px;margin-top:{p.get('gap', 26)}px}}
.stp .n{{width:58px;height:58px;border-radius:50%;border:2px solid rgba(122,78,20,.6);display:flex;align-items:center;justify-content:center;font-family:WRLora;font-style:italic;font-size:32px;color:{pc[3]}}}
.stp .t{{font-family:WRLora;font-size:{p.get('tfs', 42)}px;line-height:1.16;color:{pc[1]};padding-top:4px}}
.stp .dd{{display:block;font-family:WRInter;font-size:{p.get('dfs', 30)}px;line-height:1.38;color:{pc[2]};margin-top:6px}}"""
    sample = f"<div class=sample><span class=k>{esc(p['sample_label'])}</span><p class=s>{esc(p['sample'])}</p><div class=ln></div><div class=ln></div></div>" if p.get('sample') else ''
    stops = ''.join(f"<div class=stp><span class=n>{i + 1}</span><span class=t>{esc(x['t'])}<span class=dd>{esc(x['d'])}</span></span></div>" for i, x in enumerate(p['stops']))
    return page(*pin_shell(spec, css, sample + stops))


def pin_prayer(spec):
    p = spec['pin']; pc = PAPERS[p.get('paper', 'linen')]
    css = f""".k{{display:block;margin-top:{p.get('ktop', 46)}px}}
.pr{{margin-top:14px;font-family:WRLora;font-size:{p.get('pfs', 46)}px;line-height:1.44;color:{pc[1]};text-wrap:pretty}} .pr .mk{{color:{pc[3]};font-style:italic}}
.sc{{margin-top:40px;border-left:4px solid rgba(122,78,20,.45);padding:6px 0 6px 26px}}
.sc .q{{display:block;font-family:WRLora;font-style:italic;font-size:{p.get('qfs', 36)}px;line-height:1.36;color:{pc[2]}}}
.sc .ref{{display:block;margin-top:12px;font-family:WRInter;font-weight:600;letter-spacing:.12em;text-transform:uppercase;font-size:26px;color:{pc[3]}}}"""
    inner = (f"<span class='lbl k'>{esc(p.get('pray_label', 'Pray'))}</span><p class=pr>{mark(spec['body'], spec.get('mark'))}</p>"
             f"<div class=sc><span class=lbl>{esc(p.get('scripture_label', 'Scripture to keep'))}</span><span class=q style='margin-top:10px'>{esc(spec['scripture'])}</span><span class=ref>{esc(spec['ref'])}</span></div>")
    return page(*pin_shell(spec, css, inner))


def pin_choose(spec):
    p = spec['pin']; pc = PAPERS[p.get('paper', 'cream')]
    css = f""".ch{{margin-top:{p.get('gap', 24)}px;border:1.5px solid rgba(46,38,41,.2);border-radius:14px;padding:22px 28px 24px;background:rgba(251,246,234,.55)}}
.ch:first-of-type{{margin-top:36px}}
.ch .t{{font-family:WRLora;font-weight:500;font-size:{p.get('tfs', 44)}px;line-height:1.1;color:{pc[1]}}}
.ch .d{{font-family:WRInter;font-size:{p.get('dfs', 28)}px;line-height:1.38;color:{pc[2]};margin-top:8px}}
.ch .f{{display:block;font-family:WRLora;font-style:italic;font-size:{p.get('ffs', 32)}px;line-height:1.3;color:{pc[3]};margin-top:10px}}
.note{{margin-top:26px;font-family:WRLora;font-style:italic;font-size:34px;line-height:1.34;color:{pc[2]};text-wrap:pretty}}"""
    inner = ''.join(f"<div class=ch><div class=t>{esc(c['t'])}</div><div class=d>{esc(c['d'])}</div><span class=f>{esc(c['f'])}</span></div>" for c in p['choices'])
    inner += f"<p class=note>{esc(p['note'])}</p>" if p.get('note') else ''
    return page(*pin_shell(spec, css, inner))


TEMPLATE_FN = {'tonight': tonight, 'keep': keep, 'back': back, 'reflect': reflect, 'send': send,
               'pin_plan': pin_plan, 'pin_steps': pin_steps, 'pin_prayer': pin_prayer, 'pin_choose': pin_choose}


def build(spec, place):
    fn = TEMPLATE_FN[spec['template']]
    return fn(spec) if spec['template'].startswith('pin_') else fn(spec, place)
