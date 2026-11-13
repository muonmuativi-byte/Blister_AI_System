const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('dashboard/preview.js','utf8')+'\n'+fs.readFileSync('dashboard/exports.js','utf8')+'\n'+fs.readFileSync('dashboard/run-history.js','utf8')+'\n'+fs.readFileSync('dashboard/history-ui.js','utf8')+'\n'+fs.readFileSync('dashboard/dashboard.js','utf8');
const html=fs.readFileSync('dashboard/index.html','utf8');
function snapshot() {
 return {run:{id:'collection-1',source:'SIMULATION'},as_of:'2026-09-10T09:00:00Z',
 current_machine:{status:'FRESH',age_seconds:1,stale_after_seconds:5,running:true,servo_ready:true,
 sample:{connected:true,speed:1401,timestamp:'2026-09-10T09:00:00Z'},alarm_assessment:{status:'ASSESSED'}},
 vision_status:{total_checked:4,OK:1,NG:1,ERROR:1,TIMEOUT:1,OK_rate_percent:50,NG_rate_percent:50,sorted_count:2,sort_mismatch:0,defects:{'Missing tablet':1}},
 products:[{product_id:'product-1',result:'NG',source:'SIMULATION',sorted_to:'NG',defect_type:'Missing tablet',inspection_time:0,timestamp:'2026-09-10T09:00:00Z'}],
 active_alarms:[]};
}
function harness(initial={}) {
 class Element {
  constructor(){this.children=[];this.style={};this.value='';this.textContent='';this.attributes={};}
  set innerHTML(_){throw new Error('Unsafe HTML');}
  appendChild(el){this.children.push(el);return el;}
  replaceChildren(...children){this.children=children;this.textContent='';}
  addEventListener(type,handler){this[type]=handler;}
  setAttribute(k,v){this.attributes[k]=v;}
  removeAttribute(k){delete this.attributes[k];}
  click(){if(this.download)h.downloads.push(this.download);}
  remove(){}
 }
 const elements=Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));
 const h={authenticated:true,role:'OBSERVER',data:snapshot(),calls:[],downloads:[],sockets:[],timeouts:[],now:1000,...initial};
 const context={Date:class extends Date {static now(){return h.wallNow ?? Date.parse('2026-09-10T09:00:00Z')+h.now-1000;}},URL:{createObjectURL(){return 'blob:test';},revokeObjectURL(){}},URLSearchParams,AbortController,TextDecoder,Blob,Image:class {constructor(){this.naturalWidth=960;this.naturalHeight=720;} async decode(){if(h.pendingDecode)await h.pendingDecode;if(h.decodeMs)h.now+=h.decodeMs;if(h.badImage)throw Error("Decode failed");}},console,setInterval(){},setTimeout(fn,delay){const item={fn,delay,active:true};h.timeouts.push(item);return item;},clearTimeout(item){if(item)item.active=false;},performance:{now:()=>h.now},
 document:{addEventListener(type,fn){h.documentEvents ??={};h.documentEvents[type]=fn;},body:new Element(),getElementById(id){assert.ok(elements[id],'Unknown DOM ID '+id);return elements[id];},createElement(){return new Element();},createElementNS(){return new Element();}},
 fetch:async(url,options)=>{
  h.calls.push({url,options});
  if(h.fail)throw new Error('Offline');
  const session={user:{id:'user-1',username:'operator',role:h.role},csrf_token:'a'.repeat(64)};
  const response=(status,data)=>({ok:status===200,status,json:async()=>data});
  if(url==='/auth/login'){
   if(h.loginFailed)return response(401,{detail:'Rejected'});
   h.authenticated=true;return response(200,session);
  }
  if(!h.authenticated)return response(401,{detail:'Login required'});
  if(h.forbidden===url)return response(403,{});
  if(url.startsWith('/exports/')) {
   if(h.exportPending)return await h.exportPending;
   if(h.exportStatus)return response(h.exportStatus,{detail:'Export failed'});
   return {ok:true,status:200,headers:{get(key){return key==='content-type' ? (h.exportType || 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet') : 'attachment; filename="Blister_backend_name.xlsx"';}},blob:async()=>({size:123})};
  }
  if(url==='/auth/me')return response(200,session);
  if(url==='/auth/logout'){h.authenticated=false;return response(200,{});}
  if(url==='/vision/preview')return h.pendingPreview ? await h.pendingPreview : (h.previewResponse ?? {ok:true,status:200,headers:{get(){return 'application/json';}},json:async()=>({status:'NO_DATA',envelope:{type:'vision_observation_v0',backend_epoch:'preview-empty',revision:0,as_of:'2026-09-10T09:00:00Z',status:'NO_DATA',age_seconds:null,stale_after_seconds:5,observation:null}})});
  if(url==='/vision/observation')return h.pendingVision ? await h.pendingVision : response(200,h.vision ?? {type:'vision_observation_v0',backend_epoch:'offline-epoch',revision:0,as_of:'2026-09-10T09:00:00Z',status:'NO_DATA',age_seconds:null,stale_after_seconds:5,observation:null});
  if(url==='/integration/status')return response(200,h.integration ?? {type:'phase09e_observability',as_of:'2026-09-10T09:00:00Z',status:'NO_DATA',age_seconds:null,stale_after_seconds:3,integration:null,reason:'INTEGRATION_NOT_STARTED'});
  if(url==='/mailbox-test/status')return response(200,h.mailbox ?? {type:'mailbox_v2_test',as_of:'2026-09-10T09:00:00Z',status:'NO_DATA',transaction:null});
  if(url==='/production-control/status')return response(200,h.productionControl ?? {authority_capable:false,recovery_state:'NOT_ATTEMPTED',recovery_retry_prohibited:false,reason:'LAUNCHER_NOT_LOCAL_WRITE_CAPABLE'});
  if(url==='/production-control/recover-boot-hold')return h.recoveryResponse ?? response(200,{status:{state:'RECOVERY_UNCERTAIN_READBACK'}});
  if(url==='/production-control/epoch-bootstrap-resume')return h.bootstrapResponse ?? response(200,{status:{state:'EPOCH_BOOTSTRAP_UNCERTAIN_READBACK'}});
  if(url==='/production-control/static-authorize')return h.staticAuthorizeResponse ?? response(200,{authority_capable:true,epoch_bootstrap_state:'COMMITTED',grant:{authority_kind:'STATIC_COMMISSIONING',job_id:'static-1',revoked:false,consumed:false}});
  if(url==='/production-control/static-cancel')return h.staticCancelResponse ?? response(200,{status:{state:'STATE125_CLOSURE_COMMITTED'},physical_done:'NOT_CLAIMED'});
  if(url==='/production-control/static-reconcile-rejected')return h.rejectedRecoveryResponse ?? response(200,{status:{state:'REJECTED_BY_PLC_RECEIVER'}});
  if(url==='/production-control/static-resume-rejected-withdrawal')return h.rejectedResumeResponse ?? response(200,{status:{state:'REJECTED_BY_PLC_RECEIVER'}});
  if(url==='/snapshot')return h.pendingSnapshot ? await h.pendingSnapshot : response(200,h.data);
  if(url.startsWith('/snapshot?'))return h.pendingScoped ? await h.pendingScoped : response(200,h.scoped ?? {...h.data,product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'}});
  if(url.startsWith('/machine-runs'))return response(200,h.runs ?? [{id:'machine-1',collection_run_id:'collection-1',status:'ACTIVE'}]);
  if(url.startsWith('/events?')){
   if(h.eventPending)return await h.eventPending;
   const params=new URLSearchParams(url.split('?')[1]);
   return response(200,params.get('cursor') ? (h.eventNext ?? {items:[],next_cursor:null}) : (h.eventPage ?? {items:[],next_cursor:null}));
  }
  if(url.startsWith('/alarms/active'))return response(200,{items:h.activeAlarms ?? [],alarm_scope:{source:'SIMULATION',flow_id:'main'},as_of:'2026-09-10T09:00:00Z'});
  if(url.startsWith('/alarms/history'))return response(200,{items:h.alarmHistory ?? [],alarm_scope:{source:'SIMULATION',flow_id:'main'},as_of:'2026-09-10T09:00:00Z'});
  if(url.endsWith('/ack')){
   if(h.ackPending)return await h.ackPending;
   if(h.ackForbidden)return response(403,{});
   for(const a of h.activeAlarms ?? []){a.acknowledged_at='2026-09-10T09:00:01Z';a.acknowledged_by='user-1';a.state='ACTIVE_ACKNOWLEDGED';}
   return response(200,{state:'ACTIVE_ACKNOWLEDGED'});
  }
  if(url==='/ai-chat'){
   if(h.aiError)throw new Error('AI unavailable');
   return h.pendingAI ? await h.pendingAI : response(200,{answer:h.answer || 'Hello'});
  }
  throw new Error('Unexpected endpoint '+url);
 }};
 if(h.withWebSocket){
  context.location={protocol:h.protocol || 'https:',host:'scada.example'};
  context.WebSocket=class {
   constructor(url,protocol){this.protocol=protocol;this.url=url;this.readyState=0;this.closeCode=null;h.sockets.push(this);}
   open(){this.readyState=1;this.onopen?.({});}
   message(value){this.onmessage?.({data:typeof value==='string' ? value : JSON.stringify(value)});}
   close(code=1000){this.readyState=3;this.closeCode=code;const handler=this.onclose;handler?.({code});}
   serverClose(code=1006){this.close(code);}
  };
 }
 vm.createContext(context);vm.runInContext(source,context);
 return {state:h,e:elements,c:context};
}
const settle=()=>new Promise(resolve=>setImmediate(resolve));

test('unauthenticated starts with me only and shows Login',async()=>{
 const h=harness({authenticated:false});await settle();
 assert.equal(h.e['scada-shell'].hidden,true);assert.equal(h.e['login-panel'].hidden,false);
 assert.deepEqual(h.state.calls.map(x=>x.url),['/auth/me']);
});
test('login success confirms auth/me, clears password, uses same-origin',async()=>{
 const h=harness({authenticated:false});await settle();
 h.e['login-username'].value='operator';h.e['login-password'].value='test-only';
 await h.c.submitLogin({preventDefault(){}});await settle();
 assert.equal(h.e['login-password'].value,'');assert.equal(h.e['scada-shell'].hidden,false);
 const urls=h.state.calls.map(x=>x.url),i=urls.indexOf('/auth/login');assert.equal(urls[i+1],'/auth/me');
 const req=h.state.calls[i].options;assert.equal(req.credentials,'same-origin');assert.equal(req.headers['X-SCADA-Request'],'1');
});
test('login error remains gated and clears password/loading',async()=>{
 const h=harness({authenticated:false,loginFailed:true});await settle();h.e['login-password'].value='test-only';
 await h.c.submitLogin({preventDefault(){}});
 assert.equal(h.e['scada-shell'].hidden,true);assert.equal(h.e['login-password'].value,'');
 assert.equal(h.e['login-button'].disabled,false);assert.match(h.e['login-message'].textContent,/không hợp lệ/);
});
test('Observer and Manager role labels have no control or ACK UI',async()=>{
 for(const role of ['OBSERVER','MANAGER']){
 const h=harness({role});await settle();assert.equal(h.e['auth-role'].textContent,role);
 assert.equal(h.e['auth-user'].textContent,'operator');
 assert.ok(h.state.calls.every(c=>!c.url.endsWith('/ack')));
 }
 assert.doesNotMatch(html,/id="(?:ack-button|manager-controls)"/);
});
test('RUN STOP and unknown are distinct without guessing missing speed',async()=>{
 const h=harness();await settle();assert.equal(h.e['machine-state'].textContent,'RUN');assert.equal(h.e['latest-speed'].textContent,'1401');
 h.state.data.current_machine.running=false;await h.c.loadDashboard();assert.equal(h.e['machine-state'].textContent,'STOP');
 h.state.data.current_machine.running=null;h.state.data.current_machine.sample.speed=null;await h.c.loadDashboard();
 assert.equal(h.e['machine-state'].textContent,'UNKNOWN');assert.equal(h.e['latest-speed'].textContent,'—');
});
test('freshness expires locally; historical production/vision marked not live',async()=>{
 const h=harness();await settle();h.state.now+=5000;h.c.refreshMachineAge();
 assert.equal(h.e['latest-speed'].textContent,'—');assert.equal(h.e['machine-state'].textContent,'UNKNOWN');
 assert.equal(h.e['connection-status'].textContent,'STALE');assert.equal(h.e.total.textContent,'4');
 assert.match(h.e['production-scope'].textContent,/LỊCH SỬ/);assert.match(h.e['vision-scope'].textContent,/đã lưu/);
 assert.equal(h.e['alarm-level'].textContent,'UNKNOWN');
});
test('STALE DISCONNECTED ENDED UNKNOWN NO_DATA invalidate live telemetry',async()=>{
 for(const status of ['STALE','DISCONNECTED','ENDED','UNKNOWN','NO_DATA','INVALID_TIMESTAMP','INVALID_DATA']){
 const h=harness();await settle();h.state.data.current_machine.status=status;await h.c.loadDashboard();
 assert.equal(h.e['latest-speed'].textContent,'—',status);assert.equal(h.e['servo-state'].textContent,'UNKNOWN',status);
 assert.equal(h.e['machine-state'].textContent,'UNKNOWN',status);
 }
});
test('missing/malformed fresh sample fails closed',async()=>{
 for(const mutate of [m=>m.sample=null,m=>m.age_seconds=null,m=>m.stale_after_seconds=0,m=>m.sample.timestamp='invalid',m=>m.sample.connected=false]){
 const h=harness();await settle();mutate(h.state.data.current_machine);await h.c.loadDashboard();
 assert.equal(h.e['latest-speed'].textContent,'—');assert.equal(h.e['machine-state'].textContent,'UNKNOWN');
 }
});
test('SIMULATION stays a source label independent of freshness',async()=>{
 const h=harness();await settle();assert.equal(h.e['header-source'].textContent,'SIMULATION');
 h.state.data.current_machine.status='STALE';await h.c.loadDashboard();
 assert.equal(h.e['header-source'].textContent,'SIMULATION');assert.equal(h.e['vision-source'].textContent,'SIMULATION');
 assert.doesNotMatch(html,/PLC CONNECTED/);
});
test('counts include ERROR TIMEOUT, use backend rates and reject invalid totals',async()=>{
 const h=harness();await settle();assert.equal(h.e.total.textContent,'4');assert.equal(h.e.ok.textContent,'1');
 assert.equal(h.e.ng.textContent,'1');assert.equal(h.e['error-count'].textContent,'1');assert.equal(h.e['timeout-count'].textContent,'1');
 assert.equal(h.e['ok-rate'].textContent,'50.00%');
 for(const invalid of [{total_checked:2},{ERROR:null},{TIMEOUT:-1}]){
 h.state.data.vision_status={...snapshot().vision_status,...invalid};await h.c.loadDashboard();assert.equal(h.e.total.textContent,'—');
 }
});
test('no collection and missing vision are not fabricated zeros',async()=>{
 const h=harness();await settle();h.state.data.run=null;h.state.data.products=[];h.state.data.current_machine.status='NO_DATA';
 await h.c.loadDashboard();assert.equal(h.e.total.textContent,'—');assert.equal(h.e['product-id'].textContent,'—');
 assert.equal(h.e['alarm-count'].textContent,'—');assert.equal(h.e['alarm-level'].textContent,'UNKNOWN');
});
test('active alarm highest severity, unknown severity never normal; stale does not clear',async()=>{
 const h=harness();await settle();
 h.state.data.active_alarms=[{code:'WARN',description:'warning',severity:'WARNING',condition_quality:'KNOWN',cleared_at:null},
 {code:'FAULT',description:'fault',severity:'CRITICAL',condition_quality:'KNOWN',cleared_at:null}];
 await h.c.loadDashboard();assert.equal(h.e['alarm-count'].textContent,'2');assert.equal(h.e['alarm-code'].textContent,'FAULT');
 assert.equal(h.e['alarm-level'].textContent,'CRITICAL');
 h.state.data.current_machine.status='STALE';await h.c.loadDashboard();assert.equal(h.e['alarm-count'].textContent,'2');
 assert.match(h.e['alarm-quality'].textContent,/UNKNOWN/);assert.equal(h.e['alarm-level'].textContent,'CRITICAL');
 h.state.data.active_alarms=[{code:'X',description:'unknown',severity:'OTHER',condition_quality:'UNKNOWN'}];await h.c.loadDashboard();
 assert.equal(h.e['alarm-level'].textContent,'UNKNOWN');
});
test('cleared/history alarm never used as active and offline differs from zero',async()=>{
 const h=harness();await settle();assert.equal(h.e['alarm-count'].textContent,'0');assert.equal(h.e['alarm-level'].textContent,'NORMAL');
 h.state.data.active_alarms=[{code:'X',description:'cleared',cleared_at:'2026-09-10',severity:'CRITICAL'}];await h.c.loadDashboard();
 assert.equal(h.e['alarm-count'].textContent,'—');
 h.state.fail=true;await h.c.loadDashboard();assert.equal(h.e['alarm-count'].textContent,'—');assert.equal(h.e.total.textContent,'—');
 assert.equal(h.e['connection-status'].textContent,'API OFFLINE');
 assert.ok(h.state.calls.every(c=>c.url!=='/latest-alarm'));
});
test('403 is visible and never presented as success',async()=>{
 const h=harness();await settle();h.state.forbidden='/snapshot';await h.c.loadDashboard();
 assert.match(h.e['page-message'].textContent,/không có quyền/);assert.equal(h.e.total.textContent,'—');
});
test('History navigation keeps fixed shell and no invented data',async()=>{
 const h=harness();await settle();h.e['nav-history'].click();
 assert.equal(h.e['home-page'].hidden,true);assert.equal(h.e['placeholder-page'].hidden,true);assert.equal(h.e['history-page'].hidden,false);
 assert.equal(h.e['placeholder-title'].textContent,'HISTORY');assert.equal(h.e['nav-history'].attributes['aria-current'],'page');
 h.e['back-home'].click();assert.equal(h.e['home-page'].hidden,false);
});
test('AI literal rendering, pinned collection and concurrent send guard',async()=>{
 const h=harness({answer:'<img src=x onerror=alert(1)>\ntext'});await settle();
 h.e.aiQuestion.value='<b>question</b>';const pending=h.c.askAI();h.e.aiQuestion.value='second';await h.c.askAI();await pending;
 assert.equal(h.e['ai-chat-window'].children.length,2);
 assert.equal(h.e['ai-chat-window'].children[0].children[1].textContent,'<b>question</b>');
 assert.equal(h.e['ai-chat-window'].children[1].children[1].textContent,h.state.answer);
 const calls=h.state.calls.filter(c=>c.url==='/ai-chat');assert.equal(calls.length,1);
 assert.equal(JSON.parse(calls[0].options.body).run_id,'collection-1');assert.equal(calls[0].options.headers['X-CSRF-Token'],'a'.repeat(64));
 assert.equal(h.e['ask-button'].disabled,false);
});
test('AI Enter sends, Shift Enter/composition do not; errors release loading',async()=>{
 const h=harness({aiError:true});await settle();h.e.aiQuestion.value='help';let prevented=0;
 h.e.aiQuestion.keydown({key:'Enter',shiftKey:true,preventDefault(){prevented++;}});await settle();
 assert.equal(h.state.calls.filter(c=>c.url==='/ai-chat').length,0);
 h.e.aiQuestion.keydown({key:'Enter',isComposing:true,preventDefault(){prevented++;}});
 h.e.aiQuestion.keydown({key:'Enter',preventDefault(){prevented++;}});await settle();
 assert.equal(prevented,1);assert.match(h.e['ai-chat-window'].children[1].children[1].textContent,/AI unavailable/);
 assert.equal(h.e['ask-button'].disabled,false);
});
test('runtime alarm/product/username text cannot inject HTML',async()=>{
 const h=harness();await settle();const attack='<svg onload=alert(1)>';
 h.state.data.products[0].product_id=attack;h.state.data.products[0].defect_type=attack;
 h.state.data.active_alarms=[{code:attack,description:attack,severity:'WARNING',condition_quality:'KNOWN'}];
 await h.c.loadDashboard();assert.equal(h.e['product-id'].textContent,attack);assert.equal(h.e['alarm-message'].textContent,attack);
 assert.doesNotMatch(source,/innerHTML|localStorage|sessionStorage/);
});
test('logout revoke request clears all data and 401 restores Login',async()=>{
 const h=harness();await settle();await h.c.logoutUser();
 assert.equal(h.e['scada-shell'].hidden,true);assert.equal(h.e.total.textContent,'—');assert.equal(h.e['ai-chat-window'].children.length,0);
 const logout=h.state.calls.find(c=>c.url==='/auth/logout');assert.equal(logout.options.headers['X-CSRF-Token'],'a'.repeat(64));
 h.state.authenticated=true;await h.c.restoreSession();await settle();h.state.authenticated=false;await h.c.loadDashboard();
 assert.equal(h.e['login-panel'].hidden,false);assert.equal(h.e['latest-speed'].textContent,'—');
});
test('in-flight snapshot cannot restore data after logout',async()=>{
 const h=harness();await settle();let finish;
 h.state.pendingSnapshot=new Promise(resolve=>finish=resolve);const pending=h.c.loadDashboard();
 await h.c.logoutUser();finish({ok:true,status:200,json:async()=>snapshot()});await pending;
 assert.equal(h.e['scada-shell'].hidden,true);assert.equal(h.e.total.textContent,'—');
});
test('HTML uses unique IDs and local scripts; AI has dedicated scroll area',()=>{
 const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(ids.length,new Set(ids).size);
 for(const m of source.matchAll(/(?:byId|text|badge)\('([^']+)'/g)){if(!['nav-','prod-','vis-','hist-'].includes(m[1]))assert.ok(ids.includes(m[1]),m[1]);}
 assert.doesNotMatch(html,/<script[^>]+https:|canvas|onclick=/);
 const css=fs.readFileSync('dashboard/style.css','utf8');assert.match(css,/#ai-chat-window\{[^}]*overflow-y:auto/);
});

test('three detail pages navigate for both roles while Home remains intact',async()=>{
 for(const role of ['OBSERVER','MANAGER']){
  const h=harness({role});await settle();
  for(const page of ['overview','production','vision']){
   h.e['nav-'+page].click();assert.equal(h.e[page+'-page'].hidden,false);
   assert.equal(h.e['placeholder-page'].hidden,true);assert.equal(h.e['home-page'].hidden,true);
  }
  h.e['nav-home'].click();assert.equal(h.e['home-page'].hidden,false);
 }
});
test('Overview global telemetry never fabricates subsystem states',async()=>{
 const h=harness();await settle();assert.equal(h.e['ov-machine'].textContent,'RUN');
 assert.equal(h.e['ov-source'].textContent,'SIMULATION');
 assert.equal(h.e['ov-run'].textContent,'machine-1');
 assert.match(html,/camera-preview-viewport/);assert.match(html,/NOT_EVALUATED/);assert.doesNotMatch(html,/class="process-block"/);
 assert.match(html,/Trạng thái máy tổng thể không xác nhận trạng thái từng cụm thiết bị/);
 h.state.data.current_machine.status='DISCONNECTED';await h.c.loadDashboard();
 assert.equal(h.e['ov-machine'].textContent,'UNKNOWN');assert.equal(h.e['ov-speed'].textContent,'—');
 assert.equal(h.e['ov-quality'].textContent,'DISCONNECTED');
 h.state.fail=true;await h.c.loadDashboard();assert.equal(h.e['ov-quality'].textContent,'API OFFLINE');
});
test('Production requests machine-scoped snapshot and never uses collection totals',async()=>{
 const h=harness();await settle();
 h.state.scoped={...snapshot(),product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'},
 vision_status:{total_checked:1,OK:1,NG:0,ERROR:0,TIMEOUT:0,OK_rate_percent:100,NG_rate_percent:0,sorted_count:1,sort_mismatch:0}};
 await h.c.loadDashboard();
 assert.equal(h.e.total.textContent,'4');assert.equal(h.e['prod-total'].textContent,'1');
 assert.equal(h.e['prod-sorted'].textContent,'1');assert.equal(h.e['prod-mismatch'].textContent,'0');
 assert.ok(h.state.calls.some(c=>c.url==='/snapshot?run_id=collection-1&machine_run_id=machine-1'));
});
test('Production no active run or stale telemetry removes live numbers/table',async()=>{
 const h=harness();await settle();assert.equal(h.e['prod-total'].textContent,'4');
 h.state.runs=[];await h.c.loadDashboard();assert.equal(h.e['prod-total'].textContent,'—');
 assert.equal(h.e['prod-rows'].children.length,0);
 h.state.runs=undefined;await h.c.loadDashboard();h.state.now+=5000;h.c.refreshMachineAge();
 assert.equal(h.e['prod-total'].textContent,'—');assert.equal(h.e['prod-rows'].children.length,0);
 assert.match(h.e['vis-summary-scope'].textContent,/LỊCH SỬ/);assert.equal(h.e['vis-total'].textContent,'4');
});
test('Production rows are bounded to ten and preserve all result types safely',async()=>{
 const h=harness();await settle();
 h.state.data.products=Array.from({length:12},(_,i)=>({...snapshot().products[0],result:['OK','NG','ERROR','TIMEOUT'][i%4],product_id:'<svg onload=alert(1)>',defect_type:'<b>defect</b>'}));
 await h.c.loadDashboard();const rows=h.e['prod-rows'].children;assert.equal(rows.length,10);
 assert.deepEqual(rows.slice(0,4).map(r=>r.children[2].textContent),['OK','NG','ERROR','TIMEOUT']);
 assert.equal(rows[0].children[1].textContent,'<svg onload=alert(1)>');
 assert.equal(rows[0].children[3].textContent,'<b>defect</b>');
 assert.match(rows[0].children[5].textContent,/mô phỏng/);
});
test('Vision latest result defects summary and simulation time are evidence labeled',async()=>{
 const h=harness();await settle();
 for(const result of ['OK','NG','ERROR','TIMEOUT']) {
  h.state.data.products[0].result=result;await h.c.loadDashboard();assert.equal(h.e['vis-result'].textContent,result);
 }
 assert.equal(h.e['vis-defect'].textContent,'Missing tablet');
 assert.equal(h.e['vis-defects'].children[0].children[1].textContent,'1');
 assert.match(h.e['vis-status'].textContent,/NOT AVAILABLE/);
 assert.match(h.e['vis-time-note'].textContent,/không phải benchmark/);
 assert.match(h.e['vis-summary-scope'].textContent,/collection-1/);
});
test('missing fields and invalid scoped identity fail closed',async()=>{
 const h=harness();await settle();
 h.state.scoped={...snapshot(),product_scope:{collection_run_id:'other',machine_run_id:'other'}};
 h.state.data.products=[{}];h.state.data.vision_status.defects=null;await h.c.loadDashboard();
 assert.equal(h.e['prod-total'].textContent,'—');assert.equal(h.e['vis-result'].textContent,'UNKNOWN');
 assert.equal(h.e['vis-time'].textContent,'—');assert.match(h.e['vis-defects'].textContent,/chưa khả dụng/);
});
test('Vision defect labels render literal XSS text and logout clears detail pages',async()=>{
 const h=harness();await settle();const attack='<img src=x onerror=alert(1)>';
 h.state.data.vision_status.defects={[attack]:1};h.state.data.products[0].defect_type=attack;
 await h.c.loadDashboard();assert.equal(h.e['vis-defects'].children[0].children[0].textContent,attack);
 assert.equal(h.e['vis-defect'].textContent,attack);
 await h.c.logoutUser();assert.equal(h.e['vis-defect'].textContent,'—');
 assert.equal(h.e['prod-rows'].children.length,0);assert.equal(h.e['ov-product'].textContent,'—');
});
test('late scoped response after logout cannot restore production',async()=>{
 const h=harness();await settle();let finish;
 h.state.pendingScoped=new Promise(resolve=>finish=resolve);const pending=h.c.loadDashboard();await settle();
 await h.c.logoutUser();
 finish({ok:true,status:200,json:async()=>({...snapshot(),product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'}})});
 await pending;assert.equal(h.e['prod-total'].textContent,'—');assert.equal(h.e['scada-shell'].hidden,true);
});

test('fresh collection poll cannot renew cached production freshness during a slow scoped request',async()=>{
 const h=harness();await settle();assert.equal(h.e['prod-total'].textContent,'4');
 h.state.now+=5000;let finish;
 h.state.pendingScoped=new Promise(resolve=>finish=resolve);const pending=h.c.loadDashboard();await settle();
 h.c.refreshMachineAge();
 assert.equal(h.e['prod-total'].textContent,'—');
 finish({ok:true,status:200,json:async()=>({...snapshot(),product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'}})});
 await pending;
});

function eventItem(id='event-1') {
 return {event_id:id,timestamp:'2026-09-10T09:00:00Z',category:'SYSTEM',event_type:'GATEWAY_STARTED',source:'SIMULATION',message:'Gateway started',actor_name:null,actor_id:null,machine_run_id:null,collection_run_id:'collection-1'};
}
function alarmItem(extra={}) {
 return {alarm_instance_id:'alarm-1',code:'PLC_ALARM',description:'Alarm condition',source:'SIMULATION',severity:'CRITICAL',
 state:'ACTIVE_UNACKNOWLEDGED',condition_quality:'KNOWN',last_observed_at:'2026-09-10T09:00:00Z',raised_at:'2026-09-10T09:00:00Z',
 acknowledged_at:null,acknowledged_by:null,cleared_at:null,...extra};
}
test('Events render newest API order, null actor and literal XSS messages',async()=>{
 const e=eventItem();e.message='<img src=x onerror=alert(1)>';
 const h=harness({eventPage:{items:[e],next_cursor:null}});await settle();await h.c.loadEvents();
 const row=h.e['event-rows'].children[0];assert.equal(row.children[2].textContent,e.message);
 assert.equal(row.children[4].textContent,'—');assert.equal(row.children[3].children[0].textContent,'SIMULATION');
});
test('Events filters use API time/category/type/source/run and opaque cursor',async()=>{
 const h=harness({eventPage:{items:[eventItem()],next_cursor:'opaque+/='},eventNext:{items:[eventItem('event-2')],next_cursor:null}});await settle();
 h.e['event-category'].value='MACHINE';h.e['event-type'].value='MACHINE_RUN_STARTED';h.e['event-source'].value='SIMULATION';
 h.e['event-run'].value='12345678-1234-1234-1234-123456789abc';
 h.e['event-start'].value='2026-09-10T08:00';await h.c.applyEvents({preventDefault(){}});
 await h.c.loadEvents(true);
 const req=h.state.calls.filter(c=>c.url.startsWith('/events?')).at(-1);const params=new URLSearchParams(req.url.split('?')[1]);
 assert.equal(params.get('cursor'),'opaque+/=');assert.equal(params.get('limit'),'50');assert.equal(params.get('category'),'MACHINE');
 assert.equal(params.get('start'),new Date('2026-09-10T08:00').toISOString());
 assert.equal(params.get('machine_run_id'),h.e['event-run'].value);assert.equal(h.e['event-rows'].children.length,2);
 assert.equal(h.e['events-more'].disabled,true);
 h.e['events-reset'].click();await settle();assert.equal(h.e['event-category'].value,'');
 assert.equal(h.state.calls.filter(c=>c.url.startsWith('/events?')).at(-1).url,'/events?limit=50');
});
test('Events empty/error and invalid ranges are explicit',async()=>{
 const h=harness();await settle();await h.c.loadEvents();assert.match(h.e['events-status'].textContent,/Không có event/);
 h.e['event-start'].value='2026-09-11T00:00';h.e['event-end'].value='2026-09-10T00:00';
 const before=h.state.calls.length;await h.c.applyEvents({preventDefault(){}});assert.equal(h.state.calls.length,before);
 h.state.fail=true;await h.c.loadEvents();assert.match(h.e['events-status'].textContent,/Không tải được/);
 assert.equal(h.e['event-rows'].children.length,0);
});
test('Events stale filter response cannot overwrite new results',async()=>{
 const h=harness();await settle();let finish;
 h.state.eventPending=new Promise(resolve=>finish=resolve);const pending=h.c.loadEvents();
 h.state.eventPending=null;h.state.eventPage={items:[eventItem('new')],next_cursor:null};await h.c.loadEvents();
 finish({ok:true,status:200,json:async()=>({items:[eventItem('old')],next_cursor:'old'})});await pending;
 assert.equal(h.e['event-rows'].children.length,1);assert.equal(h.e['events-more'].disabled,true);
});
test('Alarms active acknowledged stays active, cleared only in history',async()=>{
 const acked=alarmItem({state:'ACTIVE_ACKNOWLEDGED',acknowledged_at:'2026-09-10T09:01:00Z',acknowledged_by:'manager-id'});
 const cleared=alarmItem({alarm_instance_id:'cleared',state:'CLOSED',cleared_at:'2026-09-10T09:02:00Z',acknowledged_at:'2026-09-10T09:01:00Z'});
 const h=harness({activeAlarms:[acked],alarmHistory:[acked,cleared]});await settle();await h.c.loadAlarms();
 assert.equal(h.e['active-rows'].children.length,1);assert.equal(h.e['history-rows'].children.length,1);
 assert.equal(h.e['active-rows'].children[0].children[1].children[0].textContent,'ACTIVE_ACKNOWLEDGED');
 assert.match(h.e['active-rows'].children[0].children[1].children[1].textContent,/ACK ≠ CLEAR/);
 assert.equal(h.e['history-rows'].children[0].children[1].children[0].textContent,'CLOSED');
});
test('Manager ACK uses session CSRF no actor body, refreshes and preserves active',async()=>{
 const h=harness({role:'MANAGER',activeAlarms:[alarmItem()],alarmHistory:[alarmItem()]});await settle();await h.c.loadAlarms();
 assert.equal(h.e['active-rows'].children[0].children[7].children.length,1);
 await h.c.acknowledgeAlarm('alarm-1');
 const req=h.state.calls.find(c=>c.url==='/alarms/alarm-1/ack');
 assert.equal(req.options.method,'POST');assert.equal(req.options.body,undefined);assert.equal(req.options.headers['X-CSRF-Token'],'a'.repeat(64));
 assert.equal(h.e['active-rows'].children.length,1);assert.equal(h.e['active-rows'].children[0].children[7].textContent,'Đã ACK');
 assert.ok(h.state.calls.filter(c=>c.url.startsWith('/alarms/history')).length>=2);
 await h.c.acknowledgeAlarm('alarm-1');assert.equal(h.state.calls.filter(c=>c.url.endsWith('/ack')).length,1);
});
test('Observer has no ACK action or request; backend403 is visible for Manager',async()=>{
 const h=harness({activeAlarms:[alarmItem()]});await settle();await h.c.loadAlarms();
 assert.equal(h.e['active-rows'].children[0].children[7].children.length,0);
 await h.c.acknowledgeAlarm('alarm-1');assert.ok(!h.state.calls.some(c=>c.url.endsWith('/ack')));
 h.state.role='MANAGER';await h.c.restoreSession();await settle();await h.c.loadAlarms();h.state.ackForbidden=true;
 await h.c.acknowledgeAlarm('alarm-1');assert.match(h.e['ack-status'].textContent,/không có quyền/);
 assert.equal(h.e['active-rows'].children[0].children[7].children[0].disabled,false);
});
test('ACK loading disables repeat send and error permits safe retry',async()=>{
 const h=harness({role:'MANAGER',activeAlarms:[alarmItem()]});await settle();await h.c.loadAlarms();let finish;
 h.state.ackPending=new Promise(resolve=>finish=resolve);const pending=h.c.acknowledgeAlarm('alarm-1');
 assert.equal(h.e['active-rows'].children[0].children[7].children[0].disabled,true);
 await h.c.acknowledgeAlarm('alarm-1');assert.equal(h.state.calls.filter(c=>c.url.endsWith('/ack')).length,1);
 finish({ok:false,status:503,json:async()=>({})});await pending;
 assert.match(h.e['ack-status'].textContent,/chưa được xác nhận/);assert.equal(h.e['active-rows'].children[0].children[7].children[0].disabled,false);
});
test('Alarm severity unknown/empty/error and XSS safe fields',async()=>{
 const h=harness();await settle();await h.c.loadAlarms();assert.match(h.e['active-empty'].textContent,/Không có active/);
 const attack='<svg onload=alert(1)>';
 h.state.activeAlarms=[alarmItem({description:attack,severity:'WARNING',acknowledged_by:attack})];await h.c.loadAlarms();
 assert.equal(h.e['active-rows'].children[0].children[0].children[0].className,'badge warning');
 assert.equal(h.e['active-rows'].children[0].children[2].children[0].textContent,attack);
 h.state.activeAlarms=[alarmItem({severity:'NORMAL'})];await h.c.loadAlarms();
 assert.equal(h.e['active-rows'].children[0].children[0].children[0].textContent,'UNKNOWN');
 h.state.fail=true;await h.c.loadAlarms();assert.equal(h.e['active-count'].textContent,'—');
 assert.equal(h.e['active-rows'].children.length,0);assert.match(h.e['active-empty'].textContent,/Không đọc được/);
});
test('role downgrade clears AUTH history, cursor and ACK controls',async()=>{
 const h=harness({role:'MANAGER',eventPage:{items:[{...eventItem(),category:'AUTH'}],next_cursor:'manager-cursor'},activeAlarms:[alarmItem()]});
 await settle();await h.c.loadEvents();await h.c.loadAlarms();
 h.state.role='OBSERVER';await h.c.restoreSession();await settle();
 assert.equal(h.e['event-rows'].children.length,0);assert.equal(h.e['events-more'].disabled,true);
 assert.equal(h.e['event-auth-option'].disabled,true);
});
test('event response after logout does not restore history',async()=>{
 const h=harness();await settle();let finish;
 h.state.eventPending=new Promise(resolve=>finish=resolve);const pending=h.c.loadEvents();await h.c.logoutUser();
 finish({ok:true,status:200,json:async()=>({items:[eventItem()],next_cursor:'old'})});await pending;
 assert.equal(h.e['event-rows'].children.length,0);
});

function historicalRun(status='ENDED') {
 return {id:'machine-1',collection_run_id:'collection-1',source:'SIMULATION',status,
 started_at:'2026-09-10T09:00:00Z',ended_at:status==='ACTIVE'?null:'2026-09-10T09:01:00Z',
 duration_seconds:status==='ENDED'?60:null,end_reason:status==='ENDED'?'STOP':null};
}
function historicalSnapshot() {
 const data=snapshot();data.current_machine.status='STALE';
 data.product_scope={collection_run_id:'collection-1',machine_run_id:'machine-1'};
 data.vision_status.pending_count=2;
 data.products=['OK','NG','ERROR','TIMEOUT'].map((result,i)=>({product_id:'id-'+i,result,source:'SIMULATION',
 collection_run_id:'collection-1',machine_run_id:'machine-1',defect_type:'<img src=x onerror=alert(1)>',
 sorted_to:'UNKNOWN',inspection_time:i===3?null:i,inspection_timestamp:'2026-09-10T09:00:0'+i+'Z',timestamp:'2026-09-10T09:00:0'+i+'Z'}));
 return data;
}
test('History list and selection work for both roles, retaining historical values despite stale live data',async()=>{
 for(const role of ['MANAGER','OBSERVER']) {
  const h=harness({role,runs:[historicalRun()],scoped:historicalSnapshot()});await settle();
  h.c.navigate('history');await settle();assert.equal(h.e['run-rows'].children.length,1);
  await h.c.selectHistoryRun('machine-1');assert.equal(h.e['hist-total'].textContent,'4');
  assert.equal(h.e['hist-pending'].textContent,'2');assert.equal(h.e['hist-ok-rate'].textContent,'50.00%');
  for(const id of ['ok','ng','error','timeout'])assert.equal(h.e['hist-'+id].textContent,'1');
  assert.match(h.e['hist-status'].textContent,/HISTORICAL \/ ENDED/);assert.match(h.e['hist-times'].textContent,/60 s/);
  assert.equal(h.e['hist-source'].textContent,'SIMULATION');
  h.state.now+=999999;h.c.refreshMachineAge();assert.equal(h.e['hist-total'].textContent,'4');
  assert.ok(h.state.calls.some(c=>c.url.includes('run_id=collection-1&machine_run_id=machine-1')));
 }
});
test('History ACTIVE and INTERRUPTED never invent final duration or observed STOP',async()=>{
 for(const status of ['ACTIVE','INTERRUPTED']) {
  const h=harness({runs:[historicalRun(status)],scoped:historicalSnapshot()});await settle();
  await h.c.loadRunHistory();await h.c.selectHistoryRun('machine-1');
  assert.match(h.e['hist-status'].textContent,new RegExp(status));assert.match(h.e['hist-times'].textContent,/Duration: —/);
  if(status==='ACTIVE')assert.match(h.e['hist-times'].textContent,/End: —/);
  else assert.match(h.e['hist-times'].textContent,/không phải STOP/);
 }
});
test('History time filters are sent to backend and reset restores bounded default',async()=>{
 const h=harness({runs:[]});await settle();
 h.e['runs-start'].value='2026-09-01T00:00';h.e['runs-end'].value='2026-09-11T00:00';
 h.e['runs-filter'].submit({preventDefault(){}});await settle();
 const url=h.state.calls.at(-1).url,q=new URLSearchParams(url.split('?')[1]);
 assert.equal(q.get('start'),new Date('2026-09-01T00:00').toISOString());
 assert.equal(q.get('end'),new Date('2026-09-11T00:00').toISOString());
 assert.match(h.e['runs-status'].textContent,/Không có machine run/);
 const count=h.state.calls.length;h.e['runs-start'].value='2026-09-12T00:00';h.e['runs-filter'].submit({preventDefault(){}});
 assert.equal(h.state.calls.length,count);assert.match(h.e['runs-status'].textContent,/From phải/);
 h.e['runs-reset'].click();await settle();assert.equal(h.state.calls.at(-1).url,'/machine-runs?');
});
test('History products and charts map real result values without cumulative or speed inference',async()=>{
 const data=historicalSnapshot(),h=harness({runs:[historicalRun()],scoped:data});await settle();
 await h.c.loadRunHistory();await h.c.selectHistoryRun('machine-1');
 assert.equal(h.e['hist-products'].children.length,4);
 for(let i=0;i<4;i++) {
  assert.equal(h.e['hist-products'].children[i].children[2].children[0].textContent,['OK','NG','ERROR','TIMEOUT'][i]);
  assert.equal(h.e['hist-products'].children[i].children[3].textContent,'<img src=x onerror=alert(1)>');
 }
 const mapping=h.c.historyChartData(data);
 assert.equal(JSON.stringify(mapping.distribution),JSON.stringify([{label:'OK',value:1},{label:'NG',value:1}]));
 assert.equal(mapping.inspections.length,3);assert.equal(mapping.inspections[0].value,0);
 assert.ok(mapping.inspections[0].time<mapping.inspections[2].time);
 assert.equal(h.e['hist-distribution'].children[0].attributes.role,'img');
 assert.match(h.e['hist-chart-note'].textContent,/không phải benchmark/);
 assert.match(html,/Speed \/ Production cumulative: NOT AVAILABLE/);
});
test('History missing summary and empty products show unknown and empty charts, not invented zero',async()=>{
 const data=historicalSnapshot();data.vision_status={};data.products=[];
 const h=harness({runs:[historicalRun()],scoped:data});await settle();await h.c.loadRunHistory();await h.c.selectHistoryRun('machine-1');
 assert.equal(h.e['hist-total'].textContent,'—');assert.equal(h.e['hist-pending'].textContent,'—');
 assert.match(h.e['hist-distribution'].textContent,/Chưa có/);assert.match(h.e['hist-inspections'].textContent,/Không có/);
 assert.match(h.e['hist-product-note'].textContent,/chưa có product/);
 const mapped=h.c.historyChartData({...data,products:[{inspection_time:-1,timestamp:'invalid'},{inspection_time:null,timestamp:'2026-09-10T00:00:00Z'}]});
 assert.equal(mapped.inspections.length,0);
});
test('History wrong scope fails closed and request errors cannot retain old selected values',async()=>{
 const data=historicalSnapshot(),h=harness({runs:[historicalRun()],scoped:data});await settle();
 await h.c.loadRunHistory();await h.c.selectHistoryRun('machine-1');assert.equal(h.e['hist-total'].textContent,'4');
 data.products[0].machine_run_id='other';await h.c.selectHistoryRun('machine-1');
 assert.equal(h.e['hist-total'].textContent,'—');assert.match(h.e['hist-status'].textContent,/không khớp/);
 h.state.fail=true;await h.c.loadRunHistory();assert.equal(h.e['run-rows'].children.length,0);assert.match(h.e['runs-status'].textContent,/Offline/);
});
test('History pending selection is invalidated by reset and logout',async()=>{
 for(const action of ['reset','logout']) {
  const h=harness({runs:[historicalRun()],scoped:historicalSnapshot()});await settle();await h.c.loadRunHistory();
  let resolve;h.state.pendingScoped=new Promise(r=>resolve=r);
  const pending=h.c.selectHistoryRun('machine-1');assert.match(h.e['hist-status'].textContent,/Đang tải/);
  if(action==='reset')await h.c.loadRunHistory();else h.c.showLogin('Logged out');
  resolve({ok:true,status:200,json:async()=>historicalSnapshot()});await pending;
  assert.equal(h.e['hist-total'].textContent,'—');assert.equal(h.e['hist-products'].children.length,0);
 }
});


test('Excel History downloads only selected run with response filename and no workbook data upload',async()=>{
 const h=harness({runs:[historicalRun()],scoped:historicalSnapshot()});await settle();
 assert.equal(h.e['history-export'].disabled,true);
 await h.c.loadRunHistory();await h.c.selectHistoryRun('machine-1');await h.c.downloadReport('history');
 assert.deepEqual(h.state.downloads,['Blister_backend_name.xlsx']);
 const req=h.state.calls.find(c=>c.url.startsWith('/exports/'));
 assert.equal(req.url,'/exports/history.xlsx?machine_run_id=machine-1');assert.equal(req.options.body,undefined);
 assert.equal(req.options.credentials,'same-origin');assert.match(h.e['history-export-status'].textContent,/Đã tải/);
});
test('Excel Events uses applied filters without cursor or draft inputs; Alarms pins displayed collection',async()=>{
 const h=harness();await settle();h.e['event-category'].value='MACHINE';h.e['event-source'].value='SIMULATION';
 await h.c.applyEvents({preventDefault(){}});h.e['event-category'].value='AUTH';await h.c.downloadReport('events');
 const req=h.state.calls.find(c=>c.url.startsWith('/exports/events'));
 const q=new URLSearchParams(req.url.split('?')[1]);assert.equal(q.get('category'),'MACHINE');assert.equal(q.get('source'),'SIMULATION');assert.equal(q.has('cursor'),false);
 await h.c.loadAlarms();await h.c.downloadReport('alarms');assert.ok(h.state.calls.some(c=>c.url==='/exports/alarms.xlsx?run_id=collection-1'));
});
test('Excel loading prevents duplicate download, shows errors and validates content type',async()=>{
 const h=harness();await settle();await h.c.loadEvents();
 let resolve;h.state.exportPending=new Promise(r=>resolve=r);const work=h.c.downloadReport('events');
 assert.equal(h.e['events-export'].disabled,true);await h.c.downloadReport('events');
 assert.equal(h.state.calls.filter(c=>c.url.startsWith('/exports/')).length,1);
 resolve({ok:false,status:413,json:async()=>({detail:'Too many rows'})});await work;
 assert.match(h.e['events-export-status'].textContent,/Too many rows/);assert.equal(h.e['events-export'].disabled,false);
 h.state.exportPending=null;h.state.exportType='text/html';await h.c.downloadReport('events');
 assert.equal(h.state.downloads.length,0);assert.match(h.e['events-export-status'].textContent,/không phải workbook/);
 h.state.exportStatus=403;await h.c.downloadReport('events');assert.match(h.e['events-export-status'].textContent,/không có quyền/);
});
test('Excel expired session returns Login; late download cannot survive logout or changed scope',async()=>{
 const h=harness();await settle();await h.c.loadEvents();h.state.exportStatus=401;await h.c.downloadReport('events');
 assert.equal(h.e['login-panel'].hidden,false);assert.equal(h.state.downloads.length,0);
 for(const mode of ['logout','filter']) {
  const h=harness();await settle();await h.c.loadEvents();let resolve;
  h.state.exportPending=new Promise(r=>resolve=r);const pending=h.c.downloadReport('events');
  if(mode==='logout')h.c.showLogin('logout');else {h.e['event-category'].value='SYSTEM';await h.c.applyEvents({preventDefault(){}});}
  resolve({ok:true,status:200,headers:{get:()=> 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'},blob:async()=>({})});await pending;
  assert.equal(h.state.downloads.length,0);
 }
});


test('authenticated WebSocket uses wss and suppresses base REST polling while open',async()=>{
 const h=harness({withWebSocket:true,runs:[]});await settle();await settle();
 assert.equal(h.state.sockets.length,1);const socket=h.state.sockets[0];
 assert.equal(socket.url,'wss://scada.example/ws/snapshot');assert.equal(socket.protocol,'vision-observation-v0.1');socket.open();
 const before=h.state.calls.filter(x=>x.url==='/snapshot').length;
 await h.c.loadDashboard();
 assert.equal(h.state.calls.filter(x=>x.url==='/snapshot').length,before);
 const data=snapshot();data.as_of='2026-09-10T09:00:01Z';data.current_machine.sample.speed=777;
 socket.message(data);await settle();await settle();
 assert.equal(h.e['latest-speed'].textContent,'777');
});

test('WebSocket snapshot rejects out-of-order data',async()=>{
 const h=harness({withWebSocket:true,runs:[]});await settle();await settle();const socket=h.state.sockets[0];socket.open();
 const newer=snapshot();newer.as_of='2026-09-10T09:00:05Z';newer.current_machine.sample.speed=555;
 socket.message(newer);await settle();await settle();
 const older=snapshot();older.as_of='2026-09-10T09:00:04Z';older.current_machine.sample.speed=444;
 socket.message(older);await settle();
 assert.equal(h.e['latest-speed'].textContent,'555');
});

test('WebSocket close restores REST fallback and schedules bounded reconnect',async()=>{
 const h=harness({withWebSocket:true,runs:[]});await settle();await settle();const socket=h.state.sockets[0];socket.open();
 const before=h.state.calls.filter(x=>x.url==='/snapshot').length;
 h.state.data={...snapshot(),as_of:'2026-09-10T09:00:02Z'};socket.serverClose();await settle();await settle();
 assert.ok(h.state.calls.filter(x=>x.url==='/snapshot').length>before);
 const retry=h.state.timeouts.find(x=>x.active && x.delay===1000);assert.ok(retry);retry.fn();
 assert.equal(h.state.sockets.length,2);
});

test('logout closes WebSocket and does not reconnect it',async()=>{
 const h=harness({withWebSocket:true,runs:[]});await settle();await settle();const socket=h.state.sockets[0];socket.open();
 await h.c.logoutUser();await settle();
 assert.equal(socket.closeCode,1000);assert.equal(h.e['login-panel'].hidden,false);
 assert.equal(h.state.sockets.length,1);
});

test('malformed WebSocket payload is rejected without unsafe rendering',async()=>{
 const h=harness({withWebSocket:true,runs:[]});await settle();await settle();const socket=h.state.sockets[0];socket.open();
 socket.message('{not-json');await settle();
 assert.equal(socket.closeCode,1008);
 assert.equal(h.e['machine-state'].textContent,'RUN');
});


test('queued WebSocket snapshot ages from receipt even while scoped REST blocks rendering',async()=>{
 const h=harness({withWebSocket:true});await settle();await settle();const socket=h.state.sockets[0];socket.open();
 let release;h.state.pendingScoped=new Promise(resolve=>release=resolve);
 const first=snapshot();first.as_of='2026-09-10T09:00:01Z';socket.message(first);await settle();
 const queued=snapshot();queued.as_of='2026-09-10T09:00:02Z';socket.message(queued);
 h.state.now+=10000;h.state.pendingScoped=null;
 release({ok:true,status:200,json:async()=>({...first,product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'}})});
 await settle();await settle();h.c.refreshMachineAge();
 assert.equal(h.e['connection-status'].textContent,'STALE');
 assert.equal(h.e['machine-state'].textContent,'UNKNOWN');
 assert.equal(h.e['latest-speed'].textContent,'—');
 assert.equal(h.e['prod-total'].textContent,'—');
});

test('old server as_of cannot become fresh on WebSocket arrival or REST fallback',async()=>{
 for(const withWebSocket of [false,true]){
  const h=harness({withWebSocket,runs:[]});await settle();await settle();
  h.state.wallNow=Date.parse('2026-09-10T09:00:30Z');
  const old=snapshot();old.as_of='2026-09-10T09:00:01Z';
  if(withWebSocket){h.state.sockets[0].open();h.state.sockets[0].message(old);}else{h.state.data=old;await h.c.loadDashboard();}
  await settle();h.c.refreshMachineAge();
  assert.equal(h.e['connection-status'].textContent,'STALE');assert.equal(h.e['latest-speed'].textContent,'—');
 }
});


test('silent WebSocket locally ages fresh data; explicit quality never becomes fresh',async()=>{
 const h=harness({withWebSocket:true,runs:[]});await settle();await settle();const socket=h.state.sockets[0];socket.open();
 socket.message(snapshot());await settle();h.state.now+=6000;h.c.refreshMachineAge();
 assert.equal(h.e['connection-status'].textContent,'STALE');assert.equal(h.e['machine-state'].textContent,'UNKNOWN');
 for(const status of ['STALE','DISCONNECTED','UNKNOWN']){
  const data=snapshot();data.current_machine.status=status;socket.message(data);await settle();
  assert.equal(h.e['connection-status'].textContent,status);assert.equal(h.e['latest-speed'].textContent,'—');
 }
});

function visionEnvelope(patch={}) {
 return {type:'vision_observation_v0',backend_epoch:'vision-epoch',revision:1,
 as_of:'2026-09-10T09:00:00Z',status:'FRESH',age_seconds:0,stale_after_seconds:5,
 observation:{schema_version:'vision-observation-v0.1',source:'REAL',camera_status:'STREAMING',
 detection_status:'DETECTED',quality_status:'NOT_EVALUATED',model_stage:'DETECTION_ONLY',product_id:null,
 frame_width_px:1280,frame_height_px:960,detection_count:1,
 detections:[{class_name:'Blister',confidence:.8,bbox_xyxy_px:[0,0,100,200],center_px:[50,100]}],
 observed_at:'2026-09-10T09:00:00Z',server_received_at:'2026-09-10T09:00:00Z',
 captured_at:null,fps:26.3,inference_ms:null,...patch}};
}
test('V0 REAL detection coexists with SIMULATION counters and has no product quality',async()=>{
 const h=harness({vision:visionEnvelope()});await settle();await settle();
 assert.equal(h.e['v0-source'].textContent,'REAL');assert.equal(h.e['header-source'].textContent,'SIMULATION');
 assert.equal(h.e['v0-count'].textContent,'1');assert.equal(h.e['ok'].textContent,'1');
 assert.equal(h.e['v0-rows'].children[0].children[0].textContent,'Blister');
 assert.match(html,/NOT_EVALUATED/);assert.match(html,/NOT ASSIGNED/);
 assert.equal(h.e['v0-inference'].textContent,'—');
});
test('V0 zero detection is a valid frame; camera offline is not zero',async()=>{
 const h=harness({vision:visionEnvelope({detection_status:'NOT_DETECTED',detection_count:0,detections:[]})});await settle();
 assert.equal(h.e['v0-count'].textContent,'0');assert.match(h.e['v0-rows'].children[0].children[0].textContent,/frame hợp lệ/);
 h.c.acceptVisionObservation(visionEnvelope({camera_status:'OFFLINE',detection_status:'NOT_AVAILABLE',detection_count:null,detections:null}));
 assert.equal(h.e['v0-camera'].textContent,'OFFLINE');assert.equal(h.e['v0-count'].textContent,'—');
});
test('V0 inference error stays separate from NG and quality counters',async()=>{
 const h=harness({vision:visionEnvelope({detection_status:'ERROR',detection_count:null,detections:null})});await settle();
 assert.equal(h.e['v0-detection'].textContent,'ERROR');assert.equal(h.e['v0-count'].textContent,'—');
 assert.equal(h.e['ng'].textContent,'1');
});
test('V0 stale ages without new packets and clears live boxes/count/FPS',async()=>{
 const h=harness({vision:visionEnvelope()});await settle();h.state.now+=6000;h.c.renderVisionObservation();
 assert.match(h.e['v0-freshness'].textContent,/STALE/);assert.equal(h.e['v0-count'].textContent,'—');
 assert.equal(h.e['v0-camera'].textContent,'UNKNOWN');assert.equal(h.e['v0-fps'].textContent,'—');
 assert.match(h.e['v0-rows'].children[0].children[0].textContent,/Không có detection live/);
});
test('V0 old server time cannot be refreshed by arrival; null observation is NO_DATA',async()=>{
 const h=harness({wallNow:Date.parse('2026-09-10T09:00:20Z'),vision:visionEnvelope()});await settle();
 assert.match(h.e['v0-freshness'].textContent,/STALE/);
 h.c.acceptVisionObservation({type:'vision_observation_v0',backend_epoch:'restart',revision:0,as_of:'2026-09-10T09:00:20Z',status:'NO_DATA',age_seconds:null,stale_after_seconds:5,observation:null});
 assert.match(h.e['v0-freshness'].textContent,/NO_DATA/);assert.equal(h.e['v0-source'].textContent,'UNKNOWN');
});
test('V0 WS bypasses blocked scoped production reads; legacy snapshot still renders',async()=>{
 let release;const pending=new Promise(resolve=>release=resolve);
 const h=harness({withWebSocket:true,pendingScoped:pending});await settle();await settle();
 const socket=h.state.sockets[0];socket.open();socket.message(visionEnvelope());
 assert.equal(h.e['v0-count'].textContent,'1');assert.equal(h.e['v0-source'].textContent,'REAL');
 assert.equal(h.e['header-source'].textContent,'SIMULATION');
 release({ok:true,status:200,json:async()=>({...snapshot(),product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'}})});await settle();
});
test('V0 rejects out-of-order revision, invalid quality and malformed bbox safely',async()=>{
 const h=harness({vision:visionEnvelope()});await settle();
 const old=visionEnvelope({detection_count:0,detection_status:'NOT_DETECTED',detections:[]});old.revision=0;
 assert.equal(h.c.acceptVisionObservation(old),false);assert.equal(h.e['v0-count'].textContent,'1');
 for(const change of [{quality_status:'OK'},{product_id:'invented'},{detections:[{class_name:'<img onerror=alert(1)>',confidence:1,bbox_xyxy_px:[0,0,2,2],center_px:[1,1]}]}]){
  assert.equal(h.c.acceptVisionObservation(visionEnvelope(change)),false);assert.equal(h.e['v0-count'].textContent,'—');
 }
});
test('V0 metadata renders as text, without HTML interpretation',async()=>{
 const value='<img src=x onerror=alert(1)>';
 const h=harness({vision:visionEnvelope({camera_id:value,model_version:value})});await settle();
 assert.ok(h.e['v0-metadata'].textContent.includes(value));
});
test('V0 REST fallback error remains unavailable through refresh timer then recovers',async()=>{
 const h=harness({vision:visionEnvelope()});await settle();h.state.fail=true;await h.c.loadVisionObservation();h.c.renderVisionObservation();
 assert.match(h.e['v0-freshness'].textContent,/OFFLINE/);assert.equal(h.e['v0-count'].textContent,'—');
 h.state.fail=false;await h.c.loadVisionObservation();assert.equal(h.e['v0-count'].textContent,'1');
});
test('V0 clears on logout and ignores in-flight prior-session observation',async()=>{
 let resolve;const pending=new Promise(r=>resolve=r);
 const h=harness({pendingVision:pending});await settle();await h.c.logoutUser();
 resolve({ok:true,status:200,json:async()=>visionEnvelope()});await settle();
 assert.equal(h.e['v0-source'].textContent,'UNKNOWN');assert.match(h.e['v0-freshness'].textContent,/NO_DATA/);
});

test('V0 late REST response or error cannot replace newer WS state even at same clock tick',async()=>{
 for(const reject of [false,true]){
  let resolve;const pending=new Promise(r=>resolve=r);
  const h=harness({pendingVision:pending,withWebSocket:true});await settle();
  const socket=h.state.sockets[0];socket.open();socket.message(visionEnvelope());
  resolve({ok:!reject,status:reject?503:200,json:async()=>({type:'vision_observation_v0',backend_epoch:'old-epoch',revision:0,as_of:'2026-09-10T09:00:00Z',status:'NO_DATA',age_seconds:null,stale_after_seconds:5,observation:null})});await settle();
  assert.equal(h.e['v0-count'].textContent,'1');assert.equal(h.e['v0-source'].textContent,'REAL');
 }
});

function previewResponse(envelope=visionEnvelope(),status='LIVE') {
 const metadata=Buffer.from(JSON.stringify({status,envelope}));
 const packet=Buffer.concat([Buffer.alloc(4),metadata,Buffer.from([255,216,255,217])]);packet.writeUInt32BE(metadata.length);
 return {ok:true,status:200,headers:{get(){return 'application/vnd.blister.preview';}},arrayBuffer:async()=>packet.buffer.slice(packet.byteOffset,packet.byteOffset+packet.length)};
}
test('Preview lives only in Overview with session auth and same-frame metadata',async()=>{
 const h=harness({previewResponse:previewResponse()});await settle();
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,0);
 h.c.navigate('overview');await settle();
 assert.equal(h.e['camera-preview-state'].textContent,'LIVE');assert.equal(h.e['camera-preview-source'].textContent,'REAL');
 assert.equal(h.e['camera-preview-count'].textContent,'1');assert.equal(h.e['camera-preview-image'].hidden,false);
 assert.equal(h.e['header-source'].textContent,'SIMULATION');assert.equal(h.e.ok.textContent,'1');
 const request=h.state.calls.find(x=>x.url==='/vision/preview').options;
 assert.equal(request.credentials,'same-origin');assert.equal(request.cache,'no-store');assert.deepEqual(Object.keys(request.headers),['X-SCADA-Preview']);
 assert.ok(html.indexOf('digital-twin-viewport')<html.indexOf('overview-page'));assert.match(html,/3D DIGITAL TWIN — DEFERRED/);
 h.c.navigate('vision');assert.equal(h.e['camera-preview-image'].hidden,true);
});
test('Preview zero is valid but stale/no-data/offline/error remove image and counts',async()=>{
 const h=harness({previewResponse:previewResponse(visionEnvelope({detection_status:'NOT_DETECTED',detection_count:0,detections:[]}))});await settle();
 h.c.navigate('overview');await settle();assert.equal(h.e['camera-preview-count'].textContent,'0');
 h.state.now+=6000;h.state.pendingPreview=new Promise(()=>{});h.c.refreshCameraPreview();
 assert.equal(h.e['camera-preview-state'].textContent,'STALE');assert.equal(h.e['camera-preview-image'].hidden,true);
 for(const status of ['NO_DATA','OFFLINE','ERROR']){h.c.clearCameraPreview(status);assert.equal(h.e['camera-preview-state'].textContent,status);assert.equal(h.e['camera-preview-count'].textContent,'—');}
});
test('Preview slow request has no backlog and cannot restore image after logout/navigation',async()=>{
 for(const action of ['logout','navigate']){
  let release;const h=harness({pendingPreview:new Promise(r=>release=r)});await settle();h.c.navigate('overview');
  for(let i=0;i<10;i++)h.c.refreshCameraPreview();assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,1);
  if(action==='logout')await h.c.logoutUser();else h.c.navigate('home');
  release(previewResponse());await settle();assert.equal(h.e['camera-preview-image'].hidden,true);
 }
});
test('Preview rejects old packets, malformed types, unsafe quality and decode errors',async()=>{
 for(const changes of [{wallNow:Date.parse('2026-09-10T09:00:20Z')},{badImage:true},{previewResponse:previewResponse(visionEnvelope({quality_status:'OK'}))}]){
  const h=harness({previewResponse:previewResponse(),...changes});await settle();h.c.navigate('overview');await settle();
  assert.equal(h.e['camera-preview-image'].hidden,true);assert.notEqual(h.e['camera-preview-state'].textContent,'LIVE');
 }
});
test('Preview transport failure retains only fresh image while session expiry clears it and returns Login',async()=>{
 const h=harness({previewResponse:previewResponse()});await settle();h.c.navigate('overview');await settle();
 h.state.now+=300;h.state.fail=true;await h.c.loadCameraPreview();assert.equal(h.e['camera-preview-image'].hidden,false);
 assert.equal(h.e['camera-preview-state'].textContent,'TRANSPORT_ERROR');
 h.state.fail=false;h.state.now+=300;h.state.authenticated=false;await h.c.loadCameraPreview();assert.equal(h.e['login-panel'].hidden,false);
 assert.equal(h.e['camera-preview-image'].hidden,true);
});


function scheduledPreview(h) { return vm.runInContext('previewTimer',h.c); }
test('Preview early timer wakeup rearms instead of permanently stopping the fetch loop',async()=>{
 const h=harness({previewResponse:previewResponse(),decodeMs:7.4});await settle();h.c.navigate('overview');await settle();
 const first=scheduledPreview(h),requests=h.state.calls.filter(x=>x.url==='/vision/preview').length;
 h.state.now=vm.runInContext('previewNext',h.c)-.25;first.active=false;first.fn();await settle();
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,requests);
 const rearmed=scheduledPreview(h);assert.ok(rearmed,'early callback must leave a live timer');
 assert.ok(rearmed.delay>=1,'round fractional wait up, do not spin');
 h.state.now+=rearmed.delay;rearmed.active=false;rearmed.fn();await settle();
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,requests+1);
 assert.ok(scheduledPreview(h));
});
test('Recovery click is single-shot and UNCERTAIN survives the status refresh',async()=>{
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',recovery_state:'NOT_ATTEMPTED',recovery_retry_prohibited:false,reason:'READY'}});await settle();
 h.e['prod-auth-machine'].value='A001';h.e['prod-recovery-confirm'].value='RECOVER BOOT HOLD 310 EMPTY';
 h.e['prod-legacy-attestation'].value='SEQUENCE 1 ACCEPTED TEST NO PHYSICAL DONE';
 await Promise.all([h.c.recoverBootHold(),h.c.recoverBootHold()]);
 assert.equal(h.state.calls.filter(c=>c.url==='/production-control/recover-boot-hold').length,1);
 assert.equal(h.e['prod-auth-message'].textContent,'RECOVERY_UNCERTAIN_READBACK');
 assert.equal(h.e['prod-recover'].disabled,true);
});
test('Recovery HTTP detail remains visible and retry stays locked',async()=>{
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',recovery_state:'NOT_ATTEMPTED',recovery_retry_prohibited:false,reason:'READY'},
  recoveryResponse:{ok:false,status:409,json:async()=>({detail:'Recovery retry prohibited: PARTIAL_UNRESOLVED'})}});await settle();
 await h.c.recoverBootHold();
 assert.equal(h.e['prod-auth-message'].textContent,'Recovery retry prohibited: PARTIAL_UNRESOLVED');
 assert.equal(h.e['prod-recover'].disabled,true);
});
test('Epoch bootstrap resume is enabled only for partial state and remains one-shot when uncertain',async()=>{
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',
  recovery_state:'PARTIAL_UNRESOLVED',recovery_retry_prohibited:true,epoch_bootstrap_state:'NOT_ATTEMPTED',reason:'READY'}});await settle();
 h.e['prod-auth-machine'].value='A001';h.e['prod-bootstrap-confirm'].value='RESUME EPOCH BOOTSTRAP ONCE';
 assert.equal(h.e['prod-bootstrap'].disabled,false);
 await Promise.all([h.c.resumeEpochBootstrap(),h.c.resumeEpochBootstrap()]);
 assert.equal(h.state.calls.filter(c=>c.url==='/production-control/epoch-bootstrap-resume').length,1);
 assert.equal(h.e['prod-auth-message'].textContent,'EPOCH_BOOTSTRAP_UNCERTAIN_READBACK');
 assert.equal(h.e['prod-bootstrap'].disabled,true);
});
test('Cold restart stale committed Epoch enables resume but not static authorization',async()=>{
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',
  recovery_state:'PARTIAL_UNRESOLVED',recovery_retry_prohibited:true,epoch_bootstrap_state:'COMMITTED',
  epoch_bootstrap_resume_candidate:true,epoch_bootstrap_live_verified:false,
  reason:'EPOCH_BOOTSTRAP_AUDIT_COMMITTED_READBACK_REQUIRED'}});await settle();
 assert.equal(h.e['prod-bootstrap'].disabled,false);
 assert.equal(h.e['prod-static-authorize'].disabled,true);
});
test('Epoch bootstrap structured backend error displays its real message and remains one-shot',async()=>{
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',
  recovery_state:'PARTIAL_UNRESOLVED',recovery_retry_prohibited:true,epoch_bootstrap_state:'NOT_ATTEMPTED',reason:'READY'},
  bootstrapResponse:{ok:false,status:503,json:async()=>({detail:{code:'EPOCH_BOOTSTRAP_PREFLIGHT_READ_FAILED',
    message:'Live Mailbox read is outside exact RevD allowlist',plc_write_attempted:false,automatic_retry:false}})}});await settle();
 h.e['prod-auth-machine'].value='A001';h.e['prod-bootstrap-confirm'].value='RESUME EPOCH BOOTSTRAP ONCE';
 await h.c.resumeEpochBootstrap();
 assert.equal(h.e['prod-auth-message'].textContent,'Live Mailbox read is outside exact RevD allowlist');
 assert.equal(h.state.calls.filter(c=>c.url==='/production-control/epoch-bootstrap-resume').length,1);
 assert.equal(h.e['prod-bootstrap'].disabled,true);
});
test('Static authorization sends explicit commissioning attestations without production approval',async()=>{
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',
  epoch_bootstrap_state:'COMMITTED',epoch_bootstrap_live_verified:true,reason:'READY'}});await settle();
 h.e['prod-auth-machine'].value='A001';h.e['prod-static-confirm'].value='AUTHORIZE ONE STATIC MOTION JOB';
 h.e['prod-physical-confirm'].value='NO BLISTER UNDER TOOL AND AREA CLEAR';
 h.e['prod-static-qd75'].value='QD75 NATIVE INTERFACE APPROVED';
 h.e['prod-static-safety'].value='AUTO SAFETY HANDSHAKE APPROVED';
 h.e['prod-static-route'].value='STATIC CLASS 2 DATA 5 6 5 APPROVED';
 await h.c.authorizeStaticCommissioning();
 const call=h.state.calls.find(c=>c.url==='/production-control/static-authorize');
 const body=JSON.parse(call.options.body);
 assert.equal(body.qd75_confirmation,'QD75 NATIVE INTERFACE APPROVED');
 assert.equal(body.safety_confirmation,'AUTO SAFETY HANDSHAKE APPROVED');
 assert.equal(body.static_route_confirmation,'STATIC CLASS 2 DATA 5 6 5 APPROVED');
 assert.equal('recipe_approved' in body,false);
});
test('Expired grant exposes one-shot State125 closure with explicit Job identity',async()=>{
 const job='a01bd759-6fff-4a1b-8929-6c91242e08c2';
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,
  launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',grant:null,
  static_terminal_closure:{state:'AVAILABLE',available:true,job_id:job,sequence:3,
   expired:true,cross_launcher:true,historical_launcher_session_id:'old-launcher',
   current_launcher_session_id:'current-launcher'},
  reason:'STATIC_STATE125_CLOSURE_REQUIRED'}});await settle();
 assert.equal(h.e['prod-auth-grant'].textContent,'NONE');
 assert.equal(h.e['prod-static-cancel'].disabled,false);
 assert.equal(h.e['prod-static-cancel-job'].value,job);
 h.e['prod-auth-machine'].value='A001';
 h.e['prod-static-action'].value='CANCEL MOTION ONLY HOLD AS NOT DONE';
 await Promise.all([h.c.cancelStaticCommissioning(),h.c.cancelStaticCommissioning()]);
 const calls=h.state.calls.filter(c=>c.url==='/production-control/static-cancel');
 assert.equal(calls.length,1);
 assert.deepEqual(JSON.parse(calls[0].options.body),{machine_id:'A001',job_id:job,
  confirmation:'CANCEL MOTION ONLY HOLD AS NOT DONE'});
 assert.equal(h.e['prod-static-cancel'].disabled,true);
 assert.equal(h.e['prod-auth-message'].textContent,'STATE125_CLOSURE_COMMITTED');
});
test('Cross-session rejected recovery stays visible without grant and is one-shot',async()=>{
 const job='ae3380e8-7083-42f3-a0cc-0324acc7a6f9';
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,
  launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',grant:null,
  rejected_static_recovery:{state:'AVAILABLE',available:true,job_id:job,sequence:2},
  reason:'REJECTED_STATIC_RECONCILIATION_REQUIRED'}});await settle();
 assert.equal(h.e['prod-auth-grant'].textContent,'NONE');
 assert.match(h.e['prod-rejected-state'].textContent,/AVAILABLE/);
 assert.equal(h.e['prod-rejected-reconcile'].disabled,false);
 h.e['prod-auth-machine'].value='A001';h.e['prod-rejected-job'].value=job;
 h.e['prod-rejected-confirm'].value='RECONCILE REJECTED STATIC JOB WITHOUT DONE';
 await Promise.all([h.c.reconcileRejectedStaticCommissioning(),h.c.reconcileRejectedStaticCommissioning()]);
 const calls=h.state.calls.filter(c=>c.url==='/production-control/static-reconcile-rejected');
 assert.equal(calls.length,1);
 assert.deepEqual(JSON.parse(calls[0].options.body),{machine_id:'A001',job_id:job,
  confirmation:'RECONCILE REJECTED STATIC JOB WITHOUT DONE'});
 assert.equal(h.e['prod-rejected-reconcile'].disabled,true);
});
test('Partial rejected withdrawal exposes a distinct one-shot resume action',async()=>{
 const job='ae3380e8-7083-42f3-a0cc-0324acc7a6f9';
 const h=harness({role:'MANAGER',productionControl:{authority_capable:true,
  launcher_mode:'LOCAL_REAL_ONE_JOB',machine_id:'A001',grant:null,
  rejected_static_recovery:{state:'RESUME_AVAILABLE',available:false,
   resume_available:true,job_id:job,sequence:2},
  reason:'REJECTED_STATIC_WITHDRAWAL_RESUME_REQUIRED'}});await settle();
 assert.equal(h.e['prod-rejected-reconcile'].disabled,true);
 assert.equal(h.e['prod-rejected-resume'].disabled,false);
 h.e['prod-auth-machine'].value='A001';h.e['prod-rejected-job'].value=job;
 h.e['prod-rejected-resume-confirm'].value='RESUME REJECTED WITHDRAWAL M1307 M1305 WITHOUT DONE';
 await Promise.all([h.c.resumeRejectedStaticWithdrawal(),h.c.resumeRejectedStaticWithdrawal()]);
 const calls=h.state.calls.filter(c=>c.url==='/production-control/static-resume-rejected-withdrawal');
 assert.equal(calls.length,1);assert.equal(h.e['prod-rejected-resume'].disabled,true);
 assert.equal(JSON.parse(calls[0].options.body).job_id,job);
});

function integrationEnvelope(status='FRESH') {
 const integration={schema_version:'phase09e-observability/v1',session_id:'session-1',generated_at_utc:'2026-09-10T09:00:00Z',source:'REAL_LIVE',state:'RUNNING',
  camera:{status:'STREAMING',fps:30,inference_ms:85,latest_object:{object_uid:'uid-real',quality_status:'NOT_EVALUATED'},provenance:{camera_clock_id:'Basler-real'}},
  quality_recipe:{approval_status:'PROPOSED'},
  plc:{status:'CONNECTED',read_at_utc:'2026-09-10T09:00:00Z',readiness:'NOT_READY_ZERO_EPOCH_LEASE',values:{auto_state:[0]}},
  gateway:{status:'HOLDING_INVALID_CANDIDATES',candidate_count:1,queue_depth:0},
  safety:{plc_write_performed:false,motion_command_created:false,auto_dispatch_enabled:false}};
 return {type:'phase09e_observability',as_of:'2026-09-10T09:00:00Z',status,age_seconds:status==='FRESH'?0:6,stale_after_seconds:3,integration,reason:null};
}
test('matched live launcher session overrides stale collection source scope without faking machine data',async()=>{
 const envelope=integrationEnvelope();envelope.integration.schema_version='canonical-runtime/v1';
 envelope.integration.runtime_session_id='runtime-1';envelope.integration.vision_session_id='vision-1';
 envelope.session_binding={status:'MATCHED',matched:true,launcher_session_id:'launcher-1',
  runtime_session_id:'runtime-1',vision_session_id:'vision-1',effective_mode:'LOCAL_REAL_ONE_JOB'};
 const h=harness({integration:envelope});await settle();
 assert.equal(h.e['header-source'].textContent,'REAL');
 assert.equal(h.e['connection-status'].textContent,'CANONICAL LIVE');
 assert.equal(h.e['machine-source'].textContent,'SIMULATION');
 assert.match(h.e['snapshot-scope'].textContent,/LIVE CANONICAL launcher-1/);
 assert.match(h.e['snapshot-scope'].textContent,/RECORDED COLLECTION collection-1/);
});
test('mismatched launcher session cannot relabel a simulation collection as live',async()=>{
 const envelope=integrationEnvelope();envelope.session_binding={status:'NOT_MATCHED',matched:false,
  reason:'CANONICAL_SESSION_IDENTITY_MISMATCH'};
 const h=harness({integration:envelope});await settle();
 assert.equal(h.e['header-source'].textContent,'SIMULATION');
 assert.equal(h.e['snapshot-scope'].textContent,'COLLECTION collection-1');
});
test('Phase09E status renders real UID but keeps recipe, queue, write and motion gated',async()=>{
 const h=harness({integration:integrationEnvelope()});await settle();
 assert.equal(h.e['int-camera'].textContent,'STREAMING');assert.equal(h.e['int-plc'].textContent,'CONNECTED');
 assert.equal(h.e['int-uid'].textContent,'uid-real');assert.equal(h.e['int-quality'].textContent,'NOT_EVALUATED');
 assert.equal(h.e['int-candidates'].textContent,'1 / 0');assert.equal(h.e['int-write'].textContent,'FALSE');assert.equal(h.e['int-motion'].textContent,'FALSE');
});
test('Phase09E stale status hides camera PLC and UID values',async()=>{
 const h=harness({integration:integrationEnvelope('STALE')});await settle();
 assert.equal(h.e['int-freshness'].textContent,'STALE');assert.equal(h.e['int-camera'].textContent,'UNKNOWN');
 assert.equal(h.e['int-plc'].textContent,'UNKNOWN');assert.equal(h.e['int-uid'].textContent,'—');assert.equal(h.e['int-auto'].textContent,'—');
});
test('Canonical runtime status renders replay and keeps mock PLC gated',async()=>{
 const envelope=integrationEnvelope();envelope.integration.schema_version='canonical-runtime/v1';
 envelope.integration.source='REAL_REPLAY';envelope.integration.plc={status:'MOCK_ONLY',readiness:'UNVERIFIED',values:{}};
 const h=harness({integration:envelope});await settle();
 assert.equal(h.e['int-camera'].textContent,'STREAMING');assert.equal(h.e['int-plc'].textContent,'MOCK_ONLY');
 assert.match(h.e['int-provenance'].textContent,/Canonical runtime/);assert.equal(h.e['int-write'].textContent,'FALSE');
});
test('Canonical LIVE status renders real PLC read, YOLO evidence and readiness',async()=>{
 const envelope=integrationEnvelope();const v=envelope.integration;v.schema_version='canonical-runtime/v1';
 v.runtime_session_id='runtime-real';v.tracking_generation='generation-real';
 v.camera.object_count=1;v.camera.frame_id='307';v.camera.last_frame_at_utc='2026-09-10T09:00:00Z';
 v.camera.model={profile:'V1_BLISTER_POCKET'};v.camera.latest_object={object_uid:'uid-live',raw_yolo_class:'blister_full',confidence:.9685,
  bbox_xyxy_px:[10,20,110,220],center_px:[60,120],quality_status:'UNKNOWN'};
 v.camera.pick_target={mode:'READ_ONLY_PREVIEW',preview_valid:false,target_valid:false,geometry_valid:false,
  pixel_pick_point_uv:[60,120],board_xy_mm:null,diagnostic_board_xy_estimate:{value_mm:[12.345,67.89],validity:'PROVISIONAL_UNVALIDATED'},world_xy_mm:null,calibration_status:'UNVALIDATED',
  track_age_ms:42,reason_codes:['CALIBRATION_NOT_VALIDATED','CAMERA_TO_TCP_TRANSFORM_NOT_AVAILABLE']};
 v.camera.conveyor_tracking={shadow_valid:false,encoder_count_current:36173,encoder_delta_count:12,
  module_position_mm_diagnostic:364.8533,reason_codes:['ENCODER_AT_CAPTURE_NOT_AVAILABLE']};
 v.gateway.motion_job={motion_job_id:'motion-shadow-1',lifecycle_state:'REJECTED',
  integration_state:'WAITING_FOR_PLC_EXECUTOR',receipt_ack_status:'NOT_SENT',
  execution_status:'NOT_STARTED',completion_status:'UNKNOWN',
  detection_source:'SIMULATED_TEST',executor_route:{valid:true,executor_class_code:2,route:'BOX1'},
  validation:{reasons:['CALIBRATION_NOT_VALIDATED','PLC_EXECUTOR_CONTRACT_NOT_APPROVED']}};
 v.plc={status:'CONNECTED',read_at_utc:'2026-09-10T09:00:00Z',readiness:'NOT_READY_ZERO_EPOCH_LEASE',
  mailbox_ack_state:'ALL_ZERO_UNVERIFIED',response_count:10,rtt_ms:{median:4.71},
  values:{auto_state:[0],motion_handshake_state:[0]},auto_executor:{contract_version:'v3',build_id:20261104,
   telemetry_status:'AVAILABLE',executor_state_label:'IDLE',bridge_hold_primary:900,
   bridge_hold_secondary:900,restart_reason:310,restart_label:'COLD_RESTART',queue_depth:0,
   production_dispatch:'BLOCKED'}};
 const h=harness({integration:envelope});await settle();
 assert.equal(h.e['int-plc'].textContent,'CONNECTED');assert.equal(h.e['int-plc-motion'].textContent,'0');
 assert.equal(h.e['int-ack'].textContent,'ALL_ZERO_UNVERIFIED');assert.equal(h.e['int-rtt'].textContent,'4.71 ms');
 assert.equal(h.e['int-plc-reads'].textContent,'10');assert.equal(h.e['int-model'].textContent,'V1_BLISTER_POCKET');
 assert.equal(h.e['int-class'].textContent,'blister_full');assert.equal(h.e['int-confidence'].textContent,'0.9685');
 assert.equal(h.e['int-pick-valid'].textContent,'INVALID');assert.equal(h.e['int-pick-pixel'].textContent,'60.0, 120.0');
 assert.equal(h.e['int-pick-board'].textContent,'12.345, 67.890 mm • PROVISIONAL');assert.equal(h.e['int-pick-world'].textContent,'UNAVAILABLE');
 assert.equal(h.e['int-encoder-count'].textContent,'36173');assert.equal(h.e['int-encoder-delta'].textContent,'12');
 assert.equal(h.e['int-encoder-position'].textContent,'364.8533 mm • QD75 diagnostic');
 assert.equal(h.e['int-conveyor-shadow'].textContent,'READ ONLY / INVALID');
 assert.equal(h.e['int-motion-job'].textContent,'motion-shadow-1');
 assert.equal(h.e['int-motion-lifecycle'].textContent,'REJECTED');
 assert.equal(h.e['int-motion-ack'].textContent,'NOT_SENT');
 assert.equal(h.e['int-motion-execution'].textContent,'NOT_STARTED / UNKNOWN');
 assert.match(h.e['int-motion-reason'].textContent,/WAITING_FOR_PLC_EXECUTOR/);
 assert.equal(h.e['int-executor-contract'].textContent,'v3 / 20261104');
 assert.equal(h.e['int-executor-state'].textContent,'IDLE');
 assert.equal(h.e['int-executor-hold'].textContent,'900 / 900 • 310 COLD_RESTART');
 assert.equal(h.e['int-executor-queue'].textContent,'0');
 assert.equal(h.e['int-executor-production'].textContent,'BLOCKED');
 assert.equal(h.e['int-executor-route'].textContent,'2 / BOX1 • SIMULATED_TEST');
 assert.equal(h.e['int-pick-calibration'].textContent,'UNVALIDATED');assert.equal(h.e['int-pick-age'].textContent,'42.0 ms');
 assert.match(h.e['int-pick-reason'].textContent,/CALIBRATION_NOT_VALIDATED/);
 assert.match(h.e['int-provenance'].textContent,/runtime-real/);assert.equal(h.e['int-write'].textContent,'FALSE');
 assert.equal(h.e['v0-camera'].textContent,'STREAMING');assert.equal(h.e['v0-source'].textContent,'REAL');
 assert.equal(h.e['v0-detection'].textContent,'DETECTED');assert.equal(h.e['v0-count'].textContent,'1');
 assert.equal(h.e['ov-machine'].textContent,'UNKNOWN');assert.equal(h.e['ov-servo'].textContent,'UNKNOWN');
 assert.match(h.e['ov-quality'].textContent,/MACHINE UNVERIFIED/);assert.match(h.e['vis-status'].textContent,/CANONICAL/);
});
test('Mailbox TEST status distinguishes ACK receipt from Job DONE and motion',async()=>{
 const transaction={schema_version:'mailbox-v2-one-real-test/v1',transaction_state:'ACK_VALID',
  test_id:'TEST-ONE',sequence:101,epoch:7,ack_status:'ACCEPTED_TEST',rtt_ms:4.25,
  plc_write_performed:true,motion_inhibited:true,job_done:'UNKNOWN',motion_done:'UNKNOWN',
  source:'SIMULATED_TEST',test_mode:1,blockers:[]};
 const h=harness({mailbox:{type:'mailbox_v2_test',as_of:'2026-09-10T09:00:00Z',status:'AVAILABLE',transaction}});await settle();
 assert.equal(h.e['mbx-state'].textContent,'ACK_VALID');assert.equal(h.e['mbx-id'].textContent,'TEST-ONE');
 assert.equal(h.e['mbx-ack'].textContent,'ACCEPTED_TEST');assert.equal(h.e['mbx-job-done'].textContent,'UNKNOWN');
 assert.equal(h.e['mbx-motion'].textContent,'INHIBITED');assert.equal(h.e['mbx-write'].textContent,'TRUE — TEST ONLY');
});
test('Preview starts on cadence without completion delay or interval double throttle',async()=>{
 const h=harness({previewResponse:previewResponse(),decodeMs:10});await settle();
 let release;h.state.pendingPreview=new Promise(r=>release=r);h.c.navigate('overview');
 h.state.now+=30;release(previewResponse());await settle();
 assert.equal(scheduledPreview(h).delay,160); // 200 - 30 GET - 10 decode at stable 5 FPS
 assert.equal(h.c.cameraPreviewDiagnostics().display_commits,1);
 assert.equal(h.c.cameraPreviewDiagnostics().get_ms_mean,30);
 assert.equal(h.c.cameraPreviewDiagnostics().decode_ms_mean,10);
 const before=h.state.calls.length;h.c.checkCameraPreview();assert.equal(h.state.calls.length,before);
 h.state.pendingPreview=null;h.state.now+=160;scheduledPreview(h).fn();await settle();
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,2);
 assert.equal(h.c.cameraPreviewDiagnostics().duplicates,1);
 assert.equal(h.c.cameraPreviewDiagnostics().display_commits,1);
});
test('Preview slow GET resumes immediately with only latest response and no catch-up burst',async()=>{
 let release;const h=harness({pendingPreview:new Promise(r=>release=r)});await settle();h.c.navigate('overview');
 h.state.now+=500;for(let i=0;i<20;i++)h.c.refreshCameraPreview();
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,1);
 release(previewResponse());await settle();assert.equal(scheduledPreview(h).delay,1);
 h.c.navigate('home');assert.equal(scheduledPreview(h),null);
});
test('Preview honors bounded Retry-After and has no 429 retry storm',async()=>{
 const h=harness({previewResponse:{ok:false,status:429,headers:{get:()=> '2'}}});await settle();h.c.navigate('overview');await settle();
 assert.equal(scheduledPreview(h).delay,2000);assert.equal(h.c.cameraPreviewDiagnostics().rate_limited,1);
 for(let i=0;i<30;i++){h.state.now+=10;h.c.refreshCameraPreview();}
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,1);
 h.c.navigate('home');assert.equal(scheduledPreview(h),null);
});
test('Preview hidden tab aborts a decoding frame; resume has no stale completion',async()=>{
 let finish;const h=harness({previewResponse:previewResponse(),pendingDecode:new Promise(r=>finish=r)});await settle();h.c.navigate('overview');await settle();
 h.c.document.hidden=true;h.state.documentEvents.visibilitychange();await settle();
 assert.equal(h.e['camera-preview-image'].hidden,true);assert.equal(scheduledPreview(h),null);
 finish();await settle();assert.equal(h.e['camera-preview-image'].hidden,true);
 h.state.pendingDecode=null;h.c.document.hidden=false;h.state.documentEvents.visibilitychange();
 assert.equal(scheduledPreview(h).delay,1);scheduledPreview(h).fn();await settle();
 assert.equal(h.e['camera-preview-state'].textContent,'LIVE');
});
test('Preview hung decode is bounded by the request deadline and navigation cancels retry',async()=>{
 const h=harness({previewResponse:previewResponse(),pendingDecode:new Promise(()=>{})});await settle();h.c.navigate('overview');await settle();
 const deadline=h.state.timeouts.find(x=>x.active && x.delay===1500);assert.ok(deadline);
 h.state.now+=1500;deadline.fn();await settle();
 assert.equal(h.e['camera-preview-image'].hidden,true);assert.ok(scheduledPreview(h));
 h.c.navigate('vision');assert.equal(scheduledPreview(h),null);
});
test('Preview stays at 5 FPS or slower despite a faster server hint and rejects unsafe overrides',async()=>{
 for(const [value,expected] of [['100',200],['125',200],['200',200],['500',500],['1',200],['Infinity',200]]){
  const response=previewResponse();response.headers.get=k=>k==='content-type'?'application/vnd.blister.preview':value;
  const h=harness({previewResponse:response});await settle();h.c.navigate('overview');await settle();
  assert.equal(scheduledPreview(h).delay,expected);assert.equal(h.c.cameraPreviewDiagnostics().poll_interval_ms,expected);
 }
});
test('Preview diagnostics count unique frame commits, never configured or worker FPS',async()=>{
 const h=harness({previewResponse:previewResponse()});await settle();h.c.navigate('overview');await settle();
 h.state.now+=1000;const next=visionEnvelope();next.revision=2;next.as_of='2026-09-10T09:00:01Z';
 h.state.previewResponse=previewResponse(next);await h.c.loadCameraPreview();
 const measured=h.c.cameraPreviewDiagnostics();assert.equal(measured.display_commits,2);
 assert.equal(measured.display_commits_fps,2);assert.notEqual(measured.display_commits_fps,26.3);
});

function limitedPreview(reason='RATE_LIMIT',retry='1') {
 return {ok:false,status:429,headers:{get:key=>({'retry-after':retry,'x-preview-reason':reason,'x-preview-interval-ms':'125'})[key] ?? null}};
}
test('Temporary 429 preserves original fresh frame; watchdog expires it during backoff',async()=>{
 const h=harness({previewResponse:previewResponse()});await settle();h.c.navigate('overview');await settle();
 const original=vm.runInContext('previewFrame',h.c),at=vm.runInContext('previewAt',h.c);
 h.state.now+=300;h.state.previewResponse=limitedPreview('RATE_LIMIT','10');await h.c.loadCameraPreview();
 assert.equal(h.e['camera-preview-image'].hidden,false);assert.equal(h.e['camera-preview-state'].textContent,'RATE_LIMITED');
 assert.equal(h.e['camera-preview-source'].textContent,'REAL');assert.equal(h.e['camera-preview-count'].textContent,'1');
 assert.equal(vm.runInContext('previewFrame',h.c),original);assert.equal(vm.runInContext('previewAt',h.c),at);
 h.state.now=6001;h.c.checkCameraPreview();
 assert.equal(h.e['camera-preview-image'].hidden,true);assert.equal(h.e['camera-preview-state'].textContent,'STALE');
 assert.equal(h.e['camera-preview-count'].textContent,'—');assert.equal(h.e['camera-preview-source'].textContent,'UNKNOWN');
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,2);
 h.state.now=11300;await h.c.loadCameraPreview();assert.equal(h.e['camera-preview-state'].textContent,'STALE');
});
test('429 to 200 recovers LIVE but duplicate response never renews original freshness',async()=>{
 const h=harness({previewResponse:previewResponse()});await settle();h.c.navigate('overview');await settle();
 h.state.now+=250;h.state.previewResponse=limitedPreview();await h.c.loadCameraPreview();
 h.state.now+=1000;h.state.previewResponse=previewResponse();await h.c.loadCameraPreview();
 assert.equal(h.e['camera-preview-state'].textContent,'LIVE');assert.equal(h.e['camera-preview-image'].hidden,false);
 assert.equal(h.c.cameraPreviewDiagnostics().display_commits,1);assert.equal(h.c.cameraPreviewDiagnostics().duplicates,1);
 assert.equal(vm.runInContext('previewAt',h.c),1000);
 h.state.now=6001;h.c.checkCameraPreview();assert.equal(h.e['camera-preview-state'].textContent,'STALE');
 const next=visionEnvelope();next.revision=2;next.as_of='2026-09-10T09:00:05Z';next.observation.observed_at=next.as_of;
 h.state.previewResponse=previewResponse(next);await h.c.loadCameraPreview();
 assert.equal(h.e['camera-preview-state'].textContent,'LIVE');assert.equal(h.c.cameraPreviewDiagnostics().display_commits,2);
});
test('Confirmed camera OFFLINE and access denial clear immediately, unlike transport rate limiting',async()=>{
 for(const state of ['OFFLINE','ERROR','ACCESS_DENIED']){
  const h=harness({previewResponse:previewResponse()});await settle();h.c.navigate('overview');await settle();h.state.now+=250;
  if(state==='ACCESS_DENIED')h.state.forbidden='/vision/preview';
  else {
   const e=visionEnvelope({camera_status:state==='OFFLINE'?'OFFLINE':'STREAMING',detection_status:state==='OFFLINE'?'NOT_AVAILABLE':'ERROR',detection_count:null,detections:null,error:{code:'CAMERA_UNAVAILABLE'}});
   h.state.previewResponse={ok:true,status:200,headers:{get:()=> 'application/json'},json:async()=>({status:state,envelope:e})};
  }
  await h.c.loadCameraPreview();assert.equal(h.e['camera-preview-image'].hidden,true);
  assert.equal(h.e['camera-preview-state'].textContent,state);assert.equal(h.c.cameraPreviewDiagnostics().rate_limited,0);
 }
});
test('429 cause uses only server reason; unknown details stay UNKNOWN with bounded backoff',async()=>{
 for(const [reason,retry,delay,counter] of [['RATE_LIMIT','1',1000,'rate_limit'],['VIEWER_LIMIT','5',5000,'viewer_limit'],['BUSY','1',1000,'busy'],[null,null,1000,'unknown_429'],['<script>','invalid',1000,'unknown_429'],['RATE_LIMIT','1000',30000,'rate_limit'],['RATE_LIMIT','Thu, 10 Sep 2026 09:00:03 GMT',3000,'rate_limit']]){
  const h=harness({previewResponse:limitedPreview(reason,retry)});await settle();h.c.navigate('overview');await settle();
  assert.equal(scheduledPreview(h).delay,delay);assert.equal(h.c.cameraPreviewDiagnostics()[counter],1);
  assert.equal(h.e['camera-preview-state'].textContent,'RATE_LIMITED');assert.equal(h.e['camera-preview-image'].hidden,true);
  assert.equal(h.c.cameraPreviewDiagnostics().last_429_reason,counter==='unknown_429'?'UNKNOWN':reason);
  for(let i=0;i<20;i++){h.state.now+=10;h.c.refreshCameraPreview();}
  assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,1);
 }
});
test('Diagnostics reset during GET/decode keeps completions and original freshness; backoff measures elapsed time',async()=>{
 for(const phase of ['get','decode']){
  let release;const pending=new Promise(r=>release=r);
  const h=harness({previewResponse:previewResponse(),...(phase==='get'?{pendingPreview:pending}:{pendingDecode:pending})});
  await settle();h.c.navigate('overview');await settle();h.state.now+=50;h.c.resetCameraPreviewDiagnostics();
  assert.equal(h.c.cameraPreviewDiagnostics().carried_requests,1);
  release(previewResponse());await settle();
  assert.equal(h.c.cameraPreviewDiagnostics().requests,1);assert.equal(h.c.cameraPreviewDiagnostics().display_commits,1);
  h.state.pendingPreview=null;h.state.pendingDecode=null;h.state.now+=250;
  h.state.previewResponse=limitedPreview();await h.c.loadCameraPreview();h.state.now+=400;
  assert.equal(h.c.cameraPreviewDiagnostics().backoff_ms,400);
  assert.equal(h.c.cameraPreviewDiagnostics().last_success_age_ms,650);
  h.c.resetCameraPreviewDiagnostics();assert.equal(h.c.cameraPreviewDiagnostics().backoff_ms,0);
  h.state.now+=200;assert.equal(h.c.cameraPreviewDiagnostics().backoff_ms,200);
  // Fetch-time wall-clock age is conservatively included; resetting never makes it younger.
  assert.equal(h.c.cameraPreviewDiagnostics().displayed_frame_age_ms,phase==='get'?950:900);
  h.c.navigate('home');h.state.now+=1000;assert.equal(h.c.cameraPreviewDiagnostics().backoff_ms,200);
 }
});
test('Two tabs sharing a rate budget back off independently without catch-up or clearing fresh frames',async()=>{
 const tabs=[harness({previewResponse:previewResponse()}),harness({previewResponse:previewResponse()})];
 await settle();for(const h of tabs)h.c.navigate('overview');await settle();
 for(const h of tabs){h.state.now+=250;h.state.previewResponse=limitedPreview();await h.c.loadCameraPreview();}
 for(const h of tabs){
  for(let i=0;i<20;i++){h.state.now+=25;h.c.refreshCameraPreview();}
  assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,2);
  assert.equal(h.e['camera-preview-image'].hidden,false);assert.equal(h.e['camera-preview-state'].textContent,'RATE_LIMITED');
  h.state.now+=500;h.state.previewResponse=previewResponse();await h.c.loadCameraPreview();
  assert.equal(h.e['camera-preview-state'].textContent,'LIVE');assert.equal(h.c.cameraPreviewDiagnostics().duplicates,1);
 }
});
test('Preview timer alone advances paired images for 60 simulated seconds and recovers errors without reload',async()=>{
 const h=harness({previewResponse:previewResponse()});await settle();
 let urls=0;h.c.URL.createObjectURL=()=>`blob:frame-${++urls}`;
 h.c.navigate('overview');await settle();let steps=0,lastURL=h.e['camera-preview-image'].src;
 while(h.state.now<61000 && steps<350){
  const timer=scheduledPreview(h);assert.ok(timer,'polling must always continue');
  h.state.now+=timer.delay;timer.active=false;steps++;
  const envelope=visionEnvelope();envelope.revision=steps+1;
  envelope.as_of=new Date(Date.parse('2026-09-10T09:00:00Z')+h.state.now-1000).toISOString();
  envelope.observation.observed_at=envelope.as_of;
  envelope.observation.fps=steps; // Pair-specific metadata, not actual hardware FPS.
  h.state.previewResponse=previewResponse(envelope);h.state.fail=steps===20;
  if(steps===10)h.state.previewResponse=limitedPreview();
  if(steps===30){
   envelope.status='STALE';envelope.age_seconds=6;
   h.state.previewResponse={ok:true,status:200,headers:{get:()=> 'application/json'},json:async()=>({status:'STALE',envelope})};
  }
  timer.fn();await settle();assert.ok(scheduledPreview(h));
  if([10,20,30].includes(steps)){
   assert.equal(h.e['camera-preview-state'].textContent,steps===10?'RATE_LIMITED':steps===20?'TRANSPORT_ERROR':'STALE');
  } else {
   assert.equal(h.e['camera-preview-state'].textContent,'LIVE');assert.equal(h.e['camera-preview-image'].hidden,false);
   assert.notEqual(h.e['camera-preview-image'].src,lastURL);lastURL=h.e['camera-preview-image'].src;
   assert.equal(vm.runInContext('previewFrame.envelope.revision',h.c),steps+1);
   assert.equal(h.e['camera-preview-fps'].textContent,steps.toFixed(1)+' fps (worker loop)');
   assert.equal(h.e['camera-preview-source'].textContent,'REAL');
   assert.equal(vm.runInContext('previewFrame.envelope.observation.quality_status',h.c),'NOT_EVALUATED');
  }
 }
 assert.ok(h.state.now>=61000);assert.ok(steps>250 && steps<=300);
 assert.equal(h.c.cameraPreviewDiagnostics().display_commits,steps-2); // Initial frame + successes, three failures.
 assert.equal(h.state.calls.filter(x=>x.url==='/vision/preview').length,steps+1);
});
