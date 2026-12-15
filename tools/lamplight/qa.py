"""Usage: python3 tools/lamplight/qa.py <dir with mp4s> <out dir>
Frame QA on the encoded files: sampled frames at 0, 0.5, 1.5, 3 s, the transition times, midpoint and last frame,
shown at 270 px; and the loop boundary measured as the mean absolute pixel difference between the last and first frame,
compared with the largest difference between any two consecutive frames inside the video."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
FPS = 30
def frames(mp4, W=270):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', mp4, '-vf', f'scale={W}:-2', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    H = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout.strip().split(',')[1]) * W // 1080
    H += H % 2
    a = np.frombuffer(raw, np.uint8); n = len(a) // (W * H * 3)
    return a[:n * W * H * 3].reshape(n, H, W, 3)
out = sys.argv[2]; os.makedirs(out, exist_ok=True); rep = {}
for mp4 in sorted(f for f in os.listdir(sys.argv[1]) if f.endswith('.mp4')):
    F = frames(os.path.join(sys.argv[1], mp4)); n = len(F); T = n / FPS
    trans = sorted({.6, .5 + 1.3, T - .7, T - .9, 2.2})  # underline draw start/end, retract, writing line
    ts = sorted({0, .5, 1.5, 3, T / 2, (n - 1) / FPS} | {round(t, 2) for t in trans if 0 < t < T})
    d = np.abs(F[1:].astype(np.int16) - F[:-1].astype(np.int16)).mean(axis=(1, 2, 3))
    loop = float(np.abs(F[-1].astype(np.int16) - F[0].astype(np.int16)).mean())
    rep[mp4] = dict(frames=n, seconds=round(T, 2), loop_boundary_diff=round(loop, 3), max_inner_step=round(float(d.max()), 3), median_inner_step=round(float(np.median(d)), 3), sampled_at=ts)
    tiles = [Image.fromarray(F[min(int(t * FPS), n - 1)]) for t in ts]
    sheet = Image.new('RGB', (len(tiles) * 280, tiles[0].height + 26), 'white'); dr = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(zip(ts, tiles)): sheet.paste(im, (i * 280, 26)); dr.text((i * 280 + 4, 6), f'sampled {t:.2f}s', fill='black')
    sheet.save(os.path.join(out, mp4.replace('.mp4', '-frames.jpg')), quality=82)
json.dump(rep, open(os.path.join(out, 'frame-qa.json'), 'w'), indent=1)
for k, v in rep.items(): print(k, v['seconds'], 'loop', v['loop_boundary_diff'], 'max step', v['max_inner_step'])
