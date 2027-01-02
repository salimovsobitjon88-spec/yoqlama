"""Ovoz namunasini shifrlangan holda olish. Ombor ochiq, shuning uchun har ishda bir martalik RSA kalit yaratiladi:
  ochiq kalit arxivdagi <id>.json ga yoziladi, ilova namunani AES bilan, AES kalitini RSA bilan shifrlab «ovoz-sir» shoxiga <id>.json qilib qo'yadi.
  python kalit.py boshla   -> a/<id>.json ga 'ovoz_kalit' qo'shadi;   python kalit.py kut -> namuna.wav"""
import base64, json, os, subprocess, sys, time, urllib.request
from cryptography.hazmat.primitives import hashes, serialization as s
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
i = os.environ['ISH_ID']; P = os.path.join(os.environ.get('RUNNER_TEMP', '/tmp'), 'ovoz.pem')
if sys.argv[1] == 'boshla':
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048); open(P, 'wb').write(k.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()))
    f = f'a/{i}.json'; j = json.load(open(f)); j |= dict(holat='ovoz', ovoz_kalit=base64.b64encode(k.public_key().public_bytes(s.Encoding.DER, s.PublicFormat.SubjectPublicKeyInfo)).decode()); json.dump(j, open(f, 'w'), ensure_ascii=False); sys.exit()
U = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/contents/{i}.json?ref=ovoz-sir"; d = None
for n in range(360):  # 1 soatgacha kutadi
    try: d = json.load(urllib.request.urlopen(urllib.request.Request(U, headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github.raw+json'}), timeout=60)); break
    except Exception as e:
        if getattr(e, 'code', 0) != 404: print(e, flush=True)
    time.sleep(10)
if not d: sys.exit("Ovoz namunasi kelmadi: buyurtma bergandan keyin ilovani 2-3 daqiqa ochiq qoldiring")
b = lambda q: base64.b64decode(d[q]); k = s.load_pem_private_key(open(P, 'rb').read(), None); os.remove(P)
a = k.decrypt(b('kalit'), padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
open('namuna.xom', 'wb').write(AESGCM(a).decrypt(b('iv'), b('ovoz'), i.encode()))
r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'namuna.xom', '-t', '15', '-af', 'highpass=f=70,afftdn=nf=-30,silenceremove=start_periods=1:start_threshold=-42dB,loudnorm=I=-20:TP=-2', '-ar', '24000', '-ac', '1', 'namuna.wav']); os.remove('namuna.xom')
if r.returncode: sys.exit("Ovoz namunasi o'qilmadi, ilovada qayta yozib ko'ring")
print('namuna olindi')
