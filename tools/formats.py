"""Payoff-first videos (format "payoff"): the verse is readable on frame 0.

One spec renders per placement:
    tt   1080×1920  TikTok. Text kept clear of TikTok's caption/button zones (top 230, bottom 420, right 150).
    ig   1080×1920  Instagram Reel, its own composition: the card sits inside the 3:4 crop Instagram shows in the
                    profile grid (y 240–1680), headline above it smaller, verse larger. A different file from tt.
    pin  1000×1500  Pinterest video pin (2:3).

Motion is deliberately small: the hand-inked First Light underline draws under `key` (per line, so a phrase that
wraps is underlined on each line), a 2.5% push-in, the galaxy drifting. The underline fades out in the last 0.6 s
so the video loops cleanly. No end card: the wordmark and "Go deeper" sit on screen throughout.

Spec fields: id, kicker, head, head_em, quote, key (a substring of quote), ref, verify, go_deeper, music (D/F/G),
seconds (8–12, default 9), bg (galaxy loop start, optional), and optional per-placement overrides
"ig": {"kicker", "head", "head_em"} (an Instagram render must differ from the TikTok one).
"""
import json, os, shutil, subprocess, tempfile, zlib
import render as R

FPS = 30
SIZES = {'tt': (1080, 1920), 'ig': (1080, 1920), 'pin': (1000, 1500)}


def field(spec, place, k):
    return (spec.get(place) or {}).get(k) or spec.get(k)


def split_key(spec):
    q, k = spec['quote'], spec['key']
    i = q.find(k)
    if i < 0: raise ValueError(f"{spec['id']}: key not found in quote")
    return q[:i], k, q[i + len(k):]


def html(spec, place):
    W, H = SIZES[place]
    pre, key, post = split_key(spec)
    kicker, head, head_em = field(spec, place, 'kicker'), field(spec, place, 'head'), field(spec, place, 'head_em')
    total = spec.get('seconds', 9)
    css = R.BASE_CSS.replace('TEX', R.tex())
    # placement geometry: (left, right, top, bottom, head px, verse px, kicker px, foot px, wordmark px)
    G = {'tt': (90, 150, 236, 420, 84, 66, 27, 38, 66),
         'ig': (96, 140, 270, 430, 70, 72, 27, 38, 66),
         'pin': (76, 76, 96, 74, 70, 62, 21, 27, 56)}[place]
    L, Rr, T, B, hp, vp, kp, fp, wp = G
    words = len(spec['quote'].split())  # short verses get bigger type so the card reads at phone size
    vp = round(vp * (1.25 if words <= 10 else 1.12 if words <= 16 else 1.0))
    order = ('<div id=top>{k}{h}</div><div id=mid>{leaf}</div><div class=foot>{foot}</div>')
    kick = f"<span class='lbl lav' style='display:block;font-size:{kp}px;margin-bottom:{int(kp*0.95)}px'>{R.esc(kicker)}</span>"
    headh = f"<h1 class=display>{R.em_html(head, head_em)}</h1>"
    leaf = f"""<div class=leafwrap id=lw><div class=leaf-back style="clip-path:{R.DECKLE_BACK}"></div>
  <div class=leaf id=leaf style="clip-path:{R.DECKLE_LEAF}">{R.svg(R.STROKE_LEAF,'ink--paper lm')}
   <p class=verse><span class=q>“</span>{R.esc(pre)}<span id=key>{R.esc(key)}</span>{R.esc(post)}<span class=q>”</span></p>
   <p class=ref>{R.esc(spec['ref'])}</p></div></div>"""
    foot = f"<p class=deeper>Go deeper: <b>{R.esc(spec['go_deeper'])}{R.svg(R.STROKE_LINK,'ink--night')}</b></p><span class=wordmark>Worship Room</span>"
    body = order.format(k=kick, h=headh, leaf=leaf, foot=foot)
    under = R.STROKE_UNDER
    return f"""<!doctype html><html><head><meta charset=utf-8><style>{R.fonts_css()}{css}
:root{{--w:{W}px;--h:{H}px}}
#scrim{{position:absolute;inset:0;background:radial-gradient(ellipse 85% 45% at 50% 52%,rgba(8,5,26,.5),rgba(8,5,26,0) 72%),
  linear-gradient(180deg,rgba(8,5,26,.45),rgba(8,5,26,0) 30%,rgba(8,5,26,0) 70%,rgba(8,5,26,.55))}}
#wrap{{position:absolute;left:{L}px;right:{Rr}px;top:{T}px;bottom:{B}px;display:flex;flex-direction:column}}
h1.display{{font-size:{hp}px;line-height:1.05}}
#mid{{flex:1;display:flex;align-items:center;justify-content:center;padding:{26 if place != 'pin' else 22}px 0 {60 if place == 'pin' else 26}px}}
.leafwrap{{width:100%;transform:rotate(-1.4deg)}}
.leaf{{position:relative;padding:{64 if place != 'pin' else 56}px {64 if place != 'pin' else 58}px {58 if place != 'pin' else 50}px;display:flex;flex-direction:column;justify-content:center}}
.leaf svg.lm{{width:58px;height:15px;display:block;margin-bottom:22px}}
.verse{{font-size:{spec.get('size', vp)}px;line-height:1.32}}
.ul{{position:absolute;height:.4em;pointer-events:none}}
.ul path{{stroke-dasharray:1;stroke-dashoffset:1;stroke-width:{6 if place != 'pin' else 5};stroke:#8A5A14!important;opacity:.85}}
.ref{{font-size:{max(22, fp - 8)}px;margin-top:28px}}
.foot{{display:flex;align-items:flex-end;justify-content:space-between;gap:18px}}
.deeper{{font-size:{fp}px;line-height:1.3}}
.wordmark{{font-size:{wp}px;white-space:nowrap}}
#emw{{position:relative;white-space:nowrap}}
#hl{{position:absolute;left:-3%;bottom:-.14em;width:106%;height:.36em}}
</style></head><body><div id=scrim></div><div id=wrap>{body}</div>
<script>
const e=document.getElementById('emw');
if(e) e.insertAdjacentHTML('beforeend',`{R.svg(R.STROKE_UNDER,'ink--night','id=hl')}`);
// one underline per rendered line of the key phrase, measured in the leaf's own (unrotated) coordinates
let ULS=[];
function fit(){{
// a long verse must not push the footer out of the safe zone: step the verse size down until the layout fits its box
const w=document.getElementById('wrap'), ft=document.querySelector('.foot'), v=document.querySelector('.verse'); let f=parseFloat(getComputedStyle(v).fontSize);
const over=()=>ft.getBoundingClientRect().bottom>w.getBoundingClientRect().bottom+1;
while(over() && f>40){{f-=2; v.style.fontSize=f+'px';}}
window.VERSE_PX=f;
// a long "Go deeper" guide name must not push the wordmark past the side margin: wordmark down to 52 px, then the line to 34 px
const dp=document.querySelector('.deeper'), wm=document.querySelector('.wordmark');
let d=parseFloat(getComputedStyle(dp).fontSize), m=parseFloat(getComputedStyle(wm).fontSize);
const wide=()=>ft.scrollWidth>ft.clientWidth+1;
while(wide() && m>56){{m-=2; wm.style.fontSize=m+'px';}}
while(wide() && d>34){{d-=1; dp.style.fontSize=d+'px';}}
while(wide() && m>52){{m-=2; wm.style.fontSize=m+'px';}}
window.FOOT_PX=[d,m,ft.scrollWidth,ft.clientWidth];
}}
function measure(){{
document.getElementById('lw').style.transform='none';
fit();
const leafEl=document.getElementById('leaf'), lb=leafEl.getBoundingClientRect(), fs=parseFloat(getComputedStyle(document.querySelector('.verse')).fontSize);
const rects=[...document.getElementById('key').getClientRects()].filter(r=>r.width>fs*0.9);
ULS=rects.map((r,i)=>{{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');
  const w=r.width+12, h=fs*0.4, sx=w/240, sy=h/40;  // the heroRoom stroke, scaled in real pixels so the line weight stays even
  const nums='{under[0]}'.match(/-?\\d+(\\.\\d+)?/g).map(Number); let k=0;
  const pd='{under[0]}'.replace(/-?\\d+(\\.\\d+)?/g,()=>{{const v=nums[k]*(k%2===0?sx:sy);k++;return v.toFixed(1)}});
  s.setAttribute('viewBox','0 0 '+w.toFixed(1)+' '+h.toFixed(1));s.setAttribute('class','ul ink ink--paper');
  s.innerHTML='<path d="'+pd+'" pathLength="1"/>';
  s.style.left=(r.left-lb.left-6)+'px';s.style.width=w+'px';s.style.height=h+'px';s.style.top=(r.bottom-lb.top-fs*0.2)+'px';leafEl.appendChild(s);return s}});
}}
const T={total};
const ease=x=>x<0?0:x>1?1:x*x*(3-2*x);
window.renderAt=function(t){{
  const n=ULS.length||1; ULS.forEach((s,i)=>{{const a=0.5+i*1.4/n, d=ease((t-a)/(1.4/n));
    s.querySelector('path').style.strokeDashoffset=(1-d).toFixed(3);
    s.style.opacity=(1-ease((t-(T-0.6))/0.6)).toFixed(3)}});
  const k=1+0.025*Math.sin(Math.PI*t/T);
  document.getElementById('lw').style.transform='rotate(-1.4deg) scale('+k.toFixed(4)+')';
}};
window.UL_READY=false;
Promise.all(['40px WRLora','italic 40px WRLora','600 20px WRInter','700 40px WRCaveat'].map(f=>document.fonts.load(f))).then(()=>document.fonts.ready).then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))).then(()=>{{measure();window.UL_LINES=ULS.length;window.UL_READY=true;renderAt(0);}});
</script></body></html>"""


def render(page, spec, place, out, music_mod, html_fn=None):
    """Writes out/<id>-<place>.mp4; returns {'seconds', 'thumbnail_ms', 'underline_lines'}."""
    W, H = SIZES[place]
    total = spec.get('seconds', 9)
    name = f"{spec['id']}-{place}"
    hp = os.path.join(tempfile.gettempdir(), f'_{name}.html')
    open(hp, 'w').write((html_fn or html)(spec, place))
    page.set_viewport_size({'width': W, 'height': H})
    page.goto('file://' + hp)
    page.wait_for_function('window.UL_READY === true || window.UL_LINES === 0', timeout=15000)  # underlines measured after fonts load
    page.wait_for_timeout(200)
    lines = page.evaluate('window.UL_LINES')
    fdir = os.path.join(tempfile.gettempdir(), 'pframes', name)
    shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    for f in range(int(total * FPS)):
        page.evaluate(f'renderAt({f / FPS})')
        page.screenshot(path=f'{fdir}/{f:05d}.png', omit_background=True)
    wav = os.path.join(fdir, 'm.wav')
    music_mod.make(spec['music'], total, wav, name)
    bgf = f'scale={W}:-2,crop={W}:{H}' if (W, H) != (1080, 1920) else 'null'
    start = spec.get('bg_start', zlib.crc32(name.encode()) % 6)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(start), '-stream_loop', '-1', '-i', R.A('bg', 'galaxy-vertical.mp4'),
                    '-framerate', str(FPS), '-i', f'{fdir}/%05d.png', '-i', wav,
                    '-filter_complex', f'[0:v]setpts=PTS-STARTPTS,{bgf}[bg];[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]',
                    '-map', '[v]', '-map', '2:a', '-t', str(total), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19',
                    '-c:a', 'aac', '-b:a', '160k', '-r', str(FPS), '-movflags', '+faststart', os.path.join(out, name + '.mp4')], check=True)
    shutil.rmtree(fdir, ignore_errors=True)
    print('payoff', name, f'{total}s', f'{lines} underline line(s)')
    return {'seconds': total, 'thumbnail_ms': 2200, 'underline_lines': lines}
