if(!Element.prototype.replaceChildren){
 Element.prototype.replaceChildren=function(...items){this.textContent='';this.append(...items)}
}
const $=id=>document.getElementById(id)
function add(parent,tag,value,cls=''){
 const el=document.createElement(tag)
 el.textContent=value;el.className=cls;parent.append(el);return el
}
const fmt=s=>new Date(s).toLocaleString('tr-TR',{timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})
const day=s=>s.split('-').reverse().join('.')
const pct=v=>'%'+(100*v).toFixed(1).replace('.',',')
const pick=p=>p&&p.filter(v=>v===Math.max(...p)).length===1?'1X2'[p.indexOf(Math.max(...p))]:null
const names={main:'Ana seçim',DC:'Dixon–Coles',X:'X 3.1',Lig:'Lig kalibrasyonu',Elo:'Elo',Mix:'Elo + Poisson'}
const trialNames={Draw35:'X 3.5',Form35:'Form 3.5'}
let timer,health=null
const regular=g=>g.resultKind==='regular' && g.result && !g.noterFlag && Array.isArray(g.score)
const validP=p=>Array.isArray(p)&&p.length===3&&p.every(n=>Number.isFinite(n)&&n>=0&&n<=1)&&Math.abs(p[0]+p[1]+p[2]-1)<.001
// All user-facing picks and odds read the same published vector, including archives.
const odds=(g,j)=>validP(g?.p)?pct(g.p[j]):'—'
const provisionalScore=g=>g.resultKind==='pending'&&!g.noterFlag&&!g.result&&Date.parse(g.time)<=Date.now()&&Array.isArray(g.score)&&g.score.length===2&&g.score.every(n=>Number.isInteger(n)&&n>=0)
const resultText=g=>{
 if(provisionalScore(g))return g.score.join('–')+' · Resmî onay bekleniyor'
 if(regular(g))return g.score.join('–')+' · Sonuç '+g.result
 if(g.resultKind==='special')return 'Özel karar'+(g.decisionCode?' · Kod '+g.decisionCode:'')
 if(g.resultKind==='conflict')return 'Skor uyuşmazlığı'
 if(g.resultKind==='unverified'||g.result)return 'Sonuç doğrulanmadı'
 return ''
}
function statusLine(w){
 const el=$('health')
 el.replaceChildren()
 const missing=[],cached=[]
 w.games.forEach((g,i)=>{if(!validP(g.p))missing.push(i+1);if(g.cached)cached.push(i+1)})
 const form=w.games.filter(g=>g.engine==='Form35'&&validP(g.p)).length
 const other=w.games.length-missing.length-form
 const archived=Date.now()>=Date.parse(w.close)
 const parts=[]
 if(form)parts.push('Form 3.5 · '+form+'/15')
 if(other)parts.push((archived||offline()?'Diğer kayıtlar':'Yedek')+' · '+other+'/15')
 if(missing.length)parts.push('Eksik · '+missing.length+'/15')
 $('modelLine').textContent=(archived?'Kapanıştaki tahminler':'Tahmin ve kuponlarda ortak model')+'  |  '+parts.join('  |  ')
 const active=health?.roundId===w.id
 const problems=[]
 if(!health||health.version!=='4.6.0')problems.push('Kontrol bilgisi yok')
 else if(health.mode==='offline')problems.push('Kaynağa ulaşılamadı · Son kayıt gösteriliyor')
 else if(Date.now()-Date.parse(health.checkedAt)>2*3600000)problems.push('Kontrol gecikti')
 if(health?.resultDelays?.includes(w.id))problems.push('Sonuç güncellemesi bekleniyor')
 if(missing.length)problems.push('Eksik tahmin · '+missing.join(', '))
 if(cached.length)problems.push('Son geçerli hesap · '+cached.join(', '))
 const special=w.games.filter(g=>g.resultKind==='special').length
 if(special)problems.push(special+' özel karar isabete dahil edilmedi')
 const stamp=health?.checkedAt
 if(problems.length)add(el,'strong',problems.join(' · '),'caution')
 else add(el,'strong',active&&Date.now()<Date.parse(w.close)?'Program doğrulandı':'Arşiv')
 if(stamp)add(el,'span','Son program kontrolü · '+fmt(stamp))
 const at=w.games.map(g=>g.computedAt).filter(Boolean).sort().slice(-1)[0]
 if(at)add(el,'span','Son hesap · '+fmt(at))
 else if(w.games.some(g=>g.computedDay))add(el,'span','Hesap günü · '+day(w.games.map(g=>g.computedDay).filter(Boolean).sort().slice(-1)[0]))
}
const offline=()=>!health||health.version!=='4.6.0'||health.mode==='offline'
function table(parent,cols){
 const t=add(parent,'table',''),r=add(t,'tr','')
 cols.forEach(k=>add(r,'th',k))
 return cells=>{const tr=add(t,'tr','');cells.forEach(v=>add(tr,'td',v))}
}
function trialPanel(panel,groups){
 const base=g=>g.models.BaseV3||(g.engine==='V3-AD180-R8'?g.p:null)
 const rows=groups.filter(g=>validP(base(g))&&pick(base(g))&&Object.keys(trialNames).every(k=>validP(g.models[k])&&pick(g.models[k])))
 if(!rows.length)return
 add(panel,'h3','V3 ve form modellerinin karşılaştırması')
 add(panel,'p',rows.length+' ortak maç · '+rows.filter(g=>g.result==='X').length+' beraberlik')
 const line=table(panel,['Model','Tekli doğru','İlk iki doğru','X hatası'])
 for(const [id,label] of Object.entries({main:'V3',...trialNames})){
  let hit=0,pair=0,brier=0
  for(const g of rows){
   const p=id==='main'?base(g):g.models[id]
   const rank=[0,1,2].sort((a,b)=>p[b]-p[a]||a-b)
   hit+=Number(pick(p)===g.result)
   pair+=Number(rank.slice(0,2).includes('1X2'.indexOf(g.result)))
   brier+=(p[1]-Number(g.result==='X'))**2
  }
  line([label,hit,pair,(brier/rows.length).toFixed(4).replace('.',',')])
 }
 add(panel,'p','İlk iki doğru, sonucun en yüksek iki olasılık arasında olduğu maç sayısıdır. X hatası, beraberlik olasılığının Brier skorudur. Düşük değer daha iyidir.')
}

function drawList(w){
 const box=$('drawBox'),container=$('drawRows')
 container.replaceChildren()
 const entries=w.games.map((g,i)=>({g,i})).filter(({g})=>validP(g.p))
 entries.sort((a,b)=>b.g.p[1]-a.g.p[1]||a.i-b.i)
 box.hidden=!entries.length
 if(box.hidden)box.open=false
 $('drawCount').textContent=entries.length+' maç'
 for(const {g,i} of entries){
  const row=add(container,'button','','drawGrid')
  row.type='button'
  add(row,'span',String(i+1).padStart(2,'0')+' · '+g.home+' – '+g.away+(g.cached?' (son kayıt)':''))
  add(row,'span',odds(g,1),'newX')
  row.onclick=()=>{
   const target=$('rows').children[i]
   box.open=false
   target.open=true
   target.querySelector('summary').focus({preventScroll:true})
   target.scrollIntoView({block:'start'})
  }
 }
}

function insight(parent,g){
 const m=g.insight35
 if(!m||!g.p)return
 const box=add(parent,'div','','report35')
 add(box,'h3','Beraberlik ve takım formu')
 const compare=add(box,'div','','compare35')
 const stat=(title,value)=>{
  const item=add(compare,'div','')
  add(item,'span',title)
  add(item,'b',value)
 }
 for(const [j,name] of ['1 · Ev sahibi','X · Beraberlik','2 · Deplasman'].entries())stat(name,odds(g,j))
 const clubs=add(box,'div','','club35')
 for(const [i,side] of ['home','away'].entries()){
  const team=m[side]
  const block=add(clubs,'div','')
  add(block,'b',g[side])
  add(block,'span','Gol beklentisi · '+m.goals[i].toFixed(2).replace('.',','))
  const bar=add(block,'div','','form35')
  for(const mark of team.form)add(bar,'i',mark,mark)
  add(block,'span',team.n+' maç · '+team.points+' puan')
  add(block,'span',team.gf+' gol attı · '+team.ga+' yedi')
 }
 add(box,'p','Son lig maçları soldan sağa eskiden yeniye sıralanır. G galibiyet, B beraberlik, M mağlubiyettir. Gol beklentisi hücum ve savunma modelinden hesaplanır.')
 add(box,'p','Bu sezon ligde '+m.leagueGames+' maçta '+m.leagueDraws+' beraberlik var. '+(g.models?.Draw35?'X 3.5 ligdeki '+m.trained+' geçmiş örnekle eğitildi.':'X 3.5 için yeterli eğitim verisi yok.'))
}
function renderPerformance(data){
 const groups=[]
 for(const w of data)for(const g of w.games){
  if(Date.now()>=Date.parse(w.close)&&regular(g)&&pick(g.p)&&g.models&&Object.keys(names).slice(1).every(k=>pick(g.models[k])))groups.push(g)
 }
 const panel=$('audit')
 if(!groups.length){add(panel,'p','Henüz sonuçlanmış ortak maç yok. Normal skorlar doğrulandığında karşılaştırma burada görünür.');return}
 add(panel,'p',groups.length+' sonuçlanmış ortak maç · Doğrulanan normal skorlar')
 const tr=table(panel,['Model','Doğru','İsabet','X doğru / seçim'])
 for(const [id,label] of Object.entries(names)){
  let hit=0,x=0,xhit=0
  for(const g of groups){
   const c=pick(id==='main'?g.p:g.models[id])
   if(c===g.result)hit++
   if(c==='X'){x++;if(c===g.result)xhit++}
  }
  tr([label,hit,pct(hit/groups.length),xhit+' / '+x])
 }
 add(panel,'p','Karşılaştırmaya yalnızca altı modelin de tek tercihi ve normal süre skoru doğrulanan maçlar katılır. Özel kararlar hariçtir.')
 trialPanel(panel,groups)
}
// Views below receive fixture identities and published preferences only.
const marketSites=['Bilyoner','Nesine','Misli','Oley','Tuttur','İddaa']
const marketKeys={"swanseacity":"swansea","queensparkrangers":"qpr","cardiffcity":"cardiff","birminghamcity":"birmingham","cpalace":"crystalpalace","slizbon":"splisbon","qprangers":"qpr","whampton":"wolves","braga":"spbraga","sportinglizbon":"splisbon","sportingcp":"splisbon","leedsunited":"leeds","ipswichtown":"ipswich","hullcity":"hull","newcastleunited":"newcastle","manchesterunited":"manunited","manchestercity":"mancity","nottinghamforest":"nottmforest","standardliege":"standard","unionsaintgilloise":"stgilloise","unionstgilloise":"stgilloise","kaagent":"gent","zultewaregem":"waregem","istanbulbasaksehir":"buyuksehyr","basaksehir":"buyuksehyr","ramsbasaksehir":"buyuksehyr","amedsportiffaaliyetler":"amedspor","arcacorumfk":"corum","corendonalanyaspor":"alanyaspor","erzurumsporfk":"erzurumspor","gaziantepfk":"gaziantep","naturadunyasigenclerbirligi":"genclerbirligi","tumosankonyaspor":"konyaspor","ikaseyupspor":"eyupspor","caykurrizespor":"rizespor","goztepe":"goztep","metroholdingkayserispor":"kayserispor","misirlicomtrfatihkaragumruk":"karagumruk","fatihkaragumruk":"karagumruk","bayerleverkusen":"leverkusen","bleverkusen":"leverkusen","bayernmunih":"bayernmunich","borussiadortmund":"dortmund","bdortmund":"dortmund","eintrachtfrankfurt":"einfrankfurt","hamburgersv":"hamburg","vfbstuttgart":"stuttgart","leipzig":"rbleipzig","mainz05":"mainz","tsghoffenheim":"hoffenheim","vflwolfsburg":"wolfsburg","marsilya":"marseille","olympiquelyon":"lyon","parisstgermain":"parissg","parissaintgermain":"parissg","afcbournemouth":"bournemouth","brightonhovealbion":"brighton","tottenhamhotspur":"tottenham","westhamunited":"westham","wolverhampton":"wolves","athleticbilbao":"athbilbao","atleticomadrid":"athmadrid","celtavigo":"celta","deportivoalaves":"alaves","espanyol":"espanol","racingsantander":"santander","rayovallecano":"vallecano","realbetis":"betis","realoviedo":"oviedo","realsociedad":"sociedad","acmilan":"milan","asroma":"roma","como1907":"como","herthabscberlin":"herthaberlin","amedsf":"amedspor","amedsportif":"amedspor","abilbao":"athbilbao","amadrid":"athmadrid","bmunih":"bayernmunich","alanya":"alanyaspor","efrankfurt":"einfrankfurt","erzurum":"erzurumspor","eyup":"eyupspor","gaziantepas":"gaziantep","kocaeli":"kocaelispor","leedsutd":"leeds","manccity":"mancity","mancutd":"manunited","newcastleutd":"newcastle","nforest":"nottmforest","psg":"parissg","rbetis":"betis","rmadrid":"realmadrid","rsociedad":"sociedad","samsun":"samsunspor","trabzon":"trabzonspor","konya":"konyaspor","wbremen":"werderbremen","caykurrize":"rizespor","usgilloise":"stgilloise"}
const shareOK=v=>Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&x>=0&&x<=100)&&Math.abs(v.reduce((s,x)=>s+x,0)-100)<=2
function teamToken(text){
 const k=text.toLowerCase().replace(/ı/g,'i').normalize('NFD').replace(/[^\p{L}\p{N}]/gu,'')
 return Object.prototype.hasOwnProperty.call(marketKeys,k)?marketKeys[k]:k
}
function readBulletin(text,w){
 // Keep all untrusted markup in an inert template. Only validated numbers leave it.
 const template=document.createElement('template')
 template.innerHTML=text
 const colours=new Map(),matches=new Map(),providers={}
 for(const block of template.content.querySelectorAll('div.seffaf_cubuk_maclar')){
  const date=block.querySelector('.mac_tarihi')
  const labels=block.querySelectorAll('span.oynanma_orani')
  if(!date){
   for(const item of labels){
    const colour=[...item.classList].find(c=>c.endsWith('_kenar'))
    const name=marketSites.find(p=>teamToken(item.textContent)===teamToken(p+' Oranları'))
    if(colour&&name)colours.set(colour,colours.has(colour)&&colours.get(colour)!==name?null:name)
   }
   continue
  }
  const time=date.textContent.trim().replace(/\s+/g,' ').match(/\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}/)?.[0]
  const choices={}
  for(const radio of block.querySelectorAll('input[type="radio"]')){
   const side=radio.value.toUpperCase()
   if(!['1','X','2'].includes(side))continue
   const group=radio.parentElement
   const label=group.querySelector('label')
   if(!label||Object.prototype.hasOwnProperty.call(choices,side)){choices.bad=true;break}
   const values=new Map()
   for(const item of group.querySelectorAll('span.oynanma_orani')){
    const colour=[...item.classList].find(c=>c.endsWith('_kenar'))
    const s=item.textContent.replace(/\s+/g,'').replace(',','.')
    if(colour)values.set(colour,!values.has(colour)&&/^\d{1,3}(?:\.\d{1,2})?%$/.test(s)?Number(s.slice(0,-1)):null)
   }
   choices[side]={name:teamToken(label.textContent),values}
  }
  if(!time||choices.bad||!choices[1]||!choices.X||!choices[2])continue
  const id=[time,choices[1].name,choices[2].name].join('|')
  matches.set(id,matches.has(id)?null:choices)
 }
 for(const game of w.games){
  const time=fmt(game.time).replace(',','').replace(/\s+/g,' ')
  const row=matches.get([time,teamToken(game.home),teamToken(game.away)].join('|'))
  if(!row)continue
  for(const [colour,name] of colours){
   if(!name||[...colours.values()].filter(n=>n===name).length!==1)continue
   const v=['1','X','2'].map(k=>row[k].values.get(colour))
   if(!shareOK(v))continue
   if(!providers[name])providers[name]={source:'SporTotoHedef15',at:new Date().toISOString(),games:{},browser:true}
   providers[name].games[game.id]=v
  }
 }
 return providers
}
let marketContext=null
const cacheKey='onbes.market.v1'
function marketSetup(w){
 marketContext?.abort?.abort()
 const m=w.marketArchive||health?.market,end=Date.parse(w.close)
 const active=(health?health.roundId===w.id:archive[0]===w)&&health?.mode!=='offline'&&health?.mode!=='archive'&&Date.now()<end
 const validRound=m?.roundId===w.id&&m?.close===w.close&&(!m.fixtures||
  w.games.every(g=>JSON.stringify(m.fixtures[g.id])===JSON.stringify([g.time,g.home,g.away])))
 const fixtures=w.games.map(g=>[g.id,g.time,g.home,g.away])
 const state={w,active,end,fixtures,sources:{},last:0,abort:null}
 marketContext=state
 const button=$('marketRefresh')
 button.hidden=!active
 button.disabled=false
 $('marketFeedback').textContent=''
 function merge(source,cached){
  for(const name of marketSites){
   const rec=source?.[name],at=Date.parse(rec?.at)
   if(!Number.isFinite(at)||at>=end||at>Date.now()+300000||(!w.marketArchive&&active&&Date.now()-at>48*3600000))continue
   if(!w.games.some(g=>shareOK(rec.games?.[g.id])))continue
   if(!state.sources[name]||at>Date.parse(state.sources[name].at))state.sources[name]={...rec,backup:cached||rec.backup}
  }
 }
 if(validRound)merge(m.sources,false)
 if(active){
  try{
   const cache=JSON.parse(localStorage.getItem(cacheKey))
   if(cache?.id===w.id&&cache.close===w.close&&JSON.stringify(cache.fixtures)===JSON.stringify(fixtures))merge(cache.sources,true)
  }catch{}
 }
 showMarket(state)
 if(!$('marketPanel').hidden)checkMarket()
}
function showMarket(state){
 const {w,sources}=state
 marketView(w,Object.keys(sources).length?{roundId:w.id,close:w.close,sources}:null)
 if(!state.active)return
 try{
  const save=Object.fromEntries(Object.entries(sources).filter(([,v])=>v.source==='SporTotoHedef15'))
  if(Object.keys(save).length)localStorage.setItem(cacheKey,JSON.stringify({id:w.id,close:w.close,fixtures:state.fixtures,sources:save}))
 }catch{}
}
function checkMarket(){
 const s=marketContext
 if(!s?.active||Date.now()-s.last<60000)return
 if(marketSites.slice(0,3).some(n=>{
  const r=s.sources[n]
  return !r||r.backup||Date.now()-Date.parse(r.at)>3600000||s.w.games.some(g=>!shareOK(r.games?.[g.id]))
 }))refreshMarket()
}
async function refreshMarket(){
 const s=marketContext,button=$('marketRefresh'),notice=$('marketFeedback')
 if(!s?.active||s.abort)return
 if(Date.now()>=s.end){button.hidden=true;notice.textContent='Program kapandı. Yeni veri alınmaz.';return}
 s.abort=new AbortController()
 s.last=Date.now()
 button.disabled=true
 notice.textContent='Kaynaktaki tercihler kontrol ediliyor…'
 const timeout=setTimeout(()=>s.abort?.abort(),12000)
 try{
  const sources={}
  for(const path of ['','sportoto_gelecek_yorumlar.php']){
   if(s.abort.signal.aborted||marketContext!==s||Date.now()>=s.end)return
   try{
    const res=await fetch('https://www.sportotohedef15.com/'+path,{signal:s.abort.signal,mode:'cors',credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',redirect:'error'})
    if(!res.ok||Number(res.headers.get('content-length'))>2500000)continue
    const html=await res.text()
    if(html.length>2500000||marketContext!==s)continue
    for(const [name,rec] of Object.entries(readBulletin(html,s.w))){
     if(!sources[name]||Object.keys(rec.games).length>Object.keys(sources[name].games).length)sources[name]=rec
    }
    if(marketSites.slice(0,3).every(n=>Object.keys(sources[n]?.games||{}).length===15))break
   }catch(err){if(s.abort.signal.aborted)throw err}
  }
  if(marketContext!==s)return
  if(!Object.keys(sources).length||Date.now()>=s.end)throw Error()
  let updated=0
  for(const [name,src] of Object.entries(sources)){
   // Never silently replace a complete, dated set with a partial one.
   if(Object.keys(src.games).length<Object.keys(s.sources[name]?.games||{}).length)continue
   s.sources[name]=src
   updated++
  }
  if(!updated)throw Error()
  showMarket(s)
  notice.textContent=updated+' platformun verisi tarayıcıdan güncellendi.'
 }catch{
  if(marketContext===s)notice.textContent=Object.keys(s.sources).length?'Yenileme yapılamadı. Aşağıdaki değerler belirtilen kayıt saatine aittir.':'Kaynağa ulaşılamadı veya maçlar eşleşmedi. Yeniden deneyebilirsiniz.'
 }finally{
  clearTimeout(timeout)
  s.abort=null
  if(marketContext===s)button.disabled=false
 }
}
$('marketRefresh').onclick=refreshMarket
function marketView(w,m){
 const picker=$('marketFilter'),cards=$('marketCards'),summary=$('marketStatus'),notes=$('marketSources')
 const info=$('marketInfo')
 info.textContent=''
 info.classList.remove('delayed')
 if(health?.roundId===w.id&&Date.now()<Date.parse(w.close)){
  const checks=health?.market?.checks||[]
  const matched=checks.filter(c=>c.count>0)
  const stale=Object.entries(m?.sources||{}).some(([name,rec])=>!rec.browser&&
    (rec.backup||health?.market?.sources?.[name]?.backup||Date.now()-Date.parse(rec.at)>3600000))
  if(!Object.values(m?.sources||{}).some(rec=>rec.browser)){
   if(!matched.length&&checks.length){
    const blocked=checks.some(c=>c.status.includes('403'))
    info.textContent=(blocked?'Kaynak erişimi reddetti (403). ':checks.some(c=>c.status==='Kaynak okunamadı')?'Piyasa sayfasına ulaşılamadı. ':'Bu haftayla eşleşen bülten bulunamadı. ')+(m?'Son doğrulanmış kayıt gösteriliyor. Alınma saatini kontrol edin.':'Yeni kontrolde yeniden denenecek.')
    info.classList.add('delayed')
   }else if(matched.length){
    info.textContent='Eşleşen bülten · '+matched.map(c=>c.page).join(' ve ')+(stale?' · Bazı değerler önceki kontrolden alınmıştır.':'')
    info.classList.toggle('delayed',stale)
   }else if(m&&stale){
    info.textContent='Son kaydın alınma saatini kontrol edin.'
    info.classList.add('delayed')
   }
  }
 }
 const previous=picker.value
 picker.replaceChildren(new Option('Tüm platformlar',''))
 cards.replaceChildren()
 notes.replaceChildren()
 picker.disabled=true
 picker.onchange=null
 const end=Date.parse(w.close)
 if(!m||m.roundId!==w.id||m.close!==w.close){
  summary.textContent=Date.now()>=end?'Bu arşiv için kayıtlı oynanma yüzdesi yok.':'Bu program için oynanma yüzdeleri henüz doğrulanamadı.'
  return
 }
 const valid=shareOK
 const sources=m.sources||{}
 const platforms=marketSites.filter(p=>{
  const src=sources[p],time=Date.parse(src?.at)
  return time<end&&time<=Date.now()+300000&&w.games.some(g=>valid(src.games?.[g.id]))
 })
 if(!platforms.length){
  summary.textContent='Henüz doğrulanmış oynanma yüzdesi yok.'
  return
 }
 for(const p of platforms)picker.add(new Option(p,p))
 picker.disabled=false
 if(platforms.includes(previous))picker.value=previous
 function render(){
  cards.replaceChildren()
  notes.replaceChildren()
  const names=picker.value?[picker.value]:platforms
  const found=w.games.filter(g=>names.every(p=>valid(sources[p].games[g.id]))).length
  summary.textContent=(Date.now()>=end?'Kapanış öncesi arşiv · ':health?.mode==='offline'?'Son kayıt · ':'')+names.length+' platform · '+found+'/'+w.games.length+' maçta tam veri'
  const bySource=new Map()
  for(const name of names){
   const src=sources[name]
   const key=(src.source==='SporTotoHedef15'?'SporTotoHedef15':'Elle girilen veri')+' · '+fmt(src.at)+(src.backup?' yedek':src.browser?' tarayıcı':'')
   if(!bySource.has(key))bySource.set(key,[])
   bySource.get(key).push(name)
  }
  for(const [key,names] of bySource){
   const line=add(notes,'div','')
   if(sources[names[0]].backup)add(line,'strong','Son kayıt · ','marketOld')
   add(line,'span',names.join(', ')+' · ')
   if(key.startsWith('SporTotoHedef15')){
    const a=add(line,'a','SporTotoHedef15')
    a.href=health?.roundId===w.id&&health?.market?.checks?.some(c=>c.page==='Gelecek hafta'&&c.count>0)?'https://www.sportotohedef15.com/sportoto_gelecek_yorumlar.php':'https://www.sportotohedef15.com/'
    a.target='_blank';a.rel='noopener noreferrer'
   }else add(line,'span','Elle girilen veri')
   add(line,'span',' · '+(key.startsWith('SporToto')?'Alındı ':'Kaydedildi ')+fmt(sources[names[0]].at))
  }
  if(!platforms.includes('Oley'))add(notes,'div','Oley için doğrulanmış veri yok.')
  cards.classList.toggle('oneSource',names.length===1)
  w.games.forEach((g,i)=>{
   const card=add(cards,'article','','shareCard')
   const title=add(card,'div','','shareTitle')
   add(title,'span',String(i+1).padStart(2,'0'),'shareNo')
   const team=add(title,'div','')
   add(team,'strong',g.home+' – '+g.away)
   add(team,'small',fmt(g.time))
   const table=add(card,'table','')
   table.setAttribute('aria-label',g.home+' – '+g.away+' kullanıcı tercihleri')
   const header=add(add(table,'thead',''),'tr','')
   for(const c of ['Platform','1','X','2'])add(header,'th',c).scope='col'
   const body=add(table,'tbody','')
   for(const p of names){
    const row=add(body,'tr','')
    const cellName=add(row,'th',p)
    cellName.scope='row'
    const rec=sources[p],seen=rec.times?.[g.id],origin=rec.origins?.[g.id]
    if(seen&&(seen!==rec.at||origin!==rec.source))add(cellName,'small',' · '+fmt(seen)+' · '+origin)
    const v=sources[p].games[g.id]
    const ok=valid(v)
    for(let j=0;j<3;j++){
     const cell=add(row,'td','')
     const val=add(cell,'span',ok?'%'+v[j].toLocaleString('tr-TR'):'—',ok&&v[j]===Math.max(...v)?'shareTop':'')
     if(ok)val.style.setProperty('--fill',v[j]+'%')
    }
   }
  })
 }
 picker.onchange=render
 render()
}
// Never recalculate a forecast here. Read only the saved main probabilities.
function assess(g,close,forTicket=false){
 const choice=validP(g.p)?pick(g.p):null
 const sc=g.score
 const code=Array.isArray(sc)&&sc.length===2&&sc.every(v=>Number.isInteger(v)&&v>=0)
  ?(sc[0]>sc[1]?'1':sc[0]<sc[1]?'2':'X'):null
 const verified=regular(g)&&code!==null&&code===g.result
 const row={g,choice,code:verified?code:null,kind:'wait',label:'Bekliyor'}
 if(g.resultKind==='pending'&&!g.noterFlag){
  if(provisionalScore(g))return {...row,provisional:true,label:'Onay bekliyor'}
  if(Date.parse(g.time)>Date.now())return {...row,future:true,label:'Başlamadı'}
 }
 if(g.resultKind==='special'||g.noterFlag)return {...row,kind:'skip',label:'Özel karar'}
 if(!verified)return {...row,label:g.resultKind==='conflict'?'Uyuşmazlık':g.resultKind==='pending'?'Bekliyor':'Teyit yok'}
 if(forTicket)return row
 if(!choice)return {...row,kind:'skip',label:validP(g.p)?'Eşit tercih':'Tahmin yok'}
 if(g.computedAt&&!(Date.parse(g.computedAt)<Date.parse(close)))return {...row,choice:null,kind:'skip',label:'Geçersiz kayıt'}
 return choice===code?{...row,kind:'hit',label:'Doğru'}:{...row,kind:'miss',label:'Yanlış'}
}
function tally(rows){
 const s={hit:0,miss:0,wait:0,skip:0}
 for(const r of rows)s[r.kind]++
 s.total=s.hit+s.miss
 s.rate=s.total?pct(s.hit/s.total):'—'
 return s
}
function completedWeeks(data,now){
 return data.filter(w=>Date.parse(w.close)<=now).sort((a,b)=>Date.parse(b.close)-Date.parse(a.close)).map(w=>{
  const rows=w.games.map((g,i)=>({...assess(g,w.close),i}))
  return {w,rows,s:tally(rows)}
 })
}
let archive=[],reports=[],resultWeek=null
function summaryText(s){
 return s.total?s.hit+'/'+s.total+' doğru · '+s.rate:s.wait?'Sonuç bekleniyor':'Değerlendirilen maç yok'
}
function updateResultLink(recent){
 const button=$('lastResult')
 button.hidden=!recent
 if(recent){
  button.replaceChildren()
  add(button,'span',recent.w.name+' · '+summaryText(recent.s))
  add(button,'strong','Sonuçları gör')
  button.onclick=()=>{resultWeek=recent;selectView($('resultsTab'));$('resultsTab').focus({preventScroll:true});$('scoreHero').scrollIntoView()}
 }
}
function prepareReports(){
 reports=completedWeeks(archive,Date.now())
 const recent=reports.find(x=>x.w.id===archive[+$('weeks').value]?.id)||reports[0]
 resultWeek=recent||null
 updateResultLink(recent)
 const selector=$('resultsWeek')
 selector.replaceChildren()
 for(const r of reports){
  const date=fmt(r.w.close).split(' ')[0]
  add(selector,'option',r.w.name+' · '+date+(r.s.wait?' · '+r.s.wait+' bekliyor':'')).value=r.w.id
 }
 selector.onchange=()=>{resultWeek=reports.find(x=>x.w.id===Number(selector.value));renderReport()}
 if(!$('resultsPanel').hidden)renderReport()
}
function renderReport(){
 const r=resultWeek
 $('scoreTools').hidden=!r
 $('scoreContent').hidden=!r
 $('noResults').hidden=!!r
 $('scoreHero').hidden=!r
 if(!r)return
 const {w,s,rows}=r
 $('resultsWeek').value=w.id
 $('scoreRound').textContent=w.name+' · '+fmt(w.close).split(' ')[0]
 $('scoreCount').textContent=s.total?s.hit+' / '+s.total:'—'
 $('scorePct').textContent=s.rate
 $('scoreLine').textContent=s.hit+' doğru · '+s.miss+' yanlış · '+s.wait+' bekleyen · '+s.skip+' hariç'
 const pending=rows.filter(a=>a.provisional).length,future=rows.filter(a=>a.future).length
 $('scoreNote').textContent=[pending?pending+' skor resmî onay bekliyor. Bu maçlar isabete katılmadı.':'',future?future+' maç henüz başlamadı.':''].filter(Boolean).join(' ')
 const strip=$('scoreStrip')
 strip.replaceChildren()
 for(const a of rows){
  const cell=add(strip,'span',String(a.i+1),a.kind)
  cell.title=a.g.home+' – '+a.g.away+' · '+a.label
 }
 const all=tally(reports.reduce((rows,x)=>rows.concat(x.rows),[]))
 $('scoreAll').textContent='Tüm arşiv · '+summaryText(all)
 const delayed=health?.resultDelays?.includes(w.id)
 const stamp=health?.resultsCheckedAt||health?.checkedAt
 const note=!health||health.version!=='4.6.0'||health.mode==='offline'?'Son kayıt gösteriliyor.':(delayed?'Bazı sonuçlar güncellenemedi.':'')
 $('scoreStamp').textContent=[note,stamp?'Son kontrol · '+fmt(stamp):''].filter(Boolean).join(' ')
 const filters=$('scoreFilters'),box=$('scoreRows')
 filters.replaceChildren()
 function display(kind){
  box.replaceChildren()
  for(const b of filters.children)b.setAttribute('aria-pressed',String(b.dataset.kind===kind))
  for(const a of rows){
   if(kind!=='all'&&a.kind!==kind)continue
   const {g,choice,code}=a
   const row=add(box,'div','','scoreGrid scoreRow')
   add(row,'span',String(a.i+1).padStart(2,'0'),'num')
   const match=add(row,'div','','scoreMatch')
   add(match,'strong',g.home+' – '+g.away)
   add(match,'small',fmt(g.time))
   const prediction=add(row,'div','','scorePick')
   add(prediction,'b',choice||'—')
   add(prediction,'small',choice?odds(g,'1X2'.indexOf(choice)):'')
   add(row,'strong',code||a.provisional?g.score.join('–'):'—',a.provisional?'scoreValue pending':'scoreValue')
   add(row,'b',code||'—','scoreCode')
   add(row,'span',a.label,'scoreMark '+a.kind)
  }
 }
 for(const [k,title] of Object.entries({all:'Tümü',hit:'Doğru',miss:'Yanlış',wait:'Bekleyen',skip:'Hariç'})){
  if(k!=='all'&&!s[k])continue
  const b=add(filters,'button',title+' ('+(k==='all'?rows.length:s[k])+')')
  b.type='button';b.dataset.kind=k;b.onclick=()=>display(k)
 }
 display('all')
 const parts=$('scoreBreakdown')
 parts.replaceChildren()
 for(const [i,name] of ['Ev sahibi','Beraberlik','Deplasman'].entries()){
  const code='1X2'[i],group=rows.filter(a=>a.code===code),stats=tally(group)
  const item=add(parts,'div','')
  add(item,'b',code+' · '+name)
  add(item,'span',stats.total?stats.hit+' / '+stats.total+' doğru':'Değerlendirme yok')
 }
 const history=$('historyList')
 history.replaceChildren()
 for(const entry of reports){
  const b=add(history,'button','')
  b.type='button'
  add(b,'span',entry.w.name+' · '+fmt(entry.w.close).split(' ')[0])
  add(b,'strong',summaryText(entry.s))
  b.setAttribute('aria-current',String(entry===r))
  b.onclick=()=>{resultWeek=entry;renderReport();$('resultsWeek').focus();$('scoreHero').scrollIntoView()}
 }
}

// Independent editorial indicator. Only read the publication snapshot.
function pressSources(w,g,snapshot){
 const row=snapshot?.entries?.[g.id]
 const identity=[g.time,g.home,g.away,g.feed,g.tournament]
 if(!row||snapshot.close!==w.close||JSON.stringify(row.identity)!==JSON.stringify(identity))return []
 const seen=new Set()
 return Object.values(row.sources||{}).filter(v=>{
  try{
   const u=new URL(v.url)
   if(u.protocol!=='https:'||u.username||u.password||!v.source||seen.has(v.source))return false
   if(!Array.isArray(v.votes)||!v.votes.length||!v.votes.every(x=>['1','X','2'].includes(x)))return false
   if(!(Date.parse(v.at)<=Date.parse(v.seen)&&Date.parse(v.seen)<Date.parse(w.close)))return false
   seen.add(v.source);return true
  }catch{return false}
 })
}
function pressEstimate(sources){
 if(sources.length<2)return null
 const counts=['1','X','2'].map(outcome=>sources.reduce((n,v)=>n+v.votes.filter(t=>t===outcome).length/v.votes.length,1))
 return counts.map(n=>n/(3+sources.length))
}
const reviewHosts={"AS": ["as.com", "/futbol/"], "Mundo Deportivo": ["www.mundodeportivo.com", "/futbol/"], "Málaga Hoy": ["www.malagahoy.es", "/"], "Estadio Deportivo": ["www.estadiodeportivo.com", "/futbol/"], "TuttoMercatoWeb": ["www.tuttomercatoweb.com", "/serie-a/"], "TuttoNapoli": ["www.tuttonapoli.net", "/"], "TuttoJuve": ["www.tuttojuve.com", "/"], "Sky Sport Italia": ["sport.sky.it", "/calcio/serie-a/"], "Corriere dello Sport": ["www.corrieredellosport.it", "/news/calcio/serie-a/"], "A Bola": ["www.abola.pt", "/noticias/"], "Fotomaç": ["www.fotomac.com.tr", "/"], "Sky Sports": ["www.skysports.com", "/football/news/"], "Sports Mole": ["www.sportsmole.co.uk", "/football/"]}
function newsFor(w,g){
 return (w.pressReview?.[g.id]||[]).filter(v=>{
  try{
   const [host,path]=reviewHosts[v.source],u=new URL(v.url)
   return u.origin==='https://'+host&&u.pathname.startsWith(path)&&!u.username&&!u.password&&
    JSON.stringify(v.pair)===JSON.stringify([g.home,g.away,g.time])&&
    Date.parse(v.at)<Date.parse(g.time)&&Date.parse(v.at)<=Date.parse(v.seen)
  }catch{return false}
 })
}
function newsPanel(info,rows,w){
 if(!rows.length)return
 const late=v=>Date.parse(v.seen)>=Date.parse(w.close)
 const opinions=new Map()
 for(const v of rows){
  if(!late(v)&&['1','X','2'].includes(v.lean)){
   if(!opinions.has(v.source))opinions.set(v.source,new Set())
   opinions.get(v.source).add(v.lean)
  }
 }
 const votes=[...opinions.values()].filter(a=>a.size===1)
 const count=new Set(rows.map(v=>v.source)).size
 add(info,'strong','Yerel basın · '+rows.length+' haber · '+count+' yayın','newsLead')
 const trend=votes.length<2?'Yorum eğilimi için iki bağımsız görüş yok.':
  'Yorum eğilimi · '+votes.length+' yayın · '+['1','X','2'].map(m=>m+' '+pct(votes.filter(v=>v.has(m)).length/votes.length)).join('  /  ')
 add(info,'p',trend)
 for(const v of rows){
  const card=add(info,'div','','newsCard')
  const a=add(card,'a',v.source+' ↗')
  a.href=v.url;a.rel='noopener noreferrer';a.referrerPolicy='no-referrer'
  a.target='_blank'
  add(card,'small',fmt(v.at)+(late(v)?' · Kapanıştan sonra eklendi':' · Kapanış öncesi kaydedildi'))
  add(card,'p',v.note)
  if(v.lean&&!late(v))add(card,'small','Metinden çıkarılan tercih · '+v.lean)
 }
}
function showPress(w){
 const snap=health?.media?.[w.id]||w.mediaArchive,filter=$('pressFilter'),box=$('pressRows')
 const list=w.games.map((g,i)=>{
  const sources=pressSources(w,g,snap),p=pressEstimate(sources)
  const type=!p?'empty':new Set(sources.flatMap(s=>s.votes)).size===1?'agree':'split'
  return {i,g,sources,p,type}
 })
 const n=list.filter(r=>r.p).length,closed=Date.parse(w.close)<=Date.now()
 let note=n+' / '+list.length+' maçta en az iki yayın'
 if(snap?.checked&&snap.close===w.close)note+=' · '+(closed?'Kapanış öncesi kayıt':'Son kontrol')+' '+fmt(snap.checked)
 if(!n)note=closed?'Bu program için yeterli kapanış öncesi yayın kaydı yok.':'Yeterli sayıda doğrulanmış yayın henüz bulunamadı.'
 const one=list.filter(r=>r.sources.length===1).length
 if(one)note+=' · '+one+' maçta tek yayın var. Yüzde için en az iki yayın gerekir.'
 if(health?.mediaError&&!closed)note+=' · Son medya taraması tamamlanamadı.'
 if(snap?.errors?.length&&!closed){
  const hosts=snap.errors.filter(v=>v.includes('.'))
  note+=' · '+(hosts.length?'Erişilemeyen kaynaklar · '+hosts.join(', '):'Bazı kaynaklar okunamadı.')
 }
 const coverage=list.filter(r=>newsFor(w,r.g).length).length
 if(!n)note=note.replace('Yeterli sayıda doğrulanmış yayın henüz bulunamadı.','Açık skor tahminleri yetersiz.')
 if(coverage)note=coverage+' maçta haber var · '+note
 if(!closed&&health?.review?.checked)note+=' · Haber taraması '+fmt(health.review.checked)
 if(!closed&&health?.review?.errors?.length)note+=' · Erişilemeyen haber siteleri · '+health.review.errors.join(', ')
 if(!closed&&health?.reviewError)note+=' · Haber taraması tamamlanamadı.'
 $('pressStatus').textContent=note
 function render(){
  box.replaceChildren()
  for(const {i,g,sources,p,type} of list){
   const news=newsFor(w,g)
   if(filter.value==='news'?!news.length:(filter.value!=='all'&&filter.value!==type))continue
   const item=add(box,'details','','pressRow'),title=add(item,'summary','')
   add(title,'span',String(i+1).padStart(2,'0'),'num')
   const fixture=add(title,'span',g.home+' – '+g.away,'pressFixture')
   const country=snap?.entries?.[g.id]?.country
   const label=type==='agree'?'Ortak görüş':type==='split'?'Farklı görüşler':sources.length?'İkinci tahmin eksik':'Açık tahmin yok'
   add(fixture,'small',[country,news.length?news.length+' haber':'',sources.length?sources.length+' tahmin kaynağı':'',label].filter(Boolean).join(' · '))
   for(const [j,mark] of ['1','X','2'].entries()){
    const lead=p&&Math.abs(p[j]-Math.max(...p))<1e-8
    const cell=add(title,'span','','pressOdd'+(lead?' pressLead':''))
    add(cell,'b',mark);add(cell,'span',p?pct(p[j]).replace(/,0$/,''):'—')
   }
   const info=add(item,'div','','pressEvidence')
   for(const v of sources){
    const line=add(info,'div','','pressLink')
    const a=add(line,'a',v.source)
    a.href=v.url;a.target='_blank';a.rel='noopener noreferrer'
    const picks=v.votes.map((mark,j)=>v.scores?.[j]?v.scores[j]+' ('+mark+')':mark)
    add(line,'strong',picks.join(' / '))
    add(line,'span',fmt(v.at)+(snap.checked!==v.seen?' · Önceki tarama':''))
   }
   newsPanel(info,news,w)
   if(!p&&!news.length)add(info,'p',!country&&snap?'Bu turnuva için doğrulanmış yerel kaynak tanımlı değil.':closed?'Kapanıştan önce yeterli veri kaydedilmedi.':sources.length?'Tek yayın bulundu. İkinci bir bağımsız tahmin bekleniyor.':'Takımlar ve maç tarihiyle eşleşen açık bir 1/X/2 veya skor tahmini henüz doğrulanamadı.')
  }
  if(!box.children.length)add(box,'div','Bu filtreye uygun maç yok.','pressEmpty')
 }
 filter.value='all';filter.onchange=render;render()
}

// Local copies only. A draft can be incomplete. A saved list must be playable at save time.
const ticketKey='onbes.slips.v1'
const draftKey=w=>'onbes.draft.v1.'+w.id
function ticketIdentity(w){
 return JSON.stringify([w.id,w.close,w.games.map(g=>[g.id,g.time,g.home,g.away])])
}
function draftFor(w){
 const tip=$('draftTip')
 tip.textContent='Elle yaptığınız seçimler bu cihazda saklanır.'
 try{
  const entry=JSON.parse(localStorage.getItem(draftKey(w)))
  if(!entry)return null
  if(entry.identity!==ticketIdentity(w)){
   tip.textContent='Program değiştiği için önceki taslak uygulanmadı.'
   return null
  }
  if(!Array.isArray(entry.marks)||!reviewSummary(entry.marks.map(v=>v==='-'?'1':v)))throw Error()
  tip.textContent='Bu cihazdaki taslak geri yüklendi.'
  return entry.marks
 }catch{tip.textContent='Cihazdaki taslak okunamadı.';return null}
}
function storeDraft(w,marks){
 if(!w)return
 try{
  if(marks)localStorage.setItem(draftKey(w),JSON.stringify({identity:ticketIdentity(w),marks}))
  else localStorage.removeItem(draftKey(w))
  $('draftTip').textContent=marks?'Taslak bu cihazda saklandı.':'Taslak temizlendi.'
 }catch{$('draftTip').textContent='Taslak kaydedilemedi. Cihaz depolamasını kontrol edin.'}
}
function readTickets(){
 const tickets=JSON.parse(localStorage.getItem(ticketKey)||'[]')
 if(!Array.isArray(tickets))throw Error()
 return tickets
}
function saveTicket(id){
 const data=reviewButtons.get(id),button=$(id+'Keep')
 if(!data||!reviewAllowed(data.w,health,Date.now())){button.textContent='Program kapandı';button.disabled=true;return}
 try{
  const tickets=readTickets(),{w,marks,source}=data,identity=ticketIdentity(w)
  if(tickets.some(t=>t?.identity===identity&&t.marks?.join(' ')===marks.join(' '))){
   button.textContent='Zaten kayıtlı'
  }else{
   tickets.unshift({identity,week:w.id,at:new Date().toISOString(),source,marks})
   localStorage.setItem(ticketKey,JSON.stringify(tickets))
   button.textContent='Kaydedildi ✓'
  }
 }catch{button.textContent='Kaydedilemedi'}
}
function renderTickets(){
 const box=$('savedRows')
 box.replaceChildren()
 let tickets
 try{tickets=readTickets()}catch{add(box,'p','Kayıtlar okunamadı. Tarayıcı depolamasını kontrol edin.');return}
 if(!tickets.length)add(box,'p','Henüz kupon yok. Açık programda Tümü, Kupon Hesapla veya Bakiyeli Kupon bölümünden “Kuponu kaydet”i seçin.')
 for(const t of tickets){
  const card=add(box,'details','','savedCard')
  const heading=add(card,'summary','')
  const remove=add(card,'button','Kaydı sil','deleteTicket')
  remove.type='button'
  remove.onclick=()=>{
   if(!confirm('Bu kupon bu cihazdan silinsin mi?'))return
   try{
    const fresh=readTickets()
    const idx=fresh.findIndex(item=>JSON.stringify(item)===JSON.stringify(t))
    if(idx>=0){fresh.splice(idx,1);localStorage.setItem(ticketKey,JSON.stringify(fresh))}
    renderTickets()
   }catch{remove.textContent='Silinemedi'}
  }
  const w=archive.find(item=>item.id===t?.week),summary=reviewSummary(t?.marks)
  if(!w||!summary||typeof t.source!=='string'||ticketIdentity(w)!==t.identity||!(Date.parse(t.at)<Date.parse(w.close))){
   heading.textContent='Program eşleşmedi · Değerlendirme yapılamıyor'
   continue
  }
  add(heading,'b',w.name+' · '+t.source.replace('Bakiyeli Kupon · ','Bakiyeli Kupon · Hedef '))
  add(heading,'small',fmt(t.at)+' · '+reviewPrice(summary))
  const closed=Date.now()>=Date.parse(w.close)
  let hits=0,total=0,skip=0
  const list=add(card,'div','','savedGames')
  card.append(remove)
  w.games.forEach((g,i)=>{
   const mark=t.marks[i]
   const row=add(list,'div','','savedMatch')
   add(row,'span',(i+1)+'. '+g.home+' – '+g.away)
   add(row,'b',mark)
   if(!closed)return
   // A saved choice is scorable even if the model itself had no single pick.
   const a=assess(g,w.close,true)
   if(a.code){
    total++
    const hit=mark.includes(a.code)
    if(hit)hits++
    add(row,'small',g.score.join('–')+' · '+(hit?'Doğru':'Yanlış'),hit?'win':'lost')
   }else{
    if(a.kind==='skip')skip++
    add(row,'small',(a.provisional?g.score.join('–')+' · ':'')+a.label)
   }
  })
  add(heading,'strong',closed?(total?hits+' / '+total+' doğru · ':'')+(15-total-skip)+' bekleyen · '+skip+' hariç':'Sonuçlar bekleniyor')
 }
}

// Read-only comparison of archived, timestamped choices. No live market or device cache.
function comparisonPick(values){
 if(!values)return null
 const max=Math.max(...values)
 const leaders=values.map((v,i)=>max-v<1e-10?i:-1).filter(i=>i>=0)
 return leaders.length===1?'1X2'[leaders[0]]:'='
}
function archiveShare(w,g,platform){
 const m=w.marketArchive,rec=m?.sources?.[platform]
 if(!rec||m.roundId!==w.id||m.close!==w.close||
    JSON.stringify(m.fixtures?.[g.id])!==JSON.stringify([g.time,g.home,g.away]))return null
 const at=rec.times?.[g.id]??rec.at,origin=rec.origins?.[g.id]??rec.source
 if(origin!=='SporTotoHedef15'&&!(platform==='Oley'&&origin==='Oley · Elle girilen veri'))return null
 const values=rec.games?.[g.id]
 return Date.parse(at)<Date.parse(w.close)&&shareOK(values)?values:null
}
function seasonOf(w){
 const d=new Date(Date.parse(w.close)+10800000)
 return d.getUTCFullYear()-Number(d.getUTCMonth()<6)
}
function comparisonRows(weeks,media,now){
 const rows=[]
 for(const w of weeks){
  const end=Date.parse(w.close)
  if(!(end<=now))continue
  const snapshot=w.mediaArchive||media?.[w.id]
  for(const [i,g] of w.games.entries()){
   const code=assess(g,w.close,true).code
   if(!code||!(end<=Date.parse(g.time)&&Date.parse(g.time)<=now))continue
   const editions=Date.parse(snapshot?.checked)<end?pressSources(w,g,snapshot).filter(v=>Date.parse(v.seen)<=Date.parse(snapshot.checked)):[]
   const choices={
    model:comparisonPick(validP(g.p)&&Date.parse(g.computedAt)<end?g.p:null),
    press:comparisonPick(pressEstimate(editions))
   }
   for(const site of marketSites)choices[site]=comparisonPick(archiveShare(w,g,site))
   rows.push({w,g,i,code,choices})
  }
 }
 return rows
}
function compareSources(rows,ids,common){
 const has=(r,id)=>['1','X','2'].includes(r.choices[id])
 const overlap=rows.filter(r=>ids.every(id=>has(r,id)))
 const included=common?overlap:rows.filter(r=>ids.some(id=>has(r,id)))
 const stats=ids.map(id=>{
  const counted=included.filter(r=>has(r,id))
  const hit=counted.filter(r=>r.choices[id]===r.code).length
  const draws=counted.filter(r=>r.code==='X')
  const ties=rows.filter(r=>r.choices[id]==='=').length
  const missing=rows.filter(r=>r.choices[id]==null).length
  return {id,hit,total:counted.length,ties,missing,draws:draws.length,
   drawHits:draws.filter(r=>r.choices[id]==='X').length}
 })
 return {included,stats,overlap:overlap.length}
}
function renderComparison(){
 const period=$('perfPeriod'),scope=$('perfScope'),box=$('perfRows')
 const closed=archive.filter(w=>Date.parse(w.close)<=Date.now())
 const lastPeriod=period.value
 period.replaceChildren(new Option('Tüm arşiv','all'))
 for(const y of new Set(closed.map(seasonOf)))period.add(new Option(y+' / '+(y+1)+' sezonu','s'+y))
 for(const w of closed)period.add(new Option(w.name+' · '+fmt(w.close).split(' ')[0],'w'+w.id))
 if([...period.options].some(o=>o.value===lastPeriod))period.value=lastPeriod
 const names={model:'On Beş',press:'Medya'}
 const name=id=>names[id]||id
 function render(){
  box.replaceChildren()
  const weeks=closed.filter(w=>period.value==='all'||period.value==='w'+w.id||period.value==='s'+seasonOf(w))
  const rows=comparisonRows(weeks,health?.media,Date.now())
  const available=['model',...marketSites,'press'].filter(id=>id==='model'||rows.some(r=>r.choices[id]!=null))
  const selected=scope.value
  scope.replaceChildren(new Option('Tüm kaynaklar','all'))
  if(available.some(id=>marketSites.includes(id)))scope.add(new Option('On Beş ve piyasa','market'))
  for(const id of available.slice(1))scope.add(new Option('On Beş ve '+name(id),id))
  if([...scope.options].some(o=>o.value===selected))scope.value=selected
  const ids=scope.value==='all'?available:scope.value==='market'?available.filter(id=>id!=='press'):['model',scope.value]
  const common=$('perfCommon').getAttribute('aria-pressed')==='true'
  const {included,stats,overlap}=compareSources(rows,ids,common)
  $('perfCount').textContent=rows.length+' kesinleşmiş maç'
  $('perfCoverage').textContent=ids.length<2?'Tek kaynak':overlap+' ortak maç'
  const tips=[]
  if(!rows.length)tips.push(archive.length?'Bu dönemde doğrulanan normal süre sonucu yok.':'Arşiv verileri bekleniyor.')
  else{
   if(!available.includes('press'))tips.push('Bu dönemde sonuçlanmış maçlar için yeterli medya kaydı yok.')
   if(!available.some(x=>marketSites.includes(x)))tips.push('Bu dönemde kullanılabilir piyasa kaydı yok.')
   if(common&&ids.length>1&&!overlap)tips.push('Ortak maç yok. Kaynak bazında görünümü veya iki kaynağı seçin.')
   if(common&&ids.length>1&&overlap)tips.push('Seçilen kaynakların her birinde tek bir ilk tercih bulunan '+overlap+' maç karşılaştırıldı.')
   if(!common)tips.push('Her kaynak kendi geçerli tercihleriyle ölçülür. Maç sayıları farklı olabilir.')
   if(stats.some(a=>a.total>0&&a.total<30))tips.push('Az sayıda maçtan kalıcı üstünlük çıkarılamaz.')
  }
  $('perfNote').textContent=tips.join(' ')
  if(!rows.length)return
  const head=add(box,'div','','cmpLine cmpHead')
  for(const label of ['Kaynak','Doğru / Maç','İsabet'])add(head,'span',label)
  for(const a of stats){
   const row=add(box,'div','','cmpRow')
   const line=add(row,'div','','cmpLine')
   add(line,'b',name(a.id))
   add(line,'span',a.total?a.hit+' / '+a.total:'—')
   add(line,'strong',a.total?pct(a.hit/a.total):'—')
   const track=add(row,'div','','cmpTrack')
   add(track,'div','',a.id==='model'?'primary':a.id==='press'?'press':'').style.width=(a.total?100*a.hit/a.total:0)+'%'
   add(row,'small','Beraberlik isabeti '+(a.draws?a.drawHits+'/'+a.draws:'—')+' · '+a.ties+' eşit · '+a.missing+' eksik')
  }
  const legend=add(box,'details','','cmpMore')
  add(legend,'summary','Hesaplama ve kapsam')
  add(legend,'p','İsabet, doğru ilk tercih sayısının değerlendirilen maç sayısına oranıdır. Beraberlik isabeti, berabere biten maçların kaçında X seçildiğini gösterir.')
  add(legend,'p','Eşit ve eksik sayıları dönemdeki tüm kesinleşmiş maçları kapsar. Eşit liderler, eksik kayıtlar, özel kararlar ve onay bekleyen skorlar isabete girmez. Sezon 1 Temmuz’da başlar.')
  add(legend,'p','On Beş için kapanıştan önce kaydedilen ana tahmin, piyasa için platformun son kayıtlı kullanıcı tercihi, medya için en az iki yayının ortak dağılımı kullanılır. Her yayın bir oy ağırlığındadır. Piyasa ve medya tahmin motorunu etkilemez.')
  const detail=add(box,'details','','cmpMore')
  add(detail,'summary','Maçları incele · '+included.length+' maç')
  const games=add(detail,'div','')
  detail.ontoggle=()=>{
   if(!detail.open||games.childElementCount)return
   for(const r of included){
    const item=add(games,'div','','cmpGame')
    add(item,'small',r.w.name+' · '+(r.i+1)+'. maç')
    add(item,'b',r.g.home+' – '+r.g.away+'  ·  '+r.g.score.join('–')+' ('+r.code+')')
    const tags=add(item,'div','','cmpTags')
    for(const id of ids){
     const choice=r.choices[id],hit=choice===r.code,missing=choice==null||choice==='='
     add(tags,'span',name(id)+' '+(choice==='='?'Eşit':choice||'—')+(missing?'':hit?' ✓':' ✕'),missing?'':hit?'correct':'wrong')
    }
   }
  }
 }
 period.onchange=scope.onchange=render
 for(const id of ['perfCommon','perfEach'])$(id).onclick=()=>{
  for(const key of ['perfCommon','perfEach'])$(key).setAttribute('aria-pressed',String(key===id))
  render()
 }
 render()
}

const viewTabs=[$('allTab'),$('couponTab'),$('budgetTab'),$('marketTab'),$('mediaTab'),$('resultsTab'),$('perfTab'),$('savedTab')]
function selectView(active){
 for(const tab of viewTabs){
  const selected=tab===active
  tab.setAttribute('aria-selected',String(selected))
  tab.tabIndex=selected?0:-1
  $(tab.getAttribute('aria-controls')).hidden=!selected
 }
 const performanceView=active===$('perfTab')
 if(performanceView)renderComparison()
 const saved=active===$('savedTab')
 if(saved)renderTickets()
 const results=active===$('resultsTab')
 for(const id of ['forecastHero','forecastTools','health'])$(id).hidden=results||saved||performanceView
 if(results){
  renderReport()
 }else{
  $('scoreHero').hidden=true
  $('scoreTools').hidden=true
 }
 $('copy').parentElement.hidden=active!==$('allTab')
 if(active===$('marketTab'))checkMarket()
 for(const id of ['modelLine','summary','notice'])$(id).hidden=results||saved||performanceView||active===$('marketTab')||active===$('mediaTab')
}
for(const tab of viewTabs){
 tab.onclick=()=>selectView(tab)
 tab.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return
  e.preventDefault()
  const next=e.key==='Home'?viewTabs[0]:e.key==='End'?viewTabs[viewTabs.length-1]:viewTabs[(viewTabs.indexOf(tab)+(e.key==='ArrowRight'?1:-1)+viewTabs.length)%viewTabs.length]
  selectView(next);next.focus()
 }
}
function optionalTool(init,panel){
 function failed(error){
  console.error(panel,error)
  $(panel).textContent='Bu hesaplayıcı başlatılamadı. Maçları Tümü sekmesinde görebilirsiniz.'
 }
 try{
  const setWeek=init()
  return week=>{try{setWeek(week)}catch(e){failed(e)}}
 }catch(e){failed(e);return ()=>{}}
}
function show(w){
 try{showPress(w)}catch(err){$('pressRows').replaceChildren();$('pressStatus').textContent='Yayınlar görüntülenemiyor.';console.error(err)}
 statusLine(w)
 try{marketSetup(w)}catch{
  $('marketCards').replaceChildren()
  $('marketStatus').textContent='Piyasa verisi görüntülenemiyor.'
 }
 clearInterval(timer)
 $('rows').replaceChildren()
 $('badge').textContent='SPOR TOTO · '+w.name
 $('dates').textContent='Kapanış · '+fmt(w.close)
 const picks=[]
 let correct=0,scored=0,warnings=0
 const reference=Math.min(Date.now(),Date.parse(w.close))
 const today=new Date(reference+10800000).toISOString().slice(0,10)
 w.games.forEach((g,i)=>{
 const p=g.p,c=pick(p),ordered=p?[...p].sort((a,b)=>b-a):[]
 const near=!!p&&ordered[0]-ordered[1]<.1
 const stale=g.dataThrough&&(Date.parse(today)-Date.parse(g.dataThrough))>=7*86400000
 const warning=stale||g.cached||['conflict','offline'].includes(g.audit?.status)
 if(warning)warnings++
 picks.push(c)
 const match=add($('rows'),'details','','match')
 const r=add(match,'summary','','grid')
 add(r,'span',String(i+1).padStart(2,'0'),'num')
 const teams=add(r,'div','','teams')
 add(teams,'span',g.home,'team');add(teams,'span',' – ','sep');add(teams,'span',g.away,'team')
 add(teams,'span',fmt(g.time)+(resultText(g)?' · '+resultText(g):'')+' · '+(g.source||'Seçim yok'),'info')
 if(c){
   const band=ordered[0]>=.6?'Yüksek':ordered[0]>=.45?'Orta':'Düşük'
   add(teams,'span',band+' güven','flag')
   if(near)add(teams,'span','Yakın seçim','flag warn')
   if(Date.now()>=Date.parse(w.close)){
    const verdict=assess(g,w.close)
    if(['hit','miss'].includes(verdict.kind)){
     scored++;correct+=Number(verdict.kind==='hit')
     add(teams,'span',verdict.label,verdict.kind==='hit'?'flag':'flag warn')
    }
   }
 }
 if(g.audit?.status==='snapshot'&&!warning)add(teams,'span','Kayıtlı skorlar · '+day(g.dataThrough),'flag')
 if(warning)add(teams,'span',g.cached?'Önceki hesap':g.audit?.status==='conflict'?'Skor kaynakları uyuşmuyor':stale?'Son lig skoru · '+day(g.dataThrough):'Ek kaynak çevrimdışı','flag warn')
 Array.from('1X2').forEach((k,j)=>add(r,'span',odds(g,j),c===k?'pill on':'pill'))
 add(r,'span','＋','plus')
 const body=add(match,'div','','inside')
 if(c)add(body,'strong','Seçim '+c+' · Sürpriz riski '+pct(1-ordered[0])+' · İlk iki seçenek arası '+((ordered[0]-ordered[1])*100).toFixed(1).replace('.',',')+' puan')
 else add(body,'strong',p?'Eşit olasılık, tek seçim yok.':'Bu maç için yeterli veri bulunamadı.')
 if(g.reason)add(body,'p',g.reason,'warn')
 if(g.venueNote)add(body,'p',g.venueNote+'. İlgili lig verileriyle iki takımın saha sırası değiştirilerek iki hesap yapıldı. 1 ve 2 aynı takım sırasına çevrilip ortalamaları alındı. Yalnızca normal süre değerlendirilir.','cupInfo')
 if(g.computedAt)add(body,'p','Tahmin zamanı · '+fmt(g.computedAt))
 if(g.resultKind==='special')add(body,'p','Özel karar kodu normal süre sonucu sayılmaz.')
 insight(body,g)
 if(g.models){
   const tr=table(body,['Model','1','X','2','Seçim'])
   for(const [id,label] of Object.entries({...names,BaseV3:'V3',...trialNames})){
     if(id===g.engine)continue
     const q=id==='main'?p:g.models[id]
     if(validP(q))tr([id==='main'&&g.engine==='Form35'?'Ana · Form 3.5':label,...q.map(pct),pick(q)||'—'])
   }
   add(body,'p','Karşılaştırma modelleri ana seçimi değiştirmez.')
 }
 if(g.dataThrough)add(body,'p',({E0:'Premier League',E1:'Championship',P1:'Portekiz Liga Portugal',SP1:'İspanya La Liga',I1:'İtalya Serie A',T1:'Türkiye Süper Lig'}[g.league]||g.league)+' · Ligde son skor '+day(g.dataThrough)+(g.sample?' · Ev sahibi '+g.sample[0]+', deplasman '+g.sample[1]+' geçmiş maç':''))
 if(g.audit?.added)add(body,'p','Ana veri '+day(g.audit.primaryThrough)+(g.audit.status==='snapshot'?' · Football-Data kaydından ':' · Football-Data ile ')+g.audit.added+' ek maç sonucu kullanıldı.')
 if(g.audit?.status==='snapshot')add(body,'p','Yeni skorlar çevrimiçi doğrulanamadı. Aynı sezonun daha önce doğrulanan skorları kullanıldı.')
 if(g.audit?.status==='conflict')add(body,'p','Kaynaklar uyuşmadığı için ek skorlar alınmadı.')
 if(g.audit?.status==='offline')add(body,'p','Ek kaynağa ulaşılamadı.')
 if(g.cached)add(body,'p','Yeni veri doğrulanamadı. Son geçerli hesap korundu.')
 if(stale)add(body,'p','Son lig skoru en az yedi gün önce kaydedilmiş.','warn')
 })
 $('notice').textContent=warnings?warnings+' maçta veri güncelliğini kontrol edin. Ayrıntılar için maç satırını açın.':''
 const n=picks.filter(Boolean).length
 $('summary').textContent=n+' / 15 tahmin'+(scored?' · '+correct+' / '+scored+' doğru':'')
 const btn=$('copy')
 btn.textContent='15 tahmini kopyala'
 setReview('rvMain',w,picks,'Ana tahminler')
 let shownClosed=false,shownStale=false
 function tick(){
 const s=Math.ceil((Date.parse(w.close)-Date.now())/1000)
 $('clock').textContent=s<=0?'Program kapandı · Tahminler sabitlendi':'Kalan süre · '+Math.floor(s/3600)+' sa '+Math.floor(s%3600/60)+' dk '+s%60+' sn'
 btn.disabled=s<=0||n!==15||offline()
 if(s<=0&&!shownClosed){
  expireReview()
  for(const id of ['rvManual','rvBudget'])reviewState(id,false,'Program kapandı. Liste kullanılamıyor.')
 }
 if(s<=0&&window.updateClosedPlan)window.updateClosedPlan()
 if(s<=0&&!shownClosed){
  shownClosed=true
  if(archive.includes(w)&&!reports.some(x=>x.w.id===w.id))prepareReports()
  statusLine(w)
  if(marketContext?.active)marketSetup(w)
 }
 if(health?.checkedAt&&Date.now()-Date.parse(health.checkedAt)>7200000&&!shownStale){shownStale=true;statusLine(w)}
 }
 tick();timer=setInterval(tick,1000)
 try{drawList(w)}catch(e){$('drawBox').hidden=true;console.error(e)}
 setCouponWeek(w)
 useBudgetWeek(w)
 btn.onclick=async()=>{if(Date.now()>=Date.parse(w.close)||offline())return;try{await navigator.clipboard.writeText(picks.join(' '));btn.textContent='Kopyalandı ✓'}catch{prompt('Tahminler',picks.join(' '))}}
}
async function loadJson(name){
 const abort=new AbortController()
 const timer=setTimeout(()=>abort.abort(),8000)
 try{
  const res=await fetch(name,{cache:'no-store',signal:abort.signal})
  if(!res.ok)throw Error('Yükleme hatası')
  return await res.json()
 }finally{clearTimeout(timer)}
}
async function loadRelease(){
 const block=document.getElementById('release')
 if(block){
  try{
   const pair=JSON.parse(block.textContent)
   if(pair[0][0].id===pair[1].roundId&&pair[1].version==='4.6.0')return pair
  }catch(e){console.error(e)}
 }
 return Promise.all([loadJson('program.json'),loadJson('status.json').catch(()=>null)])
}
loadRelease().then(([data,info])=>{
 if(!Array.isArray(data)||!data.length||data.some(w=>w.games?.length!==15))throw Error('Geçersiz program')
 health=info?.roundId===data[0].id?info:null
 for(const w of data)for(const g of w.games)if(!validP(g.p)){g.p=null;g.models=null}
 data.forEach((w,i)=>add($('weeks'),'option',w.name+' · '+fmt(w.close).split(' ')[0]).value=i)
 $('weeks').onchange=()=>{
  const w=data[$('weeks').value]
  show(w)
  resultWeek=reports.find(r=>r.w.id===w.id)||reports[0]||null
  updateResultLink(resultWeek)
 }
 archive=data
 show(data[0])
 const plain=document.getElementById('plain')
 if(plain)plain.hidden=true
 try{prepareReports()}catch(e){console.error(e)}
 if(!$('perfPanel').hidden)renderComparison()
 try{renderPerformance(data)}catch(e){console.error(e)}
}).catch(error=>{
 console.error('Program yüklenemedi',error)
 $('perfNote').textContent='Arşiv alınamadı. Sayfayı yenileyin.'
 $('dates').textContent='Program yüklenemedi. Sayfayı yenileyin.'
 $('pressStatus').textContent='Program yüklenemedi.'
 $('marketStatus').textContent='Program yüklenemediği için eşleştirme yapılamadı.'
})

// This list is local. A fixed external link never carries picks or account data.
function reviewSummary(marks){
 if(!Array.isArray(marks)||marks.length!==15||!Array.from(marks).every(m=>typeof m==='string'&&['1','X','2','1X','12','X2','1X2'].includes(m)))return null
 const counts=[1,2,3].map(n=>marks.filter(m=>m.length===n).length)
 try{return {...couponPrice(...counts),counts}}catch{return null}
}
function reviewAllowed(w,info,now){
 return !!w&&info?.roundId===w.id&&info.version==='4.6.0'&&['ok','partial','cached'].includes(info.mode)&&
  Number.isFinite(Date.parse(w.close))&&now<Date.parse(w.close)&&w.games?.length===15
}
const reviewButtons=new Map()
let reviewActive=null
function reviewState(id,ready,message){
 const keep=$(id+'Keep')
 if(keep){
  keep.hidden=!ready;keep.disabled=!ready
  keep.textContent='Kuponu kaydet'
  keep.onclick=ready?()=>saveTicket(id):null
 }
 const button=$(id),hint=$(id+'Hint')
 if(!button)return
 button.hidden=!ready&&!hint
 button.disabled=!ready
 if(!ready)button.onclick=null
 if(hint)hint.textContent=message
}
function setReview(id,w,marks,source,missing=''){
 const summary=reviewSummary(marks)
 const allowed=reviewAllowed(w,health,Date.now())
 if(!summary||!allowed){
  reviewButtons.delete(id)
  reviewState(id,false,allowed?missing:'Liste yalnızca doğrulanmış açık programda kullanılabilir.')
  return
 }
 const data={w,marks:marks.slice(),source,summary}
 const last=reviewButtons.get(id)
 data.done=last&&last.w===w&&last.source===source&&last.marks.join(' ')===marks.join(' ')?last.done:new Set()
 reviewButtons.set(id,data)
 reviewState(id,true,source+' · '+reviewPrice(summary))
 $(id).onclick=()=>openReview(data)
}
function reviewPrice(summary){
 return summary.columns.toLocaleString('tr-TR')+' kolon · '+summary.total.toLocaleString('tr-TR')+' TL'
}
function expireReview(){
 for(const [id,data] of reviewButtons)if(!reviewAllowed(data.w,health,Date.now()))setReview(id,data.w,null,'')
 if(reviewActive&&!reviewAllowed(reviewActive.w,health,Date.now())){
  $('rvOpen').removeAttribute('href')
  $('rvOpen').setAttribute('aria-disabled','true')
  $('rvSave').disabled=true
  $('rvNote').textContent='Program kapandı veya doğrulanamadı. Bu listeyi kullanmayın.'
 }
}
function openReview(data){
 if(!reviewAllowed(data.w,health,Date.now())){expireReview();return}
 reviewActive=data
 const {w,marks,done,source,summary}=data,dialog=$('review'),list=$('rvList')
 const price=reviewPrice(summary)
 const caption=w.name+' · Kapanış '+fmt(w.close)
 $('rvWeek').textContent=caption
 $('rvInfo').textContent=source+' · '+price
 $('rvNote').textContent=Date.now()-Date.parse(health.checkedAt)>7200000?'Son kontrol iki saatten eski. Bilyoner’de programı ve kapanış saatini doğrulayın.':''
 const link=$('rvOpen')
 link.href='https://www.bilyoner.com/'
 link.removeAttribute('aria-disabled')
 link.onclick=e=>{
  if(!reviewAllowed(w,health,Date.now())){e.preventDefault();expireReview()}
 }
 const saved=[caption,source+' · '+price,'Kontrol listesi · Bahis gönderilmedi.','']
 list.replaceChildren()
 function updateDone(){
  $('rvProgress').textContent=done.size+' / 15 kontrol edildi'
  $('rvMeter').value=done.size
  $('rvReset').disabled=done.size===0
 }
 w.games.forEach((g,i)=>{
  const title=g.home+' – '+g.away,num=String(i+1).padStart(2,'0')
  const row=add(list,'label','','reviewRow')
  const item=document.createElement('input')
  item.type='checkbox';item.checked=done.has(i)
  item.setAttribute('aria-label',num+' '+title+' · '+marks[i].split('').join(', ')+' · Kontrol ettim')
  row.append(item)
  add(row,'span',num,'num');add(row,'strong',title)
  const cells=add(row,'span','')
  for(const mark of '1X2')add(cells,'i',mark,marks[i].includes(mark)?'chosen':'')
  row.classList.toggle('checked',item.checked)
  item.onchange=()=>{
   if(item.checked)done.add(i);else done.delete(i)
   row.classList.toggle('checked',item.checked);updateDone()
  }
  saved.push(num+'. '+title+' · '+marks[i].split('').join(' / '))
 })
 updateDone()
 $('rvReset').onclick=()=>{
  done.clear()
  list.querySelectorAll('input').forEach(b=>{b.checked=false;b.parentElement.classList.remove('checked')})
  updateDone()
 }
 $('rvSave').disabled=false
 $('rvSave').onclick=()=>{
  if(!reviewAllowed(w,health,Date.now())){expireReview();return}
  const file=new Blob(['\ufeff'+saved.join('\r\n')],{type:'text/plain;charset=utf-8'})
  const a=document.createElement('a')
  a.href=URL.createObjectURL(file);a.download='On-Bes-'+w.id+'-kontrol.txt'
  document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 }
 function close(){
  if(dialog.open&&typeof dialog.close==='function')dialog.close()
  dialog.removeAttribute('open')
  document.body.classList.remove('reviewOpen')
  reviewActive=null
 }
 $('rvClose').onclick=close
 dialog.onclose=()=>{document.body.classList.remove('reviewOpen');reviewActive=null}
 if(typeof dialog.showModal==='function')dialog.showModal()
 else{dialog.setAttribute('open','');dialog.style.cssText='position:fixed;inset:0;z-index:1200'}
 document.body.classList.add('reviewOpen')
 dialog.scrollTop=list.scrollTop=0
}
window.addEventListener('pageshow',expireReview)
document.addEventListener('visibilitychange',expireReview)

// Full-cover pricing only. These selections never modify the prediction data.
const MAX_COLUMNS=2500
const COLUMN_TL=10
function couponPrice(s,d,t){
 if(![s,d,t].every(n=>Number.isInteger(n)&&n>=0)||s+d+t!==15)throw RangeError('Geçersiz maç dağılımı')
 const columns=2**d*3**t
 if(columns>MAX_COLUMNS)throw RangeError('Bir kupon en fazla 2.500 kolon olabilir.')
 return {columns,total:columns*COLUMN_TL}
}
// The same list drives both selectors and the price table.
function distributions(){
 const list=[]
 for(let s=15;s>=0;s--)for(let d=0;d<=15-s;d++){
  const t=15-s-d
  if(2**d*3**t<=MAX_COLUMNS)list.push({s,d,t,...couponPrice(s,d,t)})
 }
 return list.sort((a,b)=>a.columns-b.columns)
}
const optionsByCost=distributions()
function quickSelections(week,price){
 if(!week||week.games.length!==15||!week.games.every(g=>validP(g.p)))return null
 return planCoupon(week.games,price.total,{},price.columns).rows.map(row=>row.marks)
}
function initCoupon(){
 let quickMarks=null
 const money=n=>n.toLocaleString('tr-TR')+' TL'
 const number=n=>n.toLocaleString('tr-TR')
 const single=$('singles'),double=$('doubles'),triple=$('triples')
 let manual=false, week=null, marks=Array(15).fill('-')
 const values=['-','1','X','2','1X','12','X2','1X2']
 function choices(el,numbers,selected){
  el.replaceChildren()
  for(const n of [...new Set(numbers)].sort((a,b)=>a-b))el.add(new Option(n,n))
  el.value=String(selected)
  el.disabled=el.options.length===1
 }
 for(const n of new Set(optionsByCost.map(r=>r.s).sort((a,b)=>b-a)))single.add(new Option(n,n))
 for(const p of optionsByCost){
  const row=add($('priceRows'),'tr','')
  for(const x of [p.s,p.d,p.t,number(p.columns),money(p.total)])add(row,'td',x)
 }
 function totals(){
  const counts=[1,2,3].map(size=>marks.filter(x=>x.length===size).length)
  const [s,d,t]=manual?counts:[+single.value,+double.value,+triple.value]
  const {columns,total}=couponPrice(s,d,t)
  $('columns').textContent=number(columns)
  $('cost').textContent=money(total)
  $('breakdown').textContent=s+' tekli · '+d+' çiftli · '+t+' üçlü'
  $('mathLine').textContent=number(columns)+' kolon × '+COLUMN_TL+' TL = '+money(total)
  $('columnMeter').value=columns
  $('columnUsage').textContent=number(columns)+' / '+number(MAX_COLUMNS)+' kolon'
  let restricted=false
  if(manual){
   $('gameList').querySelectorAll('select').forEach((sel,i)=>{
    for(const opt of sel.options){
     opt.disabled=columns/marks[i].length*opt.value.length>MAX_COLUMNS
     if(opt.disabled)restricted=true
    }
   })
  }
  if(manual){
   const missing=marks.filter(m=>m==='-').length
   setReview('rvManual',week,marks,'Maç maç seç',missing+' maç için seçim yapın.')
  }else{
   quickMarks=quickSelections(week,{columns,total})
   $('applyCounts').disabled=!quickMarks
   setReview('rvManual',week,quickMarks,'Hızlı hesap','Eksik tahmin var. Maç maç seç bölümünde seçimlerinizi tamamlayın.')
  }
  $('limitText').textContent=restricted?'2.500 kolonu aşan tercihler kapalı. Yeni seçim için başka bir maçın seçeneklerini azaltabilirsiniz.':''
 }
 function quick(){
  const rows=optionsByCost.filter(r=>r.s===+single.value)
  const best=rows[rows.length-1]
  choices(double,rows.map(r=>r.d),best.d)
  choices(triple,rows.map(r=>r.t),best.t)
  totals()
 }
 function defaults(){
  return week?week.games.map(g=>pick(g.p)||'-'):Array(15).fill('-')
 }
 function drawGames(){
  $('gameList').replaceChildren()
  marks.forEach((value,i)=>{
   const g=week?.games?.[i]
   const line=add($('gameList'),'div','','calcGame')
   const label=add(line,'label',(i+1)+'. '+(g?g.home+' – '+g.away:'Maç'))
   if(g){
    const values=add(label,'span','','manualOdds')
    for(const [j,k] of Array.from('1X2').entries()){
     const cell=add(values,'span',k+' ',pick(g.p)===k?'bestOdd':'')
     add(cell,'b',odds(g,j))
    }
    add(label,'small',g.source||'Tahmin yok','modelNote')
   }
   const sel=add(line,'select','')
   sel.id='matchChoice'+i
   label.htmlFor=sel.id
   for(const v of values)sel.add(new Option(v==='-'?'Seçin':v.split('').join(' / '),v))
   sel.value=value
   sel.onchange=()=>{
    if(!values.includes(sel.value)||marks.reduce((n,m,j)=>n*(i===j?sel.value:m).length,1)>MAX_COLUMNS){
      sel.value=marks[i];return
    }
    marks[i]=sel.value;storeDraft(week,marks);totals()
   }
  })
  totals()
 }
 function switchTo(mode){
  manual=mode
  $('byCount').setAttribute('aria-pressed',String(!mode))
  $('byGame').setAttribute('aria-pressed',String(mode))
  $('quickApply').hidden=$('quickPanel').hidden=mode
  $('draftTip').hidden=$('manualHint').hidden=$('customPanel').hidden=!mode
  totals()
 }
 single.onchange=quick
 double.onchange=()=>{triple.value=String(15-Number(single.value)-Number(double.value));totals()}
 triple.onchange=()=>{double.value=String(15-Number(single.value)-Number(triple.value));totals()}
 $('applyCounts').onclick=()=>{
  if(!quickMarks)return
  marks=quickMarks.slice();storeDraft(week,marks)
  switchTo(true);drawGames()
  $('byGame').focus()
 }
 $('byCount').onclick=()=>switchTo(false)
 $('byGame').onclick=()=>switchTo(true)
 $('calcReset').onclick=()=>{
  if(manual){marks=defaults();storeDraft(week,null);drawGames()}else{single.value='15';quick()}
 }
 single.value='15'
 quick();drawGames()
 return w=>{
  week=w;marks=draftFor(w)||defaults();drawGames()
 }
}
const setCouponWeek=optionalTool(initCoupon,'calculator')

// A fixed choice count is best served by the highest-probability outcomes.
// For each price, retain every non-dominated CDF of misses up to the chosen limit.
function planCoupon(games,budget,manual={},exactColumns=null,target=15){
 if(![12,13,14,15].includes(target))throw Error('Geçersiz kupon hedefi.')
 const misses=15-target
 // cdf[j] = P(at most j misses). Extending by a match combines adjacent
 // entries with nonnegative weights, preserving componentwise dominance.
 const dominates=(a,b)=>a.cdf.every((v,j)=>v>=b.cdf[j])
 if(!Number.isSafeInteger(budget)||budget<10||budget>999999999)throw Error('Geçersiz bütçe.')
 if(!Array.isArray(games)||games.length!==15)throw Error('Hesaplama için 15 maçlık program gerekli.')
 let states=new Map([[1,[{columns:1,cdf:Array(misses+1).fill(1),rows:[]}] ]])
 let partial=false
 games.forEach(({p},i)=>{
  if(!validP(p)){
   if(!['1','X','2'].includes(manual[i]))throw Error((i+1)+'. maç için tekli seçim gerekli.')
   if(misses)throw Error('Bu hedef için 15 maçın da tahmini gerekli.')
   partial=true
   for(const group of states.values())for(const state of group)state.rows.push({size:1,marks:manual[i],manual:true,weight:null})
   return
  }
  const sum=p[0]+p[1]+p[2]
  const order=[0,1,2].sort((a,b)=>p[b]-p[a]||a-b)
  const next=new Map()
  for(let k=1;k<=3;k++){
   const chosen=order.slice(0,k).sort((a,b)=>a-b)
   const weight=k===3?1:Math.min(1,chosen.reduce((s,j)=>s+p[j],0)/sum)
   const row={size:k,weight,marks:chosen.map(j=>'1X2'[j]).join('')}
   for(const [count,group] of states){
    const columns=count*k
    if(columns>MAX_COLUMNS||columns*COLUMN_TL>budget)continue
    let frontier=next.get(columns)||[]
    for(const prev of group){
     const cdf=prev.cdf.map((v,j)=>weight*v+(1-weight)*(j?prev.cdf[j-1]:0))
     const candidate={columns,cdf,rows:[...prev.rows,row]}
     if(frontier.some(old=>dominates(old,candidate)))continue
     frontier=frontier.filter(old=>!dominates(candidate,old))
     frontier.push(candidate)
    }
    next.set(columns,frontier)
   }
  }
  states=next
 })
 // 2^d * 3^t uniquely fixes both counts, so equal-price paths have the same constraints.
 let best=null
 for(const group of states.values())for(const state of group){
  state.coverage=state.cdf[misses]
  if(exactColumns!==null&&state.columns!==exactColumns)continue
  if(!best||state.coverage>best.coverage+1e-14||
      (Math.abs(state.coverage-best.coverage)<=1e-14&&state.columns<best.columns))best=state
 }
 if(!best)throw Error('Bu dağılım uygulanamıyor.')
 return {...best,target,coverage:partial?null:best.coverage,cost:best.columns*COLUMN_TL,remaining:budget-best.columns*COLUMN_TL}
}
function readFunds(raw){
 const s=raw.trim().replace(/\s*(tl|₺)$/i,'').trim()
 if(!/^(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(s))return null
 const n=Number(s.replace(/\./g,''))
 return Number.isSafeInteger(n)&&n>=10&&n<=999999999?n:null
}
function budgetView(){
 let week=null,serial=0,manual={},needs=[],previousMarks=''
 const input=$('funds'),result=$('plan'),err=$('fundsError')
 const number=n=>n.toLocaleString('tr-TR')
 const money=n=>number(n)+' TL'
 function clear(){
  serial++
  setReview('rvBudget',week,null,'','Listeyi açmak için bütçeyi girip “Kupon oluştur”a basın.')
  result.hidden=true
  err.textContent=''
  $('planCopy').textContent='Listeyi kopyala'
  input.removeAttribute('aria-invalid')
 }
 const targets=[...$('strategy').querySelectorAll('input')]
 const currentTarget=()=>Number(targets.find(r=>r.checked).value)
 const title=n=>n===15?'15 doğru':n+'+ doğru'
 function explain(){
  const n=currentTarget()
  $('strategyHint').textContent=needs.length?'Eksik tahmin var. 14+, 13+ ve 12+ için tüm maçların olasılıkları gerekli.':
   n===15?'En az bir kolonda 15 maçın tamamını bilme olasılığını artırmayı hedefler.':
   'En az bir kolonda '+n+' veya daha fazla doğru hedeflenir. En fazla '+(15-n)+' maç seçimlerin dışında kalabilir.'
 }
 for(const radio of targets)radio.onchange=()=>{
  explain()
  if(!result.hidden)run(true)
 }
 function configure(w){
  week=w;manual={};needs=[];clear()
  const el=$('manualData')
  el.replaceChildren()
  w.games.forEach((g,i)=>{if(!validP(g.p))needs.push(i)})
  for(const r of targets)r.disabled=needs.length>0&&r.value!=='15'
  if(needs.length)targets[0].checked=true
  explain()
  if(needs.length===15){
   add(el,'strong','Hiçbir maçın tahmini doğrulanamadı. Otomatik kupon beklemede. Maliyet için Kupon Hesapla sekmesini kullanın.')
  }else if(needs.length){
   add(el,'strong','Bu maçlarda tahmin yok. Devam etmek için her birine sabit bir tekli seçin.')
   for(const i of needs){
    const g=w.games[i],label=add(el,'label','')
    add(label,'span',(i+1)+'. '+g.home+' – '+g.away)
    const sel=add(label,'select','')
    for(const v of ['','1','X','2'])sel.add(new Option(v||'Seçin',v))
    sel.onchange=()=>{manual[i]=sel.value;clear()}
   }
  }
 }
 function closed(){return !!week&&Date.now()>=Date.parse(week.close)}
 window.updateClosedPlan=()=>{
  if(result.hidden||!closed())return
  if(!$('budgetMessage').textContent.includes('Kapanmış program'))$('budgetMessage').textContent='Kapanmış program · Yalnızca örnek hesap. '+$('budgetMessage').textContent
  $('planCopy').textContent='Arşivi kopyala'
 }
 function run(changedTarget=false){
  clear()
  const budget=readFunds(input.value)
  if(budget===null){
   input.setAttribute('aria-invalid','true')
   err.textContent='10 ile 999.999.999 TL arasında bir tam sayı girin.'
   return
  }
  if(!week){err.textContent='Maç programı yüklenemedi. Sayfayı yenileyin.';return}
  let plan
  if(needs.length===15){err.textContent='Tahminler bekleniyor.';return}
  const absent=needs.filter(i=>!manual[i])
  if(absent.length){err.textContent=absent.map(i=>(i+1)+'. maç').join(', ')+' için tekli seçim gerekli.';return}
  try{plan=planCoupon(week.games,budget,manual,null,currentTarget())}
  catch(e){err.textContent=e.message;return}
  input.value=number(budget)
  $('spend').textContent=money(plan.cost)
  $('leftover').textContent=money(plan.remaining)
  $('colCount').textContent=number(plan.columns)
  $('comboTypes').textContent=['tekli','çiftli','üçlü'].map((name,i)=>plan.rows.filter(r=>r.size===i+1).length+' '+name).join(' · ')
  const notes=[]
  const marks=plan.rows.map(row=>row.marks).join(' ')
  if(changedTarget&&marks===previousMarks)notes.push('Bu bütçede iki hedef için de aynı seçimler öne çıkıyor.')
  previousMarks=marks
  if(offline())notes.push('Program doğrulanamadı. Bu liste yalnızca örnektir.')
  if(needs.length)notes.push(needs.length+' seçim size ait. Bu maçların olasılıkları bilinmiyor.')
  if(week.games.some(g=>g.p&&!pick(g.p)))notes.push('Eşit ilk tercihlerde 1, X, 2 sırası kullanıldı.')
  const highest=optionsByCost[optionsByCost.length-1]
  if(budget>highest.total)notes.unshift('Tek kupon için en büyük tam kombinasyon '+number(highest.columns)+' kolon ('+money(highest.total)+'). Kullanılmayan tutar bakiyede kalır.')
  if(week.games.some(g=>g.cached))notes.unshift('Bazı maçlarda son geçerli hesap kullanıldı.')
  if(Date.now()>=Date.parse(week.close))notes.unshift('Kapanmış program · Yalnızca örnek hesap.')
  $('budgetMessage').textContent=notes.join(' ')
  const caption=week.name+' · '+title(plan.target)
  $('planWeek').textContent=caption
  $('planGames').replaceChildren()
  const lines=[caption+' · '+number(plan.columns)+' kolon · '+money(plan.cost)]
  plan.rows.forEach(({size,weight,marks},i)=>{
   const g=week.games[i],name=g.home+' – '+g.away,kind=['','Tekli','Çiftli','Üçlü'][size]
   const row=add($('planGames'),'div','','budgetGrid')
   add(row,'span',String(i+1).padStart(2,'0'),'num')
   const teams=add(row,'div','','teams')
   add(teams,'span',g.home,'team');add(teams,'span',' – ','sep');add(teams,'span',g.away,'team')
   add(teams,'span',weight===null?'Sizin seçiminiz':'Kapsama '+pct(weight),'info')
   if(g.p&&g.engine!=='Form35')add(teams,'span',g.source||'Kayıtlı tahmin','info')
   const signs=add(row,'div','','signs')
   signs.setAttribute('role','group')
   signs.setAttribute('aria-label','Seçimler '+marks.split('').join(', '))
   Array.from('1X2').forEach((k,j)=>{
    const outcome=add(signs,'div','','outcome')
    add(outcome,'span',k,marks.includes(k)?'marked':'')
    add(outcome,'small',odds(g,j))
   })
   add(row,'span',kind,'kind kind'+size)
   lines.push((i+1)+'. '+name+' · '+marks.split('').join('/')+' · '+kind+(weight===null?' (manuel)':''))
  })
  const id=serial
  $('planCopy').onclick=async()=>{
   const copyText=(closed()?'ARŞİV · ':offline()?'ÖRNEK · ':'')+lines.join('\n')
   try{await navigator.clipboard.writeText(copyText);if(id===serial)$('planCopy').textContent='Kopyalandı ✓'}
   catch{prompt('Listeyi kopyalayın',copyText)}
  }
  setReview('rvBudget',week,plan.rows.map(r=>r.marks),'Bakiyeli Kupon · '+title(plan.target))
  result.hidden=false;window.updateClosedPlan()
 }
 $('budgetForm').onsubmit=e=>{e.preventDefault();run()}
 input.oninput=clear
 return configure
}
const useBudgetWeek=optionalTool(budgetView,'budgetPanel')
if(location.hash==='#performans')selectView($('perfTab'))
if(location.hash==='#sonuclar')selectView($('resultsTab'))
if(location.hash==='#medya')selectView($('mediaTab'))
if(location.hash==='#piyasa')selectView($('marketTab'))
if(location.hash==='#kupon')selectView($('couponTab'))
if(location.hash==='#bakiyeli')selectView($('budgetTab'))

document.documentElement.dataset.totoVersion='4.6.0'
