// Same-origin SCADA monitoring; source and quality remain independent.
const API_BASE = '';
const byId = id => document.getElementById(id);
const text = (id, value) => { byId(id).textContent = value == null ? '—' : String(value); };
let authUser = null, csrfToken = null, authGeneration = 0;
let loginBusy = false, chatBusy = false, dashboardBusy = false, sessionBusy = false;
let snapshotData = null, requestedAt = 0;
const pages = ['home','overview','production','vision','events','alarms','history'];
function badge(id, value, tone = 'unknown') { text(id, value); byId(id).className = 'badge ' + tone; }
function timeLabel(v) { return v && Number.isFinite(Date.parse(v)) ? new Date(v).toLocaleString('vi-VN') : 'UNKNOWN TIME'; }
function validCount(v) { return Number.isSafeInteger(v) && v >= 0; }
function sourceLabel(v) { return ['SIMULATION','REAL'].includes(v) ? v : 'UNKNOWN'; }
function navigate(page) {
    if (!pages.includes(page)) return;
    byId('home-page').hidden = page !== 'home';
    byId('placeholder-page').hidden = page === 'home';
    text('placeholder-title', page.toUpperCase());
    for (const p of pages) {
        if (p === page) byId('nav-' + p).setAttribute('aria-current', 'page');
        else byId('nav-' + p).removeAttribute('aria-current');
    }
}
function clearHome(label = 'UNKNOWN') {
    for (const id of ['latest-speed','sample-age','sample-timestamp','total','ok','ng','error-count','timeout-count',
        'ok-rate','ng-rate','product-id','vision-result','vision-defect','vision-time','vision-sort','alarm-count','alarm-code','machine-run']) text(id, null);
    for (const id of ['header-source','machine-source','vision-source']) text(id, 'UNKNOWN');
    badge('header-source', 'UNKNOWN');
    badge('connection-status', label);
    text('machine-state', 'UNKNOWN'); byId('machine-state').className = 'machine-state unknown';
    text('servo-state', 'UNKNOWN'); text('machine-freshness', label);
    badge('alarm-level','UNKNOWN');
    text('alarm-quality','Chưa xác định điều kiện hiện tại');
    text('alarm-message','Dữ liệu chưa khả dụng.');
    text('production-scope','Chưa đọc được thống kê'); text('vision-scope','Chưa đọc được kết quả');
    text('snapshot-scope','Chưa có dữ liệu'); text('as-of','AS OF —');
}
function machineQuality(m) {
    if (!m || !['FRESH','STALE','DISCONNECTED','NO_DATA','ENDED','INVALID_TIMESTAMP','INVALID_DATA','UNKNOWN'].includes(m.status)) return 'UNKNOWN';
    if (m.status !== 'FRESH') return m.status;
    if (!m.sample || m.sample.connected !== true || !Number.isFinite(m.age_seconds) || m.age_seconds < 0 ||
        !Number.isFinite(m.stale_after_seconds) || m.stale_after_seconds <= 0 ||
        !Number.isFinite(Date.parse(m.sample.timestamp))) return 'UNKNOWN';
    return m.age_seconds + Math.max(0, performance.now() - requestedAt)/1000 > m.stale_after_seconds ? 'STALE' : 'FRESH';
}
function renderAlarms(quality) {
    const alarms = snapshotData?.active_alarms;
    if (!Array.isArray(alarms) || alarms.some(a => !a || typeof a.code !== 'string' || typeof a.description !== 'string' || a.cleared_at != null)) {
        text('alarm-count', null); badge('alarm-level','UNKNOWN'); text('alarm-code',null);
        text('alarm-quality','Chưa xác định điều kiện hiện tại');
        text('alarm-message','Không xác nhận được danh sách active alarm.'); return;
    }
    const known = quality === 'FRESH' && snapshotData.current_machine?.alarm_assessment?.status === 'ASSESSED' &&
        alarms.every(a => a.condition_quality === 'KNOWN' && ['CRITICAL','WARNING'].includes(a.severity));
    text('alarm-count', snapshotData.run ? alarms.length : null);
    text('alarm-quality', known ? 'Điều kiện hiện tại đã được đánh giá' : 'Đã lưu • Điều kiện hiện tại UNKNOWN');
    const rank = {CRITICAL:0, WARNING:1};
    const top = [...alarms].sort((a,b) => (rank[a.severity] ?? 2) - (rank[b.severity] ?? 2))[0];
    if (!top) {
        badge('alarm-level', known ? 'NORMAL' : 'UNKNOWN', known ? 'normal' : 'unknown');
        text('alarm-code',null); text('alarm-message', snapshotData.run ? 'Không có active alarm được lưu trong phạm vi này.' : 'Chưa có dữ liệu alarm.');
    } else {
        const severity = ['CRITICAL','WARNING'].includes(top.severity) ? top.severity : 'UNKNOWN';
        badge('alarm-level',severity,severity.toLowerCase());
        text('alarm-code',top.code); text('alarm-message',top.description);
    }
}
function refreshMachineAge() {
    if (!snapshotData || !authUser) return;
    const m = snapshotData.current_machine;
    const quality = snapshotData.run ? machineQuality(m) : 'NO_DATA';
    badge('connection-status',quality,quality === 'FRESH' ? 'info' : 'unknown');
    text('machine-freshness',quality);
    const age = Number.isFinite(m?.age_seconds) && m.age_seconds >= 0 ? m.age_seconds + Math.max(0,performance.now()-requestedAt)/1000 : null;
    text('sample-age',age === null ? null : age.toFixed(1)+' s');
    text('sample-timestamp',timeLabel(m?.sample?.timestamp));
    const live = quality === 'FRESH';
    const state = live && typeof m.running === 'boolean' ? (m.running ? 'RUN' : 'STOP') : 'UNKNOWN';
    text('machine-state',state); byId('machine-state').className = 'machine-state '+state.toLowerCase();
    text('latest-speed',live && Number.isFinite(m.sample?.speed) && m.sample.speed >= 0 ? m.sample.speed : null);
    text('servo-state',live && typeof m.servo_ready === 'boolean' ? (m.servo_ready ? 'READY' : 'NOT READY') : 'UNKNOWN');
    if (!live) text('machine-run','UNKNOWN — '+quality);
    text('production-scope','Tổng collection • '+(live ? 'Theo snapshot mới' : 'LỊCH SỬ / KHÔNG LIVE'));
    text('vision-scope',snapshotData.products?.length ? 'Kết quả đã lưu • '+timeLabel(snapshotData.products[0].timestamp) : 'Chưa có kết quả đã lưu');
    renderAlarms(quality);
}
function renderSnapshot(data) {
    const v = data.vision_status;
    const counts = [v?.total_checked,v?.OK,v?.NG,v?.ERROR,v?.TIMEOUT];
    if (data.run && counts.every(validCount) && counts.slice(1).reduce((a,b)=>a+b,0) === v.total_checked) {
        ['total','ok','ng','error-count','timeout-count'].forEach((id,i)=>text(id,counts[i]));
        for (const [id,key] of [['ok-rate','OK_rate_percent'],['ng-rate','NG_rate_percent']]) {
            const n=v[key]; text(id,Number.isFinite(n) && n>=0 && n<=100 ? n.toFixed(2)+'%' : null);
        }
    } else {
        for (const id of ['total','ok','ng','error-count','timeout-count','ok-rate','ng-rate']) text(id,null);
    }
    const p = Array.isArray(data.products) ? data.products[0] : null;
    text('product-id',p?.product_id);
    text('vision-result',['OK','NG','ERROR','TIMEOUT'].includes(p?.result) ? p.result : '—');
    byId('vision-result').className = p?.result === 'OK' ? 'ok' : ['NG','ERROR','TIMEOUT'].includes(p?.result) ? 'ng' : '';
    text('vision-defect',p?.defect_type);
    text('vision-time',Number.isFinite(p?.inspection_time) && p.inspection_time >= 0 ?
        p.inspection_time + ' (đơn vị chưa xác minh)' : null);
    text('vision-sort',['OK','NG','UNKNOWN'].includes(p?.sorted_to) ? p.sorted_to : null);
    text('vision-source',sourceLabel(p?.source));
    const source=sourceLabel(data.run?.source);
    badge('header-source',source,source === 'UNKNOWN' ? 'unknown' : 'info'); text('machine-source',source);
    text('snapshot-scope',data.run ? 'COLLECTION '+data.run.id : 'Chưa có collection');
    text('as-of','AS OF '+timeLabel(data.as_of));
    refreshMachineAge();
}
async function loadDashboard() {
    if (!authUser || dashboardBusy) return;
    dashboardBusy = true;
    const generation=authGeneration, start=performance.now();
    try {
        const data=await requestJSON('/snapshot');
        if (!authUser || generation!==authGeneration) return;
        snapshotData=data; requestedAt=start;
        text('machine-run','UNKNOWN');
        renderSnapshot(data);
        text('page-message','Chỉ giám sát và phân tích. PLC giữ realtime, interlock và safety.');
        if (data.run?.id) {
            try {
                const runs=await requestJSON('/machine-runs?collection_run_id='+encodeURIComponent(data.run.id));
                const active = Array.isArray(runs) ? runs.filter(r=>r.status==='ACTIVE' && r.collection_run_id===data.run.id) : [];
                if (authUser && generation===authGeneration && snapshotData===data && machineQuality(data.current_machine)==='FRESH') {
                    text('machine-run',active.length===1 ? active[0].id : active.length===0 && data.current_machine.running===false ? 'NONE — STOP' : 'UNKNOWN');
                }
            } catch (error) { if (authUser && generation===authGeneration) text('machine-run','UNKNOWN'); }
        }
    } catch (error) {
        if (generation!==authGeneration) return;
        snapshotData=null; clearHome('API OFFLINE');
        text('page-message',error.message);
    } finally { dashboardBusy=false; }
}
async function requestJSON(path, options = {}, timeoutMs = 10000) {
    const generation = authGeneration;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
        const headers = {'X-SCADA-Request': '1', ...options.headers};
        if (csrfToken && !['GET', 'HEAD'].includes(options.method || 'GET')) headers['X-CSRF-Token'] = csrfToken;
        const response = await fetch(API_BASE + path, {...options, headers, credentials: 'same-origin', signal: controller.signal});
        const data = await response.json();
        if (generation !== authGeneration) throw new Error('Phiên đăng nhập đã thay đổi.');
        if (response.status === 401) showLogin(authUser ? 'Vui lòng đăng nhập lại.' : 'Vui lòng đăng nhập.');
        if (!response.ok) throw new Error(response.status === 401 ? 'Tên đăng nhập/mật khẩu không hợp lệ hoặc phiên đã hết hạn.' :
            response.status === 403 ? 'Bạn không có quyền hoặc request không hợp lệ.' :
            data?.error?.message || 'Dịch vụ chưa sẵn sàng.');
        if (!data || typeof data !== 'object') throw new Error('Dữ liệu không hợp lệ.');
        return data;
    } finally {
        clearTimeout(timer);
    }
}

function appendMessage(role, content) {
    const row = document.createElement('div');
    row.className = 'ai-message';
    const heading = document.createElement('b');
    heading.textContent = role + ':\n';
    const body = document.createElement('span');
    body.textContent = content;
    row.appendChild(heading);
    row.appendChild(body);
    byId('ai-chat-window').appendChild(row);
    byId('ai-chat-window').scrollTop = byId('ai-chat-window').scrollHeight;
    return body;
}

async function askAI() {
    if (!authUser) return;
    const input = byId('aiQuestion');
    const question = input.value.trim();
    if (!question || chatBusy) return;
    if (question.length > 2000) { appendMessage('Hệ thống', 'Câu hỏi tối đa 2000 ký tự.'); return; }
    chatBusy = true;
    byId('ask-button').disabled = true;
    appendMessage('Bạn', question);
    input.value = '';
    const answer = appendMessage('AI', 'Đang lấy dữ liệu và phân tích…');
    try {
        const data = await requestJSON('/ai-chat', {
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question, run_id: snapshotData?.run?.id ?? null})
        }, 120000);
        if (typeof data.answer !== 'string' || !data.answer.trim()) throw new Error('AI chưa có câu trả lời hợp lệ.');
        answer.textContent = data.answer;
    } catch (error) {
        answer.textContent = error.name === 'AbortError' ? 'Đã hết thời gian chờ AI. Bạn có thể thử lại.' : (error.message || 'Không thể kết nối AI.');
    } finally {
        chatBusy = false;
        byId('ask-button').disabled = false;
        byId('ai-chat-window').scrollTop = byId('ai-chat-window').scrollHeight;
    }
}

function showLogin(message) {
    authGeneration++; authUser=null; csrfToken=null; snapshotData=null;
    byId('scada-shell').hidden=true; byId('login-panel').hidden=false;
    byId('ai-chat-window').replaceChildren(); byId('aiQuestion').value='';
    byId('login-password').value=''; text('auth-user',''); text('auth-role','');
    clearHome('UNKNOWN'); text('login-message',message); navigate('home');
}
function acceptSession(data) {
    if (!data?.user || !['OBSERVER','MANAGER'].includes(data.user.role) ||
        typeof data.user.username!=='string' || !/^[a-f0-9]{64}$/.test(data.csrf_token ?? '')) throw new Error('Phiên đăng nhập không hợp lệ.');
    authUser=data.user; csrfToken=data.csrf_token;
    byId('login-panel').hidden=true; byId('scada-shell').hidden=false;
    text('auth-user',authUser.username); badge('auth-role',authUser.role,'info');
}
async function restoreSession() {
    if (sessionBusy || loginBusy) return;
    sessionBusy=true; const generation=authGeneration;
    try { acceptSession(await requestJSON('/auth/me')); loadDashboard(); }
    catch (error) { if (generation===authGeneration) showLogin(error.message); }
    finally { sessionBusy=false; }
}
async function submitLogin(event) {
    event.preventDefault();
    if (loginBusy || sessionBusy) return;
    loginBusy=true; byId('login-button').disabled=true; text('login-message','Đang đăng nhập…');
    try {
        await requestJSON('/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({username:byId('login-username').value,password:byId('login-password').value})});
        acceptSession(await requestJSON('/auth/me'));
        navigate('home'); loadDashboard();
    } catch (error) { text('login-message',error.message); }
    finally { byId('login-password').value=''; byId('login-button').disabled=false; loginBusy=false; }
}
async function logoutUser() {
    if (!authUser) return;
    byId('logout-button').disabled=true;
    try { await requestJSON('/auth/logout',{method:'POST'}); showLogin('Đã đăng xuất.'); }
    catch (error) { text('page-message','Chưa xác nhận đăng xuất: '+error.message); }
    finally { byId('logout-button').disabled=false; }
}
for (const page of pages) byId('nav-'+page).addEventListener('click',()=>navigate(page));
byId('open-alarms').addEventListener('click',()=>navigate('alarms'));
byId('back-home').addEventListener('click',()=>navigate('home'));
byId('login-form').addEventListener('submit',submitLogin);
byId('logout-button').addEventListener('click',logoutUser);
byId('ask-button').addEventListener('click',askAI);
byId('aiQuestion').addEventListener('keydown',event=>{
    if (event.key==='Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); askAI(); }
});
restoreSession();
setInterval(loadDashboard,2000);
setInterval(refreshMachineAge,500);
setInterval(()=>{ if(authUser) restoreSession(); },30000);
