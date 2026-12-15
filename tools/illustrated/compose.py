"""Compose illustrated posts from a finished painting: our words, Scripture, type, light and music. No drawing over the art.

Three channel compositions (the design grid is 360 units wide; video 1080 x 1920, Pin 1000 x 1500):
  tt   "page"   - the painting fills the top and dissolves into ink; left-aligned words below (the supplied films' look).
  ig   "framed" - a centered composition: label and opening line above a framed painting, the thought below. The
                  Instagram grid's 3:4 center crop holds the opening line and the painting.
  pin  "page"   - a static 2:3 page for Pinterest, its own title and copy, with IPTC AI-source metadata embedded.
Wide (5:4) and tall (9:16) paintings are both supported. Motion is light only: a soft pool that breathes where the painting's
own light is (the scene's `motion.focus`), plus the underline that follows reading time. No particles or props are drawn.
Every text block is measured; anything that does not fit is refused with the field to shorten (never squeezed off-screen).
"""
import math, os, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

INK, TEXT, LILAC, GOLD, BRAND, DIM = '#0f0e1e', '#fff6e5', '#d2c1ff', '#ffdb9e', '#e5dded', '#cfc6da'
SIZE = {'tt': (1080, 1920), 'ig': (1080, 1920), 'pin': (1000, 1500)}
SECONDS, FPS = 13, 30
IPTC_AI = 'http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia'


class Fit(ValueError):
    """The words do not fit the composition; the message names what to shorten."""


def smooth(a):
    a = max(0.0, min(1.0, a)); return a * a * (3 - 2 * a)


def wrap(font, text, width):
    """Balanced line breaks (minimum raggedness), the supplied renderer's method."""
    words = text.split()
    @lru_cache(None)
    def best(i):
        if i == len(words): return 0, ()
        cost, lines = float('inf'), ()
        for j in range(i + 1, len(words) + 1):
            line = ' '.join(words[i:j]); w = font.getlength(line)
            if w > width: break
            pen, rest = best(j)
            v = pen + (width - w) ** 2 * (.5 if j == len(words) else 1) + .21 * width ** 2
            if v < cost: cost, lines = v, (line,) + rest
        return cost, lines
    return list(best(0)[1])


class Canvas:
    def __init__(self, store, place):
        self.store, self.place = store, place
        self.w, self.h = SIZE[place]; self.s = self.w / 360
        self.img = Image.new('RGB', (self.w, self.h), INK); self.draw = ImageDraw.Draw(self.img)
        self.art_mask = Image.new('L', (self.w, self.h), 0)   # where painting pixels are (light motion stays inside)
        self.placement = None                                 # art px -> frame px: (x0, y0, scale, crop_top_px)

    def px(self, u): return round(self.s * u)

    @lru_cache(None)
    def font(self, name, size_u):
        return ImageFont.truetype(self.store.font(name), self.px(size_u))

    # ---- paintings -------------------------------------------------------------------------------------------
    def page_art(self, art):
        """tt and pin: the painting at the top, dissolving into ink (the supplied films' and Pins' geometry)."""
        pin = self.place == 'pin'; tall = art.height / art.width > 1.3
        aw = min(self.px(335), art.width) if tall else self.w
        off = (111 if pin else 36) if tall else (20 if pin else 0)
        pic = art.resize((aw, round(aw * art.height / art.width)), Image.Resampling.LANCZOS)
        start, end = (159, 226) if pin else (203, 282)
        col = Image.new('L', (1, pic.height)); col.putdata([round(255 * smooth((end + off - y / self.s) / (end - start))) for y in range(pic.height)])
        mask = col.resize(pic.size)
        if tall:
            edge = Image.new('L', (aw, 1)); edge.putdata([round(255 * smooth(min(x, aw - 1 - x) / self.px(22))) for x in range(aw)])
            mask = ImageChops.multiply(mask, edge.resize(pic.size))
        x0, y0 = (self.w - aw) // 2, -self.px(off)
        self.img.paste(pic, (x0, y0), mask); self.art_mask.paste(mask, (x0, y0))
        self.placement = (x0, y0, aw / art.width, 0)
        return (295, 488) if not pin else (239, 466)    # (first baseline, last allowed baseline), design units

    def framed_art(self, art, top_u, width_u):
        """ig: a framed painting, centered. Tall paintings show their window (the top square of the canvas)."""
        tall = art.height / art.width > 1.3
        crop = art.crop((0, 0, art.width, art.width)) if tall else art
        aw = self.px(width_u); ah = round(aw * crop.height / crop.width)
        pic = crop.resize((aw, ah), Image.Resampling.LANCZOS)
        x0, y0 = (self.w - aw) // 2, self.px(top_u)
        shadow = Image.new('L', (self.w, self.h), 0); ImageDraw.Draw(shadow).rounded_rectangle((x0 - 6, y0 + 4, x0 + aw + 6, y0 + ah + 14), 18, fill=110)
        from PIL import ImageFilter
        shadow = shadow.filter(ImageFilter.GaussianBlur(18))
        self.img.paste(Image.new('RGB', (self.w, self.h), '#05040c'), (0, 0), shadow)
        rmask = Image.new('L', (aw, ah), 0); ImageDraw.Draw(rmask).rounded_rectangle((0, 0, aw - 1, ah - 1), self.px(3.5), fill=255)
        self.img.paste(pic, (x0, y0), rmask); self.art_mask.paste(rmask, (x0, y0))
        self.draw.rounded_rectangle((x0, y0, x0 + aw - 1, y0 + ah - 1), self.px(3.5), outline=(201, 164, 107), width=2)
        self.placement = (x0, y0, aw / art.width, 0)
        return ah / self.s

    # ---- words -----------------------------------------------------------------------------------------------
    def text(self, x_u, y_u, text, font, fill, anchor='ls', right_u=None):
        left, up, right, bottom = self.draw.textbbox((self.px(x_u), self.px(y_u)), text, font=font, anchor=anchor)
        if left < 0 or up < 0 or bottom >= self.h or (right_u is not None and right > self.px(right_u) + self.px(2)):
            raise Fit(f'{self.place}: text runs off its column: "{text}"')
        self.draw.text((self.px(x_u), self.px(y_u)), text, font=font, fill=fill, anchor=anchor)
        return right


GROUPS = {  # field: (font, base size u, max lines, color, gap before u, line pad u)
    'hook': ('RoomText', 28, 3, TEXT, 14, 3), 'body': ('RoomText', 19.2, 5, TEXT, 14, 4),
    'close': ('RoomTextItalic', 20.1, 2, GOLD, 13, 4), 'verse': ('RoomTextItalic', 15.4, 4, DIM, 18, 3)}


def layout(c, fields, x_u, width_u, top_u, limit_u, sizes_from, center=False):
    """Fit label + groups into [top, limit] by stepping sizes down; returns the drawn rows and the underline anchor."""
    order = [k for k in ('hook', 'body', 'close', 'verse') if fields.get(k)]
    for k in range(10):
        f = {g: c.font(GROUPS[g][0], round(GROUPS[g][1] * sizes_from - (0.59 if g == 'hook' else 0.25) * k, 2)) for g in order}
        rows = {g: wrap(f[g], fields[g] if g != 'verse' else fields['verse']['text'], c.px(width_u)) for g in order}
        if any(not rows[g] or len(rows[g]) > GROUPS[g][2] for g in order): continue
        size = lambda g: f[g].size / c.s
        low = top_u + sum(GROUPS[g][4] + size(g) * len(rows[g]) + GROUPS[g][5] * (len(rows[g]) - 1) for g in order)
        if 'verse' in order: low += 16
        if low <= limit_u: break
    else:
        raise Fit(f'{c.place}: the words do not fit; shorten ' + ', '.join(f'{g} ({len(str(fields[g]).split())} words)' for g in order))
    spare = min(10, (limit_u - low) / max(1, len(order)))
    y = top_u; mark = None
    for g in order:
        if g == 'verse':
            y += GROUPS[g][4] + spare * .5
            c.draw.line((c.px(x_u if not center else 180 - width_u / 2), c.px(y - 8), c.px((x_u + width_u) if not center else 180 + width_u / 2), c.px(y - 8)), fill=(74, 66, 92), width=2)
        for j, line in enumerate(rows[g]):
            y += (GROUPS[g][4] + (0 if g == 'verse' else spare) if j == 0 else GROUPS[g][5]) + size(g)
            if center: right = c.text(180, y, line, f[g], GROUPS[g][3], anchor='ms'); left = c.px(180) - round(f[g].getlength(line) / 2)
            else: right = c.text(x_u, y, line, f[g], GROUPS[g][3], right_u=x_u + width_u); left = c.px(x_u)
        if g == 'verse':
            y += 15; c.text(x_u if not center else 180, y, fields['verse']['ref'].upper(), c.font('Inter', 9.2), GOLD, anchor='ls' if not center else 'ms')
        if g in ('close',) or (g == 'hook' and 'close' not in order):
            mark = (left, c.px(y + 7), round(f[g].getlength(rows[g][-1])))
    return y, mark


def compose(store, spec, place):
    """Return (still PIL image, underline mark, canvas) for one placement of a spec."""
    art = Image.open(store.art(spec['art_id'])).convert('RGB')
    c = Canvas(store, place)
    words = spec[place]
    label = words.get('label', '').upper()
    if place in ('tt', 'pin'):
        top, limit = c.page_art(art)
        width = 304 if place == 'pin' else 272
        lf = c.font('Inter', 10)
        if lf.getlength(label) > c.px(width): raise Fit(f'{place}: label too long')
        c.text(26, top, label, lf, LILAC, right_u=26 + width)
        fields = {'hook': words.get('hook') or words.get('title'), 'body': words.get('body'), 'close': words.get('close'), 'verse': words.get('verse')}
        y, mark = layout(c, fields, 26, width, top, limit, 1.0)
        c.text(26, 512 if place == 'pin' else 530, 'Worship Room', c.font('Caveat', 20 if place == 'pin' else 18.7), BRAND)
    else:  # ig framed
        lf = c.font('Inter', 10)
        hook = words['hook']
        for step in range(6):
            hf = c.font('RoomText', 25 - 1.2 * step); hrows = wrap(hf, hook, c.px(300))
            if len(hrows) <= 2: break
        else: raise Fit('ig: hook too long for two lines')
        for width in (300, 284, 268, 252):
            c2 = Canvas(store, 'ig')
            c2.text(180, 100, label, lf, LILAC, anchor='ms')
            y = 100
            for line in hrows: y += 8 + hf.size / c.s; c2.text(180, y, line, hf, TEXT, anchor='ms')
            art_h = c2.framed_art(art, y + 16, width)
            try:
                y2, mark = layout(c2, {'body': words.get('body'), 'close': words.get('close'), 'verse': words.get('verse')}, 180 - 150, 300, y + 16 + art_h + 4, 516, 0.92, center=True)
                c = c2; break
            except Fit:
                continue
        else:
            raise Fit('ig: shorten body or close (the framed painting is already at its smallest)')
        c.text(180, 548, 'Worship Room', c.font('Caveat', 18), BRAND, anchor='ms')
    return c.img, mark, c


def light_layer(store, spec, c):
    """The light pool: a soft radial glow centered on the scene's focus, in this composition's coordinates."""
    scene = store.scenes[spec['art_id']]
    fx, fy, rx, ry = scene['motion']['focus']                      # supplied in the 360-unit film geometry
    art = Image.open(store.art(spec['art_id']))
    tall = art.height / art.width > 1.3
    aw_film = 1005 if tall else 1080; x0f, y0f = ((1080 - 1005) // 2, -108) if tall else (0, 0)
    sc = aw_film / art.width
    ax, ay = (fx * 3 - x0f) / sc, (fy * 3 - y0f) / sc               # art pixels
    arx, ary = rx * 3 / sc, ry * 3 / sc
    x0, y0, k, _ = c.placement
    cx, cy, Rx, Ry = x0 + ax * k, y0 + ay * k, max(8, arx * k), max(8, ary * k)
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    d = ((xx - cx) / Rx) ** 2 + ((yy - cy) / Ry) ** 2
    m = np.clip(1 - np.sqrt(d), 0, 1) ** 1.6 * (np.asarray(c.art_mask, dtype=np.float32) / 255)
    return m.astype(np.float32), scene['motion'].get('style', 'lamp')


def level(style, t):
    ph = 2 * math.pi * t
    a = .5 - .5 * math.cos(ph * (2 if style == 'sea' else 1))
    if style == 'fire': a = .45 + .2 * math.sin(ph * 7) + .12 * math.cos(ph * 17) + .09 * math.sin(ph * 29)
    if style == 'lamp': a = min(1, 3 * a)
    if style in ('rain', 'stars', 'leaf'): a *= .7
    return max(0.0, min(1.0, a))


def film(store, spec, place, out_path, track=None, crf=17):
    """Render the 13 s movie: still + breathing light + reading-time underline, with the soundtrack. Returns facts."""
    still, mark, c = compose(store, spec, place)
    m, style = light_layer(store, spec, c)
    base = np.asarray(still, dtype=np.float32)
    warm = np.array([255, 218, 155], dtype=np.float32)
    ys, xs = np.nonzero(m > 0.003)
    box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1) if len(ys) else (0, 1, 0, 1)
    mb = m[box[0]:box[1], box[2]:box[3], None]; bb = base[box[0]:box[1], box[2]:box[3]]
    audio = store.audio(track or spec['track'])
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{c.w}x{c.h}', '-r', str(FPS), '-i', '-',
           '-i', audio, '-t', str(SECONDS), '-vf', 'scale=out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf),
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-metadata', 'comment=Illustration generated with AI (ChatGPT); words, type and motion by Worship Room', out_path]
    frame = base.copy()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n in range(SECONDS * FPS):
            t = n / (SECONDS * FPS)
            a = .20 * level(style, t)
            frame[box[0]:box[1], box[2]:box[3]] = bb * (1 - a * mb) + warm * (a * mb)
            img = Image.fromarray(frame.astype(np.uint8))
            if mark:
                amount = max(0, min(1, (SECONDS * t - 4.6) / 1.8))
                if amount:
                    x, y, wdt = mark
                    op = min(1, (1 - t) * 12)
                    ImageDraw.Draw(img, 'RGBA').line((x, y, x + amount * wdt, y), (255, 204, 153, round(165 * op)), max(2, c.px(0.7)))
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('ffmpeg failed for ' + out_path)
    return dict(seconds=SECONDS, thumbnail_ms=0, size=[c.w, c.h], style=style)


def pin(store, spec, out_path):
    still, _, c = compose(store, spec, 'pin')
    meta = PngInfo()
    xmp = ('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
           '<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/">'
           f'<Iptc4xmpExt:DigitalSourceType>{IPTC_AI}</Iptc4xmpExt:DigitalSourceType></rdf:Description></rdf:RDF></x:xmpmeta>')
    meta.add_itxt('XML:com.adobe.xmp', xmp)
    still.save(out_path, pnginfo=meta)
    return dict(size=[c.w, c.h])
