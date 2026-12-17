"""Musique du stade Éléphant : INTRO + OUTRO de Pet Racer mélangés en une boucle longue.
py elephant_racer.py <dossier Music de Pet Racer> <sortie.ogg>"""
import sys, os, re, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import load, SR
R, out = sys.argv[1], sys.argv[2]
I = load(R + '/INTRO.WAV').astype(np.float64); O = load(R + '/OUTRO.WAV').astype(np.float64)
O = np.roll(O, -13, axis=0)                     # recalage au sample près (mesuré)
n = len(I); bar = n / 12; ph = [0, 4, 8]       # 3 phrases de 4 mesures
src = {'I': I, 'O': O, 'M': 0.55 * (I + O)}
# 5 tours de 24 s : chaque phrase prend sa source (I = INTRO, O = OUTRO, M = les deux)
plan = ['III', 'OOO', 'IOM', 'MMO', 'OIM']
fade = int(0.01 * SR); w = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
total = len(plan) * n; y = np.zeros((total, 2))
for c, row in enumerate(plan):
    for p, s in enumerate(row):
        a = int(round(ph[p] * bar)); e = int(round((ph[p] + 4) * bar))
        seg = np.r_[src[s][a:e], src[s][e % n:e % n + fade]] if e < n else np.r_[src[s][a:e], src[s][:fade]]
        seg = seg.copy(); seg[:fade] *= w[:, None]; seg[-fade:] *= w[::-1, None]
        pos = c * n + a; end = pos + len(seg)
        if end <= total: y[pos:end] += seg
        else: k = total - pos; y[pos:] += seg[:k]; y[:end - total] += seg[k:]
wav = out[:-4] + '.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', wav], input=y.astype(np.float32).tobytes(), check=True)
r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'volume={-10 - lufs:.2f}dB,alimiter=limit=0.95:attack=2:release=60:level=false',
                '-ar', '22050', '-c:a', 'libvorbis', '-b:a', '88k', out], check=True)
os.remove(wav)
print(f'{out}: {total / SR:.1f} s, LUFS avant {lufs:.1f} -> -10')
