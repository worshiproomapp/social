"""Painted layouts (creative_version painted-2): the permanent look on every channel, from the owner's decision of 2026-12-25.

Four presentations of one original painting, all on the 360-unit grid the art director's proofs use:
  room       the painting inside a thin edged arch, words above and below, centered
  immersive  the painting fills the whole screen; only a soft shade sits behind the words
  daily      the painting on top, dissolving into a quiet reading field, words left-aligned
  story      two or three full-screen paintings that tell one story (tt-story)
  pin        Pinterest editorial: painting on top, a complete useful page on cream paper
Nothing is drawn over the art: motion is a breathing glow where the painting's own light is, and a slow shimmer of the
painting's own water pixels. Words are a separate still layer: on frame 0, never moving, never bent by the water. Text that does not fit is an error, never squeezed.
Crops, wall tint and motion regions come from the private store (catalog/compositions.json); a spec may override them.
"""
import math, os, re, subprocess
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from PIL.PngImagePlugin import PngInfo

VERSION = 'painted-3'
LAYOUTS = {'tt': ('room', 'immersive', 'daily', 'story'), 'ig': ('room', 'immersive', 'daily', 'story'), 'pin': ('pin',)}
SECONDS = 13
IPTC_AI = 'http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia'
INK, TEXT, GOLD, DIM = (15, 14, 30), (255, 246, 229), (255, 218, 153), (214, 205, 222)


class Fit(ValueError):
    """The words do not fit; the message says what to shorten."""


STORE = None


def use(store):
    global STORE
    if STORE is not store: STORE = store; font.cache_clear()


@lru_cache(None)
def font(n, px): return ImageFont.truetype(STORE.font(n), px)
S=3
def F(n,u): return font(n,round(u*S))
def inter(u,wt=650):
    f=ImageFont.truetype(STORE.font('Inter'),round(u*S))
    try: f.set_variation_by_axes([14,wt] if len(f.get_variation_axes())==2 else [wt])
    except Exception: pass
    return f
def crop_to(im,ar,cx=.5,cy=.5,zoom=1.0):
    W,H=im.size; w=min(W,H*ar)/zoom; h=w/ar; x=min(max(0,cx*W-w/2),W-w); y=min(max(0,cy*H-h/2),H-h); return (x,y,x+w,y+h)
def runs(text,em):
    """[(word, italic)], with the italic phrase marked"""
    i=text.replace('|',' ').find(em) if em else -1
    if '|' in text:
        ws=runs(text.replace('|',' '),em); out=[]; k=0
        for tok in text.split(' '):
            parts=tok.split('|'); fl=[ws[k+j][1] for j in range(len(parts))]; k+=len(parts); out.append((tok,fl))
        return out
    out=[]; pos=0
    for w in text.split(' '):
        out.append((w, i>=0 and i<=pos<i+len(em))); pos+=len(w)+1
    return out
def lines(sp,key,u,width):
    ls=wrapr(runs(sp[key],sp.get({'hook':'hook_em','title_on':'title_em'}[key])),u,width)
    if ls is None: raise Fit(f"{sp['id']}: a line of the {'title' if key=='title_on' else 'hook'} is too wide; shorten it or move the '|' break")
    return ls
def wrapr(rs,u,width,fr='RoomText',fi='RoomTextItalic',maxlines=9):
    if any('|' in w for w,_ in rs):   # manual breaks: 'one|two'
        cur=[[]]
        for w,i in rs:
            ps=w.split('|'); cur[-1].append((ps[0],i[0] if isinstance(i,list) else i))
            for j,q in enumerate(ps[1:]): cur.append([(q,i[j+1] if isinstance(i,list) else i)])
        f0=[F(fr,u),F(fi,u)]; sp0=f0[0].getlength(' ')
        return cur if all(sum(f0[i].getlength(w) for w,i in l)+sp0*(len(l)-1)<=width for l in cur) else None
    f=[F(fr,u),F(fi,u)]; sp=f[0].getlength(' '); n=len(rs)
    L=[f[i].getlength(w) for w,i in rs]
    best=[(0,())]+[None]*n
    B={n:(0,())}
    for a in range(n-1,-1,-1):
        b=(float('inf'),())
        w=-sp
        for j in range(a,n):
            w+=L[j]+sp
            if w>width: break
            pen=0 if False else (width-w)**2*(.45 if j==n-1 else 1)
            c=pen+.18*width**2+B[j+1][0]
            if c<b[0]: b=(c,((a,j+1),)+B[j+1][1])
        B[a]=b
    return [rs[a:b] for a,b in B[0][1]] if B[0][1] else None
class C:
    def __init__(s,w,h,bg,words=True): s.im=Image.new('RGB',(w,h),bg); s.d=ImageDraw.Draw(s.im); s.w=w; s.h=h; s.on=words
    def line(s,rs,u,x,y,fill,center=False,fr='RoomText',fi='RoomTextItalic'):
        f=[F(fr,u),F(fi,u)]; sp=f[0].getlength(' '); tot=sum(f[i].getlength(w) for w,i in rs)+sp*(len(rs)-1)
        px=x*S-(tot/2 if center else 0)
        if s.on:
          for w,i in rs: s.d.text((px,y*S),w,font=f[i],fill=fill,anchor='ls'); px+=f[i].getlength(w)+sp
        return tot
    def label(s,t,x,y,fill=GOLD,u=9.2,center=False,track=.14):
        f=inter(u); t=t.upper(); tr=u*S*track; tot=sum(f.getlength(c)+tr for c in t)-tr; px=x*S-(tot/2 if center else 0)
        for c in t if s.on else '': s.d.text((px,y*S),c,font=f,fill=fill,anchor='ls'); px+=f.getlength(c)+tr
SZ={'hook':25,'body':18.4,'close':19.4,'verse':15.2}
def blocks(sp,keys,width,top,limit,c,x,center,draw=True,hs=1.0,min_k=.80,spread=True):
    """fit stacked text between top and limit (baseline units). Returns bottom."""
    for k in np.arange(1.0*hs,min_k*hs-.001,-.03):
        rows=[];h=0
        for key in keys:
            v=sp.get(key)
            if not v: continue
            t=v['text'] if key=='verse' else v
            u=round(sp.get('size',{}).get(key,SZ[key])*k,2)
            rs=runs(t,sp.get(key+'_em')) if key!='verse' else [(w,True) for w in t.split(' ')]
            if key=='close': rs=[(w,True) for w in t.split(' ')]
            ls=wrapr(rs,u,width*S)
            if ls is None: h=1e9;break
            gap={'hook':0,'body':15,'close':9,'verse':19}[key] if rows else 0
            lh=u*(1.17 if key=='hook' else 1.32); rows.append((key,u,ls,gap,lh)); h+=gap+lh*len(ls)+(16 if key=='verse' else 0)+(13 if key=='body' and sp.get('body_ref') else 0)
        if h<=limit-top: break
    else: raise Fit(f"{sp['id']}: words do not fit ({h:.0f} > {limit-top:.0f})")
    y=top+(min(14,(limit-top-h)/3) if spread else 0)
    for key,u,ls,gap,lh in rows:
        y+=gap
        if key=='verse' and draw and c.on:
            c.d.line((x*S if not center else (x-24)*S,(y-7)*S,(x+48)*S if not center else (x+24)*S,(y-7)*S),fill=(150,125,95),width=2)
        for l in ls:
            y+=lh
            if draw: c.line(l,u,x,y-lh*.22,GOLD if key=='close' else DIM if key=='verse' else TEXT,center)
        if key=='body' and sp.get('body_ref'):
            y+=13; draw and c.label(sp['body_ref'],x,y-1,center=center,u=8.6)
        if key=='verse':
            y+=16; draw and c.label(sp['verse']['ref'],x,y-3,center=center,u=8.6)
    return y
def grad_mask(w,h,pts):
    a=np.interp(np.arange(h),[p[0]*S for p in pts],[p[1] for p in pts])[:,None]; n=np.random.default_rng(4).uniform(-5,5,(h,w)); v=np.where((a>0)&(a<1),a*255+n,a*255); return Image.fromarray(np.clip(v,0,255).astype(np.uint8))
def _compose(sp,words=True):
    """returns still, art layer info: (box in frame, crop in art px, mask)"""
    im=Image.open(STORE.art(sp['art'])).convert('RGB'); L=sp['layout']; tint=tuple(sp.get('tint',(20,18,40)))
    if L=='pin': return _pin(sp,im)
    c=C(1080,1920,INK,words); up=10 if sp['place']=='tt' else 0  # TikTok's account name sits right under the signature (seen live Dec 26)
    if L=='room':
        g=grad_mask(1080,1920,[(0,1),(420,.25),(640,0)]); c.im.paste(Image.new('RGB',(1080,1920),tint),(0,0),g)
        aw,ah=sp.get('arch',(252,236)); hl=lines(sp,'hook',25,290*S); 
        y=101; c.label(sp['label'],180,93,center=True)
        for l in hl: y+=29; c.line(l,25,180,y-3,TEXT,True)
        x0,y0=(360-aw)/2,y+14; box=(round(x0*S),round(y0*S),round(aw*S),round(ah*S))
        m=Image.new('L',(box[2]*2,box[3]*2),0); d=ImageDraw.Draw(m); r=min(box[2],box[3]*1.3)
        d.ellipse((0,0,box[2]*2-1,2*box[2]*2*.42),fill=255); d.rectangle((0,box[2]*2*.42,box[2]*2,box[3]*2),fill=255); m=m.resize((box[2],box[3]),Image.LANCZOS)
        cr=crop_to(im,aw/ah,*sp.get('at',(.5,.5)),sp.get('zoom',1))
        mask=Image.new('L',c.im.size,0); mask.paste(m,box[:2])
        edge=m.filter(ImageFilter.MaxFilter(3)); big=Image.new('L',c.im.size,0)
        o=round(5*S); mo=m.resize((box[2]+2*o,box[3]+2*o)); mi=m.resize((box[2]+2*o-4,box[3]+2*o-4)); ring=mo.copy(); ring.paste(0,(2,2),mi); big.paste(ring,(box[0]-o,box[1]-o)); c.im.paste(Image.new('RGB',c.im.size,(176,152,120)),(0,0),big)
        c.im.paste(im.resize((box[2],box[3]),Image.LANCZOS,box=cr),box[:2],m)
        blocks(sp,['body','close','verse'],260 if sp['place']=='tt' else 274,y0+ah+14,522-up,c,180,True); sig=(180,548,True)
    elif L=='immersive':
        box=(0,0,1080,1920); cr=crop_to(im,1080/1920,*sp.get('at',(.5,.5)))
        pic=im.resize((1080,1920),Image.LANCZOS,box=cr); sft=round(sp.get('shift',0)*S)
        if sft:
            q=Image.new('RGB',(1080,1920)); q.paste(pic,(0,-sft)); tail=pic.crop((0,1920-sft,1080,1920)).transpose(Image.FLIP_TOP_BOTTOM); q.paste(tail,(0,1920-sft)); pic=q; box=(0,-sft,1080,1920)
        c.im=pic 
        sh=grad_mask(1080,1920,sp.get('shade',[(0,.62),(172,.45),(237,0),(330,0),(415,.72),(640,.9)])); c.im.paste(Image.new('RGB',c.im.size,INK),(0,0),sh); c.d=ImageDraw.Draw(c.im)
        mask=Image.fromarray(255-np.asarray(sh))
        if sp.get('head','top')=='top':
            c.label(sp['label'],180,93,center=True); y=101
            for l in lines(sp,'hook',25,290*S): y+=29; c.line(l,25,180,y-3,TEXT,True)
            blocks(sp,['body','close','verse'],260 if sp['place']=='tt' else 274,sp.get('top',408),522-up,c,180,True); sig=(180,548,True)
        else:
            c.label(sp['label'],30,sp['top']-6); blocks(sp,['hook','body','close','verse'],278 if sp['place']=='tt' else 292,sp['top'],524-up,c,30,False); sig=(30,549,False)
    else: # daily
        ah=sp.get('ah',340); box=(0,0,1080,ah*S); cr=crop_to(im,360/ah,*sp.get('at',(.5,.5)),sp.get('zoom',1))
        g=grad_mask(1080,1920,[(0,0),(330,0),(640,.85)]); c.im.paste(Image.new('RGB',c.im.size,tint),(0,0),g)
        under=c.im.crop((0,0,1080,ah*S)); m=grad_mask(1080,ah*S,[(0,1),(ah-105,1),(ah-20,.06),(ah,0)])
        c.im.paste(im.resize((1080,ah*S),Image.LANCZOS,box=cr),(0,0),m); mask=Image.new('L',c.im.size,0); mask.paste(m,(0,0)); c.d=ImageDraw.Draw(c.im)
        t=ah-8; c.label(sp['label'],28,t); hl=lines(sp,'hook',24,300*S); y=t+5
        for l in hl: y+=28; c.line(l,24,28,y-3,TEXT)
        if words: c.d.line((28*S,(y+9)*S,58*S,(y+9)*S),fill=(200,165,115),width=2)
        blocks(sp,['body','close','verse'],280 if sp['place']=='tt' else 296,y+19,526-up,c,28,False,spread=False); sig=(28,550,False)
    c.d=ImageDraw.Draw(c.im)
    if words: c.d.text((sig[0]*S,(sig[1]-up)*S),'Worship Room',font=F('Caveat',17),fill=(240,232,244),anchor='ms' if sig[2] else 'ls')
    return c.im,dict(box=box,crop=cr,mask=mask)
def _pin(sp,im):
    global S; old=S; S=2.5
    try:
        c=C(1000,1500,(255,246,229)); ah=sp.get('ah',300); ink=(27,24,44); acc=(122,74,32)
        cr=crop_to(im,1000/(ah*S),*sp.get('at',(.5,.5)),sp.get('zoom',1)); c.im.paste(im.resize((1000,round(ah*S)),Image.LANCZOS,box=cr),(0,0)); c.d=ImageDraw.Draw(c.im)
        y=ah+25; c.label(sp['label'],28,y,fill=acc,u=9); 
        for l in lines(sp,'title_on',25,346*S): y+=30; c.line(l,25,28,y,ink)
        y+=12
        for b in sp['rows']:
            k=b[0]
            if k=='p':
                u=b[2] if len(b)>2 else 17.5
                for l in wrapr([(w,False) for w in b[1].split(' ')],u,346*S): y+=u*1.34; c.line(l,u,28,y,ink)
                y+=9
            if k=='ref': c.label(b[1],28,y+6,fill=acc,u=8.6); y+=15
            if k=='v':
                for l in wrapr([(w,True) for w in b[1].split(' ')],16,346*S): y+=21; c.line(l,16,28,y,ink)
                for l in wrapr([(w,False) for w in b[2].split(' ')],13.4,346*S): y+=17.5; c.line(l,13.4,28,y,(84,76,98))
                y+=8
            if k=='t':
                y+=19; f=inter(9.5); c.d.text((28*S,y*S),b[1],font=f,fill=acc,anchor='ls'); c.line([(b[2],False)],15.5,78,y,ink); c.line([(b[3],False)],15.5,222,y,ink); y+=5; c.d.line((28*S,y*S,372*S,y*S),fill=(226,212,188),width=2)
            if k=='tip':
                y+=6
                for l in wrapr([(w,False) for w in b[1].split(' ')],12.4,346*S,'Inter','Inter'):
                    y+=17; f=inter(12.4); c.d.text((28*S,y*S),' '.join(w for w,_ in l),font=f,fill=ink,anchor='ls')
        if y>565: raise Fit(f"{sp['id']}: pin overflows {y:.0f}")
        sp['_low']=y
        c.d.text((28*S,586*S),'Worship Room',font=F('Caveat',17),fill=ink,anchor='ls'); f=inter(9.6); c.d.text((372*S,585*S),sp['foot'],font=f,fill=(84,78,98),anchor='rs')
        return c.im,None
    finally: S=old
def gain(a,target=-18.5):
    o=subprocess.run(['ffmpeg','-hide_banner','-i',a,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary:')[1]
    import re; I=float(re.search(r'I:\s+(-?[\d.]+)',o)[1]); Pk=float(re.search(r'Peak:\s+(-?[\d.]+)',o)[1]); return min(target-I,-1.8-Pk)


class Mover:
    """One painting in motion. The picture and the words are two layers: light and water move the picture only, and the words are
    a still layer on top, so moving water can never bend a letter. frame(t, o) gives the frame at loop position t (0..1) with the
    words at opacity o; at t=0, o=1 it equals the checked still exactly."""
    def __init__(s,sp):
        still,A=_compose(sp); s.S=np.asarray(still).astype(np.int16); s.P=np.asarray(_compose(sp,words=False)[0]).astype(np.int16)
        H,W=s.S.shape[:2]; bx,by,bw,bh=A['box']; x0,y0,x1,y1=A['crop']; iw,ih=Image.open(STORE.art(sp['art'])).size; mask=np.asarray(A['mask']).astype(np.float32)/255
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
        def ell(fx,fy,rx,ry,p=1.5):
            cx=bx+(fx*iw-x0)/(x1-x0)*bw; cy=by+(fy*ih-y0)/(y1-y0)*bh; k=bw/(x1-x0); return np.clip(1-np.sqrt(((xx-cx)/(rx*iw*k))**2+((yy-cy)/(ry*ih*k))**2),0,1)**p*mask
        glows=[(ell(*g[:4]),g[4],g[5] if len(g)>5 else (255,214,150)) for g in sp['motion'].get('glow',[])]
        wat=[np.clip(ell(*w[:4],1)*2.2,0,1) for w in sp['motion'].get('water',[])]; wm=np.max(wat,0) if wat else None
        words=np.abs(s.S-s.P).max(2); s.W=s.S-s.P   # what the words add to the picture
        hold=cv2.GaussianBlur(cv2.dilate(((words>5)*255).astype(np.uint8),np.ones((5,5),np.uint8)),(0,0),1.6).astype(np.float32)/255
        act=np.max([g[0] for g in glows]+([wm] if wm is not None else [])+[np.zeros((H,W),np.float32)],0); ys,xs=np.nonzero(act>.004)
        s.still=not len(ys)
        if s.still: return
        s.a,s.b,s.c,s.d=ys.min(),ys.max()+1,xs.min(),xs.max()+1; q=np.s_[s.a:s.b,s.c:s.d]
        s.G=[(cv2.merge([g[0][q]]*3),g[1],np.array(g[2],np.float32)) for g in glows]; s.src=s.P[q].astype(np.float32); s.Y,s.X=yy[q],xx[q]; s.w=wm[q] if wm is not None else None; s.free=cv2.merge([1-hold[q]]*3); s.q=q
    def frame(s,t,o=1.0):
        fr=s.P+s.W if o>=1 else s.P+(s.W*o).astype(np.int16) if o>0 else s.P.copy()
        if s.still: return np.clip(fr,0,255).astype(np.uint8)
        w=2*math.pi*t; roi=s.src
        if s.w is not None:
            dep=(s.Y-s.a)/max(1,(s.b-s.a)); dx=s.w*(1.2+3.2*dep)*(np.sin(s.Y*.11+w*4)+.6*np.sin(s.Y*.047-w*3)-np.sin(s.Y*.11)-.6*np.sin(s.Y*.047)); dy=s.w*.8*(np.sin(s.X*.02+w*3)-np.sin(s.X*.02))
            roi=cv2.remap(s.src,(s.X-s.c+dx).astype(np.float32),(s.Y-s.a+dy).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        roi=roi.copy()
        for g,style,col in s.G:
            v=.5-.5*math.cos(w)
            if style=='fire': v=.2*math.sin(7*w)+.13*math.sin(17*w)+.09*math.sin(29*w)+.3*v
            if style=='lamp': v=.8*v
            roi+=(col-roi)*(g*.26*max(0,v))
        d=roi-s.src
        fr[s.q]+=np.rint(d*(1-(1-s.free)*o)).astype(np.int16) if o>0 else np.rint(d).astype(np.int16)
        return np.clip(fr,0,255).astype(np.uint8)


XMP = ('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
       '<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/">'
       f'<Iptc4xmpExt:DigitalSourceType>{IPTC_AI}</Iptc4xmpExt:DigitalSourceType></rdf:Description></rdf:RDF></x:xmpmeta>')
def tag_source(path):
    """The same truthful AI-source note our Pins carry, as the standard XMP box at the end of the file (rendering drops the painting's own
    credentials). Picture and sound are untouched. If a platform reads it and adds a label, that label stands."""
    body=bytes.fromhex('be7acfcb97a942e89c71999491e3afac')+XMP.encode()
    with open(path,'ab') as f: f.write((len(body)+8).to_bytes(4,'big')+b'uuid'+body)


def _write(out,audio,sec,frames,size=(1080,1920)):
    """Encode. The soundtrack is a loop cut to this length, so nothing fades: the end meets the beginning."""
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size[0]}x{size[1]}','-r','30','-i','-','-i',audio,'-t',str(sec),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-crf','18','-g',str(int(sec*30)),'-sc_threshold','0','-c:a','aac','-b:a','192k','-ar','48000','-af',f'volume={gain(audio):.2f}dB','-movflags','+faststart',out]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); assert p.wait()==0
    tag_source(out); return dict(seconds=sec)


def _film(sp,out,audio):
    m=Mover(sp); sec=sp.get('seconds',SECONDS); N=round(sec*30); return _write(out,audio,sec,(m.frame(n/N) for n in range(N)))


TURN=1.2   # seconds for one painting to become the next
def _story(scenes,out,audio,sec):
    """Two or three paintings, one story. The words of a scene leave, the picture turns, the next words arrive; the last half second
    returns to the first frame, so the film loops. scenes: compositions with `until` (the second at which the next begins)."""
    M=[Mover(s) for s in scenes]; N=round(sec*30); starts=[0]+[s['until'] for s in scenes[:-1]]; ss=lambda v:(lambda v:v*v*(3-2*v))(min(1.,max(0.,v)))
    def fr(n):
        t=n/30; k=max(i for i,a in enumerate(starts) if t>=a); u=t-starts[k]; o=1.0
        if k: o=min(o,ss((u-TURN+.35)/.55))
        if k<len(M)-1: o=min(o,ss((starts[k+1]-t)/.45))
        f=M[k].frame(t/sec,o)
        if k and u<TURN: f=cv2.addWeighted(M[k-1].frame(t/sec,0),1-ss(u/TURN),f,ss(u/TURN),0)
        if t>sec-.6: v=ss((t-sec+.6)/.6); f=cv2.addWeighted(f,1-v,M[0].frame(t/sec),v,0)
        return f
    return _write(out,audio,sec,(fr(n) for n in range(N)))


# Shades behind the words on a full-screen painting, lightest first. The first that keeps every word readable is used, so a painting
# with its own calm space stays bright and a busy one still gets the full shade.
SHADES=([(0,.38),(172,.3),(240,0),(335,0),(415,.5),(640,.72)],[(0,.5),(172,.38),(240,0),(332,0),(415,.62),(640,.82)],[(0,.62),(172,.45),(237,0),(330,0),(415,.72),(640,.9)])
def contrast(sp):
    """The lowest contrast between the words and the picture right behind them (WCAG ratio, against the brightest 2 percent)."""
    S,P=(np.asarray(_compose(sp,words=w)[0]).astype(float)/255 for w in (True,False)); lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); d=np.abs(S-P).max(2)>.25
    lum=lambda a:(lin(a)@np.array([.2126,.7152,.0722])); out=99
    for y in range(0,1920,96):
        m=d[y:y+96]
        if m.sum()<120: continue
        near=cv2.dilate(m.astype(np.uint8),np.ones((13,13),np.uint8))>0; bg=np.percentile(lum(P[y:y+96][near]),98); fg=np.percentile(lum(S[y:y+96][m]),70); out=min(out,(fg+.05)/(bg+.05))
    return float(out)


def params(store, spec, place):
    """One flat composition: the store's defaults for this painting and layout, then the spec's own words and overrides."""
    w = spec[place]; L = w.get('layout'); a = spec['art_id']
    if L not in LAYOUTS[place]: raise Fit(f"{spec['id']}/{place}: layout must be one of {', '.join(LAYOUTS[place])} (got {L})")
    c = store.comps.get(a) or {}
    sp = {'tint': c.get('tint', [20, 18, 40]), 'motion': c.get('motion', {}), 'at': (c.get('at') or {}).get(L, [.5, .5])}
    sp.update((c.get('layout') or {}).get(L, {})); sp.update({k: v for k, v in w.items() if v is not None})
    sp.update(id=f"{spec['id']}/{place}", art=a, layout=L, place=place)
    if place == 'pin': sp.update(title_on=w['title'], foot=w.get('foot') or 'worshiproom.com')
    return sp


def scenes_of(store, spec, place):
    """The flat full-screen compositions of a story, in order."""
    w = spec[place]; out = []
    for i, sc in enumerate(w['scenes']):
        one = dict(spec, id=f"{spec['id']}#{i + 1}", art_id=sc['art_id'], **{place: dict({k: v for k, v in sc.items() if k not in ('art_id', 'until')}, layout='immersive')})
        im, info, sp = still(store, one, place); out.append((im, info, dict(sp, until=sc.get('until'))))
    return out


def still(store, spec, place):
    """(PIL image, art info). Room tries smaller windows before it refuses the words; Immersive uses the lightest readable shade."""
    use(store)
    if spec[place].get('layout') == 'story': return scenes_of(store, spec, place)[0]
    sp = params(store, spec, place); err = None
    tries = [sp]
    if sp['layout'] == 'immersive' and 'shade' not in spec[place]:
        for sh in SHADES:
            sp = dict(sp, shade=sh)
            if contrast(sp) >= 5.5: break
        tries = [sp]
    if sp['layout'] == 'room' and 'arch' not in spec[place]: tries = [dict(sp, arch=x) for x in ((276, 236), (276, 224), (270, 212), (256, 198), (244, 188))]
    if sp['layout'] == 'daily' and 'ah' not in spec[place]: tries = [dict(sp, ah=x) for x in (378, 360, 345, 330, 315)]
    if sp['layout'] == 'pin' and 'ah' not in spec[place]: tries = [dict(sp, ah=x) for x in (330, 315, 300, 285, 270)]
    for t in tries:
        try: return (*_compose(t), t)
        except Fit as e: err = e
    raise err


def film(store, spec, place, path, track=None):
    sec = spec[place].get('seconds', SECONDS); audio = store.audio(track or spec['track'], sec)
    if spec[place].get('layout') == 'story': return dict(_story([x[2] for x in scenes_of(store, spec, place)], path, audio, sec), thumbnail_ms=0, size=[1080, 1920], layout='story')
    _, _, sp = still(store, spec, place)
    return dict(_film(sp, path, audio), thumbnail_ms=0, size=[1080, 1920], layout=sp['layout'])


def pin(store, spec, path):
    im, _, _ = still(store, spec, 'pin'); m = PngInfo()
    m.add_itxt('XML:com.adobe.xmp', XMP)
    im.save(path, pnginfo=m)
    return dict(size=[1000, 1500], layout='pin')
