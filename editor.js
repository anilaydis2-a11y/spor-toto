const list=$('list'),out=$('out'),msg=$('msg')
$('day').value=new Date().toISOString().slice(0,10)
$('load').onclick=async()=>{
 list.replaceChildren();msg.textContent='Yükleniyor…'
 try{
 const games=await daily($('day').value)
 msg.textContent=games.length+' maç bulundu. Resmî sıraya göre ekleyin.'
 games.forEach(({fixture:f})=>{
 const b=add(list,'button',f.home+' – '+f.away+' +')
 b.onclick=()=>{out.value=out.value.trimEnd()+'\n'+[f.date,f.home,f.away].join(';')+'\n';countRows()}
 })
 }catch{msg.textContent='Günlük dosya okunamadı. Satırları elle ekleyebilirsiniz.'}
}
function countRows(){$('count').textContent=(out.value.trim().split('\n').filter(s=>s.trim()).length-1)+' / 15'}
out.oninput=countRows
$('save').onclick=()=>{
 try{
 if(!parse(out.value).length)throw Error('Program boş.')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([out.value.trim()+'\n'],{type:'text/csv;charset=utf-8'}))
 a.download='program.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }catch(e){alert(e.message)}
}
