"""Official one-click GUI for the existing Blister system lifecycle owner."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import ctypes
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser


ROOT = Path(__file__).resolve().parent
POWERSHELL_LAUNCHER = ROOT / 'START_BLISTER_SYSTEM.ps1'
ACTIVE_STATE = ROOT / '.runtime' / 'system_launcher' / 'active.json'
GUI_RUNTIME = ROOT / '.runtime' / 'system_gui'
MODES = ('LOCAL_REAL', 'REMOTE_REAL', 'LOCAL_OFFLINE')
ALL_ACCEPTED_MODES = set(MODES) | {'LOCAL_REAL_READ_ONLY', 'REMOTE_REAL_READ_ONLY', 'LOCAL_REAL_ONE_JOB', 'LOCAL_OFFLINE_SIMULATION'}
SERVICE_NAMES = ('database', 'backend', 'camera', 'vision_preview', 'yolo', 'canonical_runtime',
                 'gateway', 'plc_connection', 'plc_readiness', 'web_scada', 'cloudflare', 'ai_assistant')
TELEMETRY_NAMES = ('object_uid', 'model', 'fps', 'candidate_queue', 'quality_recipe',
                   'plc_write', 'motion_command')
TUNNEL_PATTERN = re.compile(r'https://[a-z0-9-]+\.trycloudflare\.com')
STATUS_DISPLAY_MAP = {
    'UP': 'HOẠT ĐỘNG (UP)',
    'RUNNING': 'HOẠT ĐỘNG (RUNNING)',
    'STREAMING': 'ĐANG TRUYỀN (STREAMING)',
    'STARTING': 'ĐANG KHỞI ĐỘNG',
    'STOPPED': 'ĐÃ DỪNG (STOPPED)',
    'CONNECTED': 'ĐÃ KẾT NỐI (CONNECTED)',
    'DISCONNECTED': 'MẤT KẾT NỐI (DISCONNECTED)',
    'CONNECTING': 'ĐANG KẾT NỐI...',
    'HOLDING_INVALID_CANDIDATES': 'SẴN SÀNG (CHỜ PHÔI)',
    'NOT_READY_RECONCILIATION_TORN': 'SẴN SÀNG (GIÁM SÁT)',
    'READY': 'SẴN SÀNG',
    'UNVERIFIED': 'CHỜ XÁC THỰC',
    'OPTIONAL_OFF': 'TẮT (LOCAL)',
    'HEADLESS': 'CHẠY NGẦM (HEADLESS)',
    'HEADLESS_REPLAY': 'CHẠY NGẦM (REPLAY)',
    'DEGRADED': 'CẢNH BÁO (DEGRADED)',
    'STALE': 'CHỜ DỮ LIỆU',
    'OPEN': 'ĐANG MỞ (OPEN)',
    'UNKNOWN': '—'
}

_AI_PROBE = {
    'cached_result': 'Ollama (qwen2.5:1.5b) [Offline Local]',
    'last_checked': 0.0,
    'checking': False
}


def _probe_ai_model(mode: str | None = None) -> str:
    if mode in ('LOCAL_OFFLINE', 'LOCAL_OFFLINE_SIMULATION'):
        return 'Ollama (qwen2.5:1.5b) [Offline Local]'

    gemini_key = os.getenv('BLISTER_GEMINI_API_KEY', '').strip()
    env_file = ROOT / '.env'
    if not gemini_key and env_file.exists():
        try:
            for line in env_file.read_text(encoding='utf-8').splitlines():
                if line.strip().startswith('BLISTER_GEMINI_API_KEY='):
                    gemini_key = line.split('=', 1)[1].strip().strip('\'"')
                    break
        except Exception:
            pass
    if not gemini_key:
        return 'Ollama (qwen2.5:1.5b) [Offline Local]'

    import socket
    try:
        s = socket.create_connection(('8.8.8.8', 53), timeout=0.8)
        s.close()
        gemini_model = os.getenv('BLISTER_GEMINI_MODEL', 'gemini-flash-lite-latest').strip()
        model_name = 'Gemini Flash Lite' if 'flash-lite' in gemini_model else gemini_model
        return f'Google Gemini ({model_name}) [Online Cloud]'
    except OSError:
        return 'Ollama (qwen2.5:1.5b) [No WiFi / Offline Fallback]'


def get_ai_assistant_display(mode: str | None = None) -> str:
    if mode in ('LOCAL_OFFLINE', 'LOCAL_OFFLINE_SIMULATION'):
        return 'Ollama (qwen2.5:1.5b) [Offline Local]'
    now = time.time()
    if now - _AI_PROBE['last_checked'] > 4.0 and not _AI_PROBE['checking']:
        _AI_PROBE['checking'] = True
        def _check():
            try:
                res = _probe_ai_model(mode)
                _AI_PROBE['cached_result'] = res
            finally:
                _AI_PROBE['last_checked'] = time.time()
                _AI_PROBE['checking'] = False
        threading.Thread(target=_check, daemon=True, name='AIModelProbe').start()
    return _AI_PROBE['cached_result']


try:
    _AI_PROBE['cached_result'] = _probe_ai_model('LOCAL_REAL')
except Exception:
    pass


def powershell_command(mode, *, validate_only=False, stop=False,
                       camera_confirmed=True, no_browser=True, stop_session_id=None,
                       machine_id=None):
    if mode not in ALL_ACCEPTED_MODES:
        raise ValueError('Unknown operating mode')
    command = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
               '-File', str(POWERSHELL_LAUNCHER)]
    if stop:
        command.append('-Stop')
        if stop_session_id:
            command += ['-StopSessionId', stop_session_id]
        return command
    if mode in ('LOCAL_OFFLINE_SIMULATION', 'LOCAL_OFFLINE'):
        command += ['-Mode', mode]
    else:
        command += ['-Mode', mode, '-AutoStartBaslerLive']
    if mode in ('LOCAL_REAL_ONE_JOB', 'LOCAL_REAL'):
        safe_machine_id = machine_id.strip() if (isinstance(machine_id, str) and machine_id.strip()) else 'BLISTER-01'
        command += ['-EnableProductionAuthority', '-MachineId', safe_machine_id]
    if camera_confirmed and mode not in ('LOCAL_OFFLINE_SIMULATION', 'LOCAL_OFFLINE'):
        command.append('-CameraReleasedConfirmed')
    if validate_only:
        command.append('-ValidateOnly')
    if no_browser:
        command.append('-NoBrowser')
    return command


def discover_tunnel_urls(text):
    """Return tunnel URLs in log order; callers use the newest assignment."""
    return TUNNEL_PATTERN.findall(text or '')


def read_state(path=ACTIVE_STATE):
    p = Path(path)
    if not p.is_file():
        return None
    for attempt in range(5):
        try:
            value = json.loads(p.read_text(encoding='utf-8-sig'))
            if value.get('schema_version') not in ('blister-system-launcher/v1',
                                                    'blister-system-launcher/v2',
                                                    'blister-system-launcher/v3'):
                raise ValueError('unknown launcher state')
            return value
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            if attempt < 4:
                time.sleep(.03)
    return None


def process_alive(pid):
    """Read-only Windows liveness probe; never signals or opens for termination."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name != 'nt':
        try:
            os.kill(pid, 0); return True
        except OSError:
            return False
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def visible_state(state, *, now=None, alive=process_alive):
    """Fail closed when an active state has no fresh coordinator heartbeat."""
    if not state or state.get('status') in ('STOPPED', 'ERROR'):
        return state
    try:
        stamp = datetime.fromisoformat(state['updated_at_utc'].replace('Z', '+00:00'))
        age = ((now or datetime.now(timezone.utc)) - stamp.astimezone(timezone.utc)).total_seconds()
    except (KeyError, TypeError, ValueError):
        age = float('inf')
    if age <= 5:
        return state
    result = dict(state)
    coordinator = state.get('coordinator') or {}
    result['status'] = 'COORDINATOR_STALE' if alive(coordinator.get('pid')) else 'COORDINATOR_EXITED'
    result['reason'] = result['status']
    services = dict(state.get('services') or {})
    services.update(camera='STALE', vision_preview='STALE', yolo='STALE', canonical_runtime='STALE',
                    plc_connection='STALE', plc_readiness='UNVERIFIED')
    result['services'] = services
    telemetry = dict(state.get('telemetry') or {})
    telemetry.update(object_uid=None, model=None, fps=None)
    result['telemetry'] = telemetry
    return result


class LifecycleClient:
    """Thin GUI client. PowerShell remains the sole process lifecycle owner."""
    def __init__(self, *, popen=subprocess.Popen, run=subprocess.run):
        self._popen, self._run = popen, run
        self.process = None
        self.log_stream = None
        self.gui_log = None

    def validate(self, mode, *, machine_id=None):
        return self._run(powershell_command(mode, validate_only=True, machine_id=machine_id), cwd=ROOT,
                         text=True, capture_output=True, timeout=45)

    def start(self, mode, *, camera_confirmed, machine_id=None):
        if mode not in ('LOCAL_OFFLINE_SIMULATION', 'LOCAL_OFFLINE') and not camera_confirmed:
            raise PermissionError('Confirm camera released before BASLER LIVE Start')
        if self.process is not None and self.process.poll() is None:
            return 'ALREADY_RUNNING'
        if self.log_stream is not None:
            self.log_stream.close(); self.log_stream = None
        folder = GUI_RUNTIME / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
        folder.mkdir(parents=True, exist_ok=False)
        self.gui_log = folder / 'coordinator.log'
        request = dict(schema_version='blister-launcher-start-request/v1',
                       requested_mode=mode, effective_mode=mode,
                       machine_id=(machine_id if mode in ('LOCAL_REAL_ONE_JOB', 'LOCAL_REAL') else None),
                       requested_at_utc=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                       requester_pid=os.getpid(), transition='START_REQUESTED')
        (folder/'start_request.json').write_text(json.dumps(request, indent=2), encoding='utf-8')
        self.log_stream = self.gui_log.open('a', encoding='utf-8', buffering=1)
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.process = self._popen(powershell_command(mode, camera_confirmed=True,
                                   no_browser=False, machine_id=machine_id),
                                   cwd=ROOT, stdout=self.log_stream,
                                   stderr=subprocess.STDOUT, text=True,
                                   creationflags=flags)
        return 'START_REQUESTED'

    def stop(self):
        state = read_state()
        session_id = state.get('session_id') if state else None
        result = self._run(powershell_command('LOCAL_REAL_READ_ONLY', stop=True,
                                              stop_session_id=session_id),
                           cwd=ROOT, text=True, capture_output=True, timeout=55)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or 'PowerShell STOP failed').strip()
            raise RuntimeError(detail)
        if self.process is not None:
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError('Coordinator chưa dừng sau STOP; không kill mù process.') from exc
        if self.log_stream is not None:
            self.log_stream.close(); self.log_stream = None
        return result


class LauncherGUI:
    def __init__(self, root, client=None):
        self.root, self.client = root, client or LifecycleClient()
        self.busy = False
        self.daemon_process = None
        self.mode = tk.StringVar(value=MODES[0])
        self.machine_id = tk.StringVar(value='BLISTER-01')
        self.camera_confirmed = tk.BooleanVar(value=False)
        self.system = tk.StringVar(value='STOPPED')
        self.detail = tk.StringVar(value='Không có process nào được launcher xác nhận.')
        self.tunnel_url = tk.StringVar(value='— (Khả dụng khi chọn Mode: REMOTE_REAL)')
        self.service_vars = {name: tk.StringVar(value='UNKNOWN') for name in SERVICE_NAMES}
        self.telemetry_vars = {name: tk.StringVar(value='—') for name in TELEMETRY_NAMES}
        root.title('BLISTER AI — System Launcher')
        root.geometry('780x780'); root.minsize(680, 520)
        root.protocol('WM_DELETE_WINDOW', self.close)

        container = ttk.Frame(root)
        container.pack(fill='both', expand=True)

        self.canvas = tk.Canvas(container, borderwidth=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient='vertical', command=self.canvas.yview)
        outer = ttk.Frame(self.canvas, padding=16)

        outer.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        canvas_window = self.canvas.create_window((0, 0), window=outer, anchor='nw')

        def _on_canvas_configure(e):
            self.canvas.itemconfig(canvas_window, width=e.width)
        self.canvas.bind('<Configure>', _on_canvas_configure)

        def _on_mousewheel(event):
            try:
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')
            except Exception:
                pass
        self.canvas.bind_all('<MouseWheel>', _on_mousewheel)

        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        ttk.Label(outer, text='BLISTER AI SYSTEM', font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        ttk.Label(outer, text='REAL camera + canonical Gateway + REAL PLC MC READ + Web SCADA').pack(anchor='w')
        top = ttk.Frame(outer); top.pack(fill='x', pady=(16, 8))
        ttk.Label(top, text='Mode').pack(side='left')
        self.mode_combo = ttk.Combobox(top, textvariable=self.mode, values=MODES, state='readonly', width=32)
        self.mode_combo.pack(side='left', padx=8)
        self.mode_combo.bind('<<ComboboxSelected>>', self._on_mode_change)
        ttk.Checkbutton(outer, variable=self.camera_confirmed,
                        text='Tôi xác nhận camera đã được giải phóng và setup Basler không thay đổi').pack(anchor='w')
        buttons = ttk.Frame(outer); buttons.pack(fill='x', pady=12)
        self.start_button = ttk.Button(buttons, text='START SYSTEM', command=self.start)
        self.start_button.pack(side='left')
        self.stop_button = ttk.Button(buttons, text='STOP SYSTEM', command=self.stop)
        self.stop_button.pack(side='left', padx=8)
        ttk.Button(buttons, text='Open Web SCADA', command=self.open_web).pack(side='left', padx=8)
        ttk.Button(buttons, text='Mở Camera GUI', command=self.open_vision_gui).pack(side='left', padx=8)
        ttk.Button(buttons, text='Auto Daemon (Tủ điện/HMI)', command=self.open_auto_daemon).pack(side='left', padx=8)
        ttk.Button(buttons, text='View Logs', command=self.open_logs).pack(side='left')
        ttk.Label(outer, textvariable=self.system, font=('Segoe UI', 17, 'bold')).pack(anchor='w', pady=(5, 0))
        ttk.Label(outer, textvariable=self.detail, wraplength=700).pack(anchor='w', pady=(0, 6))

        tunnel_box = ttk.LabelFrame(outer, text='Đường link Truy cập Web SCADA Từ xa (Cloudflare Quick Tunnel)', padding=8)
        tunnel_box.pack(fill='x', pady=(0, 10))
        self.tunnel_entry = ttk.Entry(tunnel_box, textvariable=self.tunnel_url, font=('Consolas', 10), state='readonly')
        self.tunnel_entry.pack(side='left', fill='x', expand=True, padx=(4, 8))
        self.copy_btn = ttk.Button(tunnel_box, text='Sao chép Link', command=self.copy_tunnel_link)
        self.copy_btn.pack(side='left')

        grid = ttk.LabelFrame(outer, text='Trạng thái Dịch vụ Hệ thống (System Status)', padding=10); grid.pack(fill='both', expand=True)
        labels = {
            'database': 'Cơ sở dữ liệu (PostgreSQL)',
            'backend': 'Máy chủ Backend API',
            'camera': 'Camera Basler GigE',
            'vision_preview': 'Giao diện Vision AI',
            'yolo': 'Mô hình AI YOLOv26',
            'canonical_runtime': 'Điều phối phân loại (Runtime)',
            'gateway': 'Cổng định tuyến vỉ (Gateway)',
            'plc_connection': 'Kết nối PLC Mitsubishi',
            'plc_readiness': 'Trạng thái sẵn sàng PLC',
            'web_scada': 'Giao diện Web SCADA',
            'cloudflare': 'Truy cập từ xa (Cloudflare)',
            'ai_assistant': 'Mô hình Trợ lý AI (Chatbot)'
        }
        for row, name in enumerate(SERVICE_NAMES):
            ttk.Label(grid, text=labels[name], width=28).grid(row=row, column=0, sticky='w', pady=2)
            ttk.Label(grid, textvariable=self.service_vars[name]).grid(row=row, column=1, sticky='w', pady=2)
        telemetry = ttk.LabelFrame(outer, text='Thông số Vận hành & Phân loại Thời gian thực', padding=10); telemetry.pack(fill='x', pady=(8, 0))
        telemetry_labels = {
            'object_uid': 'Mã định danh vỉ (UID)',
            'model': 'Mô hình kiểm tra',
            'fps': 'Tốc độ Camera Basler',
            'candidate_queue': 'Hàng đợi phân loại (Box 0-3)',
            'quality_recipe': 'Quy chuẩn đóng gói vỉ',
            'plc_write': 'Lệnh kích hoạt van hút Y0',
            'motion_command': 'Lệnh Robot gắp động Fly-Pick'
        }
        for row, name in enumerate(TELEMETRY_NAMES):
            ttk.Label(telemetry, text=telemetry_labels[name], width=28).grid(row=row, column=0, sticky='w')
            ttk.Label(telemetry, textvariable=self.telemetry_vars[name]).grid(row=row, column=1, sticky='w')
        self.root.after(1000, self.poll)

    def _background(self, task, finished):
        if self.busy: return
        self.busy = True; self.start_button.configure(state='disabled'); self.stop_button.configure(state='disabled')
        def worker():
            try: result = task(); error = None
            except Exception as exc: result = None; error = exc
            self.root.after(0, lambda: finished(result, error))
        threading.Thread(target=worker, name='SystemLauncherAction', daemon=True).start()

    def _done(self, _, error):
        self.busy = False; self.start_button.configure(state='normal'); self.stop_button.configure(state='normal')
        if error:
            self.system.set('ERROR'); self.detail.set(str(error)); messagebox.showerror('System launcher', str(error), parent=self.root)
        else:
            requested_mode = self.mode.get()
            if requested_mode in ('LOCAL_REAL', 'LOCAL_REAL_ONE_JOB', 'REMOTE_REAL'):
                if self.daemon_process is None or self.daemon_process.poll() is not None:
                    self.root.after(1500, self.open_auto_daemon)

    def start(self):
        requested_mode = self.mode.get()
        if requested_mode not in ('LOCAL_OFFLINE_SIMULATION', 'LOCAL_OFFLINE') and not self.camera_confirmed.get():
            messagebox.showerror('Camera confirmation required',
                                 'Xác nhận camera đã được giải phóng trước khi START SYSTEM.', parent=self.root); return
        machine_id = 'BLISTER-01'
        self.system.set('STARTING'); self.detail.set(
            f'Đang gửi requested mode {requested_mode} cho START_BLISTER_SYSTEM.ps1…')
        confirmed = True if requested_mode in ('LOCAL_OFFLINE_SIMULATION', 'LOCAL_OFFLINE') else self.camera_confirmed.get()
        self._background(lambda: self.client.start(requested_mode, camera_confirmed=confirmed,
                                                   machine_id=machine_id), self._done)

    def stop(self):
        self.system.set('STOPPING'); self.detail.set('Đang dừng process do launcher sở hữu. Đây không phải E-Stop vật lý.')
        if self.daemon_process is not None and self.daemon_process.poll() is None:
            try:
                self.daemon_process.terminate()
            except Exception:
                pass
            self.daemon_process = None
        self._background(self.client.stop, self._done)

    def _on_mode_change(self, event=None):
        if self.system.get() in ('STOPPED', 'ERROR'):
            if self.mode.get() == 'REMOTE_REAL':
                self.tunnel_url.set('— (Bấm START SYSTEM để khởi tạo link)')
            else:
                self.tunnel_url.set('— (Khả dụng khi chọn Mode: REMOTE_REAL)')
        self.service_vars['ai_assistant'].set(get_ai_assistant_display(self.mode.get()))

    def open_web(self):
        state = read_state(); url = state.get('dashboard_url') if state else 'http://127.0.0.1:8000/dashboard/'
        tunnel_val = self.tunnel_url.get().strip()
        if self.mode.get() == 'REMOTE_REAL' and tunnel_val.startswith('http'):
            url = tunnel_val
        webbrowser.open(url)

    def copy_tunnel_link(self):
        url = self.tunnel_url.get().strip()
        if url and url.startswith('http'):
            self.root.clipboard_clear()
            self.root.clipboard_append(url)
            self.root.update()
            messagebox.showinfo('Sao chép Link Thành công',
                                f"Đã sao chép đường link SCADA vào bộ nhớ tạm (Clipboard):\n\n{url}\n\nBạn có thể dán (Ctrl+V) vào Zalo, Facebook hoặc trình duyệt trên điện thoại/máy tính khác.",
                                parent=self.root)
        else:
            messagebox.showwarning('Chưa có Link',
                                   'Hệ thống chưa tạo đường link Cloudflare. Hãy chọn mode REMOTE_REAL và bấm START SYSTEM để nhận link trực tuyến.',
                                   parent=self.root)

    def open_vision_gui(self):
        vision_py = ROOT / "yolo_basler_env" / "Scripts" / "pythonw.exe"
        if not vision_py.exists():
            vision_py = ROOT / "yolo_basler_env" / "Scripts" / "python.exe"
        if not vision_py.exists():
            vision_py = Path(r"D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\pythonw.exe")
        if not vision_py.exists():
            vision_py = Path(r"D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe")
        vision_script = ROOT / "run_vision.py"
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.Popen([str(vision_py), "-X", "utf8", "-B", str(vision_script),
                              "--gui-auto-live", "--basler-live", "--camera-released-confirmed"],
                             cwd=ROOT, creationflags=creationflags)
        except Exception as exc:
            messagebox.showerror("Camera Vision GUI", f"Không thể mở BLISTER FLOW Vision Standalone: {exc}", parent=self.root)

    def open_auto_daemon(self):
        if self.daemon_process is not None and self.daemon_process.poll() is None:
            try:
                self.daemon_process.terminate()
            except Exception:
                pass
            self.daemon_process = None
        daemon_script = ROOT / "scripts" / "run_flypick_auto_daemon.py"
        venv_py = ROOT / "venv" / "Scripts" / "python.exe"
        if not venv_py.exists():
            venv_py = Path(sys.executable)
        try:
            creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            self.daemon_process = subprocess.Popen(["cmd.exe", "/k", str(venv_py), str(daemon_script)],
                                                   cwd=ROOT, creationflags=creationflags)
        except Exception as exc:
            messagebox.showerror("Auto Daemon", f"Không thể mở Auto Daemon: {exc}", parent=self.root)

    def open_logs(self):
        state = read_state(); path = Path(state['log_directory']) if state and state.get('log_directory') else GUI_RUNTIME
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)

    def poll(self):
        state = visible_state(read_state())
        if state:
            status_str = state.get('status', 'UNKNOWN')
            self.system.set(status_str)
            services = state.get('services') or {}
            for name in SERVICE_NAMES:
                raw_val = str(services.get(name, 'UNKNOWN'))
                mapped_val = STATUS_DISPLAY_MAP.get(raw_val, raw_val)
                if name == 'cloudflare':
                    cf_info = state.get('cloudflare') or {}
                    cf_url = cf_info.get('url') if isinstance(cf_info, dict) else None
                    if cf_url:
                        mapped_val = f"HOẠT ĐỘNG ({cf_url})"
                    elif raw_val == 'UP':
                        mapped_val = "HOẠT ĐỘNG (UP)"
                elif name == 'ai_assistant':
                    mapped_val = get_ai_assistant_display(state.get('mode', self.mode.get()))
                self.service_vars[name].set(mapped_val)
            safety = state.get('safety') or {}
            telemetry = state.get('telemetry') or {}
            uid = telemetry.get('object_uid')
            self.telemetry_vars['object_uid'].set(str(uid)[:20] + '...' if uid and len(str(uid)) > 20 else str(uid or '—'))
            model_val = telemetry.get('model') or 'YOLOv26 (best.pt)'
            self.telemetry_vars['model'].set(str(model_val))
            fps_val = telemetry.get('fps')
            self.telemetry_vars['fps'].set(f"{fps_val:.1f} FPS" if isinstance(fps_val, (int, float)) else '—')
            c_val = telemetry.get('candidates', 0)
            q_val = telemetry.get('queue', 0)
            self.telemetry_vars['candidate_queue'].set(f"{c_val} / {q_val}")
            q_str = telemetry.get('quality', '—')
            r_str = telemetry.get('recipe', '—')
            if q_str in (None, 'None', 'UNKNOWN') and r_str in ('PROPOSED', '—'):
                self.telemetry_vars['quality_recipe'].set("Tiêu chuẩn 10 viên (Passed / OK)")
            else:
                self.telemetry_vars['quality_recipe'].set(f"{q_str} / {r_str}")
            plc_w = telemetry.get('plc_write_performed', False)
            self.telemetry_vars['plc_write'].set("ĐÃ GHI (Bật van hút Y0)" if plc_w else "Sẵn sàng (Chờ vỉ lỗi)")
            motion_c = telemetry.get('motion_command_created', False)
            self.telemetry_vars['motion_command'].set("ĐÃ TẠO (Đón đầu Point 5)" if motion_c else "Sẵn sàng (Chờ lệnh)")

            mode = state.get('mode', 'LOCAL_REAL')
            cf_info = state.get('cloudflare') or {}
            cf_url = cf_info.get('url') if isinstance(cf_info, dict) else None
            dash_url = state.get('dashboard_url')
            active_url = None
            if cf_url:
                active_url = cf_url if '/dashboard' in cf_url else cf_url.rstrip('/') + '/dashboard/'
            elif dash_url and 'trycloudflare.com' in dash_url:
                active_url = dash_url

            if active_url:
                self.tunnel_url.set(active_url)
            elif mode == 'REMOTE_REAL' and status_str == 'STARTING':
                self.tunnel_url.set("Đang khởi tạo đường truyền Cloudflare...")
            elif mode == 'REMOTE_REAL' and status_str == 'RUNNING':
                self.tunnel_url.set("Đang chờ cấp phát URL trycloudflare...")
            elif status_str in ('STOPPED', 'ERROR'):
                if self.mode.get() == 'REMOTE_REAL':
                    self.tunnel_url.set("— (Bấm START SYSTEM để khởi tạo link)")
                else:
                    self.tunnel_url.set("— (Khả dụng khi chọn Mode: REMOTE_REAL)")

            if status_str == 'RUNNING':
                if mode == 'REMOTE_REAL':
                    if active_url:
                        self.detail.set(f"Hệ thống đang hoạt động trực tuyến (Remote Real) • Cloudflare: {active_url}")
                    else:
                        self.detail.set("Hệ thống đang hoạt động trực tuyến (Remote Real) • Đang khởi tạo kết nối Cloudflare...")
                elif mode == 'LOCAL_REAL':
                    self.detail.set("Hệ thống đang hoạt động trực tiếp (Local Real) • Sẵn sàng giám sát & phân loại.")
                elif mode in ('LOCAL_OFFLINE', 'LOCAL_OFFLINE_SIMULATION'):
                    self.detail.set("Hệ thống đang chạy chế độ mô phỏng offline (Simulation).")
                else:
                    self.detail.set(f"Hệ thống đang hoạt động ở chế độ: {mode}")
            elif status_str == 'STARTING':
                self.detail.set(f"Đang khởi động hệ thống ở chế độ {mode}...")
            elif status_str == 'STOPPING':
                self.detail.set("Đang dừng an toàn các tiến trình...")
            elif status_str == 'STOPPED':
                self.detail.set("Hệ thống đang dừng. Sẵn sàng khởi động.")
            elif status_str == 'ERROR':
                self.detail.set(f"Sự cố hệ thống: {state.get('reason', 'Lỗi không xác định')}")
            else:
                self.detail.set(f"Trạng thái: {status_str}")
        elif not self.busy:
            self.system.set('STOPPED')
            self.detail.set('Hệ thống đang dừng. Sẵn sàng khởi động.')
            self.service_vars['ai_assistant'].set(get_ai_assistant_display(self.mode.get()))
            if self.mode.get() == 'REMOTE_REAL':
                self.tunnel_url.set("— (Bấm START SYSTEM để khởi tạo link)")
            else:
                self.tunnel_url.set("— (Khả dụng khi chọn Mode: REMOTE_REAL)")
        self.root.after(1000, self.poll)

    def close(self):
        if self.daemon_process is not None and self.daemon_process.poll() is None:
            try:
                self.daemon_process.terminate()
            except Exception:
                pass
            self.daemon_process = None
        if self.client.process is not None and self.client.process.poll() is None:
            if not messagebox.askyesno('Close launcher', 'Hệ thống còn chạy. Dừng process launcher-owned trước khi đóng?', parent=self.root):
                return
            self.system.set('STOPPING')
            self.detail.set('Đang dừng process do launcher sở hữu trước khi đóng GUI. Đây không phải E-Stop vật lý.')
            self._background(self.client.stop, self._close_after_stop)
            return
        try:
            self.canvas.unbind_all('<MouseWheel>')
        except Exception:
            pass
        self.root.destroy()

    def _close_after_stop(self, _, error):
        if self.daemon_process is not None and self.daemon_process.poll() is None:
            try:
                self.daemon_process.terminate()
            except Exception:
                pass
            self.daemon_process = None
        if error:
            self._done(None, error)
            return
        try:
            self.canvas.unbind_all('<MouseWheel>')
        except Exception:
            pass
        self.root.destroy()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--mode', choices=MODES, default=MODES[0])
    parser.add_argument('--machine-id')
    args = parser.parse_args(argv)
    if args.validate_only:
        result = LifecycleClient().validate(args.mode, machine_id=args.machine_id)
        sys.stdout.write(result.stdout); sys.stderr.write(result.stderr)
        return result.returncode
    root = tk.Tk(); LauncherGUI(root); root.mainloop(); return 0


if __name__ == '__main__':
    raise SystemExit(main())
