"""Sound checks by measurement (nobody in this pipeline can hear; the owner's ear decides what is good).

    python3 tools/illustrated/audio_qa.py --store [--write]     every track in the art store, at the level it plays in a film
    python3 tools/illustrated/audio_qa.py film.mp4 [...]        finished films (exit 1 if one fails)

Each file is judged as it plays: leveled to -18.5 LUFS with peaks under -1.8 dBFS. Errors stop a track from being used in a NEW post:
  silence     half a second or more below -50 dBFS
  early fade  the last second is 20 dB or more below the middle level (an ending that dies before the loop restarts)
  clipping    3 or more full-scale samples in a row in the source, or a peak over -1.0 dBFS in the film
  mono        more than 6 dB lost when both sides are summed (a phone has one small speaker)
  phone       quieter than -31 LUFS through a small speaker (mono, nothing under 300 Hz)
  seam        a jump where the end meets the beginning that is far larger than any step around it (a click)
Warnings are printed and never block: phone under -27, mono loss over 3 dB, a tail 12 dB down, a wide swing.
"""
import json, os, re, subprocess, sys
import numpy as np
SR = 48000
PHONE = 'pan=mono|c0=.5*c0+.5*c1,highpass=f=300:p=2,highpass=f=300:p=2,lowpass=f=12000,pan=stereo|c0=c0|c1=c0'
MONO = 'pan=stereo|c0=.5*c0+.5*c1|c1=.5*c0+.5*c1'


def loud(path, af='anull', t=None):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', path] + (['-t', str(t)] if t else []) + ['-af', af + ',ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[1]
    return float(re.search(r'I:\s+(-?[\d.]+)', e)[1]), float(re.search(r'Peak:\s+(-?[\d.]+|-inf)', e)[1])


def samples(path, t=None):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path] + (['-t', str(t)] if t else []) + ['-vn', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).astype(float)


def measure(path, seconds=None, film=False):
    if film and not seconds: seconds = int(len(samples(path)) / SR + .3)   # AAC pads the file by a few milliseconds past the loop
    x = samples(path, seconds); I, pk = loud(path, t=seconds); ph, _ = loud(path, PHONE, seconds); mo, _ = loud(path, MONO, seconds)
    g = 0 if film else min(-18.5 - I, -1.8 - pk); m = x.mean(1) * 10 ** (g / 20); w = SR // 2
    db = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    env = np.array([db(m[i:i + w]) for i in range(0, len(m) - w + 1, w // 2)]); mid = float(np.median(env)); tail = db(m[-SR:])
    full = np.abs(x).max(1) >= .9995; run = best = 0
    for v in full[np.flatnonzero(full)[0]:np.flatnonzero(full)[-1] + 1] if full.any() else []: run = run + 1 if v else 0; best = max(best, run)
    k = np.abs(np.diff(np.concatenate([m[-2400:], m[:2400]]))); near = np.sort(k)[-25:-1].mean() + 1e-9
    d = dict(lufs=round(I + g, 1), peak=round(pk + g, 1), phone=round(ph + g, 1), mono_loss=round(I - mo, 1), quietest=round(float(env.min()), 1), tail_down=round(mid - tail, 1), seam=round(float(k[2399] / near), 1), seconds=round(len(x) / SR, 2))
    err, warn = [], []
    if env.min() < -50: err.append(f'silence ({env.min():.0f} dBFS)')
    if mid - tail >= 20: err.append(f'early fade (last second {mid - tail:.0f} dB down)')
    elif mid - tail >= 12: warn.append(f'the last second is {mid - tail:.0f} dB down')
    if best >= 3 or (film and pk > -1.0): err.append('clipping')
    if d['mono_loss'] > 6: err.append(f"loses {d['mono_loss']} dB in mono")
    elif d['mono_loss'] > 3: warn.append(f"loses {d['mono_loss']} dB in mono")
    if d['phone'] < -31: err.append(f"nearly silent on a phone ({d['phone']} LUFS)")
    elif d['phone'] < -27: warn.append(f"quiet on a phone ({d['phone']} LUFS)")
    if k[2399] > .02 and d['seam'] > 4: err.append(f"a click where the loop restarts ({d['seam']}x)")
    return dict(d, errors=err, warnings=warn)


def store_report(st):
    out = {}
    for i in sorted(st.tracks):
        t = st.sound.get('tracks', {}).get(i)
        if t: out[i] = {s: measure(st.file(f['file'])) for s, f in t['files'].items() if s != 'full'}
        else: out[i] = {'13': measure(st.audio(i))}
        fix = (st.sound.get('repairs') or {}).get(i)
        if fix and not st.repaired(i): out[i]['repair'] = measure(st.file(fix['file']))
    return out


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if '--store' in sys.argv:
        from illustrated.store import open_store
        st = open_store(); r = store_report(st); bad = 0
        for i, v in r.items():
            for s, q in v.items():
                if q['errors'] or q['warnings']: print(f"{i:<13}{s:<7}phone {q['phone']:<7}{'FAIL ' + '; '.join(q['errors']) if q['errors'] else ''} {'note: ' + '; '.join(q['warnings']) if q['warnings'] else ''}")
                bad += bool(q['errors'])
        print(len(r), 'tracks measured,', bad, 'files with errors')
        if '--write' in sys.argv: json.dump(r, open(st.file('register', 'audio-qa.json'), 'w'), indent=1)
    else:
        n = 0
        for f in sys.argv[1:]: q = measure(f, film=True); n += bool(q['errors']); print(os.path.basename(f), json.dumps(q))
        sys.exit(1 if n else 0)
