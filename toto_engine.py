"""Spor Toto 1/X/2. Adapted from tahminler/elo_model.py, attack_defence.py.
No external packages. A day is eligible only after it has ended.
"""
import math, csv, io, unicodedata
from datetime import datetime
from itertools import groupby
from collections import defaultdict, Counter

# The two Sportoto response formats do not share a tournament ID space.
LEAGUES = {
    'legacy': {70:'T1',36:'E0',80:'B1',6:'D1',44:'SP1',56:'I1',26:'F1',165:'N1',95:'P1'},
    'round': {1:'T1',43:'E0',52:'E1',566:'P1',148:'B1',45:'D1',143:'I1',129:'SP1',381:'F1'},
}

# Match ID, competition, date, official order and names must all agree.
CUPS={
 3464404:(81,'2027-01-04T20:30:00+03:00',1,101,'galatasaray','konyaspor','T1','Süper Kupa yarı finali · Yeni Adana Stadyumu'),
 3464396:(81,'2027-01-05T20:30:00+03:00',139,2,'trabzonspor','fenerbahce','T1','Süper Kupa yarı finali · Gürsel Aksel, İzmir'),
 3430513:(1898,'2027-01-05T23:15:00+03:00',1148,1139,'porto','benfica','P1','Portekiz Lig Kupası yarı finali · Leiria')}
def neutral_cup(game):
    row=CUPS.get(game.get('id'))
    if not row or game.get('feed')!='round':return False
    c,t,h,a,x,y,_,_=row
    return (game.get('tournament')==c and game.get('time')==t and
            game.get('homeId') in (None,h) and game.get('awayId') in (None,a) and
            key(game.get('home',''))==x and key(game.get('away',''))==y)

def league_code(game):
    if neutral_cup(game):return CUPS[game['id']][6]
    return LEAGUES.get(game.get('feed'), {}).get(game.get('tournament'))

ALIASES=dict(acmonza='monza',
 swanseacity='swansea',queensparkrangers='qpr',cardiffcity='cardiff',birminghamcity='birmingham',
 braga='spbraga',sportinglizbon='splisbon',sportingcp='splisbon',
 leedsunited='leeds',ipswichtown='ipswich',hullcity='hull',newcastleunited='newcastle',
 manchesterunited='manunited',manchestercity='mancity',nottinghamforest='nottmforest',
 standardliege='standard',unionsaintgilloise='stgilloise',unionstgilloise='stgilloise',
 kaagent='gent',zultewaregem='waregem',istanbulbasaksehir='buyuksehyr',basaksehir='buyuksehyr',
 ramsbasaksehir='buyuksehyr',amedsportiffaaliyetler='amedspor',arcacorumfk='corum',
 corendonalanyaspor='alanyaspor',erzurumsporfk='erzurumspor',gaziantepfk='gaziantep',
 naturadunyasigenclerbirligi='genclerbirligi',tumosankonyaspor='konyaspor',
 ikaseyupspor='eyupspor',caykurrizespor='rizespor',goztepe='goztep',
 metroholdingkayserispor='kayserispor',misirlicomtrfatihkaragumruk='karagumruk',
 fatihkaragumruk='karagumruk',bayerleverkusen='leverkusen',bleverkusen='leverkusen',
 bayernmunih='bayernmunich',borussiadortmund='dortmund',bdortmund='dortmund',
 eintrachtfrankfurt='einfrankfurt',hamburgersv='hamburg',vfbstuttgart='stuttgart',
 leipzig='rbleipzig',mainz05='mainz',tsghoffenheim='hoffenheim',vflwolfsburg='wolfsburg',
 marsilya='marseille',olympiquelyon='lyon', parisstgermain='parissg',parissaintgermain='parissg',
 afcbournemouth='bournemouth',brightonhovealbion='brighton',tottenhamhotspur='tottenham',
 westhamunited='westham',wolverhampton='wolves',athleticbilbao='athbilbao',
 atleticomadrid='athmadrid',celtavigo='celta',deportivoalaves='alaves',espanyol='espanol',
 racingsantander='santander',rayovallecano='vallecano',realbetis='betis',realoviedo='oviedo',
 malagacf='malaga',realsociedad='sociedad',acmilan='milan',asroma='roma',como1907='como')
def key(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('ı','i')) if c.isalnum())
    return ALIASES.get(s,s)

def season(day):
    return day.year - int(day.month<7)
def filename(code,year):
    return f'{code}_{year%100:02d}{(year+1)%100:02d}.csv'
def parse(text,code):
    for r in csv.DictReader(io.StringIO(text.lstrip('\ufeff'))):
        if r.get('FTR') not in ('H','A','D') or r.get('Div',code)!=code: continue
        try:
            d=datetime.strptime(r['Date'],'%d/%m/%Y').date()
            h,a=key(r['HomeTeam']),key(r['AwayTeam'])
            x,y=int(r['FTHG']),int(r['FTAG'])
            if h and a and h!=a and min(x,y)>=0 and r['FTR']==('H' if x>y else 'A' if y>x else 'D'):
                yield d,h,a,x,y
        except (ValueError,KeyError,TypeError,AttributeError): continue

def clean(rows):
    data={}
    for r in rows:
        k=r[:3]
        data[k]=r if data.get(k,r)==r else None
    return sorted(r for r in data.values() if r)
def poisson(x,y):
    def pmf(l):
        p=[math.exp(-l)]
        for j in range(1,16): p.append(p[-1]*l/j)
        return p
    h,a=pmf(x),pmf(y)
    p=[sum(v*sum(a[:i]) for i,v in enumerate(h)),sum(v*z for v,z in zip(h,a)),
       sum(v*sum(h[:i]) for i,v in enumerate(a))]
    return [v/sum(p) for v in p]
def baseline(rows,h,a):
    sample=[r for r in rows if r[1]==h]+[r for r in rows if r[2]==a]
    if min(sum(r[1]==h for r in rows),sum(r[2]==a for r in rows))<4:return None
    return poisson(*[(sum(r[j] for r in sample)+6*sum(r[j] for r in rows)/len(rows))/(6+len(sample)) for j in (3,4)])

def expected(delta):
    return 1/(1+10**(-delta/400))
def ratings(rows,day):
    # Day-blocked updates, 25% shrinkage per season, K=20, home advantage 60.
    rating=defaultdict(float)
    last=season(rows[0][0])
    for d,block in groupby(rows,key=lambda r:r[0]):
        for team in rating: rating[team]*=.75**(season(d)-last)
        last=season(d)
        changes=Counter()
        for _,h,a,x,y in block:
            error=(1 if x>y else .5 if x==y else 0)-expected(rating[h]-rating[a]+60)
            diff=20*error*min(2,1+math.log1p(abs(x-y))/2)
            changes[h]+=diff
            changes[a]-=diff
        for k,v in changes.items():rating[k]+=v
    for t in rating:rating[t]*=.75**(season(day)-last)
    return rating,(5+sum(x==y for _,_,_,x,y in rows))/(len(rows)+20)
def elo(f,h,a):
    rating,draw=f
    q=expected(rating[h]-rating[a]+60)
    d=min(draw,1.98*min(q,1-q))
    return [q-d/2,d,1-q-d/2]

def fit(rows,day,half=180,ridge=8):
    # Penalised Poisson log-link, coordinate Newton iterations on sufficient statistics.
    # A coefficient per team and role, plus two unpenalised venue offsets.
    stats=defaultdict(float)
    goals=Counter()
    for d,h,a,x,y in rows:
        w=2**(-(day-d).days/half)
        for i,j,v,g in [(h,a,0,x),(a,h,1,y)]:
            stats[i,j,v]+=w
            goals['a',i]+=w*g
            goals['d',j]+=w*g
            goals['v',v]+=w*g
    groups={k:defaultdict(list) for k in 'adv'}
    mu=list(stats.values())
    for n,(i,j,v) in enumerate(stats):
        for k,t in [('a',i),('d',j),('v',v)]: groups[k][t].append(n)
    b=defaultdict(float)
    for _ in range(30):
        peak=0.
        for k in 'vad':
            penalty=0 if k=='v' else ridge
            for t,index in groups[k].items():
                yhat=sum(mu[i] for i in index)
                step=(goals[k,t]-yhat-penalty*b[k,t])/(yhat+penalty)
                delta=max(-1,min(1,step))
                b[k,t]+=delta
                scale=math.exp(delta)
                for i in index: mu[i]*=scale
                peak=max(peak,abs(delta))
        if peak<1e-6: break
    return b
def attack(b,h,a):
    def rate(i,j,v):
        return max(.15,min(3.5 if v else 3.8,math.exp(b['v',v]+b['a',i]+b['d',j])))
    return poisson(rate(h,a,0),rate(a,h,1))

class League:
    def __init__(self,history,day):
        self.rows=[r for r in history if r[0]<day and season(r[0])>=season(day)-2]
        self.current=[r for r in self.rows if season(r[0])==season(day)]
        self.names=Counter(t for r in self.rows for t in r[1:3])
        self.active={t for r in self.current for t in r[1:3]}
        self.day=day
        self.fits=None
    def covers(self,h,a):
        return h!=a and {h,a}<=self.active and min(self.names[h],self.names[a])>=4 and len(self.rows)>=50
    def candidates(self,h,a):
        if not self.covers(h,a):return {}
        if self.fits is None:self.fits=ratings(self.rows,self.day),fit(self.rows,self.day)
        e=elo(self.fits[0],h,a)
        p=attack(self.fits[1],h,a)
        return {'V2':baseline(self.current,h,a),'Elo':e,'Poisson':p,'Mix':[(x+y)/2 for x,y in zip(e,p)]}

# V3.1: past-only diagnostics. Monthly fits never see the scored month.
from functools import lru_cache

@lru_cache(maxsize=400)
def month_fit(history, start):
    return fit(history,start)

def rates(b,h,a):
    def rate(i,j,v):
        return max(.15,min(3.5 if v else 3.8,math.exp(b['v',v]+b['a',i]+b['d',j])))
    return rate(h,a,0),rate(a,h,1)

def dc_factor(x,y,i,j):
    return {(0,0):-x*y,(1,0):y,(0,1):x,(1,1):-1}.get((i,j),0.)

def dc_adjust(p,x,y,rho):
    # Changes in P(1), P(X), P(2) after correcting 00,10,01,11.
    rho=max(-.99/max(x,y),min(.99,.99/(x*y),rho))
    move=rho*x*y*math.exp(-x-y)
    return [p[0]+move,p[1]-2*move,p[2]+move]

def xfeatures(x,y):
    return [1.,min(2.,x+y-2.65),min(2.,abs(x-y))-.65]

def xprob(p,z,b):
    return 1/(1+(1-p[1])/p[1]*math.exp(-sum(u*v for u,v in zip(z,b))))

def calibrate(rows):
    prior=[]
    train=[]
    dc=[]
    for start,block in groupby(rows,key=lambda r:r[0].replace(day=1)):
        batch=list(block)
        if len(prior)>=100:
            b=month_fit(tuple(prior),start)
            for _,h,a,i,j in batch:
                x,y=rates(b,h,a)
                train.append((poisson(x,y),xfeatures(x,y),0 if i>j else 1 if i==j else 2))
                if max(i,j)<=1:dc.append(dc_factor(x,y,i,j))
        prior.extend(batch)
    # Regularised maximum likelihood, single rho shared within a league.
    lo,hi=-.18,.06
    for _ in range(22):
        rho=(lo+hi)/2
        if sum(t/(1+t*rho) for t in dc)-90*rho>0:lo=rho
        else:hi=rho
    beta=[0.,0.,0.]
    for _ in range(12):
        for j in range(3):
            grad=-45*beta[j]
            info=45
            for p,z,k in train:
                q=xprob(p,z,beta)
                grad+=z[j]*((k==1)-q)
                info+=z[j]**2*q*(1-q)
            beta[j]+=grad/info
    # Shrunk observed/expected ratios for each outcome, applied to the entire vector.
    ratios=[(70+sum(k==i for p,z,k in train))/(70+sum(p[i] for p,z,k in train)) for i in range(3)]
    return (lo+hi)/2,beta,ratios

def variants(league,h,a):
    preds=league.candidates(h,a)
    if not preds:return {}
    if not hasattr(league,'calibration'):
        league.calibration=calibrate(league.rows)
    rho,beta,ratios=league.calibration
    p=preds['Poisson']
    x,y=rates(league.fits[1],h,a)
    q=xprob(p,xfeatures(x,y),beta)
    c=[u*v for u,v in zip(p,ratios)]
    return {'V3':p,'Elo':preds['Elo'],'Mix':preds['Mix'],'DC':dc_adjust(p,x,y,rho),
            'Lig':[v/sum(c) for v in c],
            'X':[p[0]*(1-q)/(1-p[1]),q,p[2]*(1-q)/(1-p[1])]}

# V3.5. Fit once per league and cutoff. The comparison models never modify V3.
def recent(games):
    games=games[-5:]
    n=len(games)
    return dict(n=n, points=sum(3 if x>y else int(x==y) for x,y in games),
                draws=sum(x==y for x,y in games),gf=sum(x for x,y in games),
                ga=sum(y for x,y in games),
                form=''.join('G' if x>y else 'B' if x==y else 'M' for x,y in games))

def features(x,y,home,away):
    def stats(t):
        d=t['n']+3
        return ((t['points']-1.37*t['n'])/d,(t['gf']-t['ga'])/d,
                (t['draws']-.26*t['n'])/d,(t['gf']+t['ga']-2.7*t['n'])/d)
    ph,gh,dh,th=stats(home)
    pa,ga,da,ta=stats(away)
    # Separate binary responses for a draw and for home given no draw.
    z=(1., x+y-2.65, abs(x-y)-.7, abs(ph-pa)-.4, (dh+da)*2., (th+ta)*.5)
    return z,(1.,ph-pa,gh-ga,x-y-.28)

def logistic(v):
    return 1/(1+math.exp(-max(-20,min(20,v))))

def dot(b,z):
    return sum(i*j for i,j in zip(b,z))

def train_logit(samples,prior,ridge):
    # Ridge toward a fixed, weak football prior. Use damped coordinate Newton steps.
    b=list(prior)
    eta=[off+dot(b,z) for z,off,_ in samples]
    for _ in range(9):
        peak=0.
        for j in range(len(b)):
            slope=ridge*(prior[j]-b[j])
            denom=ridge
            for k,(z,_,target) in enumerate(samples):
                prob=logistic(eta[k])
                slope+=z[j]*(target-prob)
                denom+=z[j]*z[j]*prob*(1-prob)
            step=max(-.5,min(.5,slope/denom))
            b[j]+=step
            peak=max(peak,abs(step))
            for k,(z,_,_) in enumerate(samples):
                eta[k]+=step*z[j]
        if peak<1e-6:break
    return tuple(b)

def train35(rows):
    past=[]
    teams=defaultdict(list)
    draws,decisive=[],[]
    for start,month in groupby(rows,key=lambda r:r[0].replace(day=1)):
        coeff=month_fit(tuple(past),start) if len(past)>=100 else None
        for _,block in groupby(month,key=lambda r:r[0]):
            games=list(block)
            if coeff is not None:
                for _,h,a,i,j in games:
                    if min(len(teams[h]),len(teams[a]))<4:continue
                    x,y=rates(coeff,h,a)
                    z,t=features(x,y,recent(teams[h]),recent(teams[a]))
                    draws.append((z,0.,int(i==j)))
                    if i!=j:
                        p=poisson(x,y)
                        decisive.append((t,math.log(p[0]/p[2]),int(i>j)))
            for _,h,a,i,j in games:
                teams[h].append((i,j))
                teams[a].append((j,i))
            past.extend(games)
    forms={k:recent(v) for k,v in teams.items()}
    if len(draws)<100 or len(decisive)<60:return forms,None,None,len(draws)
    return (forms,train_logit(draws,(-1.06,-.27,-.27,0.,0.,0.),32.),
            train_logit(decisive,(0.,0.,0.,0.),70.),len(draws))

def analyze35(league,h,a,p):
    if not hasattr(league,'form35'):
        league.form35=train35(league.rows)
    forms,beta,gamma,n=league.form35
    x,y=rates(league.fits[1],h,a)
    info=dict(goals=[round(x,4),round(y,4)],home=forms[h],away=forms[a],
              trained=n,leagueDraws=sum(i==j for _,_,_,i,j in league.current),
              leagueGames=len(league.current),through=league.rows[-1][0].isoformat())
    if beta is None:return {},info
    z,t=features(x,y,forms[h],forms[a])
    draw=logistic(dot(beta,z))
    home=logistic(math.log(p[0]/p[2])+dot(gamma,t))
    def combine(d,w):
        return [(1-d)*w,d,(1-d)*(1-w)]
    return {'Draw35':combine(draw,p[0]/(p[0]+p[2])),
            'Form35':combine(draw,home)},info


def neutral_mix(first,reverse):
    # Reorient the second prediction into the official coupon's 1/X/2 order.
    return {k:[(x+y)/2 for x,y in zip(v,reversed(reverse[k]))]
            for k,v in first.items() if k in reverse}

def neutral_form(league,h,a,forward,reverse):
    f,info=analyze35(league,h,a,forward['V3'])
    b,back=analyze35(league,a,h,reverse['V3'])
    info['goals']=[round((x+y)/2,4) for x,y in zip(info['goals'],reversed(back['goals']))]
    return neutral_mix(f,b),info
