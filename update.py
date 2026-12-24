import json,csv,io,unicodedata,math
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from functools import lru_cache

API='https://webapi.sportoto.gov.tr/api/'
SRC='https://raw.githubusercontent.com/anilaydis2-a11y/tahminler/main/'
TZ=ZoneInfo('Europe/Istanbul')
path=Path('docs/program.json')
aliases=json.loads(Path('aliases.json').read_text())
def key(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('ı','i')) if c.isalnum())
    return aliases.get(s,s)
def stamp(s):
    t=datetime.fromisoformat(s)
    return t.astimezone(TZ) if t.tzinfo else t.replace(tzinfo=TZ)
def read(url):
    import subprocess

    return subprocess.check_output(["curl","-fsSL","--max-time","20",url]).decode('utf-8-sig')
def api(route):
    data=json.loads(read(API+route))
    if not data['isSucceed'] or not data['object']: raise ValueError(route)
    return data['object']
def matches(i):
    rows=api('GameMatch/GetGameMatches/?gameRoundId='+str(i))
    games=[]
    for r in rows:
        m=r['match']
        if r['gameRoundId']!=i or not m: raise ValueError('Program uyuşmuyor')
        h,a=m['homeTeam']['name'],m['awayTeam']['name']
        if not h or not a or key(h)==key(a): raise ValueError('Takım adı')
        result=m.get('fullTimeWin')
        games.append(dict(home=h,away=a,time=stamp(m['date']).isoformat(),id=m['externalMatchId'],
                          result={0:'X',1:'1',2:'2'}.get(result)))
    if len(games)!=15 or len({g['id'] for g in games})!=15 or len({(g['home'],g['away']) for g in games})!=15:
        raise ValueError('15 farklı maç gerekli')
    return games
@lru_cache(None)
def daily(day):
    try: return list(json.loads(read(SRC+'predictions/'+day+'.json')).values())
    except Exception as e:
        print(day,e)
        return []
def model(g):
    day=g['time'][:10]
    found=[]
    for r in daily(day):
        f=r.get('fixture',{})
        if f.get('date')==day and all(key(f[k])==key(g[k]) for k in ('home','away')):
            p=[r.get('prediction',{}).get('1x2',{}).get(k) for k in '1X2']
            if all(isinstance(x,(int,float)) and 0<=x<=1 for x in p) and abs(sum(p)-1)<.001: found.append(p)
    return found[0] if len(found)==1 else None
@lru_cache(None)
def league(code,year,cutoff):
    tag=str(year)[-2:]+str(year+1)[-2:]
    games=[]
    try:
        for r in csv.DictReader(io.StringIO(read(SRC+'data/'+code+'_'+tag+'.csv'))):
            if r['FTR'] in ('H','D','A') and datetime.strptime(r['Date'],'%d/%m/%Y').date()<cutoff:
                games.append((key(r['HomeTeam']),key(r['AwayTeam']),int(r['FTHG']),int(r['FTAG'])))
    except Exception as e: print(code,e)
    return games
def early(g,now):
    h,a=key(g['home']),key(g['away'])
    for code in 'E0 B1 T1 D1 I1 SP1 F1 N1 P1 E1 D2 SC0'.split():
        rows=league(code,now.year-int(now.month<7),now.date())
        H=[r for r in rows if r[0]==h]
        A=[r for r in rows if r[1]==a]
        if min(len(H),len(A))<4: continue
        def rate(j):
            avg=sum(r[j] for r in rows)/len(rows)
            return (sum(r[j] for r in H+A)+6*avg)/(len(H)+len(A)+6)
        x,y=rate(2),rate(3)
        p=[0.,0.,0.]
        for i in range(16):
            for j in range(16):
                p[0 if i>j else 1 if i==j else 2]+=math.exp(-x-y)*x**i*y**j/math.factorial(i)/math.factorial(j)
        return [v/sum(p) for v in p]
def update():
    state=json.loads(path.read_text()) if path.exists() else []
    rounds=[r for r in api('GameRound') if r.get('isPublished') and r.get('roundCloseDate') and 'program' in r['name'].lower()]
    now=datetime.now(TZ)
    rounds.sort(key=lambda r:stamp(r['roundCloseDate']))
    current=next((r for r in rounds if stamp(r['roundCloseDate'])>now),rounds[-1])
    i=current['id']
    close=stamp(current['roundCloseDate'])
    old=next((r for r in state if r['id']==i),None)
    if state and not old and close<stamp(state[0]['close']): raise ValueError('Eski program')
    if now<close and (not old or now<stamp(old['close'])):
        games=matches(i)
        for g in games:
            if not close<=stamp(g['time']) or (stamp(g['time'])-close).days>14: raise ValueError('Tarih')
            prev=next((v for v in (old or {}).get('games',[]) if all(g[k]==v[k] for k in ('id','home','away','time'))),{})
            p=model(g)
            if p: g.update(p=p,source='Günlük model')
            elif prev.get('source')=='Günlük model': g.update(p=prev['p'],source=prev['source'])
            else: g.update(p=early(g,now) or prev.get('p'),source='Ön tahmin')
            g['result']=None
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
    tmp.write_text(json.dumps(state,ensure_ascii=False,indent=1)+'\n')
    tmp.replace(path)
    print(state[0]['name'],sum(bool(g.get('p')) for g in state[0]['games']),'tahmin')
if __name__=='__main__': update()
