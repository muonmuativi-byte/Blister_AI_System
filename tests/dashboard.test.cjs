const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('dashboard/dashboard.js','utf8');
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
 }
 const elements=Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));
 const h={authenticated:true,role:'OBSERVER',data:snapshot(),calls:[],now:1000,...initial};
 const context={AbortController,console,setInterval(){},setTimeout(){return 1;},clearTimeout(){},performance:{now:()=>h.now},
 document:{getElementById(id){assert.ok(elements[id],'Unknown DOM ID '+id);return elements[id];},createElement(){return new Element();}},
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
  if(url==='/auth/me')return response(200,session);
  if(url==='/auth/logout'){h.authenticated=false;return response(200,{});}
  if(url==='/snapshot')return h.pendingSnapshot ? await h.pendingSnapshot : response(200,h.data);
  if(url.startsWith('/snapshot?'))return h.pendingScoped ? await h.pendingScoped : response(200,h.scoped ?? {...h.data,product_scope:{collection_run_id:'collection-1',machine_run_id:'machine-1'}});
  if(url.startsWith('/machine-runs'))return response(200,h.runs ?? [{id:'machine-1',collection_run_id:'collection-1',status:'ACTIVE'}]);
  if(url==='/ai-chat'){
   if(h.aiError)throw new Error('AI unavailable');
   return h.pendingAI ? await h.pendingAI : response(200,{answer:h.answer || 'Hello'});
  }
  throw new Error('Unexpected endpoint '+url);
 }};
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
test('navigation placeholders keep fixed shell and no invented data',async()=>{
 const h=harness();await settle();h.e['nav-events'].click();
 assert.equal(h.e['home-page'].hidden,true);assert.equal(h.e['placeholder-page'].hidden,false);
 assert.equal(h.e['placeholder-title'].textContent,'EVENTS');assert.equal(h.e['nav-events'].attributes['aria-current'],'page');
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
test('HTML uses unique IDs, no charts/remote scripts; AI has dedicated scroll area',()=>{
 const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(ids.length,new Set(ids).size);
 for(const m of source.matchAll(/(?:byId|text|badge)\('([^']+)'/g)){if(!['nav-','prod-','vis-'].includes(m[1]))assert.ok(ids.includes(m[1]),m[1]);}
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
 assert.match(html,/CLASSIFICATION/);assert.match(html,/OK OUTPUT/);assert.match(html,/NG REJECT/);
 assert.equal((html.match(/Chưa có telemetry riêng/g)||[]).length,6);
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
