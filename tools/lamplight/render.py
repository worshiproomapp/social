"""Render a lamplight-2 spec for one placement: a looping MP4 (stepped clock, JPEG frames, original motif audio,
light mix) with its frame-0 cover, or a 1000x1500 pin PNG. Writes out_dir/<id>-<place>.mp4|.png."""
import os, shutil, subprocess, tempfile
from . import family as F, motif
from .base import SIZES
FPS = 30


def render_post(spec, place, out_dir, page):
    W, H = SIZES[place]; name = f"{spec['id']}-{place}"
    hp = os.path.join(tempfile.gettempdir(), f'_ll_{name}.html'); open(hp, 'w').write(F.build(spec, place))
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.set_viewport_size({'width': W, 'height': H}); page.goto('file://' + hp)
    page.wait_for_function('window.READY===true', timeout=30000); page.wait_for_timeout(150)
    os.makedirs(out_dir, exist_ok=True)
    if place == 'pin':
        if page.evaluate('window.OVERLAP===true'): errs.append('text overlaps the pin footer')
        page.screenshot(path=os.path.join(out_dir, name + '.png'))
        return {'file': os.path.join(out_dir, name + '.png'), 'errors': errs}
    T = spec.get('seconds', 11)
    fdir = os.path.join(tempfile.gettempdir(), 'llframes', name); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    for f in range(int(T * FPS)):
        page.evaluate(f'renderAt({f / FPS})'); page.screenshot(path=f'{fdir}/{f:05d}.jpg', type='jpeg', quality=92)
    page.evaluate('renderAt(0)'); page.screenshot(path=os.path.join(out_dir, name + '.png'))
    wav = os.path.join(fdir, 'm.wav'); motif.make(spec.get('music', 'still'), T, wav, name, spec.get('mix', 'light'))
    out = os.path.join(out_dir, name + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{fdir}/%05d.jpg', '-i', wav, '-map', '0:v', '-map', '1:a',
                    '-t', str(T), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                    '-movflags', '+faststart', out], check=True)
    shutil.rmtree(fdir, ignore_errors=True)
    return {'file': out, 'seconds': T, 'thumbnail_ms': 0, 'errors': errs}
