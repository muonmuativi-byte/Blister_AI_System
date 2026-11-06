import json
from pathlib import Path
import subprocess
import time
import unittest
from uuid import uuid4

from core.launcher_identity import run_with_process_identity


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts" / "launcher_process_ownership.ps1"
VISION_ENV = Path(r"D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env")
VISION_PYTHONW = VISION_ENV / "Scripts" / "pythonw.exe"


def ps(script, timeout=20):
    return subprocess.run(["powershell.exe", "-NoProfile", "-Command", script],
                          cwd=ROOT, text=True, capture_output=True, timeout=timeout)


class LauncherProcessOwnershipTests(unittest.TestCase):
    def test_interpreter_identity_is_persisted_through_terminal_state(self):
        root = ROOT / ".runtime" / "launcher-ownership-tests" / uuid4().hex
        root.mkdir(parents=True); identity = root / "vision.process.json"; observed = []

        def operation():
            observed.append(json.loads(identity.read_text(encoding="utf-8")))
            return 0
        result = run_with_process_identity(operation, path=identity, token="token-test",
                                           session_id=str(uuid4()))
        terminal = json.loads(identity.read_text(encoding="utf-8"))
        self.assertEqual(result, 0)
        self.assertEqual(observed[0]["state"], "STARTING")
        self.assertEqual(observed[0]["pid"], terminal["pid"])
        self.assertEqual(observed[0]["schema_version"], "blister-vision-process/v2")
        self.assertEqual(observed[0]["launcher_session_id"], terminal["launcher_session_id"])
        self.assertEqual(Path(observed[0]["python_executable"]), Path(terminal["python_executable"]))
        for key in ("launch_executable", "base_executable", "prefix", "base_prefix",
                    "environment_kind"):
            self.assertIn(key, observed[0])
        self.assertEqual(terminal["state"], "STOPPED")
        self.assertEqual(terminal["exit_code"], 0)

    def test_nonzero_vision_result_persists_specific_error(self):
        root = ROOT / ".runtime" / "launcher-ownership-tests" / uuid4().hex
        root.mkdir(parents=True); identity = root / "vision.process.json"
        result = run_with_process_identity(lambda: 1, path=identity, token="token-test",
                                           session_id=str(uuid4()))
        terminal = json.loads(identity.read_text(encoding="utf-8"))
        self.assertEqual(result, 1)
        self.assertEqual(terminal["state"], "ERROR")
        self.assertEqual(terminal["error_message"], "VISION_ENTRYPOINT_RETURNED_NONZERO")

    def test_unowned_and_stale_identity_never_kill_process(self):
        child = subprocess.Popen(["powershell.exe", "-NoProfile", "-Command",
                                  "Start-Sleep -Seconds 30"])
        try:
            module = str(MODULE).replace("'", "''")
            command = (f". '{module}'; $r=Get-ProcessIdentity {child.pid}; "
                       "$r['owned']=$false; [void](Stop-OwnedProcess $r 'unowned'); "
                       "$r['owned']=$true; $r['start_utc']='2000-01-01T00:00:00Z'; "
                       f"[void](Stop-OwnedProcess $r 'stale'); if(Get-Process -Id {child.pid} "
                       "-ErrorAction SilentlyContinue){exit 0}else{exit 9}")
            result = ps(command)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIsNone(child.poll())
        finally:
            child.terminate(); child.wait(timeout=5)

    def test_hung_test_child_is_stopped_only_by_exact_owned_identity(self):
        child = subprocess.Popen(["powershell.exe", "-NoProfile", "-Command",
                                  "Start-Sleep -Seconds 30"])
        module = str(MODULE).replace("'", "''")
        command = (f". '{module}'; $r=Get-ProcessIdentity {child.pid}; "
                   "$r['owned']=$true; $r['ownership_basis']='TEST_CREATED_PROCESS'; "
                   "if(Stop-OwnedProcessTree $r 'test-hung-child'){exit 0}else{exit 8}")
        result = ps(command)
        child.wait(timeout=5)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_graceful_stop_and_restart_use_distinct_identities(self):
        stop = ROOT / ".runtime" / "launcher-ownership-tests" / (uuid4().hex + ".stop")
        stop.parent.mkdir(parents=True, exist_ok=True)
        command = (f"while(-not (Test-Path -LiteralPath '{str(stop)}'))"
                   "{Start-Sleep -Milliseconds 50}")
        first = subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", command])
        time.sleep(.1); stop.write_text("stop", encoding="utf-8"); first.wait(timeout=5)
        stop.unlink()
        second = subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", command])
        try:
            self.assertNotEqual(first.pid, second.pid)
            self.assertIsNone(second.poll())
        finally:
            stop.write_text("stop", encoding="utf-8"); second.wait(timeout=5)

    def test_correct_venv_windows_base_redirector_is_accepted(self):
        if not VISION_PYTHONW.is_file():
            self.skipTest("Approved Vision pythonw is unavailable")
        root = ROOT / ".runtime" / "launcher-ownership-tests" / uuid4().hex
        root.mkdir(parents=True); identity = root / "vision.process.json"
        script = root / "identity_probe.py"
        session, token = str(uuid4()), uuid4().hex
        script.write_text(
            "import sys, time\n"
            f"sys.path.insert(0, r'{ROOT}')\n"
            "from core.launcher_identity import run_with_process_identity\n"
            f"raise SystemExit(run_with_process_identity(lambda: time.sleep(10), path=r'{identity}', "
            f"token='{token}', session_id='{session}'))\n", encoding="utf-8")
        module = str(MODULE).replace("'", "''")
        command = (
            f". '{module}'; $p=Start-Process -FilePath '{VISION_PYTHONW}' "
            f"-ArgumentList @('-B','{script}') -WorkingDirectory '{ROOT}' -PassThru; "
            "$w=Get-ProcessIdentity $p.Id; $w['owned']=$true; "
            "try {$r=Wait-VisionProcessIdentity "
            f"'{identity}' '{token}' '{VISION_PYTHONW}' '{session}' $w 5; "
            "if(-not $r.redirector_active){throw 'Expected Windows venv redirector'}; "
            "if($r.launch_executable_path -ne '" + str(VISION_PYTHONW) + "'){throw 'Wrong launch executable'}} "
            "finally {if($r){[void](Stop-OwnedProcessTree $r 'offline-redirector-child')} "
            "elseif(Test-SameProcess $w){[void](Stop-OwnedProcessTree $w 'offline-redirector-wrapper')}}; exit 0"
        )
        result = ps(command, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_restart_after_failed_handshake_accepts_fresh_session(self):
        if not VISION_PYTHONW.is_file():
            self.skipTest("Approved Vision pythonw is unavailable")
        root = ROOT / ".runtime" / "launcher-ownership-tests" / uuid4().hex
        root.mkdir(parents=True); identity = root / "vision.process.json"
        identity.write_text(json.dumps(dict(schema_version="blister-vision-process/v2",
            token="stale-token", launcher_session_id="stale-session", pid=1)), encoding="utf-8")
        module = str(MODULE).replace("'", "''")
        rejected = ps(f". '{module}'; $w=Get-ProcessIdentity $PID; try {{"
            f"Wait-VisionProcessIdentity '{identity}' 'fresh-token' '{VISION_PYTHONW}' 'fresh-session' $w 1; exit 9"
            "} catch {if($_.Exception.Message -match '^VISION_IDENTITY_REJECTED:'){exit 0}; exit 8}")
        self.assertEqual(rejected.returncode, 0, rejected.stdout + rejected.stderr)
        # A rejected identity from an earlier session must not poison a fresh
        # launch.  Reuse the full redirector handshake test with new token,
        # session, identity path and process identities.
        self.test_correct_venv_windows_base_redirector_is_accepted()

    def test_wrong_venv_and_invalid_identity_are_rejected(self):
        if not VISION_PYTHONW.is_file():
            self.skipTest("Approved Vision pythonw is unavailable")
        cfg = (VISION_ENV / "pyvenv.cfg").read_text(encoding="utf-8")
        home = next(line.split("=", 1)[1].strip() for line in cfg.splitlines()
                    if line.strip().lower().startswith("home"))
        good = dict(launch_executable=str(VISION_PYTHONW), python_executable=str(VISION_PYTHONW),
                    base_executable=str(Path(home) / "pythonw.exe"), prefix=str(VISION_ENV),
                    base_prefix=home, environment_kind="VENV")
        module = str(MODULE).replace("'", "''")
        def check(value, pattern):
            payload = json.dumps(value).replace("'", "''")
            command = (f". '{module}'; $r='{payload}'|ConvertFrom-Json; try {{"
                       f"Assert-VisionPythonEnvironment $r '{VISION_PYTHONW}' '{Path(home) / 'pythonw.exe'}'; exit 9"
                       f"}} catch {{if($_.Exception.Message -match '{pattern}'){{exit 0}}; Write-Error $_; exit 8}}")
            result = ps(command)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        wrong = dict(good); wrong["prefix"] = str(ROOT / "venv")
        check(wrong, "venv prefix mismatch")
        invalid = dict(good); del invalid["base_executable"]
        check(invalid, "missing base_executable")

    def test_token_session_mismatch_rejects_immediately_not_as_timeout(self):
        root = ROOT / ".runtime" / "launcher-ownership-tests" / uuid4().hex
        root.mkdir(parents=True); identity = root / "vision.process.json"
        identity.write_text(json.dumps(dict(schema_version="blister-vision-process/v2",
            token="wrong", launcher_session_id="wrong", pid=1)), encoding="utf-8")
        module = str(MODULE).replace("'", "''")
        command = (f". '{module}'; $w=Get-ProcessIdentity $PID; $w['owned']=$true; try {{"
                   f"Wait-VisionProcessIdentity '{identity}' 'expected' 'x:\\pythonw.exe' 'expected' $w 5; exit 9"
                   "} catch {if($_.Exception.Message -match '^VISION_IDENTITY_REJECTED:' -and "
                   "$_.Exception.Message -notmatch 'HANDSHAKE_TIMEOUT'){exit 0}; Write-Error $_; exit 8}")
        result = ps(command)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_child_exit_before_handshake_and_absent_identity_timeout_are_distinct(self):
        module = str(MODULE).replace("'", "''")
        root = ROOT / ".runtime" / "launcher-ownership-tests" / uuid4().hex
        root.mkdir(parents=True); missing = root / "missing.json"
        exit_script = root / "exit_soon.py"
        exit_script.write_text("import time\ntime.sleep(0.2)\n", encoding="utf-8")
        launcher_python = ROOT / "venv" / "Scripts" / "python.exe"
        exited = (f". '{module}'; $p=Start-Process '{launcher_python}' -ArgumentList @('{exit_script}') -PassThru; "
                  "$w=Get-ProcessIdentity $p.Id; Start-Sleep -Milliseconds 750; try {"
                  f"Wait-VisionProcessIdentity '{missing}' 't' 'x:\\pythonw.exe' 's' $w 1; exit 9"
                  "} catch {if($_.Exception.Message -match 'VISION_CHILD_EXITED_BEFORE_IDENTITY'){exit 0}; Write-Error $_; exit 8}")
        result = ps(exited)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        timeout = (f". '{module}'; $w=Get-ProcessIdentity $PID; $w['owned']=$true; try {{"
                   f"Wait-VisionProcessIdentity '{missing}' 't' 'x:\\pythonw.exe' 's' $w 1; exit 9"
                   "} catch {if($_.Exception.Message -match '^VISION_IDENTITY_HANDSHAKE_TIMEOUT:'){exit 0}; Write-Error $_; exit 8}")
        result = ps(timeout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
