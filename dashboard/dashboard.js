// Same-origin SCADA monitoring; source and quality remain independent.
const API_BASE = '';
const byId = id => document.getElementById(id);
const text = (id, value) => { byId(id).textContent = value == null ? '—' : String(value); };
let authUser = null, csrfToken = null, authGeneration = 0;
let loginBusy = false, chatBusy = false, dashboardBusy = false, sessionBusy = false;
let snapshotData = null, requestedAt = 0;
let activeMachineRun = null, productionData = null, productionRequestedAt = 0;
let realtimeSocket = null, realtimeConnected = false, realtimeRetryTimer = null, realtimeRetryStep = 0;
let realtimeGeneration = 0, realtimeApplying = false, pendingRealtimeSnapshot = null, lastSnapshotAsOf = -Infinity;
let visionObservation = null, visionReceivedAt = 0, visionReceipt = -Infinity, visionReadBusy = false, visionUnavailable = false, visionVersion = 0;
const realtimeRetryDelays = [1000, 2000, 5000, 10000];
const pages = ['home','overview','production','vision','events','alarms','history'];
function badge(id, value, tone = 'unknown') { text(id, value); byId(id).className = 'badge ' + tone; }
function timeLabel(v) { return v && Number.isFinite(Date.parse(v)) ? new Date(v).toLocaleString('vi-VN') : 'UNKNOWN TIME'; }
function validCount(v) { return Number.isSafeInteger(v) && v >= 0; }
function sourceLabel(v) { return ['SIMULATION','REAL'].includes(v) ? v : 'UNKNOWN'; }
function navigate(page) {
    if (!pages.includes(page)) return;
    for (const name of ['home','overview','production','vision','events','alarms','history']) byId(name+'-page').hidden = page !== name;
    byId('placeholder-page').hidden = ['home','overview','production','vision','events','alarms','history'].includes(page);
    text('placeholder-title', page.toUpperCase());
    historyNavigate(page);
    previewNavigate(page);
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
    activeMachineRun = null; productionData = null; renderDetailPages(label);
}
function machineQuality(m, receivedAfter = requestedAt) {
    if (!m || !['FRESH','STALE','DISCONNECTED','NO_DATA','ENDED','INVALID_TIMESTAMP','INVALID_DATA','UNKNOWN'].includes(m.status)) return 'UNKNOWN';
    if (m.status !== 'FRESH') return m.status;
    if (!m.sample || m.sample.connected !== true || !Number.isFinite(m.age_seconds) || m.age_seconds < 0 ||
        !Number.isFinite(m.stale_after_seconds) || m.stale_after_seconds <= 0 ||
        !Number.isFinite(Date.parse(m.sample.timestamp))) return 'UNKNOWN';
    return m.age_seconds + Math.max(0, performance.now() - receivedAfter)/1000 > m.stale_after_seconds ? 'STALE' : 'FRESH';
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
    renderDetailPages(quality);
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
function resultLabel(value) {
    return ['OK','NG','ERROR','TIMEOUT'].includes(value) ? value : 'UNKNOWN';
}
function resultBadge(id, value) {
    const result=resultLabel(value);
    badge(id,result,result==='OK' ? 'normal' : result==='UNKNOWN' ? 'unknown' : 'critical');
}
function inspectionTime(product) {
    if (!Number.isFinite(product?.inspection_time) || product.inspection_time<0) return '—';
    return product.inspection_time + (product.source==='SIMULATION' ? ' • mô phỏng' : '') + ' (đơn vị chưa xác minh)';
}
function summaryValid(v) {
    return !!v && [v.total_checked,v.OK,v.NG,v.ERROR,v.TIMEOUT].every(validCount) &&
        v.OK+v.NG+v.ERROR+v.TIMEOUT===v.total_checked;
}
function percent(value) { return Number.isFinite(value) && value>=0 && value<=100 ? value.toFixed(2)+'%' : '—'; }
function renderProductRows(products) {
    const body=byId('prod-rows'); body.replaceChildren();
    for (const product of products.slice(0,10)) {
        if (!product || typeof product!=='object') continue;
        const row=document.createElement('tr');
        const result=resultLabel(product.result);
        const values=[timeLabel(product.timestamp),product.product_id,result,product.defect_type,
            ['OK','NG','UNKNOWN'].includes(product.sorted_to) ? product.sorted_to : null,inspectionTime(product)];
        values.forEach((value,index)=>{
            const cell=document.createElement('td'); cell.textContent=value==null ? '—' : String(value);
            if (index===2) cell.className=result==='OK' ? 'ok' : result==='UNKNOWN' ? '' : 'ng';
            row.appendChild(cell);
        });
        body.appendChild(row);
    }
}
function renderDetailPages(forcedQuality) {
    const data=snapshotData, m=data?.current_machine;
    const quality=forcedQuality ?? (data?.run ? machineQuality(m) : 'NO_DATA');
    const live=quality==='FRESH';
    const source=sourceLabel(data?.run?.source);
    for (const id of ['ov-source','prod-source','vis-source']) badge(id,source,source==='UNKNOWN' ? 'unknown' : 'info');
    badge('ov-machine',live && typeof m?.running==='boolean' ? (m.running ? 'RUN' : 'STOP') : 'UNKNOWN',
        live && typeof m?.running==='boolean' ? (m.running ? 'run' : 'stop') : 'unknown');
    text('ov-speed',live && Number.isFinite(m?.sample?.speed) && m.sample.speed>=0 ? m.sample.speed : null);
    text('ov-servo',live && typeof m?.servo_ready==='boolean' ? (m.servo_ready ? 'READY' : 'NOT READY') : 'UNKNOWN');
    text('ov-quality',quality);
    const current=live && m?.running===true && activeMachineRun?.collection_run_id===data?.run?.id;
    text('ov-run',current ? activeMachineRun.id : 'UNKNOWN / NO ACTIVE RUN');
    text('ov-note',quality+' • Trạng thái từng block: NOT AVAILABLE vì API chưa cung cấp telemetry riêng.');
    const product=Array.isArray(data?.products) ? data.products[0] : null;
    text('ov-product',product?.product_id); resultBadge('ov-result',product?.result);
    text('ov-time',product ? 'Kết quả đã lưu • '+timeLabel(product.timestamp) : 'Chưa có kết quả');

    const scoped=productionData;
    const usable=current && scoped?.run?.id===data.run.id && scoped.product_scope?.machine_run_id===activeMachineRun.id &&
        machineQuality(scoped.current_machine, productionRequestedAt)==='FRESH' && scoped.current_machine.running===true;
    const v=usable && summaryValid(scoped.vision_status) ? scoped.vision_status : null;
    text('prod-run',current ? activeMachineRun.id : 'UNKNOWN / NO ACTIVE RUN');
    text('prod-scope',usable ? 'Phiên máy hiện tại • AS OF '+timeLabel(scoped.as_of) :
        quality+' • Không có dữ liệu phiên máy hiện tại được xác nhận. Không hiển thị số live.');
    for (const [id,key] of [['total','total_checked'],['ok','OK'],['ng','NG'],['error','ERROR'],['timeout','TIMEOUT']]) text('prod-'+id,v?.[key]);
    text('prod-ok-rate',v ? percent(v.OK_rate_percent) : null); text('prod-ng-rate',v ? percent(v.NG_rate_percent) : null);
    text('prod-sorted',v && validCount(v.sorted_count) && v.sorted_count<=v.total_checked ? v.sorted_count : null);
    text('prod-mismatch',v && validCount(v.sort_mismatch) && validCount(v.sorted_count) && v.sort_mismatch<=v.sorted_count ? v.sort_mismatch : null);
    const products=usable && Array.isArray(scoped.products) ? scoped.products : [];
    renderProductRows(products);
    text('prod-table-note',!usable ? 'Chưa có phiên hiện tại để hiển thị.' : products.length ? 'Kết quả đã lưu của phiên đang chạy • Tối đa 10 dòng.' : 'Phiên hiện tại chưa có kết quả kiểm tra.');

    text('vis-status','NOT AVAILABLE — chưa có heartbeat Vision');
    text('vis-scope',quality+' • Latest inspection đã lưu, không phải trạng thái camera realtime.');
    text('vis-product',product?.product_id); resultBadge('vis-result',product?.result);
    text('vis-defect',product?.defect_type); text('vis-time',inspectionTime(product));
    text('vis-sorted',['OK','NG','UNKNOWN'].includes(product?.sorted_to) ? product.sorted_to : null);
    text('vis-recorded',product ? timeLabel(product.inspection_timestamp ?? product.timestamp) : null);
    text('vis-time-note',product?.source==='SIMULATION' ? 'Thời gian tổng hợp từ simulator, không phải benchmark performance máy thật.' : 'Đơn vị và hiệu năng chưa được thiết bị thật xác minh.');
    const summary=data?.run && summaryValid(data.vision_status) ? data.vision_status : null;
    for (const [id,key] of [['total','total_checked'],['ok','OK'],['ng','NG'],['error','ERROR'],['timeout','TIMEOUT']]) text('vis-'+id,summary?.[key]);
    text('vis-ng-rate',summary ? percent(summary.NG_rate_percent) : null);
    text('vis-summary-scope',data?.run ? 'Tổng collection đã lưu '+data.run.id+' • AS OF '+timeLabel(data.as_of)+' • '+(live ? 'Snapshot mới' : 'LỊCH SỬ / KHÔNG LIVE') : 'Chưa có collection.');
    const defects=byId('vis-defects'); defects.replaceChildren();
    const distribution=summary?.defects;
    if (distribution && typeof distribution==='object' && !Array.isArray(distribution) && Object.values(distribution).every(validCount)) {
        for (const [name,count] of Object.entries(distribution)) {
            const row=document.createElement('div');row.className='defect-row';
            const label=document.createElement('span');label.textContent=name;
            const n=document.createElement('b');n.textContent=String(count);row.appendChild(label);row.appendChild(n);defects.appendChild(row);
        }
        if (!Object.keys(distribution).length) defects.textContent='Chưa ghi nhận phân bố lỗi trong collection.';
    } else defects.textContent='Phân bố lỗi chưa khả dụng.';
}
// Detection-only observation never enters applyDashboardSnapshot or product counters.
function validVisionEnvelope(data) {
    if (data?.type!=='vision_observation_v0' || typeof data.backend_epoch!=='string' ||
        !Number.isSafeInteger(data.revision) || data.revision<0 || !Number.isFinite(Date.parse(data.as_of)) ||
        !Number.isFinite(data.stale_after_seconds) || data.stale_after_seconds<=0 ||
        !['NO_DATA','FRESH','STALE'].includes(data.status)) return false;
    const o=data.observation;
    if (data.status==='NO_DATA') return o===null && data.age_seconds===null;
    if (!o || !Number.isFinite(data.age_seconds) || data.age_seconds<0 ||
        o.schema_version!=='vision-observation-v0.1' || !['REAL','SIMULATION'].includes(o.source) ||
        o.quality_status!=='NOT_EVALUATED' || o.model_stage!=='DETECTION_ONLY' || o.product_id!==null ||
        !Number.isFinite(Date.parse(o.observed_at)) || !Number.isFinite(Date.parse(o.server_received_at)) ||
        !['STREAMING','OFFLINE','UNKNOWN'].includes(o.camera_status) ||
        !['DETECTED','NOT_DETECTED','ERROR','NOT_AVAILABLE','UNKNOWN'].includes(o.detection_status)) return false;
    if (['DETECTED','NOT_DETECTED'].includes(o.detection_status)) {
        if (o.camera_status!=='STREAMING' || !Array.isArray(o.detections) || o.detections.length>100 ||
            o.detection_count!==o.detections.length || (o.detection_status==='DETECTED')!==(o.detection_count>0) ||
            !Number.isSafeInteger(o.frame_width_px) || o.frame_width_px<=0 ||
            !Number.isSafeInteger(o.frame_height_px) || o.frame_height_px<=0) return false;
        return o.detections.every(d=>d?.class_name==='Blister' && Number.isFinite(d.confidence) && d.confidence>=0 && d.confidence<=1 &&
            Array.isArray(d.bbox_xyxy_px) && d.bbox_xyxy_px.length===4 && d.bbox_xyxy_px.every(Number.isFinite) &&
            Array.isArray(d.center_px) && d.center_px.length===2 && d.center_px.every(Number.isFinite) &&
            d.bbox_xyxy_px[0]>=0 && d.bbox_xyxy_px[1]>=0 && d.bbox_xyxy_px[2]>d.bbox_xyxy_px[0] && d.bbox_xyxy_px[3]>d.bbox_xyxy_px[1] &&
            d.bbox_xyxy_px[2]<=o.frame_width_px && d.bbox_xyxy_px[3]<=o.frame_height_px &&
            Math.abs(d.center_px[0]-(d.bbox_xyxy_px[0]+d.bbox_xyxy_px[2])/2)<=0.001 &&
            Math.abs(d.center_px[1]-(d.bbox_xyxy_px[1]+d.bbox_xyxy_px[3])/2)<=0.001);
    }
    return o.detections===null && o.detection_count===null;
}
function acceptVisionObservation(data, receipt=performance.now(), wall=Date.now()) {
    if (!authUser) return false;
    if (!validVisionEnvelope(data)) {
        visionObservation=null; renderVisionObservation('INVALID DATA'); return false;
    }
    const prior=visionObservation;
    if (prior?.backend_epoch===data.backend_epoch && (data.revision<prior.revision ||
        (data.revision===prior.revision && Date.parse(data.as_of)<Date.parse(prior.as_of)))) return false;
    visionObservation=data; visionReceipt=receipt; visionUnavailable=false; visionVersion++;
    visionReceivedAt=receipt-Math.max(0,wall-Date.parse(data.as_of));
    renderVisionObservation(); return true;
}
function renderVisionObservation(forced) {
    const data=visionObservation, o=data?.observation;
    const age=Number.isFinite(data?.age_seconds) ? data.age_seconds+Math.max(0,performance.now()-visionReceivedAt)/1000 : null;
    const state=forced || (visionUnavailable ? 'OFFLINE' : null) || (!data ? 'NO_DATA' : data.status==='FRESH' && age>data.stale_after_seconds ? 'STALE' : data.status);
    const fresh=state==='FRESH', evaluated=fresh && ['DETECTED','NOT_DETECTED'].includes(o?.detection_status);
    badge('v0-source',sourceLabel(o?.source),o ? 'info' : 'unknown');
    text('v0-freshness',state+(age===null ? '' : ' • '+age.toFixed(1)+' s'));
    text('v0-camera',fresh ? o.camera_status : 'UNKNOWN');
    text('v0-detection',fresh ? o.detection_status : 'UNKNOWN');
    text('v0-count',evaluated ? o.detection_count : null);
    text('v0-fps',evaluated && Number.isFinite(o.fps) && o.fps>=0 ? o.fps.toFixed(1)+' fps' : null);
    text('v0-inference',evaluated && Number.isFinite(o.inference_ms) && o.inference_ms>=0 ? o.inference_ms.toFixed(2)+' ms' : null);
    text('v0-metadata',o ? 'Camera: '+(o.camera_id ?? 'UNKNOWN')+' • Frame: '+(o.frame_width_px ?? '—')+' × '+(o.frame_height_px ?? '—')+' px • Model: '+(o.model_version ?? 'UNKNOWN')+' • DETECTION_ONLY' : 'Chưa có metadata camera/model.');
    text('v0-time',o ? 'Observed: '+timeLabel(o.observed_at)+' • Received: '+timeLabel(o.server_received_at)+' • Capture: '+timeLabel(o.captured_at) : 'Chưa có observation.');
    const body=byId('v0-rows'); body.replaceChildren();
    if (evaluated) for (const d of o.detections) {
        const row=document.createElement('tr');
        for (const value of [d.class_name,(100*d.confidence).toFixed(1)+'%',d.bbox_xyxy_px.map(x=>x.toFixed(1)).join(', '),d.center_px.map(x=>x.toFixed(1)).join(', ')]) {
            const cell=document.createElement('td');cell.textContent=value;row.appendChild(cell);
        }
        body.appendChild(row);
    }
    if (!evaluated || o.detection_count===0) {
        const row=document.createElement('tr'), cell=document.createElement('td');cell.setAttribute('colspan','4');
        cell.textContent=evaluated ? 'Không phát hiện Blister trong frame hợp lệ.' : 'Không có detection live được xác nhận.';
        row.appendChild(cell);body.appendChild(row);
    }
}
async function loadVisionObservation() {
    if (!authUser || visionReadBusy || (realtimeConnected && performance.now()-visionReceipt<2000)) return;
    visionReadBusy=true;
    const generation=authGeneration, version=visionVersion;
    try {
        const data=await requestJSON('/vision/observation');
        if (generation===authGeneration && version===visionVersion) {
            acceptVisionObservation(data,performance.now(),Date.now()); text('v0-transport','REST observation read');
        }
    } catch (_) {
        if (generation===authGeneration && version===visionVersion) { visionUnavailable=true; text('v0-transport','API OFFLINE / observation unavailable'); renderVisionObservation(); }
    } finally { visionReadBusy=false; }
}

function snapshotTimestamp(data) {
    const value=Date.parse(data?.as_of);
    return Number.isFinite(value) ? value : null;
}
function snapshotReceivedAt(data, receivedAt=performance.now(), wallTime=Date.now()) {
    // Preserve server age at as_of, plus time already spent in transport.
    // Monotonic receipt time then includes queue/render delays without renewal.
    const asOf=snapshotTimestamp(data);
    return receivedAt-(asOf===null ? 0 : Math.max(0,wallTime-asOf));
}
async function applyDashboardSnapshot(data, start, generation=authGeneration) {
    if (!authUser || generation!==authGeneration || !data || typeof data!=='object') return false;
    const timestamp=snapshotTimestamp(data);
    if (timestamp===null || timestamp<lastSnapshotAsOf) return false;
    lastSnapshotAsOf=timestamp;
    if (snapshotData?.run?.id !== data.run?.id) { activeMachineRun=null; productionData=null; }
    snapshotData=data; requestedAt=start;
    text('machine-run','UNKNOWN');
    renderSnapshot(data);
    text('page-message','Chỉ giám sát và phân tích. PLC giữ realtime, interlock và safety.');
    if (!data.run?.id) return true;
    try {
        const runs=await requestJSON('/machine-runs?collection_run_id='+encodeURIComponent(data.run.id));
        if (!authUser || generation!==authGeneration || snapshotData!==data) return true;
        const active = Array.isArray(runs) ? runs.filter(r=>r.status==='ACTIVE' && r.collection_run_id===data.run.id) : [];
        activeMachineRun = active.length===1 ? active[0] : null;
        if (machineQuality(data.current_machine)==='FRESH') {
            text('machine-run',active.length===1 ? active[0].id : active.length===0 && data.current_machine.running===false ? 'NONE — STOP' : 'UNKNOWN');
        }
        if (activeMachineRun && machineQuality(data.current_machine)==='FRESH' && data.current_machine.running===true) {
            const mid=activeMachineRun.id;
            const scopedStartedAt=performance.now();
            const scoped=await requestJSON('/snapshot?run_id='+encodeURIComponent(data.run.id)+'&machine_run_id='+encodeURIComponent(mid));
            if (!authUser || generation!==authGeneration || snapshotData!==data) return true;
            if (scoped.run?.id!==data.run.id || scoped.product_scope?.machine_run_id!==mid ||
                scoped.product_scope?.collection_run_id!==data.run.id) throw new Error('Phạm vi production không khớp.');
            productionData=scoped; productionRequestedAt=Math.min(scopedStartedAt,snapshotReceivedAt(scoped));
        } else productionData=null;
        renderDetailPages();
    } catch (error) {
        if (authUser && generation===authGeneration && snapshotData===data) {
            text('machine-run','UNKNOWN'); activeMachineRun=null; productionData=null; renderDetailPages();
            text('prod-scope','Không xác nhận được phiên/snapshot: '+error.message);
        }
    }
    return true;
}
async function loadDashboard() {
    if (!authUser || dashboardBusy || realtimeConnected) return;
    dashboardBusy = true;
    const generation=authGeneration, start=performance.now();
    try {
        const data=await requestJSON('/snapshot');
        await applyDashboardSnapshot(data,Math.min(start,snapshotReceivedAt(data)),generation);
    } catch (error) {
        if (generation!==authGeneration || realtimeConnected) return;
        snapshotData=null; clearHome('API OFFLINE');
        text('page-message',error.message);
    } finally { dashboardBusy=false; }
}
function stopRealtime() {
    realtimeGeneration++;
    realtimeConnected=false; pendingRealtimeSnapshot=null; realtimeApplying=false; realtimeRetryStep=0;
    if (realtimeRetryTimer!==null) { clearTimeout(realtimeRetryTimer); realtimeRetryTimer=null; }
    const socket=realtimeSocket; realtimeSocket=null;
    if (socket) {
        socket.onopen=socket.onmessage=socket.onerror=socket.onclose=null;
        try { socket.close(1000); } catch (_) {}
    }
}
function scheduleRealtime(generation) {
    if (!authUser || generation!==authGeneration || realtimeRetryTimer!==null) return;
    const delay=realtimeRetryDelays[Math.min(realtimeRetryStep,realtimeRetryDelays.length-1)];
    realtimeRetryStep=Math.min(realtimeRetryStep+1,realtimeRetryDelays.length-1);
    realtimeRetryTimer=setTimeout(()=>{ realtimeRetryTimer=null; startRealtime(); },delay);
}
async function drainRealtime(generation) {
    if (realtimeApplying) return;
    realtimeApplying=true;
    try {
        while (pendingRealtimeSnapshot && authUser && generation===authGeneration) {
            const {data,receivedAt}=pendingRealtimeSnapshot; pendingRealtimeSnapshot=null;
            await applyDashboardSnapshot(data,receivedAt,generation);
        }
    } finally { realtimeApplying=false; }
}
function queueRealtime(data,generation,receivedAt,wallTime) {
    if (!data || typeof data!=='object' || snapshotTimestamp(data)===null) return;
    if (!pendingRealtimeSnapshot || snapshotTimestamp(data)>=snapshotTimestamp(pendingRealtimeSnapshot.data))
        pendingRealtimeSnapshot={data,receivedAt:snapshotReceivedAt(data,receivedAt,wallTime)};
    drainRealtime(generation);
}
function startRealtime() {
    if (!authUser || realtimeSocket || typeof WebSocket!=='function' || !globalThis.location?.host) return;
    const generation=authGeneration, transportGeneration=++realtimeGeneration;
    const scheme=globalThis.location.protocol==='https:' ? 'wss:' : 'ws:';
    const socket=new WebSocket(scheme+'//'+globalThis.location.host+'/ws/snapshot','vision-observation-v0.1');
    realtimeSocket=socket;
    socket.onopen=()=>{
        if (generation!==authGeneration || transportGeneration!==realtimeGeneration) return;
        realtimeConnected=true; realtimeRetryStep=0;
    };
    socket.onmessage=event=>{
        const receivedAt=performance.now(), wallTime=Date.now();
        if (generation!==authGeneration || transportGeneration!==realtimeGeneration) return;
        try {
            const data=JSON.parse(event.data);
            if (data?.type==='vision_observation_v0') {
                acceptVisionObservation(data,receivedAt,wallTime); text('v0-transport','WebSocket observation');
            } else queueRealtime(data,generation,receivedAt,wallTime);
        }
        catch (_) { socket.close(1008); }
    };
    socket.onerror=()=>{ try { socket.close(); } catch (_) {} };
    socket.onclose=()=>{
        if (realtimeSocket===socket) realtimeSocket=null;
        realtimeConnected=false;
        if (authUser && generation===authGeneration && transportGeneration===realtimeGeneration) {
            loadDashboard(); loadVisionObservation(); text('v0-transport','WebSocket disconnected • REST fallback'); scheduleRealtime(generation);
        }
    };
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
    authGeneration++; stopRealtime(); authUser=null; csrfToken=null; snapshotData=null; lastSnapshotAsOf=-Infinity;
    resetHistoryUI();
    visionObservation=null; visionReceipt=-Infinity; visionUnavailable=false; renderVisionObservation();
    byId('scada-shell').hidden=true; byId('login-panel').hidden=false;
    byId('ai-chat-window').replaceChildren(); byId('aiQuestion').value='';
    byId('login-password').value=''; text('auth-user',''); text('auth-role','');
    clearHome('UNKNOWN'); text('login-message',message); navigate('home');
}
function acceptSession(data) {
    if (!data?.user || !['OBSERVER','MANAGER'].includes(data.user.role) ||
        typeof data.user.username!=='string' || !/^[a-f0-9]{64}$/.test(data.csrf_token ?? '')) throw new Error('Phiên đăng nhập không hợp lệ.');
    const changed=authUser && (authUser.id!==data.user.id || authUser.role!==data.user.role);
    if(changed)resetHistoryUI();
    authUser=data.user; csrfToken=data.csrf_token;
    syncHistoryRole(); startRealtime(); loadVisionObservation();
    if(changed)historyNavigate(historyPage);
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
initHistoryUI();
initRunHistory();
initExports();
restoreSession();
setInterval(()=>{ if(!realtimeConnected) loadDashboard(); },2000);
setInterval(refreshMachineAge,500);
globalThis.addEventListener?.('beforeunload',stopRealtime);
setInterval(()=>{ if(authUser) restoreSession(); },30000);

setInterval(()=>{ if(authUser) renderVisionObservation(); },500);
setInterval(loadVisionObservation,2000);
