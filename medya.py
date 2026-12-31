"""On Beş. Public editorial previews only. No prices, public tickets, or model inputs."""
import html,json,re,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin,urlsplit,quote
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo
from toto_engine import key,league_code

TZ=ZoneInfo('Europe/Istanbul')
UK=ZoneInfo('Europe/London')
PT=ZoneInfo('Europe/Lisbon')
SITE='https://anilaydis2-a11y.github.io/spor-toto/status.json'
SM='https://www.sportsmole.co.uk/football/preview/'
BBC='https://feeds.bbci.co.uk/sport/football/rss.xml'
T72='https://the72.co.uk/category/predictions/'
OBS='https://observador.pt/seccao/prognosticos/'
REC='https://www.record.pt/casas-de-apostas/'
SKY='https://www.skysports.com/football/news'
LOCAL_RSS={
    'SP1':('https://feeds.as.com/mrss-s/pages/as/site/as.com/section/futbol/subsection/primera/','AS','as.com'),
    'I1':('https://sport.sky.it/rss/sport_calcio_serie-a.xml','Sky Sport Italia','sport.sky.it'),
    'T1':('https://www.fotomac.com.tr/rss/anasayfa.xml','Fotomaç','www.fotomac.com.tr')}
SOURCES={'Sky Sports':'www.skysports.com','Sports Mole':'www.sportsmole.co.uk','BBC Sport':'www.bbc.com','The72':'the72.co.uk',
         'Observador':'observador.pt','Record':'www.record.pt'}
COUNTRIES={'E0':'İngiltere','E1':'İngiltere','P1':'Portekiz','T1':'Türkiye','D1':'Almanya','F1':'Fransa','I1':'İtalya','SP1':'İspanya','N1':'Hollanda','B1':'Belçika'}
# For other competitions accept only explicit score predictions in local newspaper headlines.
LOCAL={
'T1':('tr','TR','skor tahmini',{'fanatik.com.tr':'Fanatik','sporx.com':'Sporx','fotomac.com.tr':'Fotomaç','milliyet.com.tr':'Milliyet','hurriyet.com.tr':'Hürriyet','ntvspor.net':'NTV Spor'}),
'D1':('de','DE','Ergebnistipp',{'bild.de':'Bild','kicker.de':'kicker','sport1.de':'Sport1','sport.de':'sport.de'}),
'F1':('fr','FR','pronostic',{'lequipe.fr':"L’Équipe",'sofoot.com':'So Foot','ouest-france.fr':'Ouest-France','rmcsport.bfmtv.com':'RMC Sport'}),
'I1':('it','IT','pronostico',{'gazzetta.it':'La Gazzetta dello Sport','tuttosport.com':'Tuttosport','corrieredellosport.it':'Corriere dello Sport'}),
'SP1':('es','ES','pronóstico',{'as.com':'AS','marca.com':'Marca','mundodeportivo.com':'Mundo Deportivo','sport.es':'Sport'}),
'N1':('nl','NL','voorspelling',{'vi.nl':'Voetbal International','ad.nl':'AD','voetbalprimeur.nl':'VoetbalPrimeur'}),
'B1':('nl','BE','voorspelling',{'voetbalnieuws.be':'VoetbalNieuws','sporza.be':'Sporza','hln.be':'HLN','voetbalkrant.com':'Voetbalkrant'})}
EXTRA={'spurs':'tottenham','brightonandhovealbion':'brighton','coventrycity':'coventry','wolverhamptonwanderers':'wolves','sporting':'splisbon','slbenfica':'benfica','westhamutd':'westham','nottmforest':'nottmforest','newcastleutd':'newcastle','manutd':'manunited','mancity':'mancity','fcporto':'porto','birminghamcity':'birmingham','ipswichtown':'ipswich','brightonhovealbion':'brighton','psv':'psveindhoven'}
VENUES={'MKM Stadium':'Hull City','Tottenham Hotspur Stadium':'Tottenham','Hill Dickinson Stadium':'Everton','Coventry Building Society Arena':'Coventry','Selhurst Park':'Crystal Palace','Craven Cottage':'Fulham','Old Trafford':'Manchester United',"St James' Park":'Newcastle United','Villa Park':'Aston Villa','Portman Road':'Ipswich Town','Emirates Stadium':'Arsenal','Anfield':'Liverpool','Stamford Bridge':'Chelsea','Etihad Stadium':'Manchester City','American Express Stadium':'Brighton','Amex Stadium':'Brighton','Stadium of Light':'Sunderland','Vitality Stadium':'Bournemouth','Elland Road':'Leeds United','City Ground':'Nottingham Forest','The City Ground':'Nottingham Forest','Gtech Community Stadium':'Brentford'}
def club(t):
    t=key(t)
    return EXTRA.get(t,t)
def stamp(t):
    d=datetime.fromisoformat(t.replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('timezone')
    return d.astimezone(TZ)
def identity(g):
    return [g[k] for k in ('time','home','away','feed','tournament')]
def plain(s):
    s=re.sub(r'(?is)<(script|style|svg)\b.*?</\1>',' ',s)
    s=re.sub(r'(?i)</(?:p|li|h[1-6]|div|tr)>','\n',s)
    return '\n'.join(' '.join(l.split()) for l in html.unescape(re.sub('<[^>]+>',' ',s)).splitlines() if l.strip())
def url_ok(url,host):
    p=urlsplit(url)
    return p.scheme=='https' and p.netloc==host and not re.search(r'[\s\\<>"]',url) and len(url)<1000
def fetch(url):
    a=subprocess.run(['curl','-fsS','--compressed','--proto','=https','--max-filesize','3500000','--connect-timeout','4','--max-time','9','-A','OnBes-Football-Previews/1.0',url],capture_output=True,check=True,timeout=11)
    return a.stdout.decode('utf-8-sig')
def links(doc,base):
    for u in dict.fromkeys(re.findall(r'(?i)href=["\x27]([^"\x27]+)["\x27]',doc)):
        url=urljoin(base,html.unescape(u)).split('?')[0].split('#')[0]
        if url_ok(url,urlsplit(base).netloc):yield url
def published(doc):
    m=re.search(r'"datePublished"\s*:\s*"([^"]+)"',doc)
    if not m:raise ValueError('datePublished')
    return stamp(m[1])
def matchslug(g,url):
    a=urlsplit(url).path.strip('/').split('/')[-1]
    a=re.sub('^prognosticos?-','',a).split('-vs-')
    return len(a)==2 and club(a[0])==club(g['home']) and club(re.split(r'-(?:prediction|liga-|\d{1,2}-)',a[1])[0])==club(g['away'])
def score(a,b):
    return '1' if int(a)>int(b) else '2' if int(b)>int(a) else 'X'
def scorelines(g,text,prefix):
    out=[]
    for l in text.splitlines():
        m=re.fullmatch(prefix+r'\s*(.{1,65}?)\s+(\d{1,2})\s*[-–:]\s*(\d{1,2})\s+(.{1,65}?)\.?',l,re.I)
        if m and club(m[1])==club(g['home']) and club(m[4])==club(g['away']):
            out.append(m[2]+'-'+m[3])
    return out
def evidence(name,url,at,lines,kind='score'):
    if not lines: return
    votes=[score(*l.split('-')) for l in lines] if kind=='score' else lines
    return dict(source=name,url=url,at=at.isoformat(),votes=votes,scores=lines if kind=='score' else [])
def article(name,g,url,doc):
    dt=published(doc)
    text=plain(doc)
    day=stamp(g['time']).astimezone(PT if league_code(g)=='P1' else UK)
    if not matchslug(g,url):return
    if name=='Sports Mole':
        fixture_dates=re.findall(r'(?is)<div class="date">(.*?)</div>',doc)
        expected=day.strftime('%b %d, %Y %I.%M%p').lower().replace(' 0',' ')
        if not any(plain(d).lower().replace(' 0',' ')==expected for d in fixture_dates):return
        lines=scorelines(g,text,'We say:')
        if len(lines)==1:return evidence(name,url,dt,lines)
    if name=='The72':
        if not re.search(r'\b'+day.strftime('%A')+r'\b',text[:text.find('Prediction:')]) or not 0<(day-dt).total_seconds()<4*86400:return
        return evidence(name,url,dt,scorelines(g,text,'Prediction:'))
    if name in ('Observador','Record') and day.strftime('%d-%m-%Y') in url and 'Liga Portugal' in text:
        # Explicit editorial pick only. Never extract bookmaker prices or implied percentages.
        if name=='Observador':
            m=re.search(r'(?:o )?nosso progn[oó]stico\s*:\s*([^.,;\n]+)',text,re.I)
        else:
            m=re.search(r'A an[áa]lise aponta para [^:\n]{1,120}:\s*([^.,;\n]+)',text,re.I)
        if not m:return
        choice=m[1].lower().strip()
        if choice=='empate':return evidence(name,url,dt,['X'],'pick')
        team=re.fullmatch(r'(?:vitória|triunfo) (?:d[oa] )?(.+)',choice)
        if not team:return
        t={'encarnada':'benfica','leonina':'splisbon'}.get(team[1],club(team[1]))
        for side,mark in [('home','1'),('away','2')]:
            if t==club(g[side]):return evidence(name,url,dt,[mark],'pick')
def sutton(g,url,doc):
    dt=published(doc)
    day=stamp(g['time']).astimezone(UK)
    date=day.strftime('%A, %d %B').replace(' 0',' ')
    stadium=[k for k,t in VENUES.items() if club(t)==club(g['home'])]
    for m in re.finditer('data-block="riddle"',doc):
        segment=doc[m.end():].split('data-block="riddle"')[0]
        t=plain(segment)
        headings=re.findall(r'(?is)<h2\b[^>]*>(.*?)</h2>',doc[:m.start()])
        if not headings or plain(headings[-1])!=date:continue
        if not any(v+', '+day.strftime('%H:%M') in t for v in stadium):continue
        opponent=any(club(x)==club(g['away']) for x in re.findall(r'/football/teams/([a-z-]+)',segment.split('AI&#x27;')[0]))
        # Some BBC writers shorten Manchester City to City. Require the home venue, local date and minute as well.
        if not opponent and not (club(g['away'])=='mancity' and 'City boss' in t.split("Sutton's prediction")[0]):continue
        line=re.search(r"(?m)^Sutton['’]s prediction:\s*(\d{1,2})[-–](\d{1,2})\s*$",t)
        if line:return evidence('BBC Sport',url,dt,[line[1]+'-'+line[2]])

def sky_prediction(g,url,doc):
    if league_code(g)!='E0' or not url_ok(url,'www.skysports.com'):return
    if not urlsplit(url).path.startswith('/football/news/') or 'premier-league-predictions' not in url:return
    dt=published(doc)
    day=stamp(g['time']).astimezone(UK)
    if not 0<(day-dt).total_seconds()<=6*86400:return
    hour=day.strftime('%I').lstrip('0')
    clock=hour+('.'+day.strftime('%M') if day.minute else '')+day.strftime('%p').lower()
    wanted=day.strftime('%A')+' '+clock
    headings=[plain(k) for k in re.findall(r'(?is)<h2\b[^>]*>(.*?)</h2>',doc)]
    scores=[]
    for title,following in zip(headings,headings[1:]):
        pair=re.match(r'^(.{2,40}?) vs (.{2,40}?), ([A-Za-z]+ \d{1,2}(?:[.:]\d{2})?[ap]m)\b',title,re.I)
        result=re.match(r'^SCORE PREDICTION:\s*(\d{1,2})[-–](\d{1,2})(?:\s*\||$)',following,re.I)
        if not pair or not result:continue
        if pair[3].replace(':','.').lower()!=wanted.lower():continue
        if (club(pair[1]),club(pair[2]))!=(club(g['home']),club(g['away'])):continue
        scores.append(result[1]+'-'+result[2])
    if len(scores)==1:return evidence('Sky Sports',url,dt,scores)

def domains(code):
    if code in LOCAL:return {v:'news.google.com' for v in LOCAL[code][3].values()}
    names={'E0':['Sports Mole','BBC Sport','Sky Sports'],'E1':['Sports Mole','The72'],'P1':['Observador','Record']}.get(code,[])
    return {n:SOURCES[n] for n in names}
def rss_url(g):
    lang,region,term,_=LOCAL[league_code(g)]
    query='"'+g['home']+'" "'+g['away']+'" '+term+' when:5d'
    return f'https://news.google.com/rss/search?q={quote(query)}&hl={lang}&gl={region}&ceid={region}:{lang}'
def headlines(g,doc,direct=False):
    lang,region,term,hosts=LOCAL[league_code(g)]
    for item in ET.fromstring(doc).iter('item'):
        try:
            t=item.findtext('title').removesuffix(' - '+(item.findtext('source') or ''))
            u=item.findtext('link')
            if direct:
                _,name,domain=LOCAL_RSS[league_code(g)]
                if not url_ok(u,domain):continue
            else:
                host=urlsplit(item.find('source').attrib['url']).hostname.removeprefix('www.')
                if host not in hosts:continue
                name=hosts[host]
                if not url_ok(u,'news.google.com') or not u.startswith('https://news.google.com/rss/articles/'):continue
            t=t.replace('İDDAA','iddaa')
            if not re.search(re.escape(term),t,re.I):continue
            if re.search(r'(?i)canlı|sonuç|maç sonucu|misli|oranlar|iddaa|basket|kadın|women|u-?\d\d|femminile|femenin|féminin|odds|quoten|\blive\b|highlights|résultat',t):continue
            # Match only a literal forecast tagged as such, not any incidental score.
            pattern=r'(?i)(?:^|[ :–—-])'+re.escape(term)+r'\s*[:–-]\s*(.{2,52}?)\s+(\d{1,2})[-:–](\d{1,2})\s+(.{2,52}?)\s*[.!]?$'
            m=re.search(pattern,t)
            if not m:
                m=re.fullmatch(r'(?i)(.{2,48}?)\s+(?:vs\.?|[-–])\s+(.{2,48}?)\s+(?:maçı )?'+re.escape(term)+r'\s*:\s*(\d{1,2})[-:–](\d{1,2})[.!]?',t)
                if lang=='tr' and (not m or club(m[2])!=club(g['away'])):
                    # e.g. an attributed prediction for a named derby
                    m=re.fullmatch(r"(?i)(?:.{1,60}?(?:dan|den|tan|ten) )?(.{2,40}?)\s*[-–]\s*(.{2,40}?) (?:maçı|derbisi)(?: için|na|ne)? skor tahmini[! :]+[\"“']?(\d{1,2})[-:–](\d{1,2})[\"”'!.]?",t)
                if not m:continue
                h,a,x,y=m.groups()
            else:h,x,y,a=m.groups()
            if (club(h),club(a))!=(club(g['home']),club(g['away'])):continue
            date=item.findtext('pubDate')
            if direct and lang=='it':
                date=date.split(',')[-1].strip()
                for left,right in zip('gen feb mar apr mag giu lug ago set ott nov dic'.split(),'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()):
                    date=date.replace(' '+left+' ',' '+right+' ')
            at=parsedate_to_datetime(date)
            if at.tzinfo:yield evidence(name,u,at.astimezone(TZ),[x+'-'+y])
        except (KeyError,TypeError,ValueError,AttributeError):continue

def valid(g,v,now,close):
    try:
        code=league_code(g)
        host=domains(code).get(v['source'])
        feed=LOCAL_RSS.get(code)
        if feed and v['source']==feed[1] and url_ok(v['url'],feed[2]):host=feed[2]
        if not host:return False
        if not url_ok(v['url'],host):return False
        path=urlsplit(v['url']).path
        if host=='www.skysports.com' and (not path.startswith('/football/news/') or 'premier-league-predictions' not in path):return False
        if host=='as.com' and not path.startswith('/futbol/'):return False
        if host=='sport.sky.it' and not path.startswith('/calcio/serie-a/'):return False
        if host=='www.fotomac.com.tr' and len(path)<=2:return False
        if host=='news.google.com' and not v['url'].startswith('https://news.google.com/rss/articles/'):return False
        votes,scores=v['votes'],v['scores']
        if not isinstance(votes,list) or not 1<=len(votes)<=12 or not all(q in ('1','X','2') for q in votes):return False
        if scores:
            if not all(re.fullmatch(r'\d{1,2}-\d{1,2}',s) for s in scores):return False
            if [score(*s.split('-')) for s in scores]!=votes:return False
        elif v['source'] not in ('Record','Observador'):return False
        return stamp(g['time'])-timedelta(days=6)<=stamp(v['at'])<=stamp(v['seen'])<=now and stamp(v['seen'])<close<=stamp(g['time'])
    except (TypeError,AttributeError,KeyError,ValueError):return False

def fresh(week,now):
    games=week['games']
    codes={league_code(g) for g in games}
    urls=[]
    if codes & {'E0','E1'}:urls.append(SM)
    if 'E0' in codes:urls.extend([BBC,SKY])
    urls.extend(feed[0] for code,feed in LOCAL_RSS.items() if code in codes)
    if 'E1' in codes:urls.extend([T72,T72+'page/2/'])
    if 'P1' in codes:urls.extend([OBS,REC])
    urls.extend(rss_url(g) for g in games if league_code(g) in LOCAL)
    errors=[]
    def safe(u):
        try:
            doc=fetch(u)
            if not doc:raise ValueError()
            return doc
        except Exception:
            errors.append(urlsplit(u).netloc)
            return ''
    tasks={}
    out=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        docs=dict(zip(urls,pool.map(safe,urls)))
        if docs.get(BBC):
            try:
                for it in ET.fromstring(docs[BBC]).iter('item'):
                    if not re.search(r'(?i)sutton.+predict',it.findtext('title','')):continue
                    link=urlsplit(it.findtext('link',''))
                    if link.hostname in ('www.bbc.com','www.bbc.co.uk') and re.fullmatch('/sport/football/articles/[a-z0-9]+',link.path):
                        tasks['https://www.bbc.com'+link.path]=[('BBC Sport',g) for g in games if league_code(g)=='E0']
                    if len(tasks)>=2:break
            except ET.ParseError:errors.append('BBC RSS')
        if docs.get(SKY):
            sky=[u for u in links(docs[SKY],SKY) if '/football/news/' in u and 'premier-league-predictions' in u]
            for url in sky[:2]:tasks[url]=[('Sky Sports',g) for g in games if league_code(g)=='E0']
        for g in games:
            c=league_code(g)
            if c in LOCAL_RSS:
                address=LOCAL_RSS[c][0]
                if docs.get(address):
                    try:out.extend((g,v) for v in headlines(g,docs[address],True))
                    except ET.ParseError:errors.append(urlsplit(address).netloc)
            if c in LOCAL and docs.get(rss_url(g)):
                try:out.extend((g,v) for v in headlines(g,docs[rss_url(g)]))
                except ET.ParseError:errors.append(c)
            for base,name,marker in { 'E0':[(SM,'Sports Mole','/preview/')],
                 'E1':[(SM,'Sports Mole','/preview/'),(T72,'The72','-predictions/'),(T72+'page/2/','The72','-predictions/')],
                 'P1':[(OBS,'Observador','/prognosticos/prognostico-'),(REC,'Record','/prognosticos/prognosticos-')]}.get(c,[]):
                for u in links(docs[base],base):
                    if marker in u and matchslug(g,u):
                        tasks[u]=[(name,g)]
                        break
        for u,doc in zip(tasks,pool.map(safe,tasks)):
            if not doc:continue
            for name,g in tasks[u]:
                try:
                    v=sky_prediction(g,u,doc) if name=='Sky Sports' else sutton(g,u,doc) if name=='BBC Sport' else article(name,g,u,doc)
                    if v:out.append((g,v))
                except Exception:errors.append(name)
    return out,sorted(set(errors))
def public_records():
    if os.getenv('GITHUB_REPOSITORY','').lower()!='anilaydis2-a11y/spor-toto':return {}
    return json.loads(fetch(SITE)).get('media',{})
def collect(weeks,online=True,clock=lambda:datetime.now(TZ)):
    now=clock()
    stored=[]
    for read in (lambda:json.loads(Path('medya_kayit.json').read_text(encoding='utf-8-sig')),public_records):
        try:stored.append(read())
        except Exception:pass
    result={}
    for week in weeks[:6]:
        close=stamp(week['close'])
        rid=str(week['id'])
        entries={}
        previous=None
        for g in week['games']:
            entries[str(g['id'])]=dict(identity=identity(g),country=COUNTRIES.get(league_code(g)),sources={})
        def put(g,v):
            if not valid(g,v,now,close):return
            d=entries[str(g['id'])]['sources']
            if v['source'] not in d or stamp(d[v['source']]['at'])<=stamp(v['at']):d[v['source']]=v
        # The committed archive survives a Pages outage or a new rolling window.
        for snapshots in [*stored,{rid:week.get('mediaArchive')}]:
            if not isinstance(snapshots,dict) or not snapshots.get(rid):continue
            try:
                snap=snapshots[rid]
                if snap['close']!=week['close'] or not stamp(snap['checked'])<=now or stamp(snap['checked'])>=close:continue
                for g in week['games']:
                    row=snap['entries'].get(str(g['id']))
                    if row and row['identity']==identity(g):
                        for v in row['sources'].values():put(g,v)
                previous=max(previous or stamp(snap['checked']),stamp(snap['checked']))
            except (TypeError,ValueError,KeyError,AttributeError):continue
        checked=previous
        errors=[]
        if online and week is weeks[0] and now<close:
            try:
                found,errors=fresh(week,now)
                now=clock()
                if now<close:
                    checked=now
                    for g,v in found:put(g,dict(v,seen=now.isoformat(timespec='seconds')))
            except Exception as ex:errors=[type(ex).__name__]
        if checked:
            result[rid]=dict(close=week['close'],checked=checked.isoformat(timespec='seconds'),errors=errors,entries=entries)
    return result

if __name__=='__main__':
    data=collect(json.loads(Path('program.json').read_text(encoding='utf-8-sig')))
    for k,s in data.items():
        print(k,s['checked'],s['errors'])
        for row in s['entries'].values():print(row['identity'][1],[(v['source'],v['votes']) for v in row['sources'].values()])
    Path('medya_test.json').write_text(json.dumps(data,ensure_ascii=False,indent=1))
