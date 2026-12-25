"""ish.json dagi sahnalardan video yig'adi: erkin litsenziyali tasvir (Wikimedia Commons) + ovoz + subtitr."""
import json, re, subprocess, time, os, sys, html
import requests, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
J = json.load(open('ish.json')); W, H = (1080, 1920) if J.get('tik') else (1280, 720); FPS = 30
S = requests.Session(); S.headers['User-Agent'] = 'video-zavod/1.0 (https://github.com/%s)' % os.environ.get('GITHUB_REPOSITORY', '')
run = lambda *a: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *map(str, a)], check=True)
K = Kokoro('kokoro-v1.0.int8.onnx', 'voices-v1.0.bin'); used, credits = set(), []
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', s or ''))).strip()

def find(q):
    r = S.get('https://commons.wikimedia.org/w/api.php', timeout=60, params=dict(action='query', format='json', generator='search',
        gsrsearch='filetype:video ' + q, gsrnamespace=6, gsrlimit=30, prop='videoinfo', viprop='url|size|extmetadata|derivatives')).json()
    out = []
    for p in sorted(r.get('query', {}).get('pages', {}).values(), key=lambda p: p['index']):
        v = p['videoinfo'][0]; m = v['extmetadata']; lic = strip(m.get('LicenseShortName', {}).get('value'))
        if p['title'] in used or not re.match(r'(CC0|Public domain|CC BY \d)', lic, re.I) or v.get('duration', 0) < 5 or v['height'] < 480: continue
        d = [x for x in v.get('derivatives', []) if x.get('height') and 480 <= x['height'] <= 1080]
        url = max(d, key=lambda x: x['height'])['src'] if d else v['url']
        out.append(dict(t=p['title'], url=url, dur=v['duration'], page=v['descriptionurl'], lic=lic, by=strip(m.get('Artist', {}).get('value'))[:80]))
    return out

def clip(q, need, name):
    for c in find(q):
        try:
            with S.get(c['url'], stream=True, timeout=120) as r:
                r.raise_for_status()
                with open('src', 'wb') as f:
                    for b in r.iter_content(1 << 20): f.write(b)
            start = min(1.0, max(0, c['dur'] - need) / 2)
            run('-stream_loop', -1, '-ss', start, '-i', 'src', '-t', need, '-an', '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 16, name)
            used.add(c['t']); credits.append({k: c[k] for k in ('t', 'page', 'lic', 'by')}); time.sleep(1); return
        except Exception as e: print('otkazildi', c['t'], e, file=sys.stderr)
    raise SystemExit(f'Tasvir topilmadi: {q}')

parts, subs, wav, t = [], [], [], 0.0
ts = lambda s: '%02d:%02d:%02d,%03d' % (s // 3600, s // 60 % 60, s % 60, s * 1000 % 1000)
for i, sc in enumerate(J['sahna']):
    a = []
    for sent in re.split(r'(?<=[.!?])\s+', sc['matn'].strip()):
        x, sr = K.create(sent, voice=J.get('ovoz', 'am_michael'), speed=J.get('tezlik', .95), lang=J.get('til', 'en-us'))
        w = sent.split(); L = len(x) / sr; n = max(1, round(len(w) / 7)); at = t + sum(map(len, a)) / sr
        for k in range(n): subs.append((at + L * k / n, at + L * (k + 1) / n, ' '.join(w[len(w) * k // n:len(w) * (k + 1) // n])))
        a += [x, np.zeros(int(sr * .35), 'float32')]
    a = np.concatenate(a); a = np.pad(a, (0, -len(a) % (sr // FPS))); d = len(a) / sr; wav.append(a)
    qs = sc['q'] if isinstance(sc['q'], list) else [sc['q']]; fr = round(d * FPS); done = 0
    for k, q in enumerate(qs):
        f = fr - done if k == len(qs) - 1 else fr // len(qs); clip(q, f / FPS, f'p{i}_{k}.mp4'); done += f; parts.append(f'p{i}_{k}.mp4')
    t += d; print(i, round(t, 1), flush=True)
sf.write('v.wav', np.concatenate(wav), sr)
open('l.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
open('s.srt', 'w').write('\n'.join(f'{i+1}\n{ts(a)} --> {ts(b)}\n{x}\n' for i, (a, b, x) in enumerate(subs)))
br = int(min(6000, 90 * 8000 / t - 140))  # fayl 95 MB dan oshmasin
run('-f', 'concat', '-safe', 0, '-i', 'l.txt', '-i', 'v.wav', '-vf', "subtitles=s.srt:force_style='FontName=DejaVu Sans,FontSize=%d,Outline=1.2,Shadow=0,MarginV=%d'" % ((11, 60) if J.get('tik') else (17, 24)),
    '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', 48000, '-c:v', 'libx264', '-preset', 'medium', '-b:v', f'{br}k', '-maxrate', f'{br}k', '-bufsize', f'{br*2}k', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-shortest', 'natija.mp4')
json.dump(dict(id=J['id'], uzunlik=round(t, 1), hajm=os.path.getsize('natija.mp4'), manbalar=credits), open('manba.json', 'w'), ensure_ascii=False, indent=1)
