"""Lamplight audio (lamplight-1): one short original motif, three variations, rendered in code on GeneralUser GS.

The motif ("the room"): a rising fourth, a step down, home: 5 - 1' - 7 - 5 (in D: A4 D5 C#5 A4). It is the first thing
heard in every variation, starting on the first frame (no fade-in), so the sound is recognizable before anything else.
  still    night and rest: D major, 54 bpm, warm pad and low piano, motif an octave down, long room.
  morning  first light: G major, 66 bpm, piano in moving eighths over light strings, motif up high.
  reflect  writing and reading: F major, 60 bpm, harp and pad, motif in the middle register.
Loops cleanly: the piece is rendered past its end and the reverb tail is folded back onto the start, so the last frame
flows into the first. Loudness is measured (-17 LUFS integrated target, -1.5 dBTP); nobody in this pipeline can listen.
"""
import os, subprocess, sys, zlib, json
import numpy as np, tinysoundfont
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000
SF = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'soundfont', 'GeneralUser-GS.sf2')
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
def n(s): return 12 * (int(s[-1]) + 1) + NOTE[s[:-1]]

VAR = {
    'still':   dict(bpm=54, lead=0, pad=89, strings=None, motif=['A3', 'D4', 'C#4', 'A3'], vel=54,
                    chords=[('D2', ['D3', 'A3', 'F#4']), ('B1', ['B2', 'F#3', 'D4']), ('G1', ['G2', 'D3', 'B3']), ('A1', ['A2', 'E3', 'C#4'])], arp=None),
    'morning': dict(bpm=66, lead=0, pad=89, strings=49, motif=['D5', 'G5', 'F#5', 'D5'], vel=50,
                    chords=[('G2', ['G3', 'D4', 'B4']), ('F#2', ['D3', 'A3', 'F#4']), ('E2', ['E3', 'B3', 'G4']), ('C2', ['C3', 'G3', 'E4'])], arp='eighths'),
    'reflect': dict(bpm=60, lead=46, pad=89, strings=None, motif=['C4', 'F4', 'E4', 'C4'], vel=62,
                    chords=[('F2', ['F3', 'C4', 'A4']), ('A1', ['A2', 'E3', 'C4']), ('Bb1', ['Bb2', 'F3', 'D4']), ('F2', ['F3', 'C4', 'A4'])], arp='quarters'),
}


def events(v, total, rng):
    beat = 60 / v['bpm']; bar = 4 * beat
    ev = []
    # the motif first, from frame 0: quarter, quarter, eighth, dotted half
    durs = [1, 1, .5, 2.5]; t = 0.02
    for k, d in zip(v['motif'], durs): ev.append((t, 3, n(k), v['vel'], d * beat * 1.05)); t += d * beat
    # a quieter echo of the motif in the second half, so a replay still meets it
    t2 = max(total * .55, t + bar)
    if t2 + 5 * beat < total:
        for k, d in zip(v['motif'], durs): ev.append((t2, 3, n(k) + (12 if v['bpm'] < 60 else 0), int(v['vel'] * .72), d * beat * 1.05)); t2 += d * beat
    i, tc = 0, 0.0
    while tc < total + 4:
        bass, pad = v['chords'][i % len(v['chords'])]
        for k in pad: ev.append((tc, 1, n(k), 34, bar + .4))
        if v['strings']:
            for k in pad[:2]: ev.append((tc, 2, n(k), 26, bar + .4))
        ev.append((tc, 0, n(bass), 40, bar))
        if v['arp']:
            seq = [pad[0], pad[1], pad[2], pad[1]] * (2 if v['arp'] == 'eighths' else 1)
            step = beat / 2 if v['arp'] == 'eighths' else beat
            for j, k in enumerate(seq):
                if tc + j * step > 1.6:  # leave the first notes to the motif alone
                    ev.append((tc + j * step + rng.normal(0, .006), 0, n(k) + 12, int(np.clip(rng.normal(30, 3), 22, 38)), step * 1.6))
        tc += bar; i += 1
    return ev


def synth(v, total, rng):
    s = tinysoundfont.Synth(samplerate=SR, gain=-6); sf = s.sfload(SF)
    s.program_select(0, sf, 0, 0); s.program_select(1, sf, 0, v['pad'])
    if v['strings']: s.program_select(2, sf, 0, v['strings'])
    s.program_select(3, sf, 0, v['lead'])
    ev = events(v, total, rng)
    tl = sorted([(t, 1, ch, k, vel) for t, ch, k, vel, d in ev] + [(t + d, 0, ch, k, 0) for t, ch, k, vel, d in ev], key=lambda x: (x[0], x[1]))
    N = int((total + 4.5) * SR); out = np.zeros((N, 2), np.float32); pos = 0
    for t, on, ch, k, vel in tl:
        tgt = min(int(max(t, 0) * SR), N)
        if tgt > pos: out[pos:tgt] = np.frombuffer(s.generate(tgt - pos), dtype=np.float32).reshape(-1, 2); pos = tgt
        if on: s.noteon(ch, k, vel)
        else: s.noteoff(ch, k)
    if pos < N: out[pos:] = np.frombuffer(s.generate(N - pos), dtype=np.float32).reshape(-1, 2)
    return out


def reverb(x, rng, secs=3.0, wet=.3):
    L = int(secs * SR); t = np.arange(L) / SR
    ir = np.stack([rng.standard_normal(L), rng.standard_normal(L)], 1) * np.exp(-t / (secs / 6.5))[:, None]
    ir = sosfilt(butter(2, 5200, 'low', fs=SR, output='sos'), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    y = np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
    return (1 - wet) * x + wet * y * .9


def make(var, total, wav, key=''):
    rng = np.random.default_rng(zlib.crc32((var + key).encode()))
    x = reverb(synth(VAR[var], total, rng), rng)
    f = int(.004 * SR); x[:f] *= np.linspace(0, 1, f)[:, None]  # 4 ms: the first note still lands on frame 0, without a click
    n_ = int(total * SR); body, tail = x[:n_].copy(), x[n_:]
    body[:len(tail)] += tail[:n_]  # fold the tail onto the start: the loop has no seam
    body /= (np.abs(body).max() + 1e-9); body *= .7
    raw = wav + '.f32'; body.astype(np.float32).tofile(raw)
    # linear gain to -17 LUFS (one measurement pass): no dynamic processing that could smear the loop point
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(r.split('I:')[-1].split('LUFS')[0]); gain = -17 - I
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw,
                    '-af', f'volume={gain:.2f}dB', '-ar', str(SR), wav], check=True)
    os.remove(raw)


def measure(wav):
    """Return integrated loudness, true peak, and the loop seam (RMS of the last vs first 100 ms) in dB."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(r.split('I:')[-1].split('LUFS')[0]); TP = float(r.split('Peak:')[-1].split('dBFS')[0])
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', wav, '-f', 'f32le', '-ac', '1', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32); k = int(.1 * SR)
    rms = lambda s: 20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9)
    jump = abs(float(a[-1]) - float(a[0]))
    first_note = next((i / SR for i in range(0, len(a), 48) if abs(a[i]) > .02), None)
    return dict(lufs=I, true_peak=TP, seam_db=round(rms(a[-k:]) - rms(a[:k]), 2), sample_jump=round(jump, 4), first_sound_s=first_note)

