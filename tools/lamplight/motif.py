"""Lamplight audio, lamplight-2: the same motif and three variations, with a lighter, quieter mix (the default) and the
lamplight-1 mix kept for comparison. Changes in 'light':
  still    no octave-1 bass (the root moves up an octave and softens); pad quieter. Less weight under the reading.
  morning  the moving eighths become quiet quarters, strings lower, so the notes don't compete with the words.
  reflect  the harp's first attack is eased (softer first note, 60 ms swell) and the end is balanced with the start.
  all      target -20 LUFS (was -17), true peak at most -3 dBTP.
Rights: GeneralUser GS v2.0.3, License v2.0 (music use without restriction; see assets/soundfont/LICENSE.txt and its
sample-provenance note). The motif and arrangements are original. Nobody in this pipeline can listen: every check here
is numerical."""
import os, subprocess, zlib, copy
import numpy as np
from . import motif_base as M
SR = M.SR
LIGHT = copy.deepcopy(M.VAR)
LIGHT['still'].update(vel=50, bass_up=12, bass_vel=18, pad_vel=22)
LIGHT['morning'].update(arp='quarters', arp_vel=22, strings_vel=18, pad_vel=26, bass_vel=30)
LIGHT['reflect'].update(vel=54, first_vel=36, pad_vel=26, bass_vel=30, swell=.06)
for v in M.VAR.values(): v.setdefault('pad_vel', 34); v.setdefault('bass_vel', 40)


def events(v, total, rng):
    beat = 60 / v['bpm']; bar = 4 * beat; ev = []
    durs = [1, 1, .5, 2.5]; t = 0.02
    for i, (k, d) in enumerate(zip(v['motif'], durs)):
        ev.append((t, 3, M.n(k), v.get('first_vel', v['vel']) if i == 0 else v['vel'], d * beat * 1.05)); t += d * beat
    t2 = max(total * .55, t + bar)
    if t2 + 5 * beat < total:
        for k, d in zip(v['motif'], durs): ev.append((t2, 3, M.n(k) + (12 if v['bpm'] < 60 else 0), int(v['vel'] * .7), d * beat * 1.05)); t2 += d * beat
    i, tc = 0, 0.0
    while tc < total + 4:
        bass, pad = v['chords'][i % len(v['chords'])]
        for k in pad: ev.append((tc, 1, M.n(k), v.get('pad_vel', 34), bar + .4))
        if v['strings']:
            for k in pad[:2]: ev.append((tc, 2, M.n(k), v.get('strings_vel', 26), bar + .4))
        ev.append((tc, 0, M.n(bass) + v.get('bass_up', 0), v.get('bass_vel', 40), bar))
        if v['arp']:
            seq = [pad[0], pad[1], pad[2], pad[1]] * (2 if v['arp'] == 'eighths' else 1)
            step = beat / 2 if v['arp'] == 'eighths' else beat
            for j, k in enumerate(seq):
                if tc + j * step > 1.6:
                    ev.append((tc + j * step + rng.normal(0, .006), 0, M.n(k) + 12, int(np.clip(rng.normal(v.get('arp_vel', 30), 3), 16, 38)), step * 1.6))
        tc += bar; i += 1
    return ev


def make(var, total, wav, key='', mix='light'):
    table = LIGHT if mix == 'light' else M.VAR
    target, ceiling = (-20, -3) if mix == 'light' else (-17, -1.5)
    rng = np.random.default_rng(zlib.crc32((var + key).encode()))
    v = table[var]
    M.events = lambda vv, tt, rr: events(vv, tt, rr)  # the synth reads events through the module
    x = M.reverb(M.synth(v, total, rng), rng)
    if mix == 'light':  # take the weight out from under the words: a gentle 2nd-order high-pass at 110 Hz
        from scipy.signal import butter, sosfilt
        x = sosfilt(butter(2, 110, 'high', fs=SR, output='sos'), x, axis=0).astype(np.float32)
    sw = int(v.get('swell', .004) * SR); x[:sw] *= np.linspace(0, 1, sw)[:, None]
    n_ = int(total * SR); body, tail = x[:n_].copy(), x[n_:]
    body[:len(tail)] += tail[:n_]
    if mix == 'light':  # balance the loop: match the last 0.5 s to the first 0.5 s with a gentle tilt over the final 2 s
        k = int(.5 * SR); r = lambda s: np.sqrt((s ** 2).mean()) + 1e-9
        ratio = np.clip(r(body[:k]) / r(body[-k:]), .5, 2.0); m = int(2 * SR)
        body[-m:] *= np.linspace(1, ratio, m)[:, None]
        z = int(.012 * SR); body[-z:] += np.linspace(0, 1, z)[:, None] * (body[0] - body[-1])[None, :]  # land exactly on the first sample
    body /= (np.abs(body).max() + 1e-9); body *= .6
    raw = wav + '.f32'; body.astype(np.float32).tofile(raw)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(r.split('I:')[-1].split('LUFS')[0]); gain = target - I
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw, '-af', f'volume={gain:.2f}dB', '-ar', str(SR), wav], check=True)
    os.remove(raw)


def measure(wav, loops=2):
    """Loudness, true peak, clipping, the loop seam (last vs first 100 ms), and the second-loop transition: the largest
    50 ms RMS step across the boundary when the file is played twice, compared with the largest step anywhere inside."""
    base = M.measure(wav)
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', wav, '-f', 'f32le', '-ac', '1', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32); two = np.concatenate([a] * loops); w = int(.05 * SR)
    rms = np.array([np.sqrt((two[i:i + w] ** 2).mean()) + 1e-9 for i in range(0, len(two) - w, w)])
    db = 20 * np.log10(rms); steps = np.abs(np.diff(db)); b = len(a) // w
    base.update(clipped_samples=int((np.abs(a) > .999).sum()), boundary_step_db=round(float(steps[b - 2:b + 1].max()), 2),
                max_inner_step_db=round(float(np.delete(steps, range(b - 2, b + 1)).max()), 2))
    return base

