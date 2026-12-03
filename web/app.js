'use strict';
const $=id=>document.getElementById(id);
let token='', connected=false, running=false;
async function request(url,options={}){
 const r=await fetch(url,{...options,headers:{'X-Local-Token':token,...options.headers}});
 if(!r.ok)throw Error('Request failed ('+r.status+')');
 return r;
}
function message(s){$('message').textContent=s}
async function refresh(){
 try{
  const data=await (await request('/api/status')).json();
  connected=true;running=data.status==='running'; $('source').textContent='Authorized input: '+data.source;
  message('Scan status: '+data.status);
  $('scan').disabled=$('demo').disabled=data.status==='running';$('refresh').disabled=false;
  const c=data.coverage||{}; for(const [id,key] of [['processed','processed_files'],['review','review'],['matches','detection'],['pending','pending_files']]) $(id).textContent=c[key]??'—';
  $('report').textContent=data.report?'Saved report: '+data.report:'Report workspace: '+data.output;
  $('download').disabled=!data.report;
  $('count').textContent=data.rows?'Showing '+data.rows.length+' of '+data.count+' rows; full JSON includes all rows.':'';
  $('rows').replaceChildren();
  for(const row of data.rows||[]){
   const tr=document.createElement('tr');
   for(const val of [row.path,row.status,row.advice.action]){const td=document.createElement('td');td.textContent=val||'—';tr.append(td)}
   tr.tabIndex=0;const show=()=>{$('evidence').textContent=[row.path,row.status,row.advice.reason,...row.advice.evidence,...row.advice.warnings].join('\n')};
   tr.addEventListener('click',show);tr.addEventListener('keydown',e=>{if(e.key==='Enter')show()});$('rows').append(tr);
  }
 }catch(e){message(e.message);connected=false;$('scan').disabled=$('demo').disabled=true}
}
$('connect').onclick=()=>{token=$('token').value.trim();$('token').value='';refresh()};
$('refresh').onclick=refresh;
async function scan(mode){try{await request('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode})});$('evidence').textContent='Select a row after completion.';await refresh()}catch(e){message(e.message)}}
$('scan').onclick=()=>scan('folder');$('demo').onclick=()=>scan('demo');
$('download').onclick=async()=>{try{const blob=await(await request('/api/report')).blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){message(e.message)}};
setInterval(()=>{if(connected&&running)refresh()},3000);
