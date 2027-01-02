"""Spor Toto V4.6.0. Forecasts freeze at sales close."""
import json
import os
import csv
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
from toto_engine import CUPS, neutral_cup, neutral_mix, neutral_form, ALIASES, analyze35, league_code, League, clean, filename, key, parse, season, variants

API = 'https://webapi.sportoto.gov.tr/api/'
SRC = 'https://raw.githubusercontent.com/anilaydis2-a11y/tahminler/main/'
TZ = ZoneInfo('Europe/Istanbul')
# Also work with the previous workflow during the two-step installation.
path = Path('program.json') if os.getenv('TOTO_ROOT')=='1' or not Path('docs/program.json').exists() else Path('docs/program.json')
STATUS = Path('status.json')
VERSION = '4.6.0'
ENGINE = 'V3-AD180-R8'
DATA_ERRORS = (ValueError, TypeError, KeyError, AttributeError, subprocess.CalledProcessError, csv.Error)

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

def outcome(m):
    raw=m.get('fullTimeWin')
    code={0:'X',1:'1',2:'2'}.get(raw) if type(raw) is int else None
    flag=m.get('noterWin')
    score=m.get('score') or {}
    x,y=(score.get(k) for k in ('homeRegular','awayRegular')) if isinstance(score,dict) else (None,None)
    fields=dict(result=None, decisionCode=code, noterFlag=flag, score=None)
    if flag not in (None,0):
        return dict(fields,resultKind='special')
    if type(x) is int and type(y) is int and min(x,y)>=0:
        fields['score']=[x,y]
        derived='1' if x>y else '2' if y>x else 'X'
        if code and derived==code:
            fields['result']=code
            return dict(fields,resultKind='regular')
        if code:
            return dict(fields,resultKind='conflict')
    return dict(fields,resultKind='unverified' if raw is not None else 'pending')

def positive(n):
    return type(n) is int and n>0

def matches(i):
    rows=api('GameMatch/GetGameMatches/?gameRoundId='+str(i))
    games=[]
    for r in rows:
        m=r['match']
        rid=r.get('gameRoundId')
        if type(rid) is not int or rid not in (0,i) or not m: raise ValueError('Program uyuşmuyor')
        h,a=m['homeTeam'],m['awayTeam']
        names=[t['name'].strip() for t in (h,a)]
        club=[t.get('externalTeamId') for t in (h,a)]
        if not all(map(key,names)) or key(names[0])==key(names[1]) or not positive(m['externalMatchId']):
            raise ValueError('Eksik takım veya kimlik')
        if all(map(positive,club)) and club[0]==club[1]: raise ValueError('Takım kimlikleri aynı')
        games.append(dict(home=names[0],away=names[1],time=stamp(m['date']).isoformat(),
                          id=m['externalMatchId'],feed='round' if rid else 'legacy',
                          homeId=club[0] if positive(club[0]) else None,
                          awayId=club[1] if positive(club[1]) else None,
                          tournament=m.get('tournamentId') if positive(m.get('tournamentId')) else None,
                          **outcome(m)))
    check_games(games)
    return games

def check_games(games):
    if len(games)!=15 or len({g['id'] for g in games})!=15 or len({(key(g['home']),key(g['away'])) for g in games})!=15:
        raise ValueError('15 farklı maç gerekli')
    for g in games:
        if not positive(g['id']) or not key(g['home']) or not key(g['away']) or key(g['home'])==key(g['away']):
            raise ValueError('Geçersiz karşılaşma')
        stamp(g['time'])

def same_game(old,g):
    if not old or not positive(g.get('tournament')): return False
    if old['id']!=g['id'] or stamp(old['time'])!=stamp(g['time']): return False
    if any(key(old[k])!=key(g[k]) for k in ('home','away')): return False
    if old.get('tournament')!=g['tournament']: return False
    if old.get('feed') and old['feed']!=g['feed']: return False
    if not old.get('feed') and g['tournament']==45 and not league_code(g): return False
    return all(not old.get(k) or old[k]==g.get(k) for k in ('homeId','awayId'))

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
    code=league_code(g)
    if not code: return None
    day=g['time'][:10]
    found=[]
    for r in daily(day):
        if not isinstance(r,dict): continue
        f=r.get('fixture')
        if not isinstance(f,dict) or f.get('date')!=day or f.get('league_code')!=code: continue
        if not all(isinstance(f.get(k),str) and key(f[k])==key(g[k]) for k in ('home','away')): continue
        pred=r.get('prediction')
        prob=pred.get('1x2') if isinstance(pred,dict) else None
        p=[prob.get(k) for k in '1X2'] if isinstance(prob,dict) else []
        found.append(p if valid(p) else None)
    return found[0] if len(found)==1 else None

def history(item):
    c,y=item
    name=filename(c,y)
    try:
        rows=list(parse(read(SRC+'data/'+name),c))
        if not rows: raise ValueError('CSV boş')
        return rows
    except DATA_ERRORS as e:
        print('Geçmiş dosyası okunamadı',name,str(e))
        return []

def supplement(primary, extra, day):
    # Require full agreement on the primary history and append later days only.
    known=set(r for r in primary if r[0]<day)
    candidate=[r for r in extra if r[0]<day]
    if len({r[:3] for r in candidate})!=len(candidate):return [], 'conflict'
    if len(known)<20 or not known.issubset(set(candidate)):
        return [], 'conflict'
    last=max(r[0] for r in known)
    if {r for r in candidate if r[0]<=last}!=known:
        return [], 'conflict'
    teams={t for r in known for t in r[1:3]}
    add=[r for r in candidate if r[0]>last]
    if any(not {r[1],r[2]}<=teams for r in add):
        return [], 'conflict'
    if len({(r[0],t) for r in add for t in r[1:3]})!=2*len(add):
        return [], 'conflict'
    return add, 'extended' if add else 'same'

def season_signature(rows):
    import hashlib
    return hashlib.sha256(json.dumps(sorted(rows),default=str,separators=(',',':')).encode()).hexdigest()

def saved_extension(c,primary,day):
    # Only the exact, previously checked primary season is eligible.
    file=Path('lig_skorlari.json')
    if not file.is_file():return []
    try:
        data=json.loads(file.read_text(encoding='utf-8-sig'))[filename(c,season(day))]
        if season_signature(primary)!=data['base'] or season_signature(data['scores'])!=data['check']:return []
        extra=[]
        for when,h,a,x,y in data['scores']:
            d=datetime.strptime(when,'%Y-%m-%d').date()
            if season(d)!=season(day) or d>=day or h==a or not h or not a:return []
            if any(type(v) is not int or v<0 for v in (x,y)):return []
            extra.append((d,h,a,x,y))
        return supplement(primary,primary+extra,day)[0]
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return []

def extend_history(c,primary,day,end):
    # Only use results from finished days. Compare the entire common season.
    if (day-end).days<2 or len(primary)<20:return [],'primary'
    tag=filename(c,season(day)).split('_')[1][:4]
    try:
        text=read(f'https://www.football-data.co.uk/mmz4281/{tag}/{c}.csv')
        candidate=list(parse(text,c))
        if not candidate:raise ValueError('CSV boş')
        extra,status=supplement(primary,candidate,day)
    except DATA_ERRORS:
        extra,status=[],'offline'
    if status in ('same','offline'):
        backup=saved_extension(c,primary,day)
        if backup:return backup,'snapshot'
    return extra,status

def leagues(games,day):
    codes=sorted({league_code(g) for g in games} - {None})
    parts=[(c,y) for c in codes for y in range(season(day)-2,season(day)+1)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=dict(zip(parts,pool.map(history,parts)))
    result={}
    for c in codes:
        blocks=[rows[k] for k in parts if k[0]==c]
        if all(blocks):
            end=max((r[0] for r in blocks[-1] if r[0]<day),default=None)
            if not end:continue
            extra,status=extend_history(c,blocks[-1],day,end)
            merged=clean([r for block in blocks for r in block]+extra)
            if not merged: continue
            result[c]=League(merged,day)
            result[c].audit=dict(primaryThrough=end.isoformat(),added=len(extra),status=status)
            print(c,'ana veri',end,'ek skor',len(extra),'durum',status,'son skor',result[c].rows[-1][0])
    return result

def select_primary(g):
    """Publish one distribution per fixture. Only called for the open round."""
    if not valid(g['p']):return
    models=dict(g.get('models') or {})
    if g['engine']==ENGINE and valid(models.get('Form35')):
        models['BaseV3']=g['p']
        g.update(engine='Form35',p=models['Form35'],models=models)
    label={'Form35':'Form 3.5',ENGINE:'Yedek · V3','daily':'Yedek · Günlük'}[g['engine']]
    g['source']=label+(' · Son geçerli hesap' if g.get('cached') else '')

def predict(g,prev,fits,now):
    c=league_code(g)
    g.update(p=None,source='Veri yetersiz',engine='none')
    if not c:
        g['reason']='Turnuva ve lig eşleşmesi doğrulanamadı.'
        return
    if not same_game(prev,g) or prev.get('league')!=c or not valid(prev.get('p')):
        prev={}
    neutral=neutral_cup(g)
    if neutral:
        g['venueNote']=CUPS[g['id']][7]+' · Tarafsız saha'
        if prev.get('venueNote')!=g['venueNote']:prev={}
    fit=fits.get(c)
    h,a=key(g['home']),key(g['away'])
    try:
        options=variants(fit,h,a) if fit and fit.rows and fit.current else {}
        if neutral and options:
            forward,reverse=options,variants(fit,a,h)
            options=neutral_mix(forward,reverse)
    except (ValueError,ArithmeticError):
        options={}
    p=options.get('V3')
    through=str(fit.rows[-1][0]) if fit and fit.rows else ''
    cached=prev.get('engine') in (ENGINE,'Form35') and (not valid(p) or (prev.get('dataThrough') or '')>through)
    if valid(p) and not cached:
        g.update(p=p,source='V3 · Hücum / savunma',engine=ENGINE,league=c,
                 dataThrough=through,sample=[fit.names[h],fit.names[a]],
                 models={k:v for k,v in options.items() if k!='V3' and valid(v)},
                 audit=fit.audit,computedDay=fit.day.isoformat())
        # Keep the V3 distribution if form training is unavailable.
        try:
            extra,details=neutral_form(fit,h,a,forward,reverse) if neutral else analyze35(fit,h,a,p)
            if all(valid(q) for q in extra.values()):
                g['insight35']=details
                g['models'].update(extra)
        except (ValueError, ArithmeticError, KeyError) as exc:
            print('::warning::Form analizi eksik',c,type(exc).__name__)
    elif not cached:
        q=None if neutral else model(g)
        if valid(q):
            g.update(p=q,source='Günlük model',engine='daily',league=c,computedDay=now.date().isoformat())
        elif prev.get('engine')=='daily':
            cached=True
        else:
            if neutral:g['reason']='Tarafsız saha hesabı için iki takımın güncel lig geçmişi doğrulanamadı.'
            elif not fit:g['reason']=c+' lig geçmişi yüklenemedi ve günlük tahmin bulunamadı.'
            elif not {h,a}<=fit.active:g['reason']=c+' liginde bu sezon için takım eşleşmesi doğrulanamadı.'
            else:g['reason']='Geçerli maç geçmişi veya eşleşen günlük tahmin bulunamadı.'
    if cached:
        for k in ('p','engine','league','dataThrough','sample','models','audit','computedDay','computedAt','insight35'):
            if k in prev:g[k]=prev[k]
        g['cached']=True
    select_primary(g)
    if neutral and g['p']:g['source']+=' · Tarafsız saha'
    if not cached and g['p']:
        unchanged=all(g.get(k)==prev.get(k) for k in ('p','engine','dataThrough','computedDay','models','sample','insight35'))
        g['computedAt']=(prev.get('computedAt') if unchanged else None) or now.isoformat(timespec='seconds')

def validate(state):
    if not isinstance(state,list) or not state: raise ValueError('Program arşivi boş')
    if len({w['id'] for w in state})!=len(state): raise ValueError('Yinelenen hafta')
    for w in state:
        if not positive(w['id']) or not isinstance(w['name'],str) or not w['name'].strip():raise ValueError('Program kimliği')
        close=stamp(w['close'])
        check_games(w['games'])
        for g in w['games']:
            if 'p' not in g or (g['p'] is not None and not valid(g['p'])):raise ValueError('Geçersiz olasılık')
            if g.get('models') and (not g['p'] or not all(valid(v) for v in g['models'].values())): raise ValueError('Model hatası')
            if g.get('engine')=='Form35' and (not valid(g['p']) or g['p']!=(g.get('models') or {}).get('Form35')):
                raise ValueError('Ana tahmin Form 3.5 ile uyuşmuyor')
            if g.get('result') not in (None,'1','X','2'): raise ValueError('Sonuç kodu')
            if g.get('resultKind')=='regular':
                sc=g.get('score')
                if not isinstance(sc,list) or len(sc)!=2 or any(type(i) is not int or i<0 for i in sc):
                    raise ValueError('Normal skor eksik')
                code='1' if sc[0]>sc[1] else '2' if sc[0]<sc[1] else 'X'
                if g.get('result')!=code or g.get('noterFlag'):raise ValueError('Skor uyumsuz')
            elif g.get('resultKind') and g.get('result'):raise ValueError('Özel karar normal sonuç olamaz')
            if g.get('computedAt') and stamp(g['computedAt'])>=close:raise ValueError('Kapanış sonrası tahmin')
    return state

def read_state():
    return validate(json.loads(path.read_text(encoding='utf-8-sig'))) if path.exists() else []

def write_json(dest,data):
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+'\n',encoding='utf8')
    tmp.replace(dest)

RESULT_KEYS=('result','resultKind','score','noterFlag','decisionCode')

def settle(state,now):
    closed=[w for w in state if now>=stamp(w['close'])]
    extra=[w for w in closed[5:] if any(g.get('resultKind') not in ('special','regular') for g in w['games'])]
    # Rotate through older unresolved rounds, even after long interruptions.
    if extra:
        i=int(now.timestamp()//1800)%len(extra)
        extra=extra[i:i+1]
    late=[]
    for w in closed[:5]+extra:
        try:
            current={g['id']:g for g in matches(w['id'])}
        except DATA_ERRORS as exc:
            print('Sonuç bekleniyor',w['id'],type(exc).__name__)
            late.append(w['id'])
            continue
        for g in w['games']:
            r=current.get(g['id'])
            if not r or not same_game(g,r):
                if w['id'] not in late:late.append(w['id'])
                continue
            if r['resultKind']=='pending' and g.get('resultKind') in ('regular','special'):continue
            for k in RESULT_KEYS:g[k]=r[k]
    return late

def update():
    daily.cache_clear()
    state=read_state()
    now=datetime.now(TZ)
    rounds=[r for r in api('GameRound') if r.get('isPublished') and r.get('roundCloseDate')
            and ('program' in r['name'].lower() or 'hafta' in r['name'].lower())]
    rounds.sort(key=lambda r:stamp(r['roundCloseDate']))
    current=next((r for r in rounds if stamp(r['roundCloseDate'])>now),None)
    if current:
        i=current['id']
        close=stamp(current['roundCloseDate'])
        old=next((r for r in state if r['id']==i),None)
        if old and now>=stamp(old['close']):raise ValueError('Kapanmış program tekrar açılmadı')
        if state and not old and close<stamp(state[0]['close']):raise ValueError('Eski program')
        games=matches(i)
        if old and any(g.get('result') or g.get('resultKind') in ('special','regular') for g in old['games']):
            raise ValueError('Sonuçlu program yenilenemez')
        if any(not close<=stamp(g['time'])<=close+timedelta(days=14) or g['resultKind']!='pending' or g['score'] is not None for g in games):
            raise ValueError('Geçersiz maç tarihi veya erken sonuç')
        fits=leagues(games,now.date())
        previous={g['id']:g for g in (old or {}).get('games',[])}
        for g in games: predict(g,previous.get(g['id'],{}),fits,now)
        week=dict(id=i,name=current['name'],close=close.isoformat(),games=games)
        for key_name in ('marketArchive','mediaArchive','pressReview'):
            if old and old.get(key_name) and old['close']==week['close']:
                week[key_name]=old[key_name]
        state=[week]+[r for r in state if r['id']!=i]
    elif state and now<stamp(state[0]['close']):
        raise ValueError('Açık program kaynaktan doğrulanamadı')
    late=settle(state,now)
    validate(state)
    end=datetime.now(TZ)
    if current and end>=close:raise ValueError('Kapanış geçti')
    if current and old and end>=stamp(old['close']):raise ValueError('Önceki kapanış geçti')
    active=state[0]
    missing=[i for i,g in enumerate(active['games'],1) if g['p'] is None]
    cached=[i for i,g in enumerate(active['games'],1) if g.get('cached')]
    mode=('archive' if not current else 'empty' if len(missing)==15 else
          'partial' if missing else 'cached' if cached else 'ok')
    write_json(path,state)
    return dict(mode=mode,formCount=sum(g.get('engine')=='Form35' for g in active['games']),checkedAt=end.isoformat(timespec='seconds'),missing=missing,
                cached=cached,resultDelays=late,roundId=active['id'],version=VERSION)

def save_markets(info):
    # GitHub Actions already persists program.json. Keep market data outside games.
    from piyasa import merge_history
    state=read_state()
    now=datetime.now(TZ)
    changed=False
    for w in state:
        old=w.get('marketArchive')
        seed=Path('piyasa_'+str(w['id'])+'.json') if w['id']!=1553 else Path('piyasa_yedek.json')
        records=[old,info.get('market')]
        if seed.is_file():
            try:records.append(json.loads(seed.read_text(encoding='utf-8-sig')))
            except (OSError,ValueError):pass
        merged=merge_history(w,now,*records)
        if merged!=old:
            if merged:w['marketArchive']=merged
            else:w.pop('marketArchive',None)
            changed=True
    if changed:write_json(path,validate(state))


def save_media(records):
    """Persist only validated pre-close evidence, never pass forecasts to collectors."""
    from medya import identity, valid
    state=read_state()
    changed=False
    now=datetime.now(TZ)
    for w in state[:6]:
        snap=records.get(str(w['id']))
        if not snap or snap.get('close')!=w['close']:continue
        end=stamp(w['close'])
        checked=stamp(snap['checked'])
        if checked>=end or checked>now:continue
        entries={}
        for g in w['games']:
            row=snap['entries'].get(str(g['id']))
            if not row or row.get('identity')!=identity(g):continue
            sources={k:v for k,v in row['sources'].items()
                     if v.get('source')==k and valid(g,v,checked,end)}
            if sources:
                entries[str(g['id'])]=dict(identity=identity(g),country=row.get('country'),sources=sources)
        if entries:
            record=dict(close=w['close'],checked=snap['checked'],entries=entries)
            if w.get('mediaArchive')!=record:
                w['mediaArchive']=record
                changed=True
    if changed:write_json(path,validate(state))


def run():
    try:
        info=update()
    except DATA_ERRORS as exc:
        state=read_state()
        if not state:raise
        print('::warning::Program doğrulanamadı, son kayıt korunuyor.',type(exc).__name__,str(exc)[:200].replace('\n',' '))
        info=dict(mode='offline',checkedAt=None,attemptedAt=datetime.now(TZ).isoformat(timespec='seconds'),
                  roundId=state[0]['id'],version=VERSION)
        # A failure in the new program should not block previously closed weeks.
        check=datetime.now(TZ)
        if any(stamp(w['close'])<=check for w in state):
            try:
                info['resultDelays']=settle(state,check)
                validate(state)
                write_json(path,state)
                info['resultsCheckedAt']=check.isoformat(timespec='seconds')
            except DATA_ERRORS as err:
                print('::warning::Kapanan program güncellenemedi',type(err).__name__)
                info['resultDelays']=[w['id'] for w in state if stamp(w['close'])<=check]
    # Reporting only. The forecast file is already finalized. Pass only fixture identities.
    if info['mode'] not in ('archive','offline'):
        try:
            from piyasa import collect
            w=read_state()[0]
            fixtures=[{k:g[k] for k in ('id','time','home','away')} for g in w['games']]
            market=collect(dict(id=w['id'],close=w['close'],games=fixtures))
            if market:
                sizes=' · '.join(f"{p} {len(v['games'])}/15" for p,v in market['sources'].items())
                print('Piyasa tercihleri',sizes or 'Doğrulanmış veri yok')
                info['market']=market
        except Exception as exc:
            print('Piyasa bilgisi alınamadı',type(exc).__name__)
    try:save_markets(info)
    except Exception as exc:
        print('::warning::Piyasa arşivi güncellenemedi',type(exc).__name__)
    # Isolate media after the forecast is saved. Pass only schedule fields.
    try:
        from medya import collect as collect_media
        weeks=[dict(id=w['id'],close=w['close'],mediaArchive=w.get('mediaArchive'),games=[
            {k:g.get(k) for k in ('id','home','away','time','feed','tournament')}
            for g in w['games']]) for w in read_state()[:6]]
        info['media']=collect_media(weeks,online=info['mode'] not in ('offline','archive'))
        save_media(info['media'])
        press=info['media'].get(str(info['roundId']),{})
        ready=sum(len(x['sources'])>=2 for x in press.get('entries',{}).values())
        info['mediaReady']=ready
        info['mediaSingle']=sum(len(x['sources'])==1 for x in press.get('entries',{}).values())
        print('Medya Tahminleri',ready,'/15',press.get('errors',[]))
    except Exception as exc:
        info['mediaError']=type(exc).__name__
        print('::warning::Medya bilgisi alınamadı',type(exc).__name__)
    try:
        import press_review
        state=read_state()
        info['review']=press_review.update(state,info['mode'] not in ('archive','offline'))
        write_json(path,validate(state))
        print('Yerel basın',info['review'])
    except Exception as exc:
        info['reviewError']=type(exc).__name__
        print('::warning::Basın taraması tamamlanamadı',type(exc).__name__)
    closed=[w for w in read_state() if stamp(w['close'])<=datetime.now(TZ)]
    report=''
    if closed:
        last=max(closed,key=lambda w:stamp(w['close']))
        normal=[g for g in last['games'] if g.get('resultKind')=='regular']
        scored=[g for g in normal if valid(g['p']) and g['p'].count(max(g['p']))==1]
        hits=sum(g['result']=='1X2'[g['p'].index(max(g['p']))] for g in scored)
        ratio=f"%{100*hits/len(scored):.1f}".replace('.',',') if scored else '—'
        report=f"Program {last['id']} · {len(normal)}/15 normal sonuç · {hits}/{len(scored)} doğru · {ratio}"
        print('Sonuçlar',report)
    write_json(STATUS,info)
    if path.parent==Path('docs'):write_json(path.parent/'status.json',info)
    count=sum(g['p'] is not None for g in read_state()[0]['games'])
    analysed=sum(g.get('engine')=='Form35' for g in read_state()[0]['games'])
    print('V4.6.0 • Ana model Form 3.5',analysed,'/ 15')
    print('V4.6.0',info['mode'],count,'/ 15',{k:v for k,v in info.items() if k not in ('market','media')})
    if info['mode'] in ('empty','offline','partial','cached') or info.get('resultDelays'):
        print('::warning::Veri kontrolü gerekli. Durum',info['mode'],'Eksik maçlar',info.get('missing',[]))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as f:
            f.write(f"### Spor Toto V4.6.0 · {info['mode']}\n\n{count}/15 tahmin · {analysed}/15 Form 3.5 · Eksik maçlar {info.get('missing',[])} · Son kayıt {info.get('cached',[])} · Bekleyen programlar {info.get('resultDelays',[])}\n")
            if info.get('review'):f.write(f"\nYerel basın · {info['review']['articles']} haber · {info['review']['matches']} maç\n")
            for i,g in enumerate(read_state()[0]['games'],1):
                if not g['p']:f.write(f"\n- Maç {i} · {g.get('reason','Tahmin bekleniyor')}\n")
                if g.get('venueNote'):f.write(f"\n- Maç {i} · {g['venueNote']} · Normal süre\n")
            if info.get('mediaError'):f.write('\nMedya güncelleme hatası · '+info['mediaError']+'\n')
            if info.get('media') and 'mediaReady' in info:
                f.write(f"\nTek yayın bulunan maçlar · {info['mediaSingle']}. Kaynak uyarıları · {', '.join(press.get('errors',[])) or 'Yok'}\n")
                f.write(f"\nMedya Tahminleri · {ready}/15 maçta en az iki yayın.\n")
            if report:f.write('\nSonuçlar · '+report+'\n')
            if info.get('market'):
                for item in info['market'].get('checks',[]):
                    f.write(f"\n- {item['page']} · {item['status']} · {item['count']} kayıt\n")
                rows=info['market']['sources']
                summary=' · '.join(f"{p} {len(v['games'])}/15" + (" (son kayıt)" if v.get("backup") else "") for p,v in rows.items())
                f.write("\nPiyasa · "+(summary or "Kaynak boş. Sekme açıldığında tarayıcıdan tekrar denenecek.")+"\n")
    return info

def plain_report(week,info):
    """The saved main picks are readable even before JavaScript starts."""
    from html import escape
    def cells(g):
        values=g.get('p')
        if not valid(values):return '<span>—</span>'*3
        return ''.join('<span class="'+('on' if v==max(values) and values.count(v)==1 else '')+'">%'+
                       f'{v*100:.1f}'.replace('.',',')+'</span>' for v in values)
    out=['<article id="plain"><h2>'+escape(week['name'])+'</h2>',
         '<p>Kapanış · '+stamp(week['close']).strftime('%d.%m.%Y %H:%M')+' · Yayın kaydı</p>',
         '<div class="plainRow"><strong>Karşılaşma</strong><b>1</b><b>X</b><b>2</b></div>']
    for i,g in enumerate(week['games'],1):
        out.append('<div class="plainRow"><strong>'+str(i)+'. '+escape(g['home'])+' – '+escape(g['away'])+'</strong>'+cells(g)+'</div>')
    market=info.get('market') or week.get('marketArchive') or {}
    if market.get('roundId')==week['id'] and market.get('close')==week['close'] and market.get('sources'):
        from piyasa import valid as valid_share, identity
        if market.get('fixtures')==identity(week):
            out.append('<details id="plainMarket"><summary>Piyasa Tahminleri · Yayın kaydı</summary>')
            for name,record in market['sources'].items():
                out.append('<h3>'+escape(name)+' · '+stamp(record['at']).strftime('%d.%m.%Y %H:%M')+'</h3>')
                out.append('<div class="plainRow"><strong>Karşılaşma</strong><b>1</b><b>X</b><b>2</b></div>')
                for i,g in enumerate(week['games'],1):
                    values=record['games'].get(str(g['id']))
                    if not valid_share(values):continue
                    line=''.join('<span>%'+format(v,'g').replace('.',',')+'</span>' for v in values)
                    out.append('<div class="plainRow plainShare"><strong>'+str(i)+'. '+escape(g['home'])+' – '+escape(g['away'])+'</strong>'+line+'</div>')
            out.append('</details>')
    out.append('<p>Basit görünüm · Tüm sekmeleri açmak için güncel bir tarayıcıda JavaScript’i etkinleştirin.</p></article>')
    return ''.join(out)

def build_page(template,script,state,info):
    # All three resources belong to one validated Pages publication.
    import re
    if re.search(r'</script',script,re.I):raise ValueError('Geçersiz betik')
    def insert(key,body):
        nonlocal template
        start='<!--'+key+'-->'
        end='<!--/'+key+'-->'
        if template.count(start)!=1 or template.count(end)!=1:raise ValueError('Şablon eksik · '+key)
        left,_,rest=template.partition(start)
        _,sep,right=rest.partition(end)
        if not sep:raise ValueError(key)
        template=left+start+body+end+right
    payload=json.dumps([state,info],ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    insert('static-list',plain_report(state[0],info))
    insert('release','<script type="application/json" id="release">'+payload+'</script>\n<script>\n'+script+'\n</script>')
    return template

def publish_page(state,info):
    dest=Path('index.html')
    page=build_page(dest.read_text(encoding='utf-8'),Path('app.js').read_text(encoding='utf-8'),state,info)
    dest.write_text(page,encoding='utf-8')
    print('Yayın hazır · HTML içinde',len(state[0]['games']),'maç ve',len(state),'program')

if __name__=='__main__':
    if '--check' in sys.argv:
        state=read_state()
        info=json.loads(STATUS.read_text())
        if not state or info['version']!=VERSION or state[0]['id']!=info['roundId'] or info['mode'] not in {'empty','partial','offline','archive','ok','cached'}:raise ValueError('Durum ve program farklı')
        if info['mode'] not in ('offline','archive'):
            games=state[0]['games']
            if info.get('formCount')!=sum(g.get('engine')=='Form35' for g in games):
                raise ValueError('Form 3.5 sayısı uyuşmuyor')
            if any(valid((g.get('models') or {}).get('Form35')) and g.get('engine')!='Form35' for g in games):
                raise ValueError('Açık programda form modeli etkin değil')
        if os.environ.get('GITHUB_ACTIONS')=='true' or '--page' in sys.argv:
            publish_page(state,info)
    else:run()
