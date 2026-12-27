const fields=[['client','Prepared for',64],['company','Company / prepared by',100],['product','Product or agency name',40],['title','Cover title',78],['subtitle','Cover description',155],['website','Company website or contact',65]]
$('fields').innerHTML=fields.map(([id,title,n])=>'<label>'+title+'<input type="text" maxlength="'+n+'" id="'+id+'"></label>').join('')
let wide=false
function resize(){
 const width=$('stage').clientWidth
 const fitWidth=(width-34)/794
 const small=window.matchMedia('(max-width:810px)').matches
 const ratio=Math.min(1,fitWidth,wide||small?1:Math.max(.28,($('stage').clientHeight-84)/1122))
 $('book').style.transform='scale('+ratio+')'
 $('frame').style.width=794*ratio+'px'
 $('frame').style.height=1122*ratio+'px'
}
function show(i,reset=false){
 current=Math.max(0,Math.min(i,pages.length-1))
 document.querySelectorAll('.page').forEach((x,j)=>x.classList.toggle('selected',j===current))
 $('where').value=current
 $('prev').disabled=!current;$('next').disabled=current===pages.length-1
 if(reset)$('stage').scrollTop=0
 resize()
}
function controls(){
 for(let id in initial)if(id!=='logo'&&$(id))$(id).value=theme[id]
 $('palette').value=theme.primary+','+theme.secondary
 if($('palette').selectedIndex===-1)$('palette').value=''
}
function applyProfile(data){
 let v={...initial}
 for(const [id,,n] of [...fields,['footer','',92]]){
  if(id==='client'){v.client=initial.client;continue}
  if(typeof data[id]!=='string'||data[id].length>n)throw Error('Check '+id+' in the profile.')
  v[id]=data[id]
 }
 for(let id of ['primary','secondary']){
  if(!/^#[a-fA-F0-9]{6}$/.test(data[id]))throw Error('Invalid color.')
  v[id]=data[id]
 }
 if(!['Light','Dark'].includes(data.style))throw Error('Unknown cover style.')
 v.style=data.style
 if(!['','CampusOS'].includes(data.logo)&&!(typeof data.logo==='string'&&data.logo.length<4300000&&/^data:image\/(png|jpeg);base64,[A-Za-z0-9+/]+=*$/.test(data.logo)))throw Error('Upload a PNG or JPEG.')
 v.logo=data.logo
 theme=v;controls();render()
}
for(const id in initial){
 if(id==='logo')continue
 $(id).oninput=()=>{theme[id]=$(id).value;if(['primary','secondary'].includes(id))$('palette').value='';if(fields.some(a=>a[0]===id)||id==='style')current=0;render()}
}
$('palette').onchange=()=>{
 if(!$('palette').value)return
 ;[theme.primary,theme.secondary]=$('palette').value.split(',')
 controls();render()
}
$('where').onchange=()=>show(+$('where').value,true)
$('prev').onclick=()=>show(current-1,true)
$('next').onclick=()=>show(current+1,true)
$('zoom').onclick=()=>{wide=!wide;$('zoom').textContent=wide?'Fit page':'Fit width';resize()}
$('book').onclick=e=>{const a=e.target.closest('a[href^="#"]');if(a){e.preventDefault();show(pages.findIndex(p=>p.id===a.hash.slice(1)),true)}}
$('remove').onclick=()=>{theme.logo='';render()}
$('upload').onclick=()=>$('logo').click()
$('logo').onchange=async()=>{
 const f=$('logo').files[0];$('logo').value=''
 if(!f)return
 try{
  if(!/^image\/(png|jpeg)$/.test(f.type)||f.size>3145728)throw Error('Choose a PNG or JPEG under 3 MB.')
  const src=await new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(r.result);r.onerror=rej;r.readAsDataURL(f)})
  const img=new Image();img.src=src;await img.decode()
  theme.logo=src;render()
 }catch(e){alert(e.message||'Could not read this image.')}
}
$('export').onclick=async()=>{await document.fonts.ready;await Promise.all([...document.images].map(x=>x.decode().catch(()=>{})));fit();if(!errors.length)window.print()}
$('save').onclick=()=>{
 const url=URL.createObjectURL(new Blob([JSON.stringify({...theme,client:undefined},null,2)],{type:'application/json'}))
 const a=document.createElement('a');a.href=url;a.download='branding.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1500)
}
$('load').onclick=()=>$('profile').click()
$('profile').onchange=async()=>{
 const file=$('profile').files[0];$('profile').value=''
 if(!file)return
 try{
  if(file.size>4400000)throw Error('Profile too large.')
  const data=JSON.parse(await file.text())
  if(typeof data.logo==='string'&&/^data:image\/(png|jpeg);base64,/.test(data.logo)){const img=new Image();img.src=data.logo;await img.decode()}
  applyProfile(data)
 }catch(e){alert('Could not load profile. '+e.message)}
}
$('reset').onclick=()=>{current=0;applyProfile(initial)}
window.addEventListener('resize',resize)
window.addEventListener('afterprint',resize)
controls();render()
window.ready=document.fonts.ready.then(async()=>{await Promise.all([...document.images].map(x=>x.decode()));fit();resize();return true})
