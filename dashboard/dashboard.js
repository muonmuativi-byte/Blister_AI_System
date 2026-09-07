// Separate latest telemetry (/machine-status) from historical analytics.
const API_BASE = 'http://127.0.0.1:8000';
const byId = id => document.getElementById(id);
const text = (id, value) => { byId(id).textContent = value == null ? '—' : String(value); };
let dashboardBusy = false;
let machineBusy = false;
let currentMachine = null;
let machineRequestedAt = 0;
let lastPlottedSample = null;
let alarmBusy = false;
let chatBusy = false;
let speedChart = null;
let qualityChart = null;
const speedData = [];
const timeLabels = [];

async function requestJSON(path, options = {}, timeoutMs = 10000) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
        const response = await fetch(API_BASE + path, {...options, signal: controller.signal});
        const data = await response.json();
        if (!response.ok) throw new Error(data?.error?.message || 'Dịch vụ chưa sẵn sàng.');
        if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('Dữ liệu không hợp lệ.');
        return data;
    } finally {
        clearTimeout(timer);
    }
}

function initCharts() {
    if (typeof Chart === 'undefined') {
        text('chart-status', 'Không tải được biểu đồ. Các số liệu và chat vẫn hoạt động.');
        return;
    }
    try {
        speedChart = new Chart(byId('speedChart'), {
            type: 'line',
            data: {labels: timeLabels, datasets: [{label: 'Mẫu tốc độ (đơn vị chưa xác minh)', data: speedData, borderWidth: 2}]},
            options: {responsive: true, animation: false}
        });
        qualityChart = new Chart(byId('qualityChart'), {
            type: 'bar',
            data: {labels: ['OK', 'NG', 'ERROR', 'TIMEOUT'], datasets: [{label: 'Lượt kiểm tra', data: [0, 0, 0, 0], borderWidth: 1}]},
            options: {responsive: true, animation: false}
        });
    } catch (error) {
        text('chart-status', 'Biểu đồ chưa sẵn sàng.');
        speedChart = null;
        qualityChart = null;
    }
}

function validCount(value) {
    return Number.isSafeInteger(value) && value >= 0;
}

async function loadDashboard() {
    if (dashboardBusy) return;
    dashboardBusy = true;
    try {
        const data = await requestJSON('/analytics/all');
        const m = data.machine_status, v = data.vision_status;
        const errors = v?.ERROR === undefined ? 0 : v.ERROR;
        const timeouts = v?.TIMEOUT === undefined ? 0 : v.TIMEOUT;
        if (!m || !v || ![m.samples, m.alarm_count, v.total_checked, v.OK, v.NG, errors, timeouts].every(validCount)
            || v.OK + v.NG + errors + timeouts !== v.total_checked || !v.defects || typeof v.defects !== 'object'
            || Array.isArray(v.defects) || !Object.values(v.defects).every(validCount)
            || (m.average_speed !== null && !Number.isFinite(m.average_speed))) {
            throw new Error('Thống kê không hợp lệ.');
        }
        text('connection-status', 'Đã đọc thống kê — chưa xác định trạng thái máy');
        text('speed', m.average_speed === null ? '—' : Math.round(m.average_speed));
        text('samples', m.samples);
        text('alarm', m.alarm_count);
        text('total', v.total_checked);
        text('ok', v.OK);
        text('ng', v.NG);
        byId('total').title = 'ERROR: ' + errors + ' | TIMEOUT: ' + timeouts + ' | Pending: ' + (v.pending_count ?? 0);
        byId('defects').replaceChildren();
        for (const [name, count] of Object.entries(v.defects)) {
            const row = document.createElement('p');
            row.textContent = name + ': ' + count;
            byId('defects').appendChild(row);
        }
        if (qualityChart) {
            qualityChart.data.datasets[0].data = [v.OK, v.NG, errors, timeouts];
            qualityChart.update();
        }
    } catch (error) {
        text('connection-status', 'Không đọc được thống kê');
        for (const id of ['speed', 'samples', 'alarm', 'total', 'ok', 'ng']) text(id, null);
        byId('total').title = '';
        text('defects', 'Dữ liệu chưa khả dụng.');
        if (qualityChart) { qualityChart.data.datasets[0].data = []; qualityChart.update(); }
    } finally {
        dashboardBusy = false;
    }
}


function clearCurrentMachine(label) {
    text('machine-freshness', label);
    text('latest-speed', null);
    text('current-alarms', 'Chưa xác định');
    byId('current-alarms').style.color = 'gray';
}

function refreshMachineAge() {
    if (!currentMachine || currentMachine.status !== 'FRESH') return;
    // Include request transit time conservatively; a slow response must not look new.
    const age = currentMachine.age_seconds + Math.max(0, performance.now() - machineRequestedAt) / 1000;
    text('sample-age', age.toFixed(1) + ' giây');
    if (age > currentMachine.stale_after_seconds) {
        clearCurrentMachine('DỮ LIỆU CŨ — chưa xác định trạng thái máy');
        return;
    }
    text('machine-freshness', 'Mẫu dữ liệu còn mới (không xác nhận kết nối PLC)');
    text('latest-speed', currentMachine.sample.speed);
    const alarms = currentMachine.alarm_assessment.alarms;
    text('current-alarms', alarms.length ? alarms.map(a => a.alarm_code).join(', ') : 'Không thấy lỗi theo các luật đang kiểm tra');
    byId('current-alarms').style.color = alarms.some(a => a.severity === 'CRITICAL') ? 'red' : alarms.length ? 'orange' : 'inherit';
}

async function loadMachineStatus() {
    if (machineBusy) return;
    machineBusy = true;
    const requestedAt = performance.now();
    try {
        const data = await requestJSON('/machine-status');
        if (!['FRESH', 'STALE', 'NO_DATA', 'INVALID_TIMESTAMP', 'INVALID_DATA'].includes(data.status)) throw new Error('Invalid state');
        if (data.status === 'FRESH' && (!data.sample || !Number.isFinite(data.sample.speed)
            || !Number.isFinite(data.age_seconds) || data.age_seconds < 0
            || !Number.isFinite(data.stale_after_seconds) || data.stale_after_seconds <= 0
            || !Number.isFinite(Date.parse(data.sample.timestamp))
            || data.alarm_assessment?.status !== 'ASSESSED' || !Array.isArray(data.alarm_assessment?.alarms)
            || !data.alarm_assessment.alarms.every(a => a && typeof a.alarm_code === 'string' && ['CRITICAL', 'WARNING'].includes(a.severity)))) {
            throw new Error('Invalid latest sample');
        }
        currentMachine = data;
        machineRequestedAt = requestedAt;
        text('sample-timestamp', data.sample?.timestamp ?? 'Chưa có');
        text('sample-age', Number.isFinite(data.age_seconds) ? data.age_seconds.toFixed(1) + ' giây' : 'Chưa xác định');
        const labels = {STALE: 'DỮ LIỆU CŨ — chưa xác định trạng thái máy', NO_DATA: 'CHƯA CÓ MẪU MÁY',
            INVALID_TIMESTAMP: 'THỜI GIAN MẪU KHÔNG HỢP LỆ', INVALID_DATA: 'DỮ LIỆU MẪU KHÔNG HỢP LỆ'};
        if (data.status !== 'FRESH') { clearCurrentMachine(labels[data.status]); return; }
        refreshMachineAge();
        const sampleKey = String(data.sample.id) + ':' + data.sample.timestamp;
        const age = data.age_seconds + Math.max(0, performance.now() - requestedAt) / 1000;
        if (speedChart && sampleKey !== lastPlottedSample && age <= data.stale_after_seconds) {
            lastPlottedSample = sampleKey;
            speedData.push(data.sample.speed);
            timeLabels.push(new Date(data.sample.timestamp).toLocaleTimeString());
            if (speedData.length > 20) { speedData.shift(); timeLabels.shift(); }
            speedChart.update();
        }
    } catch (error) {
        currentMachine = null;
        clearCurrentMachine('KHÔNG ĐỌC ĐƯỢC MẪU MÁY');
        text('sample-age', 'Chưa xác định');
        text('sample-timestamp', 'Chưa xác định');
    } finally {
        machineBusy = false;
    }
}

async function loadAlarm() {
    if (alarmBusy) return;
    alarmBusy = true;
    try {
        const alarm = await requestJSON('/latest-alarm');
        if (alarm.status === 'NO_ALARM') {
            text('alarm-status', 'Chưa có bản ghi — trạng thái máy chưa xác định');
            for (const id of ['alarm-code', 'alarm-level']) text(id, null);
            text('alarm-message', 'Chưa có cảnh báo trong lịch sử.');
            text('alarm-history', 'Chưa có bản ghi.');
            byId('alarm-box').style.border = '2px solid gray';
            return;
        }
        if (!['severity', 'alarm_code', 'description', 'timestamp'].every(key => typeof alarm[key] === 'string' && alarm[key].trim())) {
            throw new Error('Dữ liệu cảnh báo không hợp lệ.');
        }
        const severity = alarm.severity === 'HIGH' ? 'CRITICAL' : alarm.severity;
        text('alarm-status', 'Lịch sử — chưa xác định active/cleared');
        text('alarm-code', alarm.alarm_code);
        text('alarm-message', alarm.description);
        text('alarm-level', ['CRITICAL', 'WARNING', 'INFO', 'NORMAL'].includes(severity) ? severity : 'UNKNOWN (' + severity + ')');
        byId('alarm-box').style.border = '2px solid ' + (severity === 'CRITICAL' ? 'red' : severity === 'WARNING' ? 'orange' : 'gray');
        text('alarm-history', alarm.timestamp + '\n' + alarm.alarm_code + '\n' + alarm.description);
    } catch (error) {
        text('alarm-status', 'Không đọc được cảnh báo');
        text('alarm-code', null);
        text('alarm-level', 'UNKNOWN');
        text('alarm-message', 'Không thể xác nhận tình trạng cảnh báo.');
        text('alarm-history', 'Dữ liệu chưa khả dụng.');
        byId('alarm-box').style.border = '2px solid gray';
    } finally {
        alarmBusy = false;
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
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question})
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

initCharts();
loadDashboard();
loadAlarm();
loadMachineStatus();
setInterval(loadDashboard, 5000);
setInterval(loadAlarm, 10000);
setInterval(loadMachineStatus, 2000);
setInterval(refreshMachineAge, 500);
byId('aiQuestion').addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        askAI();
    }
});
