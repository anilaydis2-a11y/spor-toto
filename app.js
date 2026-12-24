const $=id=>document.getElementById(id), demo=new URLSearchParams(location.search).has('demo')
const keys=['1','X','2']
const norm=s=>s.trim().toLocaleLowerCase('tr').replace(/ı/g,'i').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/\s+/g,' ')
const idOf=r=>r.map(norm).join('|')
async function read(url){
 const res=await fetch(url,{cache:'no-store'})
 if(!res.ok)throw Error('HTTP '+res.status)
 return res.text()
}
const base=read('ayarlar.json').then(t=>JSON.parse(t).kaynak)
async function daily(date){
 const data=JSON.parse(await read(await base+date+'.json'))
 if(!data||typeof data!=='object')throw Error('JSON')
 return Object.values(data).filter(r=>r?.fixture?.date===date && r.fixture.home && r.fixture.away)
}
function parse(t){
 const [header,...lines]=t.trim().split(/\r?\n/)
 if(header.trim()!=='tarih;ev;deplasman')throw Error('CSV başlığı hatalı.')
 const rows=lines.filter(x=>x.trim()).map(x=>x.split(';').map(s=>s.trim()))
 if(!rows.length)return []
 if(rows.length!==15 || new Set(rows.map(idOf)).size!==15)throw Error('Programda 15 farklı maç olmalı.')
 rows.forEach(([d,h,a,...extra],i)=>{
 if(!/^\d{4}-\d\d-\d\d$/.test(d)||!Number.isFinite(Date.parse(d))||new Date(d).toISOString().slice(0,10)!==d||!h||!a||norm(h)===norm(a)||extra.length)throw Error((i+1)+'. maçın tarihini ve takımlarını kontrol edin.')
 })
 return rows
}
function pick(p){
 const v=keys.map(k=>p?.[k])
 if(!v.every(n=>Number.isFinite(n)&&n>=0&&n<=1)||Math.abs(v.reduce((a,b)=>a+b)-1)>.001)return null
 const max=Math.max(...v)
 return v.filter(n=>n===max).length===1?keys[v.indexOf(max)]:null
}
function add(parent,tag,value,cls=''){
 const el=document.createElement(tag)
 el.textContent=value;el.className=cls;parent.append(el);return el
}
async function show(){
 if(demo){
 $('badge').textContent='ARŞİV ÖRNEĞİ • RESMÎ PROGRAM DEĞİLDİR'
 $('mode').href='./';$('mode').textContent='Programa dön'
 }
 const rows=parse(await read(demo?'ornek.csv':'program.csv'))
 if(!rows.length){
 $('dates').textContent='Haftalık program henüz girilmedi.'
 add($('rows'),'p','Program yayımlandığında 15 maç burada görünecek. Arşivden bir liste incelemek için “Örneği gör” bağlantısını kullanın.')
 return
 }
 const days=[...new Set(rows.map(r=>r[0]))].sort()
 const fmt=d=>new Date(d).toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'})
 $('dates').textContent=[...new Set([days[0],days.at(-1)])].map(fmt).join(' – ')
 const data={},errors=[]
 await Promise.all(days.map(async d=>{try{data[d]=await daily(d)}catch{errors.push(d)}}))
 const picks=rows.map((r,i)=>{
 const [d,h,a]=r
 const found=data[d]?.filter(({fixture:f})=>idOf([d,f.home,f.away])===idOf(r))
 const rec=found?.length===1?found[0]:null,p=rec?.prediction?.['1x2'],choice=pick(p)
 const row=add($('rows'),'div','','row match')
 add(row,'span',String(i+1).padStart(2,'0'),'num')
 const teams=add(row,'div','','teams')
 add(teams,'strong',h);add(teams,'i',' – ','sep');add(teams,'strong',a)
 const status=!found?'Kaynak okunamadı':found.length>1?'Birden fazla eşleşme':!rec?'Analiz bekleniyor':!choice?'Tek seçim yok':rec.league
 add(teams,'span',[d.slice(5).split('-').reverse().join('.'),rec?.fixture.time,status].filter(Boolean).join(' · '))
 const boxes=add(row,'div','','picks')
 keys.forEach(k=>{
 const box=add(boxes,'b',k,k===choice?'on':'')
 add(box,'em',choice?'%'+(100*p[k]).toLocaleString('tr-TR',{maximumFractionDigits:1}):'—')
 })
 return choice
 })
 const count=picks.filter(Boolean).length
 $('summary').textContent=count+' / 15 tahmin hazır'
 if(errors.length)$('notice').textContent='Veri alınamadı · '+errors.join(', ')+'. Günlük dosya henüz oluşmamış olabilir.'
 const btn=$('copy')
 btn.disabled=count!==15
 btn.onclick=async()=>{
 const line=(demo?'Arşiv örneği • ':'')+picks.join(' ')
 try{await navigator.clipboard.writeText(line);btn.textContent='Kopyalandı ✓'}catch{prompt('Tahminleri kopyalayın',line)}
 }
}
if($('rows'))show().catch(e=>{$('dates').textContent='Program yüklenemedi';$('notice').textContent=e.message})
