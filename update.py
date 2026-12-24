"""V3.1 — GitHub Actions entry point. Only the active coupon can receive forecasts."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
from toto_engine import ALIASES, TOURNAMENT, League, clean, filename, key, parse, season, variants

API = 'https://webapi.sportoto.gov.tr/api/'
SRC = 'https://raw.githubusercontent.com/anilaydis2-a11y/tahminler/main/'
TZ = ZoneInfo('Europe/Istanbul')
path = Path('docs/program.json') if Path('docs/program.json').exists() else Path('program.json')
if Path('aliases.json').is_file():
    ALIASES.update(json.loads(Path('aliases.json').read_text(encoding='utf-8-sig')))

def stamp(s):
    t = datetime.fromisoformat(s)
    return t.astimezone(TZ) if t.tzinfo else t.replace(tzinfo=TZ)

def read(url):
    data = subprocess.run(['curl','-fsSL','--connect-timeout','6','--max-time','20',
                           '--retry','1',url],capture_output=True,check=True)
    return data.stdout.decode('utf-8-sig')

def api(route):
    data=json.loads(read(API+route))
    if not data['isSucceed'] or not data['object']: raise ValueError(route)
    return data['object']

def matches(i):
    rows=api('GameMatch/GetGameMatches/?gameRoundId='+str(i))
    games=[]
    for r in rows:
        m=r['match']
        if r.get('gameRoundId') not in (0,i) or not m: raise ValueError('Program uyuşmuyor')
        h,a=m['homeTeam']['name'],m['awayTeam']['name']
        if not h or not a or key(h)==key(a) or not m['externalMatchId']: raise ValueError('Eksik takım veya kimlik')
        games.append(dict(home=h,away=a,time=stamp(m['date']).isoformat(),id=m['externalMatchId'],
                          tournament=m.get('tournamentId'),result={0:'X',1:'1',2:'2'}.get(m.get('fullTimeWin'))))
    if len(games)!=15 or len({g['id'] for g in games})!=15 or len({(g['home'],g['away']) for g in games})!=15:
        raise ValueError('15 farklı maç gerekli')
    return games

def valid(p):
    return (isinstance(p,list) and len(p)==3 and all(type(x) in (int,float) and 0<=x<=1 for x in p)
            and abs(sum(p)-1)<.001)

@lru_cache(None)
def daily(day):
    try:
        records=json.loads(read(SRC+'predictions/'+day+'.json'))
        return list(records.values())
    except (ValueError,AttributeError,subprocess.CalledProcessError):
        print(day,'günlük veri alınamadı')
        return []

def model(g):
    day=g['time'][:10]
    found=[]
    for r in daily(day):
        if not isinstance(r,dict): continue
        f=r.get('fixture') or {}
        if f.get('date')!=day or not all(key(f.get(k) or '')==key(g[k]) for k in ('home','away')): continue
        prob=(r.get('prediction') or {}).get('1x2') or {}
        p=[prob.get(k) for k in '1X2'] if isinstance(prob,dict) else []
        if valid(p): found.append(p)
    return found[0] if len(found)==1 else None

def history(item):
    c,y=item
    name=filename(c,y)
    try:
        rows=list(parse(read(SRC+'data/'+name),c))
        if not rows: raise ValueError('CSV boş')
        return rows
    except (ValueError,subprocess.CalledProcessError) as e:
        print('Geçmiş dosyası okunamadı',name,str(e))
        return []

def supplement(primary, extra, day):
    # Require full agreement on the primary history and append later days only.
    known=set(r for r in primary if r[0]<day)
    candidate=[r for r in extra if r[0]<day]
    if len(known)<20 or not known.issubset(set(candidate)):
        return [], 'conflict'
    last=max(r[0] for r in known)
    if {r for r in candidate if r[0]<=last}!=known:
        return [], 'conflict'
    teams={t for r in known for t in r[1:3]}
    add=[r for r in candidate if r[0]>last]
    if len({r[:3] for r in add})!=len(add) or any(not {r[1],r[2]}<=teams for r in add):
        return [], 'conflict'
    if len({(r[0],t) for r in add for t in r[1:3]})!=2*len(add):
        return [], 'conflict'
    return add, 'extended' if add else 'same'

def leagues(games,day):
    codes=sorted({TOURNAMENT[g['tournament']] for g in games if g['tournament'] in TOURNAMENT})
    parts=[(c,y) for c in codes for y in range(season(day)-2,season(day)+1)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=dict(zip(parts,pool.map(history,parts)))
    result={}
    for c in codes:
        blocks=[rows[k] for k in parts if k[0]==c]
        if all(blocks):
            end=max((r[0] for r in blocks[-1] if r[0]<day),default=None)
            if not end:continue
            extra,status=[],'primary'
            if c=='B1' and (day-end).days>=7:
                tag=filename(c,season(day)).split('_')[1][:4]
                try:
                    text=read(f'https://www.football-data.co.uk/mmz4281/{tag}/B1.csv')
                    extra,status=supplement(blocks[-1],list(parse(text,c)),day)
                except (ValueError,subprocess.CalledProcessError):
                    status='offline'
            merged=clean([r for block in blocks for r in block]+extra)
            result[c]=League(merged,day)
            result[c].audit=dict(primaryThrough=end.isoformat(),added=len(extra),status=status)
            print(c,'ana veri',end,'ek skor',len(extra),'durum',status)
    return result

def predict(g,prev,fits):
    c=TOURNAMENT.get(g['tournament'])
    h,a=key(g['home']),key(g['away'])
    fit=fits.get(c)
    options=variants(fit,h,a) if fit else {}
    p=options.get('V3')
    cached=prev.get('engine')=='V3-AD180-R8' and valid(prev.get('p'))
    if cached and (not valid(p) or (prev.get('dataThrough') or '')>str(fit.rows[-1][0])):
        for k in ('p','engine','league','dataThrough','sample','models','audit','computedDay'):
            if k in prev:g[k]=prev[k]
        g['source']='V3.1 · Son geçerli hesap'
        g['cached']=True
    elif valid(p):
        g.update(p=p,source='V3.1 · Hücum / savunma',engine='V3-AD180-R8',league=c,
                 dataThrough=str(fit.rows[-1][0]),sample=[fit.names[h],fit.names[a]],
                 models={k:v for k,v in options.items() if k!='V3' and valid(v)},
                 audit=fit.audit,computedDay=fit.day.isoformat())
    else:
        fallback=model(g)
        if valid(fallback):
            g.update(p=fallback,source='Günlük model',engine='daily')
        elif valid(prev.get('p')):
            g.update(p=prev['p'],source='Önceki kayıt · '+prev.get('engine','V2'),engine=prev.get('engine','V2'))
        else:
            g.update(p=None,source='Veri yetersiz',engine='none')
    g['result']=None

def update():
    state=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else []
    rounds=[r for r in api('GameRound') if r.get('isPublished') and r.get('roundCloseDate')
            and ('program' in r['name'].lower() or 'hafta' in r['name'].lower())]
    now=datetime.now(TZ)
    rounds.sort(key=lambda r:stamp(r['roundCloseDate']))
    current=next((r for r in rounds if stamp(r['roundCloseDate'])>now),None)
    if current:
        i=current['id']
        close=stamp(current['roundCloseDate'])
        old=next((r for r in state if r['id']==i),None)
        if state and not old and close<stamp(state[0]['close']): raise ValueError('Eski program')
        if not old or now<stamp(old['close']):
            games=matches(i)
            if any(not close<=stamp(g['time']) or (stamp(g['time'])-close).days>14 or g['result'] for g in games):
                raise ValueError('Geçersiz maç tarihi veya kapanış öncesi sonuç')
            fits=leagues(games,now.date())
            for g in games:
                prev=next((v for v in (old or {}).get('games',[]) if all(g[k]==v[k] for k in ('id','home','away','time'))),{})
                predict(g,prev,fits)
            if datetime.now(TZ)>=close: raise ValueError('Kapanış geçti')
            state=[dict(id=i,name=current['name'],close=close.isoformat(),games=games)]+[r for r in state if r['id']!=i]
    for week in state[:5]:
        if now<stamp(week['close']) or (now-stamp(week['close'])).days>21: continue
        try: results={g['id']:g for g in matches(week['id'])}
        except Exception as e:
            print('Sonuç bekleniyor',e)
            continue
        for g in week['games']:
            r=results.get(g['id'])
            if r and r['result'] and all(r[k]==g[k] for k in ('home','away')): g['result']=r['result']
    if not state: raise ValueError('Açık program bulunamadı')
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    tmp.replace(path)
    print(state[0]['name'],sum(bool(g.get('p')) for g in state[0]['games']),'tahmin')
    print('V3.1 motoru:',sum(g.get('engine')=='V3-AD180-R8' for g in state[0]['games']),'/ 15')
if __name__=='__main__':
    update()
