"""Tayyor videoni Instagram Reels sifatida joylaydi. Token GitHub Secrets'dan (IG_TOKEN), hech qayerga yozilmaydi."""
import json, os, sys, time, requests
url, T = sys.argv[1], os.environ.get('IG_TOKEN', '')
J = json.load(open('ish.json')); M = json.load(open('n/manba.json'))
G = 'https://graph.instagram.com/v23.0'

def javob(r):
    d = r.json()
    if 'error' in d: raise RuntimeError(d['error'].get('message', 'Instagram xatosi'))
    return d

try:
    if not T: raise RuntimeError("IG_TOKEN siri qo'shilmagan")
    H = {'Authorization': 'Bearer ' + T}
    manba = ', '.join(dict.fromkeys(f"{c['by'] or '?'} ({c['lic']})" for c in M['manbalar']))
    matn = (J.get('izoh') or M['nom']) + '\n\nText: Wikipedia (CC BY-SA). Video: Wikimedia Commons — ' + manba
    c = javob(requests.post(G + '/me/media', headers=H, data=dict(media_type='REELS', video_url=url, caption=matn[:2200]), timeout=60))['id']
    for _ in range(90):
        s = javob(requests.get(f'{G}/{c}', headers=H, params=dict(fields='status_code,status'), timeout=60))
        if s['status_code'] != 'IN_PROGRESS': break
        time.sleep(10)
    if s['status_code'] != 'FINISHED': raise RuntimeError(s.get('status') or s['status_code'])
    i = javob(requests.post(G + '/me/media_publish', headers=H, data=dict(creation_id=c), timeout=120))['id']
    p = requests.get(f'{G}/{i}', headers=H, params=dict(fields='permalink'), timeout=60).json()
    M['ig'] = dict(ok=True, havola=p.get('permalink', ''))
except Exception as e:
    M['ig'] = dict(ok=False, xato=str(e).replace(T, '***') if T else str(e))
json.dump(M, open('n/manba.json', 'w'), ensure_ascii=False, indent=1)
