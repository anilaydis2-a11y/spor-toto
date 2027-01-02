"""Offline checks, independent of the current match week. Run with python3 test.py."""
import copy
import json
import re
import subprocess
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
import toto_engine as e
import update as u

def fixture():
    return dict(id=7,home='Hull City',away='Liverpool',time='2026-12-26T15:30:00+03:00',
                homeId=3,awayId=4,feed='round',tournament=43,**u.outcome({}))

class Data(unittest.TestCase):
    def test_tournaments(self):
        self.assertEqual(e.league_code(dict(feed='round',tournament=45)),'D1')
        for feed in ['legacy',None]:
            self.assertIsNone(e.league_code(dict(feed=feed,tournament=45)))
        self.assertEqual(e.league_code(dict(feed='legacy',tournament=36)),'E0')
    def test_result(self):
        for x,y,v in [(1,1,0),(2,0,1),(0,2,2)]:
            r=u.outcome(dict(fullTimeWin=v,score=dict(homeRegular=x,awayRegular=y)))
            self.assertEqual(r['result'],['X','1','2'][v])
            self.assertEqual(r['resultKind'],'regular')
    def test_special(self):
        r=u.outcome(dict(fullTimeWin=2,noterWin=1))
        self.assertIsNone(r['result'])
        self.assertEqual((r['resultKind'],r['decisionCode']),('special','2'))
    def test_empty_score(self):
        for v in (0,1,2,None,False,'1'):
            self.assertIsNone(u.outcome(dict(fullTimeWin=v))['result'])
    def test_conflict(self):
        self.assertEqual(u.outcome(dict(fullTimeWin=2,score=dict(homeRegular=1,awayRegular=1)))['resultKind'],'conflict')
    def test_identity(self):
        g=fixture()
        self.assertTrue(u.same_game(g,g))
        for k,v in dict(homeId=12,awayId=3,tournament=45,id=5,feed='legacy',time='2026-12-26T11:00:00+03:00',home='Liverpool').items():
            self.assertFalse(u.same_game(g,dict(g,**{k:v})))
    def test_duplicate_game(self):
        with self.assertRaises(ValueError):u.check_games([fixture()]*15)
    def test_empty_game(self):
        with patch.object(u,'api',return_value=[]),self.assertRaises(ValueError):u.matches(7)
    def test_daily_source(self):
        rec=dict(fixture=dict(date='2026-12-26',home='Hull',away='Liverpool',league_code='E0'),
                 prediction={'1x2':{'1':.2,'X':.3,'2':.5}})
        for items,want in [([rec],[.2,.3,.5]),([rec,rec],None),([dict(rec,fixture=dict(rec['fixture'],league_code='D1'))],None),
                           ([dict(fixture='bad'),rec],[.2,.3,.5]),([dict(rec,prediction='bad')],None)]:
            with patch.object(u,'daily',return_value=items):self.assertEqual(u.model(fixture()),want)
    def test_cache(self):
        g=fixture()
        for engine in ('daily',u.ENGINE):
            prev=dict(g,engine=engine,league='E0',p=[.3,.3,.4])
            for original,ok in [(prev,True),(dict(prev,tournament=1),False),(dict(prev,league='D1'),False)]:
                x=fixture()
                with patch.object(u,'model',return_value=None):u.predict(x,original,{},datetime.now(u.TZ))
                self.assertEqual(bool(x.get('cached')),ok)
    def test_invalid_probs(self):
        for v in ([True,0,0],[.8,.2,-.1],[.4,.4,.4],[0,float('nan'),1],[],None):
            self.assertFalse(u.valid(v))
    def test_alias(self):
        for a,b in [('Çaykur Rizespor','Rizespor'),('KAA Gent','Gent'),('Nottingham Forest',"Nott'm Forest")]:
            self.assertEqual(e.key(a),e.key(b))
    def test_poisson(self):
        for x,y in [(.15,3.5),(1.5,.2),(1,1)]:
            self.assertTrue(u.valid(e.poisson(x,y)))
            self.assertAlmostEqual(e.poisson(x,y)[0],e.poisson(y,x)[2])
    def test_duplicate_score(self):
        d=date.today()
        self.assertFalse(e.clean([(d,'a','b',1,0),(d,'a','b',2,0)]))

@patch.dict(u.os.environ,{'GITHUB_REPOSITORY':''})
class Lifecycle(unittest.TestCase):
    def setUp(self):
        loader=patch('medya.fresh',return_value=([],[]))
        loader.start()
        self.addCleanup(loader.stop)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for attr,name in [('path','program.json'),('STATUS','status.json')]:
            p=patch.object(u,attr,Path(tmp.name)/name)
            p.start()
            self.addCleanup(p.stop)
        self.games=[dict(fixture(),id=i,home='Home'+str(i),homeId=100+i,away='Away'+str(i),awayId=300+i) for i in range(1,16)]
        self.close='2026-12-26T15:25:00+03:00'
        self.rd=dict(id=99,name='Sınama programı',isPublished=True,roundCloseDate=self.close)
        for attr,ret in [('api',[self.rd]),('matches',self.games),('leagues',{}),('daily',[])]:
            p=patch.object(u,attr,return_value=ret)
            setattr(self,attr,p.start())
            self.addCleanup(p.stop)
        p=patch.object(u,'datetime')
        self.clock=p.start()
        self.addCleanup(p.stop)
        self.clock.fromisoformat=datetime.fromisoformat
        self.clock.now.return_value=datetime.fromisoformat(self.close)-timedelta(hours=1)
    def seed(self):
        self.matches.return_value=copy.deepcopy(self.games)
        with patch.object(u,'model',return_value=[.4,.35,.25]):return u.update()
    def test_empty(self):
        self.assertEqual(u.update()['mode'],'empty')
    def test_partial(self):
        with patch.object(u,'model',side_effect=[None]+[[.4,.3,.3]]*14):
            self.assertEqual(u.update()['missing'],[1])
    def test_market_never_writes_predictions(self):
        self.seed()
        before=u.path.read_bytes()
        for result in [ValueError('test'),{'sources':{'Nesine':{'games':{'1':[0,100,0]}}}}]:
            self.matches.return_value=copy.deepcopy(self.games)
            with patch.object(u,'model',return_value=[.4,.35,.25]),patch('piyasa.collect',side_effect=[result]) as feed,patch('builtins.print'),patch.dict(u.os.environ,{'GITHUB_STEP_SUMMARY':''}):
                self.assertEqual(u.run()['mode'],'ok')
                self.assertEqual(set(feed.call_args.args[0]['games'][0]),{'home','away','time','id'})
            self.assertEqual(u.path.read_bytes(),before)

    def test_outage(self):
        self.seed()
        old=u.path.read_bytes()
        self.api.side_effect=ValueError('test')
        with patch.dict(u.os.environ,{'GITHUB_STEP_SUMMARY':''}),patch('builtins.print'):
            self.assertEqual(u.run()['mode'],'offline')
        self.assertEqual(old,u.path.read_bytes())
    def test_unchanged(self):
        self.seed()
        old=u.path.read_bytes()
        self.clock.now.return_value+=timedelta(minutes=15)
        self.seed()
        self.assertEqual(old,u.path.read_bytes())
    def test_close(self):
        self.seed()
        self.clock.now.return_value=datetime.fromisoformat(self.close)
        self.matches.return_value=[dict(g,**u.outcome(dict(fullTimeWin=0,score=dict(homeRegular=1,awayRegular=1)))) for g in self.games]
        with patch.object(u,'predict',side_effect=AssertionError):self.assertEqual(u.update()['mode'],'archive')
        for g in u.read_state()[0]['games']:
            self.assertEqual(g['p'],[.4,.35,.25])
            self.assertEqual(g['result'],'X')
    def test_old_closed_form_is_immutable(self):
        self.seed()
        state=u.read_state()
        g=state[0]['games'][0]
        g.update(engine=u.ENGINE,models={'Form35':[.3,.4,.3]})
        u.write_json(u.path,state)
        self.clock.now.return_value=datetime.fromisoformat(self.close)
        self.assertEqual(u.update()['mode'],'archive')
        closed=u.read_state()[0]['games'][0]
        self.assertEqual(closed['engine'],u.ENGINE)
        self.assertEqual(closed['p'],g['p'])

    def test_early_result(self):
        self.games[0].update(u.outcome(dict(fullTimeWin=1,noterWin=1)))
        with self.assertRaises(ValueError):u.update()
    def test_deadline_during_work(self):
        self.clock.now.side_effect=[self.clock.now.return_value,datetime.fromisoformat(self.close)]
        with self.assertRaises(ValueError):u.update()
        self.assertFalse(u.path.exists())
    def test_late_results(self):
        self.seed()
        w=u.read_state()[0]
        state=[dict(copy.deepcopy(w),id=300+i) for i in range(6)]
        self.matches.return_value=[dict(g,**u.outcome(dict(fullTimeWin=1,noterWin=1))) for g in self.games]
        u.settle(state,datetime.fromisoformat(self.close)+timedelta(days=35))
        self.assertEqual(state[-1]['games'][0]['resultKind'],'special')
        self.assertIsNone(state[-1]['games'][0]['result'])
    def test_result_when_round_list_fails(self):
        self.seed()
        old=u.read_state()[0]
        self.clock.now.return_value=datetime.fromisoformat(self.close)+timedelta(days=2)
        self.api.side_effect=ValueError('New round unavailable')
        self.matches.return_value=[dict(g,**u.outcome(dict(fullTimeWin=1,score=dict(homeRegular=1,awayRegular=0)))) for g in self.games]
        with patch.dict(u.os.environ,{'GITHUB_STEP_SUMMARY':''}),patch('builtins.print'):
            self.assertEqual(u.run()['mode'],'offline')
        for before,after in zip(old['games'],u.read_state()[0]['games']):
            self.assertEqual(before['p'],after['p'])
            self.assertEqual(after['result'],'1')

    def test_keep_confirmed_result(self):
        self.seed()
        state=u.read_state()
        self.matches.return_value=copy.deepcopy(state[0]['games'])
        g=state[0]['games'][0]
        g.update(u.outcome(dict(fullTimeWin=2,score=dict(homeRegular=0,awayRegular=2))))
        u.settle(state,datetime.fromisoformat(self.close))
        self.assertEqual(g['result'],'2')

    def test_archived_prediction(self):
        self.seed()
        old=u.read_state()
        old[0]['games'][0]['computedAt']=self.close
        with self.assertRaises(ValueError):u.validate(old)

class Market(unittest.TestCase):
    def setUp(self):
        import piyasa
        self.market=piyasa
        self.week=dict(id=77,close='2030-12-25T13:00:00+03:00',games=[
            dict(home='Leeds United',away='Manchester City',time='2030-12-26T15:30:00+03:00',id=41)])
        def cell(c,s):
            return f'<span class="oynanma_orani {c}_kenar"><span>{s}</span></span>'
        self.row='<div class="seffaf_cubuk_maclar"><div class="mac_tarihi">3.Maç 📅 26.12.2030 15:30</div>'
        for s,n,v,t in zip('1X2',['Leeds Utd','Beraber','Manc.City'],[24,29,47],[36,30,33]):
            self.row+=f'<input type="radio" value="{s}"><label>{n}</label>'
            self.row+=cell('x',str(v)+'<span>%</span>')+cell('y',str(t)+'%')
        self.row+='</div>'
        self.legend='<div class="seffaf_cubuk_maclar">'+cell('y','Bilyoner Oranları')+cell('x','Nesine Oranları')+'</div>'

    def read(self,row=None,labels=None):
        return self.market.parse_page((self.row if row is None else row)+(self.legend if labels is None else labels),self.week)

    def test_sources_by_legend(self):
        self.assertEqual(self.read(),{'Nesine':{'41':[24,29,47]},'Bilyoner':{'41':[36,30,33]}})
        self.assertEqual(self.read(labels=self.legend.replace('Nesine','Oley'))['Oley']['41'],[24,29,47])
        self.assertNotIn('Nesine',self.read(labels=self.legend.replace('Nesine','Hedef15')))

    def test_reject_ambiguous_rows(self):
        for r in [self.row*2,self.row.replace('15:30','15:31'),self.row.replace('2030','2020'),self.row.replace('Leeds Utd','Man Utd')]:
            self.assertFalse(self.read(r))
        self.assertFalse(self.read(labels=''))

    def test_bad_shares_isolated(self):
        for value in ('-1','n/a','101','88'):
            self.assertEqual(self.read(self.row.replace('24<span>',value+'<span>')),{'Bilyoner':{'41':[36,30,33]}})
        self.assertFalse(self.market.valid([True,40,60]))
        self.assertFalse(self.market.valid([0,0,0]))

    def test_unreachable(self):
        future=datetime.now(u.TZ)+timedelta(days=2)
        with patch.object(self.market,'published',return_value={}),patch.object(self.market,'fetch',side_effect=ValueError),patch('builtins.print'),patch.object(Path,'is_file',return_value=False):
            self.assertEqual(self.market.collect(dict(self.week,close=future.isoformat()))['sources'],{})

    def test_market_freeze(self):
        with patch.object(self.market,'fetch',side_effect=AssertionError):
            self.assertIsNone(self.market.collect(dict(self.week,close='2000-01-01T00:00:00+03:00')))

    def snapshot(self,now):
        return dict(roundId=77,close=self.week['close'],fixtures=self.market.identity(self.week),
                    sources={'Nesine':dict(at=now.isoformat(),source='SporTotoHedef15',games={'41':[24,29,47]})})

    def test_snapshot_identity(self):
        now=datetime.fromisoformat(self.week['close'])-timedelta(hours=1)
        r=self.snapshot(now)
        for edit in [dict(roundId=78),dict(close=now.isoformat()),dict(fixtures={}),dict(fixtures={'41':['','A','B']})]:
            self.assertEqual(self.market.checked_snapshot(self.week,now,dict(r,**edit)),{})

    def test_snapshot_expires(self):
        end=datetime.fromisoformat(self.week['close'])
        now=end-timedelta(hours=1)
        for hours in [-1,49]:
            self.assertFalse(self.market.checked_snapshot(self.week,now,self.snapshot(now-timedelta(hours=hours))))
        self.assertFalse(self.market.checked_snapshot(self.week,end,self.snapshot(now)))

    def test_previous_publication(self):
        now=datetime.now(u.TZ)
        self.week['close']=(now+timedelta(days=1)).isoformat()
        r=self.snapshot(now-timedelta(hours=3))
        with patch.object(self.market,'fetch',side_effect=OSError),patch.object(self.market,'published',return_value=r),patch.object(Path,'is_file',return_value=False),patch('builtins.print'):
            result=self.market.collect(self.week)['sources']['Nesine']
        self.assertEqual(result,dict(r['sources']['Nesine'],backup=True))

    def test_backup_newest(self):
        now=datetime.fromisoformat(self.week['close'])-timedelta(hours=1)
        old=self.snapshot(now-timedelta(hours=2))
        new=self.snapshot(now)
        for web,file in [(old,new),(new,old)]:
            with patch.object(self.market,'published',return_value=web),patch.object(Path,'is_file',return_value=True),patch.object(Path,'read_text',return_value=json.dumps(file)):
                self.assertEqual(self.market.fallback(self.week,now)['Nesine']['at'],now.isoformat())

    def test_fetch_status(self):
        with patch.object(self.market.subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'error page\n403')),patch('builtins.print'):
            with self.assertRaisesRegex(OSError,'HTTP 403'):
                self.market.fetch()

    def test_oley_date_and_id(self):
        now=datetime.now(u.TZ)
        data=dict(observedAt=now.isoformat(),roundId=77,games={'41':[30,30,40],'123':[50,20,30]})
        with patch.object(Path,'read_text',return_value=json.dumps(data)):
            self.assertEqual(self.market.oley_extra(self.week,now)['games'],{'41':[30,30,40]})
            self.assertFalse(self.market.oley_extra(self.week,now+timedelta(hours=3)))
            self.assertFalse(self.market.oley_extra(dict(self.week,id=78),now))

class Review421(unittest.TestCase):
    def test_buttons_in_both_panels(self):
        html=Path('index.html').read_text()
        for panel,end,btn in [('calculator','quickPanel','rvManual'),('budgetPanel','strategy','rvBudget')]:
            area=html.split('id="'+panel+'"')[1].split('id="'+end+'"')[0]
            self.assertEqual(html.count('id="'+btn+'"'),1)
            self.assertIn('id="'+btn+'"',area)
            self.assertIn('Bilyoner Listesi</button>',area)
            self.assertNotIn('hidden',area.split('<div class="reviewBar">')[1].split('</div>')[0])

    def check_list(self,body):
        subprocess.run(['node','-e',"""
const src=require('fs').readFileSync('app.js','utf8'),assert=require('assert/strict')
const f=Function(src.slice(src.indexOf('const validP='),src.indexOf('const resultText='))+
src.slice(src.indexOf('const MAX_COLUMNS='),src.indexOf('function initCoupon'))+
src.slice(src.indexOf('function planCoupon'),src.indexOf('function budgetView'))+
src.slice(src.indexOf('function reviewSummary'),src.indexOf('const reviewButtons='))+
'return {quickSelections,reviewSummary,optionsByCost}')()
const w={games:Array.from({length:15},(_,i)=>({p:[[.35,.5,.15],[.2,.25,.55],[.71,.15,.14]][i%3]}))}
""" +body],check=True)
    def test_quick_all_prices(self):
        self.check_list("""
for(const p of f.optionsByCost){
 const picks=f.quickSelections(w,p)
 assert.deepEqual(f.reviewSummary(picks),{counts:[p.s,p.d,p.t],columns:p.columns,total:p.total})
}""")
    def test_no_automatic_fill_if_missing(self):
        self.check_list("w.games[3].p=null;assert.equal(f.quickSelections(w,f.optionsByCost[0]),null)")
    def test_independent_quick_list(self):
        self.check_list("const a=f.quickSelections(w,f.optionsByCost[0]);a[0]='1X';assert.equal(f.quickSelections(w,f.optionsByCost[0]).join(''),'X21'.repeat(5))")


class Review42(unittest.TestCase):
    def js(self,body):
        subprocess.run(['node','-e',"""
const s=require('fs').readFileSync('app.js','utf8'),assert=require('assert/strict')
const {summary,allowed}=Function(s.slice(s.indexOf('function reviewSummary'),s.indexOf('const reviewButtons='))+s.slice(s.indexOf('const MAX_COLUMNS='),s.indexOf('function distributions('))+';return {summary:reviewSummary,allowed:reviewAllowed}')()
const w={id:1,close:'2030-01-01T12:00:00+03:00',games:Array(15).fill({})},m=Array(15).fill('1'),info={version:s.match(/dataset.totoVersion='([^']+)'/)[1],roundId:1,mode:'ok'},end=Date.parse(w.close)
""" +body],check=True)
    def test_singles(self):
        self.js("assert.deepEqual(summary(m),{counts:[15,0,0],columns:1,total:10})")
    def test_combinations(self):
        self.js("for(const pair of ['1X','12','X2']){m[0]=pair;m[1]='1X2';assert.deepEqual(summary(m),{counts:[13,1,1],columns:6,total:60})}")
    def test_limit(self):
        self.js("m.fill('1X',0,11);assert.equal(summary(m).total,20480);m[11]='12';assert.equal(summary(m),null)")
    def test_invalid(self):
        self.js("for(const a of [[],m.slice(1),m.concat('2'),Array(15),...['-','',null,'XX','1 X','x','<b>'].map(x=>[x,...m.slice(1)])])assert.equal(summary(a),null)")
    def test_expiration(self):
        self.js("assert(allowed(w,info,end-1));assert(!allowed(w,info,end));assert(!allowed(w,info,end+1));assert(!allowed({...w,close:'bad'},info,0))")
    def test_week(self):
        self.js("assert(!allowed({...w,id:2},info,0));assert(!allowed({...w,games:[]},info,0));assert(!allowed(w,{...info,version:'0'},0))")
    def test_unverified(self):
        self.js("for(const mode of ['offline','archive','empty',null])assert(!allowed(w,{...info,mode},0));assert(!allowed(w,null,0))")
    def test_homepage_in_review(self):
        html=Path('index.html').read_text()
        link=html.split('<a id="rvOpen"',1)[1].split('>',1)[0]
        self.assertIn('href="https://www.bilyoner.com/"',link)
        self.assertIn('target="_blank"',link)
        self.assertNotIn('www.bilyoner.com/'+'spor-toto',html+Path('app.js').read_text())

    def test_external_link(self):
        html=Path('index.html').read_text()
        js=Path('app.js').read_text().split('function reviewSummary')[1].split('// Full-cover pricing only')[0]
        self.assertIn('rel="noopener noreferrer" referrerpolicy="no-referrer"',html)
        self.assertIn("link.href='https://www.bilyoner.com/'\n",js)
        self.assertNotRegex(js,r'fetch\(|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|\.cookie|postMessage')
        self.assertNotIn('type="password"',html)


class Page411(unittest.TestCase):
    def setUp(self):
        self.tpl=Path('index.html').read_text()
        self.js=Path('app.js').read_text()
        self.w=dict(id=1,name='Kontrol haftası 77123',close='2026-12-29T22:25:00+03:00',
                    games=[dict(fixture(),id=i,p=[.42,.33,.25]) for i in range(15)])
        self.info=dict(roundId=1,version=u.VERSION)
    def page(self):
        return u.build_page(self.tpl,self.js,[self.w],self.info)
    def test_no_secondary_request_required(self):
        self.assertNotIn('<script src=',self.page())
        self.assertIn('id="release"',self.page())
        self.assertEqual(self.page().count('class="plainRow"'),16)
    def test_embedded_data_matches(self):
        data=self.page().split('id="release">',1)[1].split('</script>')[0]
        self.assertEqual(json.loads(data),[[self.w],self.info])
    def test_escaped_club(self):
        self.w['games'][0]['home']='</script><img src=x>'
        self.assertNotIn('<img src=x>',self.page())
    def test_page_regeneration(self):
        self.tpl=self.page()
        self.w['name']='Yeni program'
        self.assertNotIn('Kontrol haftası 77123',self.page())
        self.assertEqual(self.page().count('id="release"'),1)
    def test_legacy_browser(self):
        for feature in ['.at(-1)','Object.hasOwn(','.replaceAll(','??=']:
            self.assertNotIn(feature,self.js)
    def test_plain_market(self):
        import piyasa
        self.info['market']=dict(roundId=1,close=self.w['close'],fixtures=piyasa.identity(self.w),
            sources={'Bilyoner':dict(at='2026-12-29T09:00:00+03:00',games={'0':[40,30,30]})})
        self.assertEqual(self.page().count('class="plainRow plainShare"'),1)
        self.info['market']['roundId']=2
        self.assertNotIn('id="plainMarket"',self.page())
    def test_bad_template(self):
        with self.assertRaises(ValueError):u.build_page('',self.js,[self.w],self.info)

class Interface(unittest.TestCase):
    def report(self,code):
        subprocess.run(['node','-e',"""
const src=require('fs').readFileSync('app.js','utf8'),assert=require('assert/strict')
const {assess,tally,completedWeeks}=Function(src.slice(src.indexOf('const pct='),src.indexOf('const resultText='))+src.slice(src.indexOf('function assess('),src.indexOf('let archive='))+';return {assess,tally,completedWeeks}')()
const close='2026-12-26T15:25:00+03:00',g={p:[.5,.3,.2],resultKind:'regular',score:[1,0],result:'1'}
const check=over=>assess({...g,...over},close)
"""+code],check=True)

    def test_hits_and_misses(self):
        self.report("const s=tally([check({}),check({score:[1,1],result:'X'}),check({score:[0,1],result:'2',p:[.1,.2,.7]})]); assert.equal(s.hit,2);assert.equal(s.rate,'%66,7');assert.equal(s.miss,1)")
    def test_wait_and_skip(self):
        self.report("const s=tally([check({resultKind:'pending'}),check({score:[1,2]}),check({resultKind:'special'}),check({p:null}),check({p:[.4,.4,.2]}),check({computedAt:close})]);assert.equal(s.total,0);assert.equal(s.rate,'—');assert.equal(s.wait,2);assert.equal(s.skip,4)")
    def test_closed_only(self):
        self.report("let w={close,games:[g]};assert.equal(completedWeeks([w],Date.parse(close)-1).length,0);assert.equal(completedWeeks([w],Date.parse(close))[0].s.hit,1)")
    def test_weighted_archive(self):
        self.report("const rows=completedWeeks([{close,games:[g]},{close,games:[g,{...g,p:[.1,.2,.7]}]}],Date.parse(close));assert.equal(tally(rows.flatMap(r=>r.rows)).rate,'%66,7')")
    def test_results_tab(self):
        self.assertIn('aria-controls="resultsPanel"',Path('index.html').read_text())
        self.assertIn('#sonuclar',Path('app.js').read_text())

    def test_versions(self):
        h=Path('index.html').read_text()
        j=Path('app.js').read_text()
        if 'id="release"' in h:
            # The built page embeds a single script instead of a versioned script URL.
            payload=h.split('id="release">',1)[1].split('</script>',1)[0]
            self.assertEqual(json.loads(payload)[1]['version'],u.VERSION)
            self.assertIn('<script>\n'+j+'\n</script>',h)
        else:
            self.assertIn('app.js?v='+u.VERSION,h)
        self.assertIn("dataset.totoVersion='"+u.VERSION+"'",j)
        self.assertIn('V'+u.VERSION+'</small>',h)
        self.assertNotIn('riskLine',h)
        for el in re.findall(r"\$\('([^']+)'\)",j):
            self.assertIn('id="'+el+'"',h)
    def test_strategy_control(self):
        html=Path('index.html').read_text()
        self.assertEqual(re.findall('name="target" value="([0-9]+)"',html),['15','14','13','12'])
        self.assertIn('name="target" value="15" checked',html)

    def test_strategy_math(self):
        subprocess.run(['node','-e',"""
const src=require('fs').readFileSync('app.js','utf8'),assert=require('assert/strict')
const plan=Function(src.slice(src.indexOf('const validP='),src.indexOf('const resultText='))+
src.slice(src.indexOf('const MAX_COLUMNS='),src.indexOf('function initCoupon'))+
src.slice(src.indexOf('function planCoupon'),src.indexOf('function budgetView'))+'return planCoupon')()
const g=Array.from({length:15},(_,i)=>({p:[[.42,.32,.26],[.39,.24,.37],[.71,.15,.14],[.44,.30,.26]][i%4]}))
const best=[0,0,0,0]
function brute(i,cols,pmf){
 if(i===15){
  let cum=0
  for(let k=0;k<4;k++){
   cum+=pmf[k]
   best[k]=Math.max(best[k],cum)
  }
  return
 }
 const p=[...g[i].p].sort((a,b)=>b-a)
 for(let n=1;n<=3&&cols*n<=12;n++){
  const q=p.slice(0,n).reduce((s,x)=>s+x,0)
  brute(i+1,cols*n,pmf.map((v,j)=>q*v+(1-q)*(pmf[j-1]||0)))
 }
}
brute(0,1,[1,0,0,0])
for(let k=0;k<=3;k++){
 const x=plan(g,120,{},null,15-k)
 assert(Math.abs(x.coverage-best[k])<1e-12)
 assert(x.cost<=120&&x.rows.length===15)
 assert(plan(g,999999999,{},null,15-k).columns<=2500)
}
assert.throws(()=>plan(g,100,{},null,11))
g[0].p=null
assert.throws(()=>plan(g,100,{0:'X'},null,13))
assert.equal(plan(g,100,{0:'X'}).coverage,null)
"""],check=True)

    def test_js(self):
        subprocess.run(['node','--check','app.js'],check=True)
        subprocess.run(['node','-e',"""
const src=require('fs').readFileSync('app.js','utf8'),assert=require('assert/strict')
const f=Function(src.slice(src.indexOf('const validP='),src.indexOf('const resultText='))+
src.slice(src.indexOf('const MAX_COLUMNS='),src.indexOf('function initCoupon'))+
src.slice(src.indexOf('function planCoupon'),src.indexOf('function budgetView'))+
'return {couponPrice,planCoupon,readFunds,optionsByCost}')()
for(let s=0;s<=15;s++)for(let d=0;d<=15-s;d++){
 const t=15-s-d
 if(2**d*3**t>2500)assert.throws(()=>f.couponPrice(s,d,t),RangeError)
 else assert.equal(f.couponPrice(s,d,t).total,10*2**d*3**t)
}
for(const v of ['9','-3','12,5','1.2.3','1.000.000.000'])assert.equal(f.readFunds(v),null)
assert.equal(f.readFunds('999.999.999 TL'),999999999)
const g=Array.from({length:15},()=>({p:[.6,.3,.1]}))
for(const [b,c] of [[10,10],[19,10],[20,20],[999999999,20480]])assert.equal(f.planCoupon(g,b).cost,c)
assert.equal(f.optionsByCost.length,50)
assert.equal(f.optionsByCost.at(-1).columns,2304)
assert.equal(f.couponPrice(4,11,0).columns,2048)
assert.throws(()=>f.couponPrice(3,12,0))
assert.throws(()=>f.couponPrice(5,7,3))
assert.throws(()=>f.couponPrice(-1,16,0))
const uniform=g.map(()=>({p:[1/3,1/3,1/3]}))
for(const budget of [10,19,20,30,1000,20479,20480,21870,23039,23040,25000,25001,999999999]){
 const plan=f.planCoupon(uniform,budget)
 assert.equal(plan.columns,f.optionsByCost.filter(r=>r.total<=budget).at(-1).columns)
 assert.equal(plan.remaining,budget-plan.cost)
 assert(plan.columns<=2500)
}
assert.equal(f.planCoupon(g,999999999).rows.filter(x=>x.size===1).length,4)
const dates=Array.from({length:15},(_,i)=>({p:[[.3,.5,.2],[.3,.2,.5],[.5,.2,.3]][i%3],models:{Draw35:[.9,.05,.05]}}))
const before=JSON.stringify(dates)
assert.equal(f.planCoupon(dates,10).rows.map(x=>x.marks).join(''),'X21'.repeat(5))
for(let s=0;s<=15;s++)for(let d=0;d<=15-s;d++){
 const t=15-s-d
 if(2**d*3**t>2500){
  assert.throws(()=>f.planCoupon(dates,999999999,{},2**d*3**t))
  continue
 }
 const price=f.couponPrice(s,d,t)
 const plan=f.planCoupon(dates,price.total,{},price.columns)
 assert.equal(plan.cost,price.total)
 assert.deepEqual([1,2,3].map(n=>plan.rows.filter(r=>r.size===n).length),[s,d,t])
 plan.rows.forEach(({marks,size},i)=>{
  const p=dates[i].p
  const order=[0,1,2].sort((a,b)=>p[b]-p[a])
  assert.equal(marks,order.slice(0,size).sort().map(j=>'1X2'[j]).join(''))
 })
}
assert.equal(before,JSON.stringify(dates))
g[0].p=null
assert.throws(()=>f.planCoupon(g,10))
const r=f.planCoupon(g,30,{0:'X'})
assert.equal(r.rows[0].weight,null)
assert.equal(r.rows[0].marks,'X')
assert(r.cost<=30)
"""],check=True)
class Test31(unittest.TestCase):
    def setUp(self):
        self.now=date(2026,12,24)
        self.rows=[(self.now-timedelta(days=i),'a','b',i%3,i%2) for i in range(200,10,-1)]
        self.row=(self.now-timedelta(days=1),'a','b',1,0)
    def supplement(self,r):
        return u.supplement(self.rows,self.rows+r,self.now)
    def test_new(self):
        self.assertEqual(self.supplement([self.row]),([self.row],'extended'))
    def test_incomplete(self):
        self.assertEqual(u.supplement(self.rows,self.rows[1:]+[self.row],self.now),([], 'conflict'))
    def test_future(self):
        self.assertEqual(self.supplement([(self.now,'a','b',0,0)]),([], 'same'))
    def test_conflicting_score(self):
        self.assertEqual(self.supplement([self.rows[0][:3]+(9,9)]),([], 'conflict'))
    def test_unknown(self):
        self.assertEqual(self.supplement([self.row[:2]+('c',0,0)]),([], 'conflict'))
    def test_duplicate(self):
        self.assertEqual(self.supplement([self.row]*2),([], 'conflict'))
    def test_dc(self):
        for x,y in [(3.8,3.5),(.15,3.5),(1.,1.)]:
            p=e.poisson(x,y)
            self.assertEqual(p,e.dc_adjust(p,x,y,0))
            q=e.dc_adjust(p,x,y,-.1)
            self.assertTrue(u.valid(q))
            self.assertGreater(q[1],p[1])
    def test_variants(self):
        a=e.League(self.rows,self.now)
        b=e.League(self.rows+[(self.now,'a','b',0,8)],self.now)
        choices=e.variants(a,'a','b')
        self.assertEqual(choices,e.variants(b,'a','b'))
        self.assertEqual(len(choices),6)
        self.assertTrue(all(u.valid(v) for v in choices.values()))
        self.assertEqual(a.candidates('a','b')['Poisson'],choices['V3'])
    def test_freshness(self):
        fit=e.League(self.rows,self.now)
        fit.audit={}
        g=dict(fixture(),home="A",away="B",tournament=148)
        prev=dict(g,league="B1",engine='V3-AD180-R8',p=[.4,.4,.2],dataThrough='2026-12-20')
        u.predict(g,prev,{"B1":fit},datetime.now(u.TZ))
        self.assertTrue(g['cached'])
        self.assertEqual(g['p'],prev['p'])
    def test_multiple_leagues(self):
        with patch.object(u,'history',return_value=self.rows),patch.object(u,'read',return_value=''):
            fits=u.leagues([dict(feed="round",tournament=148),dict(feed="round",tournament=43)],self.now)
            self.assertEqual(set(fits),{'B1','E0'})

class Fix41(unittest.TestCase):
    def test_new_round_ids(self):
        for code,num in [('E1',52),('P1',566),('SP1',129)]:
            self.assertEqual(e.league_code(dict(feed='round',tournament=num)),code)
            self.assertIsNone(e.league_code(dict(feed='legacy',tournament=num)))

    def test_official_teams(self):
        for a,b in [('Malaga CF','Malaga'),('Swansea City','Swansea'),('Queens Park Rangers','QPR'),('Cardiff City','Cardiff'),
                    ('Wolverhampton','Wolves'),('Sporting Lizbon','Sp Lisbon'),('Birmingham City','Birmingham')]:
            self.assertEqual(e.key(a),e.key(b))

    def test_market_aliases(self):
        import piyasa
        for a,b in [('Q.P. Rangers','Queens Park Rangers'),('S.Lizbon','Sporting Lizbon'),
                    ('W.Hampton','Wolverhampton'),('C.Palace','Crystal Palace')]:
            self.assertEqual(piyasa.team(a),piyasa.team(b))
        self.assertNotEqual(e.key('C.Palace'),e.key('Crystal Palace'))

    def setUp(self):
        self.day=date(2026,12,29)
        self.rows=[(self.day-timedelta(days=i),'a','b',1,0) for i in range(40,10,-1)]
        self.more=[(self.day-timedelta(days=2),'b','a',2,2)]
        self.saved={'E0_2627.csv':dict(base=u.season_signature(self.rows),scores=self.more,check=u.season_signature(self.more))}

    def fallback(self,c='E0',primary=None,when=None,source=None):
        with patch.object(Path,'is_file',return_value=True),patch.object(Path,'read_text',return_value=json.dumps(self.saved,default=str)),patch.object(u,'read',side_effect=ValueError('offline') if source is None else None),patch.object(u,'parse',return_value=source):
            return u.extend_history(c,primary or self.rows,when or self.day,self.rows[-1][0])

    def test_extra_urls(self):
        for c in ('E0','E1','P1','B1'):
            with patch.object(u,'read',return_value='csv') as request,patch.object(u,'parse',return_value=self.rows+self.more):
                self.assertEqual(u.extend_history(c,self.rows,self.day,self.rows[-1][0]),(self.more,'extended'))
                self.assertTrue(request.call_args.args[0].endswith('/2627/'+c+'.csv'))

    def test_snapshot_works(self):
        self.assertEqual(self.fallback(),(self.more,'snapshot'))
        self.assertEqual(self.fallback(source=self.rows),(self.more,'snapshot'))

    def test_wrong_base_or_league(self):
        self.assertEqual(self.fallback(primary=self.rows[:-1]),([], 'offline'))
        self.assertEqual(self.fallback(c='E1'),([], 'offline'))

    def test_conflict_does_not_use_backup(self):
        self.assertEqual(self.fallback(source=self.rows[2:]+self.more),([], 'conflict'))

    def test_cutoff(self):
        self.assertEqual(self.fallback(when=self.more[0][0]),([], 'offline'))
        self.assertFalse(u.supplement(self.rows,self.rows+self.more,self.more[0][0])[0])

    def test_altered_file(self):
        self.saved['E0_2627.csv']['scores']=[(self.more[0][0],'b','a',4,4)]
        self.assertFalse(self.fallback()[0])

    def test_recent_history(self):
        with patch.object(u,'read',side_effect=AssertionError):
            self.assertEqual(u.extend_history('E0',self.rows,self.day,self.day-timedelta(days=1)),([], 'primary'))

    def test_same_day_duplicate(self):
        self.assertEqual(u.supplement(self.rows,self.rows+self.rows[:1],self.day),([], 'conflict'))

class Trial35(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.day=date(2026,12,24)
        cls.rows=[(cls.day-timedelta(days=k),'hull','liverpool',k%4,k%3) for k in range(420,0,-1)]
        cls.fit=e.League(cls.rows,cls.day)
        cls.fit.audit={'status':'primary'}
        cls.p=e.variants(cls.fit,'hull','liverpool')['V3']
        cls.models,cls.info=e.analyze35(cls.fit,'hull','liverpool',cls.p)

    def test_last_five(self):
        self.assertEqual(e.recent([(9,9),(0,1),(0,0),(3,2),(1,2),(0,0)]),
                         dict(n=5,points=5,draws=2,gf=4,ga=5,form='MBGMB'))

    def test_limited_training(self):
        fit=e.League(self.rows[-60:],self.day)
        p=e.variants(fit,'hull','liverpool')['V3']
        models,info=e.analyze35(fit,'hull','liverpool',p)
        self.assertFalse(models)
        self.assertEqual(info['trained'],0)

    def test_new_leagues(self):
        for i,c in [(165,'N1'),(95,'P1')]:
            self.assertEqual(e.league_code(dict(feed='legacy',tournament=i)),c)
            self.assertIsNone(e.league_code(dict(feed='round',tournament=i)))
        self.assertEqual(e.key('Sporting Lizbon'),e.key('Sp Lisbon'))
        self.assertEqual(e.key('Braga'),e.key('Sp Braga'))

    def test_no_future(self):
        future=[(self.day+timedelta(days=i),'hull','liverpool',99,0) for i in (0,1)]
        fit=e.League(self.rows+future,self.day)
        p=e.variants(fit,'hull','liverpool')['V3']
        self.assertEqual(e.analyze35(fit,'hull','liverpool',p),(self.models,self.info))
        self.assertEqual(self.info['through'],'2026-12-23')

    def test_models(self):
        self.assertEqual(set(self.models),{'Form35','Draw35'})
        self.assertTrue(all(u.valid(q) for q in self.models.values()))
        self.assertEqual(self.models['Draw35'][1],self.models['Form35'][1])
        self.assertAlmostEqual(self.models['Draw35'][0]/self.models['Draw35'][2],self.p[0]/self.p[2])

    def test_form_primary(self):
        g=fixture()
        u.predict(g,{},dict(E0=self.fit),datetime.now(u.TZ))
        self.assertEqual(g['p'],self.models['Form35'])
        self.assertEqual(g['engine'],'Form35')
        self.assertEqual(g['models']['BaseV3'],self.p)
        self.assertEqual(g['insight35'],self.info)
        self.assertEqual(g['models']['Form35'],self.models['Form35'])

    def test_cache_preserves_form(self):
        g=fixture()
        u.predict(g,{},dict(E0=self.fit),datetime.now(u.TZ))
        fresh=fixture()
        u.predict(fresh,g,{},datetime.now(u.TZ))
        self.assertTrue(fresh['cached'])
        self.assertEqual(fresh['insight35'],g['insight35'])

        self.assertEqual(fresh['engine'],'Form35')
        self.assertEqual(fresh['p'],self.models['Form35'])
        self.assertEqual(fresh['models']['BaseV3'],self.p)
        self.assertEqual(fresh['computedAt'],g['computedAt'])

    def test_previous_form_cache(self):
        old=dict(fixture(),league='E0',engine=u.ENGINE,p=self.p,models=dict(self.models))
        g=fixture()
        u.predict(g,old,{},datetime.now(u.TZ))
        self.assertEqual(g['p'],self.models['Form35'])
        self.assertTrue(g['cached'])
        self.assertNotIn('BaseV3',old['models'])
        self.assertIn('Form 3.5',g['source'])

    def test_bad_primary(self):
        state=json.loads(Path('program.json').read_text(encoding='utf-8-sig'))
        g=state[0]['games'][0]
        g.update(p=[.5,.2,.3],engine='Form35',models={'Form35':[.3,.2,.5]})
        with self.assertRaisesRegex(ValueError,'Form 3.5'):u.validate(state)

    def test_short_training_fallback(self):
        g=fixture()
        fit=e.League(self.rows[-60:],self.day)
        fit.audit={}
        u.predict(g,{},dict(E0=fit),datetime.now(u.TZ))
        self.assertEqual(g['engine'],u.ENGINE)
        self.assertIn('Yedek',g['source'])
        self.assertEqual(g['p'],e.variants(fit,'hull','liverpool')['V3'])

    def test_diagnostic_error_isolated(self):
        g=fixture()
        with patch.object(u,'analyze35',side_effect=ValueError('test')),patch('builtins.print'):
            u.predict(g,{},dict(E0=self.fit),datetime.now(u.TZ))
        self.assertEqual(g['p'],self.p)
        self.assertNotIn('insight35',g)

    def test_league_history(self):
        self.assertEqual(self.info['leagueGames'],len(self.fit.current))
        self.assertEqual(self.info['leagueDraws'],sum(x==y for *_,x,y in self.fit.current))
        self.assertTrue(100<=self.info['trained']<len(self.fit.rows))

    def test_model_invalid(self):
        state=json.loads(Path('program.json').read_text(encoding='utf-8-sig'))
        g=state[0]['games'][0]
        g.update(p=[.4,.3,.3],models={'Draw35':[.8,.3,.1]})
        with self.assertRaises(ValueError):u.validate(state)

class Press43(unittest.TestCase):
    def setUp(self):
        import medya as m
        self.m=m
        self.g=dict(fixture(),away='Leeds United',time='2026-12-29T22:30:00+03:00')
        self.w=dict(id=4225,close='2026-12-29T22:25:00+03:00',games=[self.g])
        self.now=m.stamp('2026-12-29T12:00:00+03:00')
        self.close=m.stamp(self.w['close'])
        self.u='https://www.sportsmole.co.uk/football/hull-city/preview/hull-city-vs-leeds-prediction-example.html'
        self.v=m.evidence('Sports Mole',self.u,self.now,['1-1'])
        self.doc='<script>{"datePublished":"2026-12-28T09:00:00Z"}</script><div class="date">Dec 29, 2026 7.30pm</div><h2>We say: Hull City 1-1 Leeds United</h2>'
    def article(self,doc):
        return self.m.article('Sports Mole',self.g,self.u,doc)
    def test_score(self):self.assertEqual(self.article(self.doc)['votes'],['X'])
    def test_wrong_time(self):self.assertIsNone(self.article(self.doc.replace('7.30','7.45')))
    def test_reverse(self):self.assertIsNone(self.article(self.doc.replace('Hull City 1-1 Leeds United','Leeds 1-1 Hull City')))
    def test_no_result_from_odds(self):self.assertIsNone(self.article(self.doc.replace('We say:','Odds:')))
    def test_data_security(self):
        for url in ('javascript:alert(1)','https://www.sportsmole.co.uk.fake.example/','http://www.sportsmole.co.uk/'):
            self.assertFalse(self.m.valid(self.g,dict(self.v,url=url,seen=self.now.isoformat()),self.now,self.close))
    def test_mismatched_pick(self):
        self.assertFalse(self.m.valid(self.g,dict(self.v,votes=['1'],seen=self.now.isoformat()),self.now,self.close))
    def test_closed(self):
        with patch('medya.fresh') as f,patch('medya.public_records',return_value={}):
            self.m.collect([self.w],True,lambda:self.close)
            f.assert_not_called()
    def test_cache(self):
        with patch('medya.fresh',return_value=([(self.g,self.v),(self.g,self.v)],[])),patch('medya.public_records',return_value={}):
            storage=self.m.collect([self.w],True,lambda:self.now)
        with patch('medya.public_records',return_value=storage):
            def n():
                return len(self.m.collect([self.w],False,lambda:self.close)['4225']['entries']['7']['sources'])
            self.assertEqual(n(),1)
            self.g['away']='Liverpool'
            self.assertEqual(n(),0)
    def test_future(self):
        t=self.now+timedelta(seconds=2)
        self.assertFalse(self.m.valid(self.g,dict(self.v,at=t.isoformat(),seen=self.now.isoformat()),self.now,self.close))
    def test_wrong_country(self):
        self.assertFalse(self.m.valid(dict(self.g,tournament=1),dict(self.v,seen=self.now.isoformat()),self.now,self.close))
    def test_no_late_download(self):
        seq=iter([self.now,self.close])
        with patch('medya.fresh',return_value=([(self.g,self.v)],[])),patch('medya.public_records',return_value={}):
            self.assertEqual(self.m.collect([self.w],True,lambda:next(seq)),{})
    def test_tr(self):
        g=dict(self.g,home='Galatasaray',away='Fenerbahçe',tournament=1)
        xml='<rss><channel><item><title>Galatasaray - Fenerbahçe derbisi için skor tahmini: 2-1 - Fanatik</title><link>https://news.google.com/rss/articles/demo</link><source url="https://www.fanatik.com.tr">Fanatik</source><pubDate>Tue, 29 Dec 2026 06:00:00 GMT</pubDate></item></channel></rss>'
        self.assertEqual(list(self.m.headlines(g,xml))[0]['votes'],['1'])
        self.assertFalse(list(self.m.headlines(g,xml.replace('skor tahmini','maç sonucu'))))
    def test_two_writers(self):
        v=self.m.evidence('The72','https://the72.co.uk/',self.now,['0-1','1-1'])
        self.assertEqual(v['votes'],['2','X'])
    def test_seen_after_close(self):
        self.assertFalse(self.m.valid(self.g,dict(self.v,seen=self.close.isoformat()),self.close,self.close))
    def test_medya_tab(self):
        self.assertIn('aria-controls="mediaPanel"',Path('index.html').read_text())
        self.assertIn('#medya',Path('app.js').read_text())


class Archive44(unittest.TestCase):
    def setUp(self):
        import piyasa
        self.w=dict(id=8,close='2026-12-01T10:00:00+03:00',games=[
            dict(id=i,time='2026-12-02T13:00:00+03:00',home='a',away='b') for i in [1,2]])
        self.end=datetime.fromisoformat(self.w['close'])
        self.item=dict(roundId=8,close=self.w['close'],fixtures=piyasa.identity(self.w),
            sources={'Nesine':dict(at=(self.end-timedelta(hours=2)).isoformat(),source='SporTotoHedef15',
                games={'1':[50,30,20],'2':[30,40,30]})})
        self.merge=lambda *items:piyasa.merge_history(self.w,self.end+timedelta(days=20),*items)
    def test_time(self):
        for bad in [self.w['close'],'2026-12-01T11:00:00+03:00','2026-11-30',None]:
            self.item['sources']['Nesine']['at']=bad
            self.assertIsNone(self.merge(self.item))
    def test_identity(self):
        for field in ['roundId','close','fixtures']:
            self.assertIsNone(self.merge(dict(self.item,**{field:None})))
    def test_partial(self):
        sample=copy.deepcopy(self.item)
        sample['sources']['Nesine'].update(at=(self.end-timedelta(minutes=10)).isoformat(),games={'1':[51,29,20],'2':[5,0,0]})
        saved=self.merge(sample,self.item)
        self.assertEqual(saved['sources']['Nesine']['games'],{'1':[51,29,20],'2':[30,40,30]})
        self.assertEqual(len(set(saved['sources']['Nesine']['times'].values())),2)
        self.assertEqual(saved,self.merge(saved,None))
    def test_invalid(self):
        for bad in [None,{},dict(self.item,sources={}),dict(self.item,sources={'Nesine':{'source':'xx'}})]:
            self.assertIsNone(self.merge(bad))
    def test_freeze(self):
        before=copy.deepcopy(self.w)
        record=self.merge(self.item)
        self.assertEqual(self.merge(record,self.item),record)
        self.assertEqual(before,self.w)
    def test_pending_score(self):
        s=Path('app.js').read_text()
        subprocess.run(['node','-e',s[s.index('const pct='):s.index('const resultText=')]+
          s[s.index('function assess('):s.index('let archive=')]+"""
const g={resultKind:'pending',time:'2020-01-01',score:[0,0],p:[0.25,0.5,0.25]},a=assess(g,'2019-12-31')
const assert=require('assert/strict')
assert(a.provisional&&!a.code&&tally([a]).total===0)
assert(!assess({...g,resultKind:'conflict'},'2019-12-31').provisional)
assert(assess({...g,time:'2100-01-01'},'2099-12-31').future)
"""],check=True)


class Performance45(unittest.TestCase):
    def js(self,checks):
        subprocess.run(['node','-e',"""
const src=require('fs').readFileSync('app.js','utf8'),assert=require('assert/strict')
const piece=(start,end)=>src.slice(src.indexOf(start),src.indexOf(end,src.indexOf(start)))
const {comparisonRows,compareSources,seasonOf}=Function(
 piece('const pct=','const resultText=')+piece('function assess(','function tally(')+
 piece('const marketSites=','const marketKeys=')+piece('const shareOK=','function teamToken(')+
 piece('function pressSources(','function showPress(')+piece('function comparisonPick(','function renderComparison(')+
 ';return {comparisonRows,compareSources,seasonOf}')()
const at='2026-12-26T11:00:00+03:00',close='2026-12-26T15:25:00+03:00',time='2026-12-26T15:30:00+03:00'
const g={id:7,home:'A',away:'B',feed:'round',tournament:43,p:[.45,.3,.25],result:'X',score:[1,1],resultKind:'regular',computedAt:at,time}
const rec={source:'SporTotoHedef15',at,games:{7:[45,45,10]}}
const pub=(source,votes)=>({source,url:'https://www.bbc.com/sport/football/articles/abc',votes,at,seen:at})
const media={close,checked:at,entries:{7:{identity:[time,'A','B','round',43],sources:{a:pub('BBC Sport',['1','X']),b:pub('Sports Mole',['X'])}}}}
const w={id:1,close,games:[g],marketArchive:{roundId:1,close,fixtures:{7:[time,'A','B']},sources:{Nesine:rec}},mediaArchive:media}
const rows=()=>comparisonRows([w],{},Date.parse(time)+36000000)
const choices=()=>rows()[0].choices
"""+checks],check=True)
    def test_matches_only(self):
        self.js("""assert.equal(rows().length,1)
for(const resultKind of ['special','conflict','pending','unverified']){g.resultKind=resultKind;assert.equal(rows().length,0)}
g.resultKind='regular';g.score=[2,1];assert.equal(rows().length,0)
g.score=[1,1];assert.equal(comparisonRows([w],{},Date.parse(at)).length,0)""")
    def test_media(self):
        self.js("""assert.equal(choices().press,'X')
media.entries[7].sources.a.votes=['1'];assert.equal(choices().press,'=')
media.entries[7].sources.b.seen=close;assert.equal(choices().press,null)""")
    def test_dates(self):
        self.js("""g.computedAt=close;rec.times={7:close};media.checked=close
for(const key of ['model','Nesine','press'])assert.equal(choices()[key],null)""")
    def test_identity(self):
        self.js("""g.home='C';assert.equal(choices().press,null);assert.equal(choices().Nesine,null)""")
    def test_shared(self):
        self.js("""const ids=['model','Nesine','press']
assert.equal(compareSources(rows(),ids,true).included.length,0)
assert.equal(compareSources(rows(),ids,false).stats[1].ties,1)
rec.games[7]=[33,34,33];const result=compareSources(rows(),ids,true)
assert.deepEqual(result.stats.map(r=>r.hit),[0,1,1])
assert.deepEqual(result.stats.map(r=>r.drawHits),[0,1,1])
assert.equal(result.overlap,1)""")
    def test_read_only(self):
        self.js("""const before=JSON.stringify(w);rows();assert.equal(JSON.stringify(w),before)
assert.equal(seasonOf({close:'2026-06-30T21:00:00Z'}),2026)
assert.equal(seasonOf({close:'2026-06-30T20:59:59Z'}),2025)""")
    def test_unequal_coverage(self):
        self.js("""const list=rows()
list.push({code:'2',choices:{model:'2',press:null}})
assert.deepEqual(compareSources(list,['model','press'],true).stats.map(x=>x.total),[1,1])
assert.deepEqual(compareSources(list,['model','press'],false).stats.map(x=>x.total),[2,1])""")
    def test_saved_press(self):
        import medya as m
        g=dict(fixture(),away='Leeds United',time='2026-12-29T22:30:00+03:00')
        w=dict(id=4225,close='2026-12-29T22:25:00+03:00',games=[g])
        now=m.stamp('2026-12-29T12:00:00+03:00')
        v=m.evidence('Sports Mole','https://www.sportsmole.co.uk/football/hull-city/preview/hull-city-vs-leeds-prediction-example.html',now,['1-1'])
        with patch('medya.public_records',return_value={}),patch('medya.fresh',return_value=([(g,v)],[])):
            w['mediaArchive']=m.collect([w],True,lambda:now)['4225']
            later=lambda:m.collect([w],False,lambda:m.stamp(w['close']))['4225']['entries']['7']['sources']
            self.assertEqual(len(later()),1)
            g['home']='Other'
            self.assertEqual(len(later()),0)

class Coverage451(unittest.TestCase):
    def test_cup_mapping_is_fixture_specific(self):
        g=dict(feed='round',tournament=81,id=3464404,homeId=1,awayId=101,
               home='Galatasaray',away='Tümosan Konyaspor',time='2027-01-04T20:30:00+03:00')
        self.assertEqual(e.league_code(g),'T1')
        for k,v in dict(id=1,homeId=2,awayId=3,away='Other',time='2027-01-03T20:30:00+03:00',feed='legacy').items():
            self.assertIsNone(e.league_code(dict(g,**{k:v})))
    def test_neutral_order(self):
        a,b=dict(Form35=[.6,.3,.1]),dict(Form35=[.3,.2,.5])
        v=e.neutral_mix(a,b)['Form35']
        self.assertEqual(v,e.neutral_mix(b,a)['Form35'][::-1])
        for x,y in zip(v,[.55,.25,.2]):self.assertAlmostEqual(x,y)
    def test_next_week(self):
        import piyasa as p
        w=dict(id=42,close=(datetime.now(p.TZ)+timedelta(hours=1)).isoformat(),games=[fixture()])
        source={name:{'7':[40,30,30]} for name in ('Bilyoner','Nesine','Misli')}
        with patch.object(p,'fetch',return_value=''),patch.object(p,'parse_page',side_effect=[{},source]):
            got=p.collect(w)
        self.assertEqual([c['count'] for c in got['checks']],[0,3])
        self.assertEqual(set(got['sources']),set(source))
    def test_backup_on_403(self):
        import piyasa as p
        obj=json.loads(Path('piyasa_1554.json').read_text())
        w=dict(id=1554,close=obj['close'],games=[dict(id=int(i),time=t,home=h,away=a) for i,(t,h,a) in obj['fixtures'].items()])
        now=datetime.fromisoformat(obj['sources']['Misli']['at'])+timedelta(minutes=3)
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):return now
        with patch.object(p,'published',return_value={}),patch.object(p,'datetime',Clock),patch.object(p,'fetch',side_effect=OSError('HTTP 403')):
            data=p.collect(w)
        self.assertEqual(sum(len(s['games']) for s in data['sources'].values()),45)
        self.assertTrue(all(s['backup'] for s in data['sources'].values()))
        self.assertTrue(all('403' in q['status'] for q in data['checks']))
        self.assertFalse(p.checked_snapshot(w,datetime.fromisoformat(w['close']),obj))
        w['games'][0]['away']='Other'
        self.assertFalse(p.checked_snapshot(w,now,obj))
    def test_sky_exact(self):
        import medya as m
        g=dict(home='Coventry',away='Brentford',feed='round',tournament=43,time='2026-12-30T22:30:00+03:00')
        link='https://www.skysports.com/football/news/123/premier-league-predictions'
        doc='<script>{"datePublished":"2026-12-28T18:00:00+0000"}</script><h2>Coventry vs Brentford, Wednesday 7.30pm, live</h2><h2>SCORE PREDICTION: 1-1</h2>'
        self.assertEqual(m.sky_prediction(g,link,doc)['votes'],['X'])
        for v in [doc.replace('7.30','7.45'),doc.replace('Wednesday','Friday'),doc.replace('Coventry','Leeds'),doc+doc]:
            self.assertIsNone(m.sky_prediction(g,link,v))
    def test_direct_press(self):
        import medya as m
        g=dict(home='Villarreal',away='Sevilla',feed='round',tournament=129,time='2026-12-30T22:30:00+03:00')
        doc='<rss><item><title>Pronóstico: Villarreal 2-1 Sevilla</title><link>https://as.com/futbol/primera/abc</link><pubDate>Mon, 28 Dec 2026 18:00:00 GMT</pubDate></item></rss>'
        row,=m.headlines(g,doc,True)
        self.assertEqual((row['votes'],row['source']),(['1'],'AS'))
        now=datetime.fromisoformat('2026-12-29T18:00:00+03:00')
        row['seen']=now.isoformat()
        self.assertTrue(m.valid(g,row,now,now+timedelta(hours=1)))
        row['url']='https://as.com/other'
        self.assertFalse(m.valid(g,row,now,now+timedelta(hours=1)))
        self.assertFalse(list(m.headlines(g,doc.replace('Pronóstico','Resultado'),True)))
class LocalPress46(unittest.TestCase):
    def test_competitions(self):
        for i,(c,t,h,a,x,y,code,_) in e.CUPS.items():
            g=dict(id=i,tournament=c,time=t,homeId=h,awayId=a,home=x,away=y,feed='round')
            self.assertEqual(e.league_code(g),code)
            self.assertIsNone(e.league_code(dict(g,awayId=99999)))
            self.assertIsNone(e.league_code(dict(g,time='2029-01-01')))
        self.assertEqual(e.key('AC Monza'),e.key('Monza'))
    def test_editorial(self):
        import press_review as pr
        g=dict(home='Juventus',away='Torino',time='2027-01-05T20:00:00+03:00')
        for text,pick in [('Juventus è favorita','1'),('Torino è favorito','2'),('Prevediamo un pareggio','X'),('Torino non è favorito',None),('Quote Juventus è favorita',None),('Juventus è favorita. Torino è favorito',None)]:
            self.assertEqual(pr.angle(g,text),pick)
    def test_articles(self):
        import press_review as pr
        g=dict(home='Juventus',away='Torino',time='2027-01-05T20:00:00+03:00',feed='round',tournament=143)
        doc='''<script>{"datePublished":"2027-01-02T12:00:00+01:00"}</script><h1>Juventus - Torino</h1><article><p>Le formazioni e le ultime notizie sulla partita di martedì. Juventus è favorita.</p></article>'''
        def run(d=doc,host='www.tuttojuve.com',days=0):
            return pr.analyze(g,'TuttoJuve','https://'+host+'/news/derby',d,pr.stamp(g['time'])-timedelta(days=1)+timedelta(days=days))
        self.assertEqual(run()['lean'],'1')
        self.assertIsNone(run(doc.replace('Torino','Napoli')))
        self.assertIsNone(run(doc.replace('Torino','Torino Primavera')))
        self.assertIsNone(run(host='example.org'))
        self.assertIsNone(run(days=2))
        self.assertIsNone(run(doc.replace('2027-01','2026-12')))
    def test_notes_only(self):
        import press_review as pr
        g=dict(home='Juventus',away='Torino',time='2027-01-05T20:00:00+03:00')
        self.assertIsNone(pr.angle(g,'Juventus, tre infortuni. Torino, rientra il capitano.'))
if __name__=='__main__': unittest.main()
