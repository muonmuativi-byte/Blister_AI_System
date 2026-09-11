// Bounded historical reads, independent from live telemetry and its freshness timer.
let runList = [], runFilters = {}, selectedRun = null, runExportReady = false;
let runListRevision = 0, runDetailRevision = 0;
const historyMetrics = ['total','ok','ng','error','timeout','ok-rate','ng-rate','pending','sorted','mismatch'];
function runState(run) { return ['ACTIVE','ENDED','INTERRUPTED'].includes(run?.status) ? run.status : 'UNKNOWN'; }
function runDuration(run) {
    return runState(run)==='ENDED' && Number.isFinite(run.duration_seconds) && run.duration_seconds>=0 ? run.duration_seconds+' s' : '—';
}
function clearRunDetail(message='Chọn một machine run.') {
    runDetailRevision++; selectedRun=null;runExportReady=false;refreshExportButtons();
    text('hist-status',message);text('hist-id',null);text('hist-times',null);badge('hist-source','UNKNOWN');
    for(const key of historyMetrics)text('hist-'+key,null);
    byId('hist-products').replaceChildren();
    text('hist-product-note','Chưa có dữ liệu của run được chọn.');
    text('hist-distribution','Chưa có dữ liệu.');text('hist-inspections','Chưa có dữ liệu.');
    text('hist-chart-note','Chọn run để xem biểu đồ.');
}
function resetRunHistory() {
    runListRevision++;runList=[];runFilters={};clearRunDetail();
    byId('run-rows').replaceChildren();byId('runs-start').value='';byId('runs-end').value='';
    text('runs-status','Chưa tải machine run.');
}
function runTimeFilters() {
    const filters={};
    for(const [id,key] of [['runs-start','start'],['runs-end','end']]) {
        if(!byId(id).value)continue;
        const date=new Date(byId(id).value);
        if(!Number.isFinite(date.getTime()))throw new Error('Thời gian không hợp lệ.');
        filters[key]=date.toISOString();
    }
    if(filters.start && filters.end && filters.start>filters.end)throw new Error('From phải trước hoặc bằng To.');
    return filters;
}
function renderRunList() {
    const body=byId('run-rows');body.replaceChildren();
    for(const run of runList) {
        const row=document.createElement('tr');row.className=selectedRun?.id===run.id ? 'selected' : '';
        const first=document.createElement('td'), button=document.createElement('button');
        button.type='button';button.textContent=timeLabel(run.started_at);button.title=run.id;
        button.setAttribute('aria-pressed',String(selectedRun?.id===run.id));
        button.addEventListener('click',()=>selectHistoryRun(run.id));first.appendChild(button);row.appendChild(first);
        cell(row,runState(run)==='ACTIVE' ? '—' : (run.ended_at ? timeLabel(run.ended_at) : '—'));
        cell(row,runState(run),runDuration(run));cellBadge(row,sourceLabel(run.source),'info');
        cell(row,run.end_reason,run.collection_run_id);body.appendChild(row);
    }
}
async function loadRunHistory() {
    if(!authUser)return;
    const revision=++runListRevision,generation=authGeneration;
    runList=[];clearRunDetail('Đang tải danh sách run…');renderRunList();text('runs-status','Đang tải…');
    try {
        const data=await requestJSON('/machine-runs?'+new URLSearchParams(runFilters));
        if(revision!==runListRevision || generation!==authGeneration || !authUser)return;
        if(!Array.isArray(data) || data.length>100 || data.some(r=>!r || typeof r.id!=='string' || typeof r.collection_run_id!=='string'))throw new Error('Machine run response không hợp lệ.');
        runList=data;renderRunList();clearRunDetail();
        text('runs-status',data.length ? data.length+' run • Start time trong khoảng đã Apply • Tối đa 100 kết quả mới nhất, chưa có pagination.' : 'Không có machine run phù hợp.');
    }catch(error) {
        if(revision!==runListRevision || generation!==authGeneration)return;
        clearRunDetail('Không đọc được danh sách.');text('runs-status','Không tải được History: '+error.message);
    }
}
function historyChartData(data) {
    const v=summaryValid(data?.vision_status) ? data.vision_status : null;
    const inspections=(Array.isArray(data?.products) ? data.products.slice(0,10) : [])
        .filter(p=>p && Number.isFinite(p.inspection_time) && p.inspection_time>=0 && Number.isFinite(Date.parse(p.inspection_timestamp ?? p.timestamp)))
        .map(p=>({time:Date.parse(p.inspection_timestamp ?? p.timestamp),value:p.inspection_time,id:p.product_id,source:sourceLabel(p.source)}))
        .sort((a,b)=>a.time-b.time);
    return {distribution:v && v.OK+v.NG>0 ? [{label:'OK',value:v.OK},{label:'NG',value:v.NG}] : [],inspections};
}
function svgNode(tag,attrs={},content) {
    const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [key,value] of Object.entries(attrs))node.setAttribute(key,String(value));
    if(content!=null)node.textContent=String(content);return node;
}
function chartCanvas(id,title) {
    const root=byId(id);root.replaceChildren();
    const svg=svgNode('svg',{viewBox:'0 0 360 220',role:'img','aria-label':title});
    svg.appendChild(svgNode('title',{},title));root.appendChild(svg);return svg;
}
function chartTooltip(mark,value) {
    mark.setAttribute('tabindex','0');mark.setAttribute('aria-label',value);mark.appendChild(svgNode('title',{},value));
}
function renderHistoryCharts(data,run) {
    const mapped=historyChartData(data),source=sourceLabel(run.source);
    text('hist-chart-note',source+' • Inspection time: tối đa 10 kết quả gần nhất, đơn vị chưa xác minh. '+
        (source==='SIMULATION' ? 'Thời gian mô phỏng, không phải benchmark máy thật.' : 'Chưa xác minh hiệu năng máy thật.'));
    if(!mapped.distribution.length)text('hist-distribution','Chưa có kết quả OK/NG hợp lệ để vẽ.');
    else {
        const svg=chartCanvas('hist-distribution','OK vs NG — '+source+' — toàn selected run');
        const max=Math.max(...mapped.distribution.map(d=>d.value),1);
        svg.appendChild(svgNode('text',{x:45,y:18},'Số sản phẩm'));
        svg.appendChild(svgNode('line',{x1:45,y1:175,x2:335,y2:175,stroke:'#8a9bab'}));
        svg.appendChild(svgNode('line',{x1:45,y1:30,x2:45,y2:175,stroke:'#8a9bab'}));
        for(const [i,d] of mapped.distribution.entries()) {
            const height=d.value/max*125,x=95+i*130;
            const rect=svgNode('rect',{x,y:175-height,width:65,height,fill:i===0 ? '#23764d' : '#b52b37'});
            chartTooltip(rect,d.label+': '+d.value+' sản phẩm • '+source);svg.appendChild(rect);
            svg.appendChild(svgNode('text',{x:x+20,y:165-height},d.value));
            svg.appendChild(svgNode('text',{x:x+20,y:192},d.label));
        }
        svg.appendChild(svgNode('text',{x:105,y:215},'Kết quả • Không gồm ERROR/TIMEOUT'));
    }
    if(!mapped.inspections.length)text('hist-inspections','Không có inspection time/timestamp hợp lệ trong các products trả về.');
    else {
        const svg=chartCanvas('hist-inspections','Inspection time — '+source+' — tối đa 10 products');
        const points=mapped.inspections,lo=points[0].time,hi=points[points.length-1].time;
        const max=Math.max(...points.map(p=>p.value),1);
        svg.appendChild(svgNode('text',{x:45,y:18},'Inspection time (đơn vị chưa xác minh)'));
        svg.appendChild(svgNode('line',{x1:45,y1:175,x2:335,y2:175,stroke:'#8a9bab'}));
        svg.appendChild(svgNode('line',{x1:45,y1:30,x2:45,y2:175,stroke:'#8a9bab'}));
        svg.appendChild(svgNode('text',{x:8,y:178},'0'));
        svg.appendChild(svgNode('text',{x:5,y:42},Number(max.toPrecision(3))));
        for(const p of points) {
            const x=hi===lo ? 190 : 55+(p.time-lo)/(hi-lo)*270,y=175-p.value/max*130;
            const circle=svgNode('circle',{cx:x,cy:y,r:5,fill:'#246a9a'});
            chartTooltip(circle,timeLabel(new Date(p.time).toISOString())+' • '+p.id+' • '+p.value+' • '+p.source);svg.appendChild(circle);
        }
        svg.appendChild(svgNode('text',{x:45,y:195},new Date(lo).toLocaleTimeString('vi-VN')));
        svg.appendChild(svgNode('text',{x:335,y:195,'text-anchor':'end'},new Date(hi).toLocaleTimeString('vi-VN')));
        svg.appendChild(svgNode('text',{x:115,y:215},'Thời gian inspection (local)'));
    }
}
async function selectHistoryRun(id) {
    if(!authUser)return;
    const run=runList.find(r=>r.id===id);if(!run)return;
    clearRunDetail('Đang tải selected run…');selectedRun=run;renderRunList();
    const revision=runDetailRevision,generation=authGeneration;
    text('hist-id',run.id);badge('hist-source',sourceLabel(run.source),'info');
    try {
        const data=await requestJSON('/snapshot?'+new URLSearchParams({run_id:run.collection_run_id,machine_run_id:run.id}));
        if(revision!==runDetailRevision || generation!==authGeneration || !authUser)return;
        if(data.run?.id!==run.collection_run_id || data.product_scope?.collection_run_id!==run.collection_run_id ||
            data.product_scope?.machine_run_id!==run.id || data.run?.source!==run.source)throw new Error('Phạm vi selected run không khớp.');
        if(!Array.isArray(data.products) || data.products.length>10 || data.products.some(p=>!p || p.machine_run_id!==run.id ||
            p.collection_run_id!==run.collection_run_id || p.source!==run.source))throw new Error('Phạm vi product history không khớp.');
        const state=runState(run);
        text('hist-status',(state==='ACTIVE' ? 'ACTIVE RUN • Giá trị đã đọc, chưa final' : state==='ENDED' ? 'HISTORICAL / ENDED • Giá trị đã lưu' :
            'HISTORICAL / '+state+' • Phiên không hoàn chỉnh')+' • AS OF '+timeLabel(data.as_of)+' • Refresh để cập nhật danh sách/trạng thái run.');
        text('hist-times','Start: '+timeLabel(run.started_at)+' • End: '+(state==='ACTIVE' ? '—' : run.ended_at ? timeLabel(run.ended_at) : '—')+
            ' • Duration: '+runDuration(run)+(state==='INTERRUPTED' ? ' • End là mốc ghi nhận cuối, không phải STOP đã xác minh.' : ''));
        const v=summaryValid(data.vision_status) ? data.vision_status : null;
        for(const [key,field] of [['total','total_checked'],['ok','OK'],['ng','NG'],['error','ERROR'],['timeout','TIMEOUT']])text('hist-'+key,v?.[field]);
        text('hist-ok-rate',v ? percent(v.OK_rate_percent) : null);text('hist-ng-rate',v ? percent(v.NG_rate_percent) : null);
        text('hist-pending',v && validCount(v.pending_count) ? v.pending_count : null);
        text('hist-sorted',v && validCount(v.sorted_count) && v.sorted_count<=v.total_checked ? v.sorted_count : null);
        text('hist-mismatch',v && validCount(v.sort_mismatch) && validCount(v.sorted_count) && v.sort_mismatch<=v.sorted_count ? v.sort_mismatch : null);
        const body=byId('hist-products');body.replaceChildren();
        for(const p of data.products) {
            const row=document.createElement('tr');cell(row,timeLabel(p.timestamp));cell(row,p.product_id);
            const result=resultLabel(p.result);cellBadge(row,result,result==='OK' ? 'normal' : result==='UNKNOWN' ? 'unknown' : 'critical');
            cell(row,p.defect_type);cell(row,['OK','NG','UNKNOWN'].includes(p.sorted_to) ? p.sorted_to : null);
            cell(row,inspectionTime(p));cellBadge(row,sourceLabel(p.source),'info');body.appendChild(row);
        }
        text('hist-product-note',data.products.length ? data.products.length+' kết quả gần nhất • API giới hạn 10, chưa hỗ trợ pagination; không phải toàn bộ products.' : 'Run chưa có product đã hoàn tất.');
        renderHistoryCharts(data,run);runExportReady=true;refreshExportButtons();
    }catch(error) {
        if(revision!==runDetailRevision || generation!==authGeneration)return;
        clearRunDetail('Không tải được selected run: '+error.message);renderRunList();
    }
}
function initRunHistory() {
    byId('runs-filter').addEventListener('submit',event=>{
        event.preventDefault();try{runFilters=runTimeFilters();loadRunHistory();}catch(error){text('runs-status',error.message);}
    });
    byId('runs-refresh').addEventListener('click',()=>loadRunHistory());
    byId('runs-reset').addEventListener('click',()=>{byId('runs-start').value='';byId('runs-end').value='';runFilters={};loadRunHistory();});
}
