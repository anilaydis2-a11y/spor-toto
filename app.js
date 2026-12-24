const $=id=>document.getElementById(id)
function add(parent,tag,value,cls=''){
 const el=document.createElement(tag)
 el.textContent=value;el.className=cls;parent.append(el);return el
}
const fmt=s=>new Date(s).toLocaleString('tr-TR',{timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})
const day=s=>s.split('-').reverse().join('.')
const pct=v=>'%'+(100*v).toFixed(1).replace('.',',')
const pick=p=>p&&p.filter(v=>v===Math.max(...p)).length===1?'1X2'[p.indexOf(Math.max(...p))]:null
const names={main:'Ana seçim',DC:'Dixon–Coles',X:'X modeli',Lig:'Lig kalibrasyonu',Elo:'Elo',Mix:'Elo + Poisson'}
let timer
function table(parent,cols){
 const t=add(parent,'table',''),r=add(t,'tr','')
 cols.forEach(k=>add(r,'th',k))
 return cells=>{const tr=add(t,'tr','');cells.forEach(v=>add(tr,'td',v))}
}
function performance(data){
 const groups=[]
 for(const w of data)for(const g of w.games){
  if(Date.now()>=Date.parse(w.close)&&g.result&&g.p&&g.models&&Object.keys(names).slice(1).every(k=>g.models[k]))groups.push(g)
 }
 const panel=$('audit')
 if(!groups.length){add(panel,'p','Henüz sonuçlanmış ortak maç yok. Bu tablonun verileri V3.1 kurulumuyla birikmeye başlar.');return}
 add(panel,'p',groups.length+' sonuçlanmış ortak maç · Tüm V3.1 programları')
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
 add(panel,'p','Karşılaştırmaya yalnızca altı tahmini ve normal süre sonucu bulunan maçlar katılır. Özel kararlar farklı olabilir.')
}
const viewTabs=[$('allTab'),$('couponTab'),$('budgetTab')]
function selectView(active){
 for(const tab of viewTabs){
  const selected=tab===active
  tab.setAttribute('aria-selected',String(selected))
  tab.tabIndex=selected?0:-1
  $(tab.getAttribute('aria-controls')).hidden=!selected
 }
 $('copy').hidden=active!==$('allTab')
}
for(const tab of viewTabs){
 tab.onclick=()=>selectView(tab)
 tab.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return
  e.preventDefault()
  const next=e.key==='Home'?viewTabs[0]:e.key==='End'?viewTabs.at(-1):viewTabs[(viewTabs.indexOf(tab)+(e.key==='ArrowRight'?1:-1)+viewTabs.length)%viewTabs.length]
  selectView(next);next.focus()
 }
}
function show(w){
 setCouponWeek(w)
 useBudgetWeek(w)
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
 add(teams,'span',fmt(g.time)+(g.result?' · Sonuç '+g.result:'')+' · '+(g.source||'Seçim yok'),'info')
 if(c){
   const band=ordered[0]>=.6?'Yüksek':ordered[0]>=.45?'Orta':'Düşük'
   add(teams,'span',band+' güven','flag')
   if(near)add(teams,'span','Yakın seçim','flag warn')
   if(g.result){scored++;correct+=Number(c===g.result)}
 }
 if(warning)add(teams,'span','Veriyi kontrol edin','flag warn')
 Array.from('1X2').forEach((k,j)=>add(r,'span',p?pct(p[j]):'—',c===k?'pill on':'pill'))
 add(r,'span','＋','plus')
 const body=add(match,'div','','inside')
 if(c)add(body,'strong','Seçim '+c+' · Sürpriz riski '+pct(1-ordered[0])+' · İlk iki seçenek arası '+((ordered[0]-ordered[1])*100).toFixed(1).replace('.',',')+' puan')
 else add(body,'strong',p?'Eşit olasılık, tek seçim yok.':'Bu maç için yeterli veri bulunamadı.')
 if(g.models){
   const tr=table(body,['Model','1','X','2','Seçim'])
   for(const [id,label] of Object.entries(names)){
     const q=id==='main'?p:g.models[id]
     if(q)tr([label,...q.map(pct),pick(q)||'—'])
   }
   add(body,'p','Karşılaştırma modelleri ana seçimi değiştirmez.')
 }
 if(g.dataThrough)add(body,'p',g.league+' · Ligde son skor '+day(g.dataThrough)+(g.sample?' · Ev sahibi '+g.sample[0]+', deplasman '+g.sample[1]+' geçmiş maç':''))
 if(g.audit?.added)add(body,'p','Ana veri '+day(g.audit.primaryThrough)+' · Football-Data ile '+g.audit.added+' ek maç sonucu kullanıldı.')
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
 function tick(){
 const s=Math.floor((Date.parse(w.close)-Date.now())/1000)
 $('clock').textContent=s<=0?'Program kapandı · Tahminler sabitlendi':'Kalan süre · '+Math.floor(s/3600)+' sa '+Math.floor(s%3600/60)+' dk '+s%60+' sn'
 btn.disabled=s<=0||n!==15
 }
 tick();timer=setInterval(tick,1000)
 btn.onclick=async()=>{try{await navigator.clipboard.writeText(picks.join(' '));btn.textContent='Kopyalandı ✓'}catch{prompt('Tahminler',picks.join(' '))}}
}
fetch('program.json',{cache:'no-store'}).then(r=>r.json()).then(data=>{
 data.forEach((w,i)=>add($('weeks'),'option',w.name+' · '+fmt(w.close).split(' ')[0]).value=i)
 $('weeks').onchange=()=>show(data[$('weeks').value])
 show(data[0]);performance(data)
}).catch(()=>{$('dates').textContent='Program yüklenemedi. Sayfayı yenileyin.'})

// Full-cover pricing only. These selections never modify the prediction data.
function couponPrice(s,d,t){
 if(![s,d,t].every(Number.isInteger)||s<5||d<0||t<0||s+d+t!==15)throw RangeError('Geçersiz maç dağılımı')
 const columns=2**d*3**t
 return {columns,total:columns*10}
}
function initCoupon(){
 const money=n=>n.toLocaleString('tr-TR')+' TL'
 const number=n=>n.toLocaleString('tr-TR')
 const single=$('singles'),double=$('doubles'),triple=$('triples')
 let manual=false, week=null, marks=Array(15).fill('-')
 const values=['-','1','X','2','1X','12','X2','1X2']
 function range(el,limit,chosen){
  el.replaceChildren()
  for(let i=0;i<=limit;i++)el.add(new Option(i,i))
  el.value=String(chosen)
  el.disabled=limit===0
 }
 for(let i=15;i>=5;i--){
  single.add(new Option(i,i))
  const row=add($('priceRows'),'tr',''),p=couponPrice(i,0,15-i)
  for(const x of [i,15-i,number(p.columns),money(p.total)])add(row,'td',x)
 }
 function totals(){
  const counts=[1,2,3].map(size=>marks.filter(x=>x.length===size).length)
  const [s,d,t]=manual?counts:[+single.value,+double.value,+triple.value]
  const {columns,total}=couponPrice(s,d,t)
  $('columns').textContent=number(columns)
  $('cost').textContent=money(total)
  $('breakdown').textContent=s+' tekli · '+d+' çiftli · '+t+' üçlü'
  $('mathLine').textContent=number(columns)+' kolon × 10 TL = '+money(total)
  $('limitText').textContent=s===5?'En az 5 maç tekli kalmalı. Başka bir maçı çiftli veya üçlü yapmak için önce çoklu bir maçı tekliye çevirin.':''
  $('gameList').querySelectorAll('select').forEach((sel,i)=>{
   for(const opt of sel.options)opt.disabled=s===5&&marks[i].length===1&&opt.value.length>1
  })
 }
 function quick(){
  const left=15-Number(single.value)
  range(double,left,0);range(triple,left,left);totals()
 }
 function drawGames(){
  $('gameList').replaceChildren()
  marks.forEach((value,i)=>{
   const g=week?.games?.[i]
   const line=add($('gameList'),'div','','calcGame')
   const label=add(line,'label',(i+1)+'. '+(g?g.home+' – '+g.away:'Maç'))
   const sel=add(line,'select','')
   sel.id='matchChoice'+i
   label.htmlFor=sel.id
   for(const v of values)sel.add(new Option(v==='-'?'Tekli':v.split('').join(' / '),v))
   sel.value=value
   sel.onchange=()=>{
    if(!values.includes(sel.value)|| (marks[i].length===1 && sel.value.length>1 && marks.filter(m=>m.length===1).length<=5)){
      sel.value=marks[i];return
    }
    marks[i]=sel.value;totals()
   }
  })
  totals()
 }
 function switchTo(mode){
  manual=mode
  $('byCount').setAttribute('aria-pressed',String(!mode))
  $('byGame').setAttribute('aria-pressed',String(mode))
  $('quickPanel').hidden=mode
  $('manualHint').hidden=$('customPanel').hidden=!mode
  totals()
 }
 single.onchange=quick
 double.onchange=()=>{triple.value=String(15-Number(single.value)-Number(double.value));totals()}
 triple.onchange=()=>{double.value=String(15-Number(single.value)-Number(triple.value));totals()}
 $('byCount').onclick=()=>switchTo(false)
 $('byGame').onclick=()=>switchTo(true)
 $('calcReset').onclick=()=>{
  if(manual){marks.fill('-');drawGames()}else{single.value='15';quick()}
 }
 single.value='15'
 quick();drawGames()
 return w=>{
  if(week&&week!==w)marks.fill('-')
  week=w;drawGames()
 }
}
const setCouponWeek=initCoupon()

// A fixed choice count is best served by the highest-probability outcomes.
// For each price, keep the best prefix. Future factors do not depend on its marks.
function planCoupon(games,budget,minSingles=5){
 if(!Number.isSafeInteger(budget)||budget<10||budget>999999999)throw Error('Geçersiz bütçe.')
 if(!Array.isArray(games)||games.length!==15)throw Error('Hesaplama için 15 maçlık program gerekli.')
 let states=new Map([[1,{columns:1,multi:0,coverage:1,rows:[]}]])
 games.forEach(({p},i)=>{
  if(!Array.isArray(p)||p.length!==3||p.some(n=>!Number.isFinite(n)||n<0||n>1)||Math.abs(p[0]+p[1]+p[2]-1)>.001)
   throw Error((i+1)+'. maç için geçerli olasılık yok. Kupon hesaplanamadı.')
  const sum=p[0]+p[1]+p[2]
  const order=[0,1,2].sort((a,b)=>p[b]-p[a]||a-b)
  const next=new Map()
  for(let k=1;k<=3;k++){
   const chosen=order.slice(0,k).sort((a,b)=>a-b)
   const weight=k===3?1:Math.min(1,chosen.reduce((s,j)=>s+p[j],0)/sum)
   const row={size:k,weight,marks:chosen.map(j=>'1X2'[j]).join('')}
   for(const prev of states.values()){
    const columns=prev.columns*k,multi=prev.multi+(k>1?1:0)
    if(columns*10>budget||multi>15-minSingles)continue
    const coverage=prev.coverage*weight
    const old=next.get(columns)
    if(!old||coverage>old.coverage)next.set(columns,{columns,multi,coverage,rows:[...prev.rows,row]})
   }
  }
  states=next
 })
 // 2^d * 3^t uniquely fixes both counts, so equal-price paths have the same constraints.
 let best=null
 for(const state of states.values()){
  if(!best||state.coverage>best.coverage+1e-14||
      (Math.abs(state.coverage-best.coverage)<=1e-14&&state.columns<best.columns))best=state
 }
 return {...best,cost:best.columns*10,remaining:budget-best.columns*10}
}
function readFunds(raw){
 const s=raw.trim().replace(/\s*(tl|₺)$/i,'').trim()
 if(!/^(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(s))return null
 const n=Number(s.replaceAll('.',''))
 return Number.isSafeInteger(n)&&n>=10&&n<=999999999?n:null
}
function budgetView(){
 let week=null,serial=0
 const input=$('funds'),result=$('plan'),err=$('fundsError')
 const number=n=>n.toLocaleString('tr-TR')
 const money=n=>number(n)+' TL'
 const percent=p=>p>0&&p<.000001?'%0,0001 altı':p<1&&p>.999999?'%99,9999 üzeri':'%'+(p*100).toLocaleString('tr-TR',{maximumFractionDigits:4})
 function clear(){
  serial++
  result.hidden=true
  err.textContent=''
  $('planCopy').textContent='Listeyi kopyala'
  input.removeAttribute('aria-invalid')
 }
 function run(){
  clear()
  const budget=readFunds(input.value)
  if(budget===null){
   input.setAttribute('aria-invalid','true')
   err.textContent='10 ile 999.999.999 TL arasında bir tam sayı girin.'
   return
  }
  if(!week){err.textContent='Maç programı yüklenemedi. Sayfayı yenileyin.';return}
  const min=$('keepFive').checked?5:0
  let plan
  try{plan=planCoupon(week.games,budget,min)}
  catch(e){err.textContent=e.message;return}
  input.value=number(budget)
  $('spend').textContent=money(plan.cost)
  $('leftover').textContent=money(plan.remaining)
  $('colCount').textContent=number(plan.columns)
  $('comboTypes').textContent=['tekli','çiftli','üçlü'].map((name,i)=>plan.rows.filter(r=>r.size===i+1).length+' '+name).join(' · ')
  $('coverage').textContent=percent(plan.coverage)
  $('miss').textContent=percent(1-plan.coverage)
  const notes=['Model tahmini, maçların bağımsız olduğu varsayımına dayanır. Kâr garantisi yoktur.']
  if(budget>10*3**(15-min))notes.unshift('Bu ayarda en yüksek tam kombinasyon bedeli '+money(10*3**(15-min))+'.')
  if(week.games.some(g=>g.cached))notes.unshift('Bazı maçlarda son geçerli hesap kullanıldı.')
  if(Date.now()>=Date.parse(week.close))notes.unshift('Kapanmış program · Yalnızca örnek hesap.')
  $('budgetMessage').textContent=notes.join(' ')
  $('planWeek').textContent=week.name
  $('planGames').replaceChildren()
  const lines=[week.name+' · '+number(plan.columns)+' kolon · '+money(plan.cost)]
  plan.rows.forEach(({size,weight,marks},i)=>{
   const g=week.games[i],name=g.home+' – '+g.away,kind=['','Tekli','Çiftli','Üçlü'][size]
   const row=add($('planGames'),'div','','budgetGrid')
   add(row,'span',String(i+1).padStart(2,'0'),'num')
   const teams=add(row,'div','','teams')
   add(teams,'span',g.home,'team');add(teams,'span',' – ','sep');add(teams,'span',g.away,'team')
   add(teams,'span','Kapsama '+pct(weight),'info')
   const signs=add(row,'div','','signs')
   signs.setAttribute('role','img')
   signs.setAttribute('aria-label','Seçimler '+marks.split('').join(', '))
   for(const k of '1X2')add(signs,'span',k,marks.includes(k)?'marked':'')
   add(row,'span',kind,'kind kind'+size)
   lines.push((i+1)+'. '+name+' · '+marks.split('').join('/')+' · '+kind)
  })
  const id=serial
  $('planCopy').onclick=async()=>{
   try{await navigator.clipboard.writeText(lines.join('\n'));if(id===serial)$('planCopy').textContent='Kopyalandı ✓'}
   catch{prompt('Listeyi kopyalayın',lines.join('\n'))}
  }
  result.hidden=false
 }
 $('budgetForm').onsubmit=e=>{e.preventDefault();run()}
 input.oninput=clear
 $('keepFive').onchange=()=>{if(!result.hidden)run()}
 return w=>{week=w;clear()}
}
const useBudgetWeek=budgetView()
if(location.hash==='#bakiyeli')selectView($('budgetTab'))
