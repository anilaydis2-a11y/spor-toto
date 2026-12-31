"""Read-only public selection percentages. No prediction or coupon code."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import os
import re
import subprocess
from toto_engine import key

URL = 'https://www.sportotohedef15.com/'
TZ = ZoneInfo('Europe/Istanbul')
PROVIDERS = ('Bilyoner','Nesine','Misli','Oley','Tuttur','İddaa')
# These names only match the public bulletin. Never change the model's aliases.
SHORT = {
 'cpalace':'crystalpalace','slizbon':'splisbon','qprangers':'qpr','whampton':'wolves',
 'herthabscberlin':'herthaberlin','amedsf':'amedspor','amedsportif':'amedspor','abilbao':'athbilbao','amadrid':'athmadrid',
 'bmunih':'bayernmunich','alanya':'alanyaspor','efrankfurt':'einfrankfurt',
 'erzurum':'erzurumspor','eyup':'eyupspor','gaziantepas':'gaziantep',
 'kocaeli':'kocaelispor','leedsutd':'leeds','manccity':'mancity','mancutd':'manunited',
 'newcastleutd':'newcastle','nforest':'nottmforest','psg':'parissg','rbetis':'betis',
 'rmadrid':'realmadrid','rsociedad':'sociedad','samsun':'samsunspor','trabzon':'trabzonspor',
 'konya':'konyaspor','wbremen':'werderbremen','caykurrize':'rizespor','usgilloise':'stgilloise'
}
def team(name):
    token=key(name)
    return SHORT.get(token,token)

def valid(v):
    return (isinstance(v,list) and len(v)==3 and
            all(type(x) in (int,float) and 0<=x<=100 for x in v) and 98<=sum(v)<=102)

class Bulletin(HTMLParser):
    """Identify each source from its own legend, independently of its position."""
    def __init__(self):
        super().__init__()
        self.depth=0
        self.row=None
        self.rows=[]
        self.legend=defaultdict(set)
        self.part=None
        self.span=0
        self.colour=None

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        classes=(a.get('class') or '').split()
        if tag=='div':
            self.depth+=1
            if 'seffaf_cubuk_maclar' in classes:
                self.row={'names':{},'date':'','shares':defaultdict(dict),'side':None}
                self.start=self.depth
                self.span=0
                self.part=None
            if self.row is not None and 'mac_tarihi' in classes:self.part='date'
        if self.row is None:return
        if tag=='input' and a.get('type')=='radio':
            self.row['side']=(a.get('value') or '').upper()
        if tag=='label':self.part='name'
        if tag=='span':
            if self.span:self.span+=1
            elif 'oynanma_orani' in classes:
                self.colour=next((x for x in classes if x.endswith('_kenar')),None)
                self.span=1
                self.text=''

    def handle_data(self,data):
        if self.row is None:return
        if self.span:self.text+=data
        elif self.part=='date':self.row['date']+=data
        elif self.part=='name':
            names=self.row['names']
            side=self.row['side']
            names[side]=names.get(side,'')+data

    def handle_endtag(self,tag):
        if self.row is not None:
            if tag=='span' and self.span:
                self.span-=1
                if not self.span and self.colour:
                    text=''.join(self.text.split()).replace(',','.')
                    side=self.row['side']
                    if side in ('1','X','2'):
                        items=self.row['shares'][self.colour]
                        good=side not in items and re.fullmatch(r'\d{1,3}(?:\.\d{1,2})?%',text)
                        items[side]=float(text[:-1]) if good else None
                    elif self.row['date']=='':
                        name=next((p for p in PROVIDERS if key(text) in (key(p),key(p)+'oranlari')),None)
                        self.legend[self.colour].add(name)
            if tag in ('label','div'):self.part=None
            if tag=='div' and self.depth==self.start:
                if self.row['date']:self.rows.append(self.row)
                self.row=None
        if tag=='div':self.depth=max(0,self.depth-1)

def parse_page(page,week):
    parser=Bulletin()
    parser.feed(page)
    parser.close()
    legend={c:next(iter(s)) for c,s in parser.legend.items() if len(s)==1 and None not in s}
    counts=Counter(legend.values())
    matches=defaultdict(list)
    for r in parser.rows:
        date=re.search(r'(\d{2}\.\d{2}\.\d{4} \d{2}:\d{2})',' '.join(r['date'].split()))
        if not date or not all(k in r['names'] for k in '1X2'):continue
        ident=(date[1],team(r['names']['1']),team(r['names']['2']))
        matches[ident].append(r)
    result={}
    for g in week['games']:
        kick=datetime.fromisoformat(g['time']).astimezone(TZ)
        ident=(kick.strftime('%d.%m.%Y %H:%M'),team(g['home']),team(g['away']))
        if len(matches[ident])!=1:continue
        row=matches[ident][0]
        for c,name in legend.items():
            values=[row['shares'][c].get(s) for s in '1X2']
            if counts[name]==1 and valid(values):
                result.setdefault(name,{})[str(g['id'])]=values
    return result

UPCOMING=URL+'sportoto_gelecek_yorumlar.php'

def fetch(url=URL):
    # Keep TLS verification enabled. Retry transient failures only.
    r=subprocess.run(['curl','-sSL','--proto','=https','--http1.1','--compressed',
                      '--connect-timeout','5','--max-time','12','--retry','1','--retry-delay','1',
                      '--max-filesize','2500000','--write-out','\n%{http_code}',url],
                     capture_output=True,timeout=29)
    data,_,code=r.stdout.rpartition(b'\n')
    http=code.decode('ascii','ignore') if code.isdigit() and len(code)==3 else '000'
    print('Piyasa HTTP',http,'curl',r.returncode,'bayt',len(data))
    if r.returncode or http!='200':
        raise OSError('HTTP '+http+' / curl '+str(r.returncode))
    return data.decode('utf-8-sig')

def identity(week):
    return {str(g['id']):[g['time'],g['home'],g['away']] for g in week['games']}

def checked_snapshot(week,now,record):
    # A snapshot is only valid for the exact round, identities and closing time.
    if (record.get('roundId')!=week['id'] or record.get('close')!=week['close']
        or record.get('fixtures')!=identity(week) or now>=datetime.fromisoformat(week['close'])):
        return {}
    out={}
    for p,src in record.get('sources',{}).items():
        if p not in PROVIDERS or src.get('source')!='SporTotoHedef15':continue
        seen=datetime.fromisoformat(src['at'])
        if not timedelta(0)<=now-seen<=timedelta(hours=48):continue
        rows={i:v for i,v in src['games'].items() if i in record['fixtures'] and valid(v)}
        if rows:
            times=src.get('times',{})
            if times:
                rows={i:v for i,v in rows.items() if timedelta(0)<=now-datetime.fromisoformat(times.get(i,src['at']))<=timedelta(hours=48)}
            if rows:
                out[p]=dict(source='SporTotoHedef15',at=src['at'],games=rows,backup=True)
                if times:out[p]['times']={i:times[i] for i in rows if i in times}
    return out

def published():
    # Read only this project's public Pages output. Never send a token.
    if os.environ.get('GITHUB_REPOSITORY','').lower()!='anilaydis2-a11y/spor-toto':
        return {}
    result=subprocess.run(['curl','-fsS','--proto','=https','--connect-timeout','4',
                           '--max-time','8','--max-filesize','250000',
                           'https://anilaydis2-a11y.github.io/spor-toto/status.json'],
                          check=True,capture_output=True,timeout=10)
    return json.loads(result.stdout).get('market') or {}

def fallback(week,now):
    records={}
    snapshot=Path('piyasa_yedek.json')
    specific=Path('piyasa_'+str(week['id'])+'.json')
    for load in (published,lambda:json.loads(specific.read_text(encoding='utf-8-sig')) if specific.is_file() else {},lambda:json.loads(snapshot.read_text(encoding='utf-8-sig')) if snapshot.is_file() else {}):
        try:
            for p,rec in checked_snapshot(week,now,load()).items():
                if p not in records or datetime.fromisoformat(rec['at'])>datetime.fromisoformat(records[p]['at']):
                    records[p]=rec
        except Exception as ex:
            print('Piyasa yedeği okunamadı',type(ex).__name__)
    return records

def oley_extra(week,now):
    # Optional snapshot from a verified source, never carried to a different round.
    data=json.loads(Path('oley.json').read_text(encoding='utf-8-sig'))
    seen=datetime.fromisoformat(data['observedAt'])
    if data['roundId']!=week['id'] or not timedelta(0)<=now-seen<=timedelta(hours=2):
        return None
    available={str(g['id']) for g in week['games']}
    rows={i:v for i,v in data['games'].items() if i in available and valid(v)}
    if rows:return {'source':'Oley · Elle girilen veri','at':seen.isoformat(),'games':rows}

def collect(week):
    end=datetime.fromisoformat(week['close'])
    if datetime.now(TZ)>=end:return None
    values,checks={},[]
    for label,url in [('Ana bülten',URL),('Gelecek hafta',UPCOMING)]:
        if datetime.now(TZ)>=end:return None
        count=0
        try:
            matched=parse_page(fetch(url),week)
            count=sum(len(rows) for rows in matched.values())
            for name,rows in matched.items():
                for gid,shares in rows.items():
                    values.setdefault(name,{}).setdefault(gid,shares)
            status='Eşleşti' if count else 'Eşleşen kayıt yok'
        except Exception as ex:
            status='Erişim reddedildi (403)' if 'HTTP 403' in str(ex) else 'Kaynak okunamadı'
        checks.append(dict(page=label,status=status,count=count))
        print('Piyasa',label,status,count)
        if all(len(values.get(n,{}))==len(week['games']) for n in ('Bilyoner','Nesine','Misli')):break
    now=datetime.now(TZ)
    if now>=end:return None
    sources={p:dict(source='SporTotoHedef15',at=now.isoformat(timespec='seconds'),games=values[p])
             for p in PROVIDERS if values.get(p)}
    if 'Oley' not in sources and Path('oley.json').is_file():
        try:
            extra=oley_extra(week,now)
            if extra:sources['Oley']=extra
        except Exception as ex:
            print('Oley verisi doğrulanamadı',type(ex).__name__)
    if not all(len(values.get(n,{}))==len(week['games']) for n in ('Bilyoner','Nesine','Misli')):
        print('Piyasa yedekleri kontrol ediliyor')
        backup=fallback(week,now)
        if backup:print('Piyasa · Son kayıt',[(p,r['at']) for p,r in backup.items()])
        for name,rec in backup.items():
            if name not in sources:sources[name]=rec
            else:
                target=sources[name]
                for gid,row in rec['games'].items():
                    if gid not in target['games']:
                        target['games'][gid]=row
                        target.setdefault('times',{})[gid]=rec.get('times',{}).get(gid,rec['at'])
    if datetime.now(TZ)>=end:return None
    return dict(roundId=week['id'],close=week['close'],fixtures=identity(week),sources=sources,checks=checks)


def merge_history(week, now, *snapshots):
    """Keep each fixture's newest valid pre-close observation, including partial feeds."""
    end=datetime.fromisoformat(week['close'])
    fixtures=identity(week)
    sources={}
    for item in snapshots:
        if not isinstance(item,dict) or (item.get('roundId'),item.get('close'),item.get('fixtures'))!=(
                week['id'],week['close'],fixtures) or not isinstance(item.get('sources'),dict):
            continue
        for name,row in item['sources'].items():
            if name not in PROVIDERS or not isinstance(row,dict):continue
            origin=row.get('source')
            if origin!='SporTotoHedef15' and not (name=='Oley' and origin=='Oley · Elle girilen veri'):continue
            times=row.get('times',{})
            if not isinstance(times,dict) or not isinstance(row.get('games'),dict):continue
            for gid,values in row['games'].items():
                if gid not in fixtures or not valid(values):continue
                try:
                    seen=datetime.fromisoformat(times.get(gid,row.get('at')))
                    if not seen.tzinfo or seen>=end or seen>now:continue
                except (TypeError,ValueError):continue
                dst=sources.setdefault(name,dict(source=origin,games={},times={},origins={}))
                if gid in dst['times'] and datetime.fromisoformat(dst['times'][gid])>=seen:continue
                dst['games'][gid]=values[:]
                dst['times'][gid]=seen.astimezone(TZ).isoformat()
                old=row.get('origins')
                per_game=old.get(gid) if isinstance(old,dict) else None
                dst['origins'][gid]=per_game if name=='Oley' and per_game in ('SporTotoHedef15','Oley · Elle girilen veri') else origin
    for row in sources.values():
        row['at']=max(row['times'].values())
        row['source']=next(row['origins'][k] for k,t in row['times'].items() if t==row['at'])
    if sources:
        return dict(roundId=week['id'],close=week['close'],fixtures=fixtures,sources=sources)
