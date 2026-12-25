"""Mavzudan sahnalar: matn Vikipediyadan (CC BY-SA), tasvir so'zi maqola nomidan."""
import re

def api(S, til, **p):
    return S.get(f'https://{til}.wikipedia.org/w/api.php', timeout=60, params=dict(action='query', format='json', redirects=1, **p)).json().get('query', {})

LUGAT = {"sher":"Lion","fil":"Elephant","jirafa":"Giraffe","yo'lbars":"Tiger","bo'ri":"Wolf","ayiq":"Bear","zebra":"Zebra",
    "gepard":"Cheetah","qoplon":"Leopard","begemot":"Hippopotamus","timsoh":"Crocodile","maymun":"Monkey","tulki":"Fox","bug'u":"Deer",
    "burgut":"Eagle","kit":"Whale","delfin":"Dolphin","akula":"Shark","ilon":"Snake","kenguru":"Kangaroo","panda":"Giant panda",
    "tuya":"Camel","karkidon":"Rhinoceros"}

def maqola(S, soz):
    """Ingliz Vikipediyasidagi mos maqola nomi. Avval inglizcha nom, keyin o'zbekchadan havola, keyin qidiruv."""
    def aniq(til, t, **p):
        for x in api(S, til, titles=t, prop='pageprops' + ('|langlinks' if p else ''), **p).get('pages', {}).values():
            if 'missing' not in x and 'disambiguation' not in x.get('pageprops', {}): return x
    soz = re.sub('[‘’ʻʼ`]', "'", soz)
    if soz.lower() in LUGAT: return LUGAT[soz.lower()]
    T = soz[:1].upper() + soz[1:]
    uz = aniq('uz', T, lllang='en')
    if uz and uz.get('langlinks'): return uz['langlinks'][0]['*']
    en = aniq('en', T)
    if en: return en['title']
    r = api(S, 'en', list='search', srsearch=soz, srlimit=1).get('search')
    return r[0]['title'] if r else None

def gaplar(S, nom):
    x = next(iter(api(S, 'en', titles=nom, prop='extracts', explaintext=1).get('pages', {}).values()))
    t = x.get('extract', '')
    t = re.split(r'\n=+ (?:See also|References|Notes|External links|Further reading|Bibliography) =+', t)[0]
    t = re.sub(r'\n=+[^\n]*=+', '\n', t)
    for _ in range(3): t = re.sub(r'\s*\([^()]*\)', '', t)
    g = re.split(r'(?<=[.!?])\s+(?=[A-Z])', re.sub(r'\s+', ' ', t).strip())
    return [s for s in g if 30 < len(s) < 260 and '{' not in s]

def sahnalar(S, mavzu, daqiqa):
    sozlar = [s.strip() for s in re.split(r'[,;\n]+', mavzu) if s.strip()][:40]
    topildi = [m for m in (maqola(S, s) for s in sozlar) if m]
    if not topildi: raise SystemExit('Mavzu bo‘yicha maqola topilmadi: ' + mavzu)
    limit = int(min(float(daqiqa), 10) * 140 / len(topildi))  # har bir maqolaga so'z
    out = []
    for nom in topildi:
        n, qism = 0, []
        for s in gaplar(S, nom):
            if n and n + len(s.split()) > limit: break
            qism.append(s); n += len(s.split())
            if sum(len(x.split()) for x in qism) >= 22:  # har ~9 soniyada yangi kadr
                out.append(dict(q=re.sub(r'\s*\(.*', '', nom), matn=' '.join(qism))); qism = []
        if qism: out.append(dict(q=re.sub(r'\s*\(.*', '', nom), matn=' '.join(qism)))
    return out
