"""ish.json dagi sahnalardan video yig'adi: erkin litsenziyali tasvir (Wikimedia Commons) + ovoz + subtitr."""
import json, re, subprocess, time, os, sys, html
import requests
J = json.load(open('ish.json')); W, H = (1080, 1920) if J.get('tik') else (1280, 720); FPS = 30
S = requests.Session(); S.headers['User-Agent'] = 'video-zavod/1.0 (https://github.com/%s)' % os.environ.get('GITHUB_REPOSITORY', '')
run = lambda *a: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *map(str, a)], check=True)
if 'mavzu' in J:
    from mavzu import sahnalar, matnli
    J['sahna'] = matnli(S, J['mavzu'], J['matn'][:12000]) if (J.get('matn') or '').strip() else sahnalar(S, J['mavzu'], J.get('daqiqa', 1))
if 'sahna' in J:
    import soundfile as sf, numpy as np
    from kokoro_onnx import Kokoro
    K = Kokoro('kokoro-v1.0.int8.onnx', 'voices-v1.0.bin')
used, credits, buzuq = set(), [], set()
# mavzu rejimida olinmaydiganlar: eski kinolar va noxush kadrlar
BAD = re.compile(r'(?<!\d)1[89]\d\d(?!\d)|electrocut|\bdead|death|kill|hunt|slaughter|carcass|blood|abuse|circus|mating|\bsex|sea.?lion|dream|tarzan|trailer|vocaliz|toothpaste|statue|\btoy|cartoon|\bgame|\bsong', re.I)
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', s or ''))).strip()

BOSHQA = re.compile(r'\b(tanks?|panzer|engines?|vehicles?|aircraft|helicopters?|locomotives?|spiders?|zebrafish|finch(es)?|mussels?|football|rugby)\b', re.I)  # nomdosh, lekin boshqa narsa
TABIAT = re.compile(r'zoo|safari|national park|wildlife|reserve|in the wild|panthera|equus|loxodonta|giraffa', re.I)

XOTIRA = {}  # bir so'z bo'yicha qidiruv bir marta so'raladi

def find(q, all=False):  # q: qidiruv so'zi yoki aniq 'File:...' nomi
    src = dict(titles=q) if q.startswith('File:') else dict(generator='search', gsrsearch='filetype:video ' + q, gsrnamespace=6, gsrlimit=40)
    r = XOTIRA.get(q)
    for urinish in range(0 if r else 6):  # band bo'lsa yoki cheklov qo'ysa, kutib qayta so'raymiz
        x = S.get('https://commons.wikimedia.org/w/api.php', timeout=60, params=dict(action='query', format='json', **src, prop='videoinfo', viprop='url|size|extmetadata|derivatives', viurlwidth=320) | dict(maxlag=5))
        try: r = x.json()
        except ValueError: r = dict(error=x.text[:200])
        if 'error' not in r: break
        print('qidiruv', q, x.status_code, str(r['error'])[:300], file=sys.stderr); time.sleep(10 * (urinish + 1))
    if r.get('query'): XOTIRA[q] = r
    else: print('bosh javob', q, x.status_code, str(r)[:400], file=sys.stderr)
    out = []
    for p in sorted(r.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
        v = p['videoinfo'][0]; m = v['extmetadata']; lic = strip(m.get('LicenseShortName', {}).get('value'))
        if not re.match(r'(CC0|Public domain|CC BY \d)', lic, re.I) or v.get('duration', 0) < 5 or v['height'] < 480: continue
        if 'mavzu' in J and (lic.lower().startswith('public') or BAD.search(p['title']) or v['duration'] > 900): continue
        meta = ' '.join([p['title']] + [strip(m.get(k, {}).get('value')) for k in ('Categories', 'ImageDescription')])
        if 'mavzu' in J and any(b.group().lower() not in q.lower() for b in BOSHQA.finditer(meta)): continue
        d = [x for x in v.get('derivatives', []) if x.get('height') and 480 <= x['height'] <= 1080 and re.search(r'\.(webm|mp4|ogv|mov)(\?|$)', x['src'])]  # DASH/HLS ro'yxat fayllari emas
        url = max(d, key=lambda x: x['height'])['src'] if d else v['url']
        out.append(dict(tabiat=bool(TABIAT.search(meta)), t=p['title'], url=url, dur=v['duration'], h=v['height'], th=v.get('thumburl'), page=v['descriptionurl'], lic=lic, by=strip(m.get('Artist', {}).get('value'))[:80]))
    if 'mavzu' in J and not q.startswith('File:'):  # nomida shu so'z borlarigina
        w = re.compile(r'\b%s(e?s)?\b' % re.escape(q.split()[-1]), re.I)
        out = [c for c in out if w.search(c['t'])]
        out = [c for c in out if c['tabiat']] or out  # hayvon bo'lsa, faqat tabiat kadrlari (nomdosh dengiz, mashina, mashg'ulot emas)
    return out if q.startswith('File:') else [c for c in out if c['t'] not in buzuq and (all or c['t'] not in used)]

if 'qidir' in J:  # faqat nomzodlarni ko'rsatish: rasmlar varag'i va ro'yxat
    L = []
    for q in J['qidir']:
        for c in find(q)[:J.get('soni', 8)]:
            used.add(c['t']); n = len(L)
            try: open(f't{n}.jpg', 'wb').write(S.get(c['th'], timeout=60).content); time.sleep(.3); run('-i', f't{n}.jpg', '-vf', f"scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,drawtext=text='{n}':fontsize=34:fontcolor=yellow:box=1:boxcolor=black:x=4:y=4", '-frames:v', 1, f'c{n:03d}.png')
            except Exception as e: print(c['t'], e, file=sys.stderr); continue
            L.append(dict(n=n, q=q, t=c['t'], dur=round(c['dur']), h=c['h'], lic=c['lic']))
    run('-i', 'c%03d.png', '-vf', f'tile=5x{-(-len(L) // 5)}', '-frames:v', 1, 'natija.jpg')
    json.dump(dict(id=J['id'], royxat=L), open('manba.json', 'w'), ensure_ascii=False, indent=0); sys.exit()

def clip(q, need, name):
    q, _, at = q.partition('@')  # 'File:Nom.webm@12' = 12-soniyadan boshlab
    L = find(q)
    if not L:  # yangi klip qolmadi: shu so'z bo'yicha oldingilarini qayta ishlatamiz
        for x in list(used): used.discard(x)
        L = find(q)
    for c in L:
        try:
            with S.get(c['url'], stream=True, timeout=120) as r:
                r.raise_for_status()
                with open('src', 'wb') as f:
                    for b in r.iter_content(1 << 20): f.write(b)
            marta = sum(x['t'] == c['t'] for x in credits)  # shu klip qayta kelsa, keyingi joyidan boshlanadi
            start = float(at) if at else min(1.0, max(0, c['dur'] - need) / 2) if not marta else (1 + marta * need) % max(1, c['dur'] - need)
            run('-stream_loop', -1, '-ss', start, '-i', 'src', '-t', need, '-an', '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 16, name)
            used.add(c['t']); credits.append({k: c[k] for k in ('t', 'page', 'lic', 'by')}); time.sleep(1); return True
        except Exception as e: print('otkazildi', c['t'], e, file=sys.stderr); buzuq.add(c['t'])
    if any(c['t'] in used for c in find(q, True)):  # yangisi yuklanmadi: boshqa hayvon emas, shu so'zning oldingi klipi
        used.difference_update({c['t'] for c in find(q, True)}); return clip(q + (f'@{at}' if at else ''), need, name)
    return False

def klip(q, need, name):  # aniq so'z bo'yicha topilmasa: uning qismlari, keyin videoning boshqa so'zlari
    soz = q.partition('@')[0].split(); boshqa = [x for sc in J['sahna'] for x in (sc['q'] if isinstance(sc['q'], list) else [sc['q']])]
    for x in dict.fromkeys([q] + ([] if q.startswith('File:') else soz) + [x for x in boshqa if x != q]):
        if clip(x, need, name): return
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
        f = fr - done if k == len(qs) - 1 else fr // len(qs); klip(q, f / FPS, f'p{i}_{k}.mp4'); done += f; parts.append(f'p{i}_{k}.mp4')
    t += d; print(i, round(t, 1), flush=True)
sf.write('v.wav', np.concatenate(wav), sr)
if J.get('mening_ovozim'):  # talaffuz Kokoro'dan, ovoz tusi foydalanuvchi namunasidan (Chatterbox VC). Jumlalar orasidagi pauzada bo'linadi, vaqtlar o'zgarmaydi
    A, H = np.concatenate(wav), int(20 * sr); bolak, i = [], 0
    while i < len(A):
        e = len(A) if len(A) - i < H * 1.3 else i + int(H * .6) + int(np.argmin(np.convolve(np.abs(A[i + int(H * .6):i + H]), np.ones(sr // 5), 'same')))
        bolak.append((i, e)); i = e
    for k, (a, e) in enumerate(bolak): sf.write(f'vc{k}.wav', A[a:e], sr)
    subprocess.run([os.path.expanduser('~/vc/bin/python'), 'ovozim.py', 'namuna.wav', str(len(bolak))], check=True)
    B = np.zeros(len(A), 'float32')
    for k, (a, e) in enumerate(bolak):
        x, s = sf.read(f'vcn{k}.wav', dtype='float32'); x = np.interp(np.arange(e - a) * s / sr, np.arange(len(x)), x, right=0) if s != sr else x; n = min(len(x), e - a); B[a:a + n] = x[:n]
    sf.write('v.wav', B, sr); os.remove('namuna.wav')
open('l.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
open('s.srt', 'w').write('\n'.join(f'{i+1}\n{ts(a)} --> {ts(b)}\n{x}\n' for i, (a, b, x) in enumerate(subs)))
br = int(min(6000, 90 * 8000 / t - 140))  # fayl 95 MB dan oshmasin
run('-f', 'concat', '-safe', 0, '-i', 'l.txt', '-i', 'v.wav', '-vf', "subtitles=s.srt:force_style='FontName=DejaVu Sans,FontSize=%d,Outline=1.2,Shadow=0,MarginV=%d'" % ((11, 60) if J.get('tik') else (17, 24)),
    '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', 48000, '-c:v', 'libx264', '-preset', 'medium', '-b:v', f'{br}k', '-maxrate', f'{br}k', '-bufsize', f'{br*2}k', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-shortest', 'natija.mp4')
json.dump(dict(id=J['id'], nom=J.get('nom') or J.get('mavzu', J['id']), matnli=bool(J.get('matn')), uzunlik=round(t, 1), hajm=os.path.getsize('natija.mp4'), manbalar=credits), open('manba.json', 'w'), ensure_ascii=False, indent=1)
