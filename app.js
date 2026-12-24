const $=id=>document.getElementById(id)
function add(parent,tag,value,cls=''){
 const el=document.createElement(tag)
 el.textContent=value;el.className=cls;parent.append(el);return el
}
const fmt=s=>new Date(s).toLocaleString('tr-TR',{timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})
let timer
function show(w){
 clearInterval(timer)
 $('rows').replaceChildren()
 $('badge').textContent='SPOR TOTO • '+w.name
 $('dates').textContent='Kapanış · '+fmt(w.close)
 const picks=[]
 let correct=0,scored=0
 w.games.forEach((g,i)=>{
 const p=g.p, best=p?Math.max(...p):0
 const choice=p&&p.filter(n=>n===best).length===1?'1X2'[p.indexOf(best)]:null
 picks.push(choice)
 const row=add($('rows'),'div','','row match')
 add(row,'span',String(i+1).padStart(2,'0'),'num')
 const teams=add(row,'div','','teams')
 add(teams,'strong',g.home);add(teams,'i',' – ','sep');add(teams,'strong',g.away)
 if(choice&&g.result){scored++;correct+=Number(choice===g.result)}
 add(teams,'span',fmt(g.time)+' · '+(choice?g.source:'Seçim yok')+(g.result?' · Sonuç '+g.result:''))
 const boxes=add(row,'div','','picks')
 Array.from('1X2').forEach((k,j)=>{
 const box=add(boxes,'b',k,k===choice?'on':'')
 add(box,'em',p?'%'+(100*p[j]).toFixed(1).replace('.',','):'—')
 })
 })
 const n=picks.filter(Boolean).length
 $('summary').textContent=n+' / 15 tahmin'+(scored?' · '+correct+' / '+scored+' doğru':'')
 const btn=$('copy')
 btn.textContent='Tahminleri kopyala'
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
 show(data[0])
}).catch(()=>{$('dates').textContent='Program yüklenemedi. Sayfayı yenileyin.'})
