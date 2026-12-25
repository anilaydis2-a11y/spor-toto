"""Read-only public selection percentages. No prediction or coupon code."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import re
import subprocess
from toto_engine import key

URL = 'https://www.sportotohedef15.com/'
TZ = ZoneInfo('Europe/Istanbul')
PROVIDERS = ('Bilyoner','Nesine','Misli','Oley','Tuttur','İddaa')
# These names only match the public bulletin. Never change the model's aliases.
SHORT = {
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

def fetch():
    r=subprocess.run(['curl','-fsSL','--proto','=https','--connect-timeout','5','--max-time','12',
                      '--max-filesize','2500000',URL],check=True,capture_output=True,timeout=15)
    return r.stdout.decode('utf-8-sig')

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
    try:
        values=parse_page(fetch(),week)
    except Exception as ex:
        print('Piyasa kaynağı okunamadı',type(ex).__name__)
        values={}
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
    return dict(roundId=week['id'],close=week['close'],sources=sources)
