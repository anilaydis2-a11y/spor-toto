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
function filter(mode){
 let visible=0
 for(const r of $('rows').children){
   r.hidden=mode!=='all'&&r.dataset[mode]!=='yes'
   if(!r.hidden)visible++
 }
 $('empty').hidden=visible>0
 document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(mode===b.dataset.mode)))
 $('summary').textContent=mode==='all'?$('summary').dataset.total:visible+' / 15 maç'
}
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>filter(b.dataset.mode))
function show(w){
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
 match.dataset.near=near?'yes':'no'
 match.dataset.draw=p&&p[1]>=.25?'yes':'no'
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
 $('summary').dataset.total=n+' / 15 tahmin'+(scored?' · '+correct+' / '+scored+' doğru':'')
 filter('all')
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
