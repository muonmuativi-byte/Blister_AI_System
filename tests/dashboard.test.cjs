const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('dashboard/dashboard.js', 'utf8');
const stats = {machine_status: {average_speed: 950, samples: 5, alarm_count: 0},
    vision_status: {total_checked: 2, OK: 1, NG: 1, defects: {'Missing tablet': 1}}};

function harness(initial = {}) {
    class Element {
        constructor() { this.children = []; this.style = {}; this.value = ''; this.textContent = ''; }
        set innerHTML(_) { throw new Error('Unsafe HTML assignment'); }
        appendChild(el) { this.children.push(el); return el; }
        replaceChildren(...children) { this.children = children; this.textContent = ''; }
        addEventListener(type, handler) { this[type] = handler; }
    }
    const elements = {};
    const h = {alarm: {status: 'NO_ALARM'}, stats, answer: 'Hello', fail: false, now: 1000,
        machine: {status: 'NO_DATA', sample: null}, authenticated: true, role: 'OBSERVER', calls: [], activeAlarms: [], ...initial};
    const context = {
        AbortController, console, setInterval() {}, setTimeout() {return 1;}, clearTimeout() {},
        performance: {now: () => h.now},
        document: {getElementById(id) { return elements[id] ??= new Element(); }, createElement() {return new Element();}},
        fetch: async (url, options) => {
            h.calls.push({url, options});
            if (h.fail) throw new Error('Offline');
            const session = {user: {id: 'test-user', username: 'test-user', role: h.role}, csrf_token: 'a'.repeat(64)};
            if (url === '/auth/login') {
                if (h.loginFailed) return {ok: false, status: 401, json: async () => ({detail: 'Rejected'})};
                h.authenticated = true;
                return {ok: true, status: 200, json: async () => session};
            }
            if (!h.authenticated) return {ok: false, status: 401, json: async () => ({detail: 'Login required'})};
            if (url === '/auth/logout') {
                h.authenticated = false;
                return {ok: true, status: 200, json: async () => ({status: 'LOGGED_OUT'})};
            }
            if (url === '/machine-status' && h.pendingMachine) return await h.pendingMachine;
            const data = url === '/auth/me' ? session : url === '/alarms/active' ? {items: h.activeAlarms} :
                url.endsWith('/ack') ? {state: 'ACTIVE_ACKNOWLEDGED'} :
                url.endsWith('/machine-status') ? h.machine : url.endsWith('/latest-alarm') ? h.alarm : url.endsWith('/ai-chat') ? {answer: h.answer} : h.stats;
            return {ok: true, status: 200, json: async () => data};
        },
    };
    vm.createContext(context);
    vm.runInContext(source, context); // No Chart on purpose: other features must still run.
    return {...h, state: h, elements, context};
}
const settle = () => new Promise(resolve => setImmediate(resolve));

function freshMachine() {
    return {status: 'FRESH', age_seconds: 1, stale_after_seconds: 5,
        sample: {id: 7, speed: 1401, timestamp: '2026-09-07T12:00:00+00:00'},
        alarm_assessment: {status: 'ASSESSED', alarms: [{alarm_code: 'HIGH_SPEED', severity: 'WARNING'}]}};
}

test('latest speed is separate from historical average and expires without another response', async () => {
    const h = harness(); await settle();
    h.state.machine = freshMachine();
    await h.context.loadMachineStatus();
    assert.equal(h.elements['latest-speed'].textContent, '1401');
    assert.equal(h.elements.speed.textContent, '950');
    assert.equal(h.elements['current-alarms'].style.color, 'orange');
    h.state.now += 5000;
    h.context.refreshMachineAge();
    assert.equal(h.elements['latest-speed'].textContent, '—');
    assert.match(h.elements['machine-freshness'].textContent, /DỮ LIỆU CŨ/);
});

test('stale and invalid data do not assert current alarm; recovery restores display', async () => {
    const h = harness(); await settle();
    h.state.machine = {...freshMachine(), status: 'STALE'};
    await h.context.loadMachineStatus();
    assert.equal(h.elements['current-alarms'].textContent, 'Chưa xác định');
    h.state.machine = freshMachine();
    await h.context.loadMachineStatus();
    assert.equal(h.elements['latest-speed'].textContent, '1401');
    h.state.machine = {status: 'FRESH'};
    await h.context.loadMachineStatus();
    assert.equal(h.elements['latest-speed'].textContent, '—');
});

test('failed request clears current data but leaves historical endpoint independent', async () => {
    const h = harness(); await settle();
    h.state.machine = freshMachine();
    await h.context.loadMachineStatus();
    h.state.fail = true;
    await h.context.loadMachineStatus();
    assert.equal(h.elements['latest-speed'].textContent, '—');
    assert.equal(h.elements.speed.textContent, '950');
});

test('CRITICAL and legacy HIGH are red; unknown severity is not green', async () => {
    const h = harness(); await settle();
    for (const [severity, color] of [['CRITICAL', 'red'], ['HIGH', 'red'], ['WARNING', 'orange'], ['new', 'gray'], ['NORMAL', 'gray'], ['INFO', 'gray']]) {
        h.state.alarm = {severity, alarm_code: 'PLC_ALARM', description: 'Test', timestamp: '2026-09-07T12:00:00'};
        await h.context.loadAlarm();
        assert.equal(h.elements['alarm-box'].style.border, '2px solid ' + color);
        if (color === 'gray') assert.match(h.elements['alarm-level'].textContent, /^UNKNOWN/);
    }
});

test('empty history and offline are distinct and never undefined', async () => {
    const h = harness(); await settle();
    assert.match(h.elements['alarm-message'].textContent, /Chưa có cảnh báo/);
    assert.equal(h.elements['alarm-code'].textContent, '—');
    h.state.fail = true;
    await h.context.loadAlarm();
    assert.equal(h.elements['alarm-level'].textContent, 'UNKNOWN');
    assert.match(h.elements['alarm-status'].textContent, /Không đọc được/);
});

test('missing Chart does not stop stats and failures clear old values', async () => {
    const h = harness(); await settle();
    assert.equal(h.elements.speed.textContent, '950');
    assert.match(h.elements['chart-status'].textContent, /Không tải được/);
    h.state.fail = true;
    await h.context.loadDashboard();
    assert.equal(h.elements.speed.textContent, '—');
    assert.equal(h.elements.ok.textContent, '—');
});

test('chat displays literal text and rejects simultaneous sends', async () => {
    const h = harness(); await settle();
    h.state.answer = '<img src=x onerror=alert(1)>\nLine two';
    h.elements.aiQuestion.value = '<b>question</b>';
    const pending = h.context.askAI();
    h.elements.aiQuestion.value = 'second';
    await h.context.askAI();
    await pending;
    const rows = h.elements['ai-chat-window'].children;
    assert.equal(rows.length, 2);
    assert.equal(rows[0].children[1].textContent, '<b>question</b>');
    assert.equal(rows[1].children[1].textContent, h.state.answer);
    assert.equal(h.elements['ask-button'].disabled, false);
});

test('HTML IDs are unique, divs balanced, and JS uses only existing IDs', () => {
    const html = fs.readFileSync('dashboard/index.html', 'utf8');
    const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]);
    assert.equal(ids.length, new Set(ids).size);
    let depth = 0;
    for (const [tag] of html.matchAll(/<\/?div\b[^>]*>/g)) {
        depth += tag.startsWith('</') ? -1 : 1;
        assert.ok(depth >= 0);
    }
    assert.equal(depth, 0);
    for (const match of source.matchAll(/(?:byId|text)\('([^']+)'/g)) assert.ok(ids.includes(match[1]), match[1]);
    const css = fs.readFileSync('dashboard/style.css', 'utf8');
    assert.equal((css.match(/#ai-chat-window\s*\{/g) || []).length, 1);
    assert.doesNotMatch(css, /\.panel\s*\{\s*\.panel/);
    assert.doesNotMatch(css, /\.dashboard\s*\{\s*\.dashboard/);
});


test('ERROR/TIMEOUT count separately and invalid totals still fail closed', async () => {
    const h = harness(); await settle();
    h.state.stats = {...stats, vision_status: {...stats.vision_status, total_checked: 4, ERROR: 1, TIMEOUT: 1}};
    await h.context.loadDashboard();
    assert.equal(h.elements.total.textContent, '4');
    assert.equal(h.elements.ok.textContent, '1');
    assert.equal(h.elements.ng.textContent, '1');
    assert.match(h.elements.total.title, /ERROR: 1.*TIMEOUT: 1/);
    for (const invalid of [{total_checked: 2}, {ERROR: null}, {TIMEOUT: -1}]) {
        h.state.stats.vision_status = {...stats.vision_status, total_checked: 4, ERROR: 1, TIMEOUT: 1, ...invalid};
        await h.context.loadDashboard();
        assert.equal(h.elements.total.textContent, '—');
        assert.equal(h.elements.total.title, '');
    }
});


test('login gate prevents monitoring before authentication and clears password', async () => {
    const h = harness({authenticated: false}); await settle();
    assert.equal(h.elements['scada-shell'].hidden, true);
    assert.equal(h.elements['login-panel'].hidden, false);
    assert.deepEqual(h.state.calls.map(c => c.url), ['/auth/me']);
    h.context.document.getElementById('login-username').value = 'observer-test';
    h.elements['login-password'].value = 'test-only password';
    await h.context.submitLogin({preventDefault() {}}); await settle();
    assert.equal(h.elements['login-password'].value, '');
    assert.equal(h.elements['scada-shell'].hidden, false);
    assert.equal(h.elements['manager-controls'].hidden, true);
    const login = h.state.calls.find(c => c.url === '/auth/login');
    assert.equal(login.options.credentials, 'same-origin');
    assert.equal(login.options.headers['X-SCADA-Request'], '1');
    assert.doesNotMatch(source, /localStorage|sessionStorage|innerHTML/);
});

test('manager ACK uses CSRF without a client actor; Observer cannot submit through UI', async () => {
    const h = harness({role: 'MANAGER', activeAlarms: [{alarm_instance_id: 'alarm-test', code: 'PLC_ALARM', source: 'SIMULATION', condition_quality: 'KNOWN', acknowledged_at: null}]});
    await settle();
    assert.equal(h.elements['manager-controls'].hidden, false);
    h.elements['ack-alarm'].value = 'alarm-test';
    await h.context.acknowledgeSelectedAlarm(); await settle();
    const ack = h.state.calls.find(c => c.url === '/alarms/alarm-test/ack');
    assert.equal(ack.options.headers['X-CSRF-Token'], 'a'.repeat(64));
    assert.equal(ack.options.method, 'POST');
    assert.equal(ack.options.body, undefined);
    h.state.role = 'OBSERVER';
    await h.context.restoreSession();
    const before = h.state.calls.filter(c => c.url.endsWith('/ack')).length;
    await h.context.acknowledgeSelectedAlarm();
    assert.equal(h.state.calls.filter(c => c.url.endsWith('/ack')).length, before);
    assert.equal(h.elements['manager-controls'].hidden, true);
});

test('logout clears data and session expiry reopens login', async () => {
    const h = harness(); await settle();
    await h.context.logoutUser();
    assert.equal(h.elements['scada-shell'].hidden, true);
    assert.equal(h.elements.speed.textContent, '—');
    assert.equal(h.elements['ai-chat-window'].children.length, 0);
    const logout = h.state.calls.find(c => c.url === '/auth/logout');
    assert.equal(logout.options.headers['X-CSRF-Token'], 'a'.repeat(64));
    h.state.authenticated = true;
    await h.context.restoreSession(); await settle();
    h.state.authenticated = false;
    await h.context.loadMachineStatus();
    assert.equal(h.elements['login-panel'].hidden, false);
    assert.equal(h.elements['latest-speed'].textContent, '—');
});

test('in-flight monitoring cannot restore live values after logout', async () => {
    const h = harness(); await settle();
    let finish;
    h.state.pendingMachine = new Promise(resolve => { finish = resolve; });
    const pending = h.context.loadMachineStatus();
    await h.context.logoutUser();
    finish({ok: true, status: 200, json: async () => freshMachine()});
    await pending;
    assert.equal(h.elements['scada-shell'].hidden, true);
    assert.equal(h.elements['latest-speed'].textContent, '—');
});
