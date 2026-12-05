'use strict';
const $=id=>document.getElementById(id);
let token='', connected=false, running=false, selected=null;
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
  $('scan').disabled=$('demo').disabled=data.status==='running';$('refresh').disabled=false;$('file').disabled=running;$('dropScan').disabled=running||!selected;$('applyApi').disabled=$('testApi').disabled=$('disableApi').disabled=false;
  $('engine').textContent=data.trusted_ai?'Trusted local AI + static':'Static scanner';$('apiStatus').textContent=(data.api_enabled?'Enabled for this local session':'Disabled')+(data.reputation_error?' · External lookup unavailable':'')+(data.reputation_summary?.new_requests!==undefined?' · New requests: '+data.reputation_summary.new_requests:'');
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
$('download').onclick=async()=>{try{const blob=await(await request('/api/report')).blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='security-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){message(e.message)}};
setInterval(()=>{if(connected&&running)refresh()},3000);

const drop=$('drop');
function selectFile(file){if(!file)return;selected=file;$('dropScan').textContent='Scan '+file.name;$('dropScan').disabled=!connected||running}
$('file').onchange=()=>selectFile($('file').files[0]);
drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('active')});
drop.addEventListener('dragleave',()=>drop.classList.remove('active'));
drop.addEventListener('drop',e=>{e.preventDefault();drop.classList.remove('active');if(!connected||running)return;if(e.dataTransfer.files.length!==1){message('Choose exactly one file; folder scans use the authorized input directory.');return}selectFile(e.dataTransfer.files[0])});
$('dropScan').onclick=async()=>{if(!selected||running||!connected)return;if(!confirm('Scan this authorized file using the local scanner?'))return;if(!selected.size||selected.size>100*1024*1024){message('Choose a nonempty file up to 100 MiB.');return}try{$('dropScan').disabled=true;message('Staging file locally…');await request('/api/drop',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-File-Name':encodeURIComponent(selected.name)},body:selected});selected=null;$('file').value='';$('dropScan').textContent='Scan selected file';await refresh()}catch(e){message(e.message);$('dropScan').disabled=false}};
async function configure(enabled){try{const payload={enabled,key:$('apiKey').value.trim(),consent:$('consent').checked,limit:Number($('limit').value),scope:$('scope').value};await request('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});$('apiKey').value='';await refresh()}catch(e){$('apiStatus').textContent=e.message}}
$('applyApi').onclick=()=>configure(true);$('disableApi').onclick=()=>configure(false);
$('testApi').onclick=async()=>{try{const r=await (await request('/api/test-key',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:$('apiKey').value.trim(),consent:$('consent').checked})})).json();$('apiStatus').textContent='Connection: '+r.status}catch(e){$('apiStatus').textContent=e.message}};
