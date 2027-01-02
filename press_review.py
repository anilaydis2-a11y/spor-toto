"""Independent pre-match press context. Never produces model inputs or scored picks."""
import re,json,unicodedata
from datetime import datetime,timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit,unquote
from medya import TZ,stamp,plain,links,fetch,url_ok
from toto_engine import league_code

# League, publication, host, index path, allowed article prefix
SITES=[
 ('SP1','AS','as.com','/futbol/primera/','/futbol/'),
 ('SP1','Mundo Deportivo','www.mundodeportivo.com','/futbol/laliga','/futbol/'),
 ('SP1','Málaga Hoy','www.malagahoy.es','/malaga_cf/','/'),
 ('SP1','Estadio Deportivo','www.estadiodeportivo.com','/futbol/','/futbol/'),
 ('I1','TuttoMercatoWeb','www.tuttomercatoweb.com','/serie-a/','/serie-a/'),
 ('I1','TuttoNapoli','www.tuttonapoli.net','/','/'),
 ('I1','TuttoJuve','www.tuttojuve.com','/','/'),
 ('I1','Sky Sport Italia','sport.sky.it','/calcio/serie-a','/calcio/serie-a/'),
 ('I1','Corriere dello Sport','www.corrieredellosport.it','/calcio/serie-a','/news/calcio/serie-a/'),
 ('P1','A Bola','www.abola.pt','/','/noticias/'),
 ('T1','Fotomaç','www.fotomac.com.tr','/fenerbahce','/'),
 ('T1','Fotomaç','www.fotomac.com.tr','/trabzonspor','/'),
 ('E0','Sky Sports','www.skysports.com','/football/news','/football/news/'),
 ('E0','Sports Mole','www.sportsmole.co.uk','/football/preview/','/football/')]
def norm(s):
    s=unicodedata.normalize('NFD',s.lower().replace('ı','i'))
    return re.sub('[^a-z0-9]+',' ',''.join(c for c in s if not unicodedata.combining(c))).strip()
def names(team):
    t=norm(team)
    return [t]+{'ac monza':['monza'],'como 1907':['como'],'malaga cf':['malaga'],'athletic bilbao':['athletic club'],'santander':['racing de santander'],'juventus':['juve'],'manchester city':['man city'],'tottenham':['spurs'],'leeds united':['leeds']}.get(t,[])
def contains(text,team):
    return any(' '+s+' ' in ' '+text+' ' for s in names(team))
def pair(g):return [g['home'],g['away'],g['time']]
def allowed(g,r,now):
    try:
        u=r['url']
        return (r['pair']==pair(g) and stamp(g['time'])-timedelta(days=8)<=stamp(r['at'])<=stamp(r['seen'])<=now
            and stamp(r['at'])<stamp(g['time']) and any(league_code(g)==code and r['source']==name
            and url_ok(u,host) and urlsplit(u).path.startswith(prefix) for code,name,host,_,prefix in SITES))
    except (KeyError,ValueError,TypeError):return False

TOPICS=[('Eksikler',r'infortun\w*|lesion\w*|squalificat\w*|sancionad\w*|sakat\w*|cezali|injur\w*|suspens\w*|ausencias'),
 ('Kadro ve taktik',r'formazioni|tattica|alineacion\w*|lineups|line ups|convocad\w*|kadrosu|muhtemel|esquema|tactica'),
 ('Form',r'racha|ultime cinque|ultimos cinco|unbeaten|imbattut\w*|invict\w*|yenilmez\w*'),
 ('Hedef ve motivasyon',r'pressione|presion|motiv\w*|hedef\w*|objetivo\w*|obiettivo\w*')]
def angle(g,text):
    # Only explicit unambiguous editorial leans. No odds, speculative team news or negations.
    votes=set()
    for part in re.split(r'[.!?;\n]',text):
        s=norm(part)
        if not s or len(s)>200 or re.search(r'\b(no|non|nao|not|sin|if|se|değil|degil|odds|quote|cuotas|apost\w*|bookmaker\w*|bet\w*|oran\w*)\b',s):continue
        if re.search(r'\b(prevediamo un pareggio|pronosticamos un empate|we predict a draw|prevemos um empate|beraberlik bekliyoruz)\b',s):votes.add('X')
        for i,team in enumerate(pair(g)[:2]):
            for name in names(team):
                if re.search(r'\b'+re.escape(name)+r' (?:e (?:la |il |o |a )?favorit[oa]|es (?:el |la )?favorit[oa]|are favourites|is the favourite|favorimiz)\b',s):
                    votes.add('12'[i])
    return next(iter(votes)) if len(votes)==1 else None

def analyze(g,source,url,doc,now):
    dates=re.findall(r'"datePublished"\s*:\s*"([^"]+T[^"]+)"',doc)
    if not dates or now>=stamp(g['time']):return
    at=stamp(dates[0])
    title=re.search(r'(?is)<h1\b[^>]*>(.*?)</h1>',doc) or re.search(r'(?is)<title>(.*?)</title>',doc)
    if not title:return
    title=plain(title[1])
    area=re.search(r'(?is)<article\b[^>]*>(.*?)</article>',doc)
    parts=[plain(p) for p in re.findall(r'(?is)<p\b[^>]*>(.*?)</p>',area[1] if area else doc)]
    body='\n'.join(p for p in parts if len(p)>45)[:5500]
    headline=norm(title)
    if not body or not all(contains(headline,t) for t in pair(g)[:2]):return
    if re.search(r'\b(highlights|diretta|live|directo|sonucu|risultato|femminile|women|femenino|primavera|u\d\d|basket|resumen|canli|transfer|pagelle)\b',headline):return
    topics=[name for name,pattern in TOPICS if re.search(r'\b(?:'+pattern+r')\b',norm(body))]
    vote=angle(g,body)
    if not topics and not vote:return
    row=dict(pair=pair(g),source=source,url=url,at=at.isoformat(),seen=now.isoformat(timespec='seconds'),
             note='Metinde geçen konular · '+', '.join(topics) if topics else 'Yazarın açık favori değerlendirmesi',lean=vote)
    if allowed(g,row,now):return row

def scan(games):
    errors=set()
    def read(url):
        try:return fetch(url)
        except Exception:errors.add(urlsplit(url).netloc);return ''
    feeds={'https://'+host+index:(code,name,prefix) for code,name,host,index,prefix in SITES if any(league_code(g)==code for g in games)}
    tasks={}
    with ThreadPoolExecutor(6) as pool:
        for base,doc in zip(feeds,pool.map(read,feeds)):
            code,name,prefix=feeds[base]
            for u in links(doc,base):
                path=urlsplit(u).path
                if not path.startswith(prefix) or len(path)<25:continue
                for g in games:
                    if league_code(g)==code and all(contains(norm(unquote(path)),t) for t in pair(g)[:2]):
                        if sum(x[0]==g and x[1]==name for x in tasks.values())<2:tasks[u]=(g,name)
        for url,doc in zip(tasks,pool.map(read,tasks)):
            g,name=tasks[url]
            try:r=analyze(g,name,url,doc,datetime.now(TZ))
            except (ValueError,TypeError):continue
            if r:yield g,r
    yield None,sorted(errors)

def update(state,online):
    notes=json.loads(Path('press_notes.json').read_text(encoding='utf8'))
    w=state[0]
    errors=[]
    now=datetime.now(TZ)
    if online and now<stamp(w['close']):
        for g,r in scan(w['games']):
            if g is None:errors=r
            elif stamp(r['seen'])<stamp(w['close']):
                seed=notes.setdefault(str(g['id']),[])
                if all(v['url']!=r['url'] for v in seed):seed.append(r)
    now=datetime.now(TZ)
    for week in state:
        archive={}
        for g in week['games']:
            k=str(g['id'])
            old=week.get('pressReview',{}).get(k,[])
            records={r['url']:r for r in old+notes.get(k,[]) if allowed(g,r,now)}
            if records:archive[k]=sorted(records.values(),key=lambda r:r['at'],reverse=True)[:12]
        if archive:week['pressReview']=archive
        else:week.pop('pressReview',None)
    rows=w.get('pressReview',{})
    return dict(matches=len(rows),articles=sum(map(len,rows.values())),errors=errors,checked=now.isoformat(timespec='seconds'))
