"""Format lab: new format families, rendered as prototypes before any of them enters a pack as an experiment.

    python3 tools/lab.py <spec.json> <out_dir>

Every family keeps the brand's pieces (galaxy, Lora with one italic emphasis, First Light ink, parchment, tracked labels,
script wordmark) and changes composition, hierarchy and motion. Families:
  cinematic  Scripture typography: the verse set large on the night sky, no card; one phrase in warm First Light;
             a single slow sweep of light crosses the text. Readable on frame 0.
  memorize   A memorization aid, never a test: the verse on the card; a few words soften to faint ink one at a time,
             then all return. Label says "say it along". No scores, no "can you remember".
  plan       Reading-plan preview: the first week of a plan as a ledger on parchment; each day gets a hand-inked tick.
Spec: {"family": ..., "id": ..., "seconds": 9, "music": "D|F|G", ...family fields}. Text must come from guides/WEB.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R, formats as F

W, H = 1080, 1920


def page(css, body, js):
    return f"""<!doctype html><html><head><meta charset=utf-8><style>{R.fonts_css()}{R.BASE_CSS.replace('TEX', R.tex())}
:root{{--w:{W}px;--h:{H}px}}
#scrim{{position:absolute;inset:0;background:radial-gradient(ellipse 90% 50% at 50% 50%,rgba(8,5,26,.55),rgba(8,5,26,0) 75%)}}
#wrap{{position:absolute;left:96px;right:150px;top:236px;bottom:420px;display:flex;flex-direction:column}}
.foot{{display:flex;align-items:flex-end;justify-content:space-between;gap:18px}}
.deeper{{font-size:38px;line-height:1.3}}.wordmark{{font-size:66px;white-space:nowrap}}
{css}</style></head><body><div id=scrim></div><div id=wrap>{body}</div>
<script>const ease=x=>x<0?0:x>1?1:x*x*(3-2*x);{js}
const e=document.getElementById('emw');if(e)e.insertAdjacentHTML('beforeend',`{R.svg(R.STROKE_UNDER,'ink--night','id=hl')}`);
renderAt(0);window.UL_LINES=0;</script></body></html>"""


def foot(spec):
    return f"<div class=foot><p class=deeper>Go deeper: <b>{R.esc(spec['go_deeper'])}{R.svg(R.STROKE_LINK,'ink--night')}</b></p><span class=wordmark>Worship Room</span></div>"


def cinematic(spec):
    pre, key, post = F.split_key(spec)
    css = """#mid{flex:1;display:flex;flex-direction:column;justify-content:center}
.v{font-family:WRLora;font-size:104px;line-height:1.12;color:#F2EDF8;letter-spacing:-.015em;text-wrap:balance}
.v .k{font-style:italic;color:#FFE3B5;text-shadow:0 0 18px rgba(255,200,130,.45),0 0 42px rgba(255,180,110,.25)}
.ref{margin-top:44px;font-size:30px;color:#DDB872!important;opacity:1}
#sweep{position:absolute;inset:-30% -60%;background:linear-gradient(100deg,rgba(255,233,199,0) 42%,rgba(255,233,199,.13) 50%,rgba(255,233,199,0) 58%);mix-blend-mode:screen;pointer-events:none;
 -webkit-mask-image:radial-gradient(ellipse 45% 40% at 50% 50%,#000 55%,transparent 100%);mask-image:radial-gradient(ellipse 45% 40% at 50% 50%,#000 55%,transparent 100%)}"""
    body = f"""<span class='lbl lav' style='font-size:27px'>{R.esc(spec['kicker'])}</span>
<div id=mid><div id=vb style='position:relative'><p class=v>“{R.esc(pre)}<span class=k>{R.esc(key)}</span>{R.esc(post)}”</p><div id=sweep></div></div>
<p class='lbl gold ref'>{R.esc(spec['ref'])}</p></div>{foot(spec)}"""
    js = f"""const T={spec.get('seconds', 9)};window.renderAt=function(t){{
 document.getElementById('sweep').style.transform='translateX('+(-60+120*ease(t/T))+'%)';
 document.getElementById('vb').style.transform='scale('+(1+0.02*Math.sin(Math.PI*t/T)).toFixed(4)+')';}};"""
    return page(css, body, js)


def memorize(spec):
    words = spec['quote'].split()
    soft = spec['soften']  # indexes of words that soften (never the first word, never the reference)
    spans = ''.join(f"<span class=w id=w{i}>{R.esc(w)}</span> " for i, w in enumerate(words))
    css = """#top h1{font-size:80px;line-height:1.05}#mid{flex:1;display:flex;align-items:center}
.leafwrap{width:100%;transform:rotate(-1.4deg)}.leaf{padding:66px 66px 60px}
.verse{font-size:84px;line-height:1.3}.w{display:inline-block;position:relative}
.w .ln{position:absolute;left:0;right:0;bottom:.18em;height:3px;background:#8A5A14;opacity:0;border-radius:2px}
.ref{font-size:28px;margin-top:30px}.leaf svg.lm{width:58px;height:15px;display:block;margin-bottom:22px}
.tip{font-family:WRLora;font-style:italic;font-size:36px;color:rgba(242,237,248,.86);margin-top:22px}"""
    body = f"""<div id=top><span class='lbl lav' style='display:block;font-size:27px;margin-bottom:24px'>{R.esc(spec['kicker'])}</span>
<h1 class=display>{R.em_html(spec['head'], spec['head_em'])}</h1><p class=tip>{R.esc(spec['tip'])}</p></div>
<div id=mid><div style='width:100%'><div class=leafwrap><div class=leaf-back style="clip-path:{R.DECKLE_BACK}"></div>
<div class=leaf style="clip-path:{R.DECKLE_LEAF}">{R.svg(R.STROKE_LEAF,'ink--paper lm')}<p class=verse>“{spans.strip()}”</p>
<p class=ref>{R.esc(spec['ref'])}</p></div></div></div></div>{foot(spec)}"""
    js = f"""const S={json.dumps(soft)},T={spec.get('seconds', 9)};
S.forEach(i=>{{const w=document.getElementById('w'+i);w.insertAdjacentHTML('beforeend','<span class=ln></span>')}});
window.renderAt=function(t){{S.forEach((i,n)=>{{const a=2.2+n*0.55, back=T-1.6;
 const o=t<back?1-0.88*ease((t-a)/0.5):0.12+0.88*ease((t-back)/0.6);
 const w=document.getElementById('w'+i);w.style.opacity=o.toFixed(3);w.querySelector('.ln').style.opacity=((1-o)*0.9/0.88).toFixed(3);}});}};"""
    return page(css, body, js)


def plan(spec):
    rows = ''.join(f"<div class=row id=r{i}><span class=d>Day {d}</span><span class=rd>{R.esc(r)}</span><svg class=tick viewBox='0 0 40 30'><path d='M4 16 L15 26 L36 4' pathLength='1'/></svg></div>"
                   for i, (d, r) in enumerate(spec['days']))
    css = """#top h1{font-size:80px;line-height:1.05}#mid{flex:1;display:flex;align-items:center}
.leafwrap{width:100%;transform:rotate(-1.2deg)}.leaf{padding:56px 60px 50px}
.row{display:grid;grid-template-columns:150px 1fr 44px;align-items:center;padding:15px 0;border-bottom:1px solid rgba(99,64,13,.18)}
.row:last-child{border-bottom:0}.d{font-family:WRInter;font-weight:600;letter-spacing:.16em;text-transform:uppercase;font-size:22px;color:#8A5A14}
.rd{font-family:WRLora;font-size:42px;color:#2A1F3A}.tick{width:40px;height:30px}
.tick path{fill:none;stroke:#8A5A14;stroke-width:4;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1}"""
    body = f"""<div id=top><span class='lbl lav' style='display:block;font-size:27px;margin-bottom:24px'>{R.esc(spec['kicker'])}</span>
<h1 class=display>{R.em_html(spec['head'], spec['head_em'])}</h1></div>
<div id=mid><div class=leafwrap><div class=leaf-back style="clip-path:{R.DECKLE_BACK}"></div><div class=leaf style="clip-path:{R.DECKLE_LEAF}">{rows}</div></div></div>{foot(spec)}"""
    js = f"""const N={len(spec['days'])},T={spec.get('seconds', 9)};window.renderAt=function(t){{for(let i=0;i<N;i++){{
 const a=1.0+i*0.8,d=ease((t-a)/0.45),f=1-ease((t-(T-0.7))/0.6);
 document.querySelector('#r'+i+' .tick path').style.strokeDashoffset=(1-d*f).toFixed(3);}}}};"""
    return page(css, body, js)


FAMILIES = {'cinematic': cinematic, 'memorize': memorize, 'plan': plan}

if __name__ == '__main__':
    import music
    from playwright.sync_api import sync_playwright
    specs, out = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = R.launch(p); pg = b.new_page()
        for s in specs:
            F.html = lambda spec, place, s=s: FAMILIES[s['family']](spec)  # reuse formats.render's frame + mux pipeline
            F.render(pg, s, 'tt', out, music)
        b.close()
