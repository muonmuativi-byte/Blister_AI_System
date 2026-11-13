from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

import RUN_BLISTER_SYSTEM as launcher


ROOT = Path(__file__).resolve().parents[1]


class FakeProcess:
    def __init__(self): self.returncode = None; self.wait_calls = 0
    def poll(self): return self.returncode
    def wait(self, timeout=None): self.wait_calls += 1; self.returncode = 0; return 0


class PythonSystemLauncherTests(unittest.TestCase):
    def test_local_and_remote_use_same_authoritative_powershell_owner(self):
        for mode in launcher.MODES:
            machine_id = 'BLISTER-01' if mode == 'LOCAL_REAL_ONE_JOB' else None
            command = launcher.powershell_command(mode, camera_confirmed=True,
                                                  machine_id=machine_id)
            self.assertIn(str(ROOT/'START_BLISTER_SYSTEM.ps1'), command)
            self.assertIn(mode, command)
            if mode not in ('LOCAL_OFFLINE_SIMULATION', 'LOCAL_OFFLINE'):
                self.assertIn('-AutoStartBaslerLive', command)
                self.assertIn('-CameraReleasedConfirmed', command)
            else:
                self.assertNotIn('-AutoStartBaslerLive', command)
            self.assertNotIn('gateway.main', ' '.join(command))

    def test_one_job_passes_exact_requested_mode_and_machine_identity(self):
        command = launcher.powershell_command(
            'LOCAL_REAL_ONE_JOB', camera_confirmed=True, machine_id='BLISTER-01')
        self.assertEqual(command[command.index('-Mode') + 1], 'LOCAL_REAL_ONE_JOB')
        self.assertEqual(command[command.index('-MachineId') + 1], 'BLISTER-01')
        self.assertIn('-EnableProductionAuthority', command)
        default_cmd = launcher.powershell_command('LOCAL_REAL_ONE_JOB', camera_confirmed=True)
        self.assertEqual(default_cmd[default_cmd.index('-MachineId') + 1], 'BLISTER-01')

    def test_one_job_start_persists_request_before_coordinator_creation(self):
        process = FakeProcess(); popen = Mock(return_value=process)
        root = ROOT/'.runtime'/'system_gui'/'offline-tests'/uuid4().hex
        root.mkdir(parents=True)
        with \
             patch.object(launcher, 'GUI_RUNTIME', Path(root)):
            client = launcher.LifecycleClient(popen=popen, run=Mock())
            self.assertEqual(client.start('LOCAL_REAL_ONE_JOB', camera_confirmed=True,
                                          machine_id='BLISTER-01'), 'START_REQUESTED')
            request_path = next(Path(root).glob('run-*/start_request.json'))
            request = json.loads(request_path.read_text(encoding='utf-8'))
            self.assertEqual(request['requested_mode'], 'LOCAL_REAL_ONE_JOB')
            self.assertEqual(request['effective_mode'], 'LOCAL_REAL_ONE_JOB')
            self.assertEqual(request['machine_id'], 'BLISTER-01')
            command = popen.call_args.args[0]
            self.assertEqual(command[command.index('-Mode') + 1], request['requested_mode'])
            client.log_stream.close()

    def test_start_twice_does_not_spawn_duplicate_coordinator(self):
        process = FakeProcess(); popen = Mock(return_value=process)
        client = launcher.LifecycleClient(popen=popen, run=Mock())
        self.assertEqual(client.start('LOCAL_REAL_READ_ONLY', camera_confirmed=True), 'START_REQUESTED')
        self.assertEqual(client.start('LOCAL_REAL_READ_ONLY', camera_confirmed=True), 'ALREADY_RUNNING')
        self.assertEqual(popen.call_count, 1)
        client.log_stream.close()

    def test_start_again_after_prior_coordinator_exit_creates_one_new_owner(self):
        first, second = FakeProcess(), FakeProcess()
        popen = Mock(side_effect=[first, second])
        client = launcher.LifecycleClient(popen=popen, run=Mock())
        self.assertEqual(client.start('LOCAL_REAL_READ_ONLY', camera_confirmed=True), 'START_REQUESTED')
        first.returncode = 0
        self.assertEqual(client.start('LOCAL_REAL_READ_ONLY', camera_confirmed=True), 'START_REQUESTED')
        self.assertEqual(popen.call_count, 2)
        client.log_stream.close()

    def test_camera_confirmation_is_required_before_process_creation(self):
        popen = Mock(); client = launcher.LifecycleClient(popen=popen, run=Mock())
        with self.assertRaises(PermissionError):
            client.start('LOCAL_REAL_READ_ONLY', camera_confirmed=False)
        popen.assert_not_called()

    def test_stop_delegates_to_owner_and_never_uses_taskkill(self):
        result = SimpleNamespace(returncode=0, stdout='stopped', stderr='')
        run = Mock(return_value=result); client = launcher.LifecycleClient(popen=Mock(), run=run)
        session_id = str(uuid4())
        with patch.object(launcher, 'read_state', return_value={'session_id': session_id}):
            self.assertIs(client.stop(), result)
        command = run.call_args.args[0]
        self.assertIn('-Stop', command); self.assertNotIn('taskkill', ' '.join(command).lower())
        self.assertEqual(command[command.index('-StopSessionId')+1], session_id)

    def test_stop_failure_is_reported_instead_of_claiming_stopped(self):
        result = SimpleNamespace(returncode=1, stdout='', stderr='ownership mismatch')
        client = launcher.LifecycleClient(popen=Mock(), run=Mock(return_value=result))
        with self.assertRaisesRegex(RuntimeError, 'ownership mismatch'):
            client.stop()

    def test_tunnel_url_discovery_uses_newest_session_url(self):
        urls = launcher.discover_tunnel_urls(
            'old https://first-one.trycloudflare.com\nnew https://second-two.trycloudflare.com')
        self.assertEqual(urls[-1], 'https://second-two.trycloudflare.com')

    def test_source_guards_cover_database_camera_backend_and_no_write(self):
        ps = (ROOT/'START_BLISTER_SYSTEM.ps1').read_text(encoding='utf-8')
        vision = (ROOT/'run_vision.py').read_text(encoding='utf-8')
        self.assertIn("$PostgresContainer = 'blister-postgres'", ps)
        self.assertIn('Test-RegionAvailable $CameraOwnerLock', ps)
        self.assertIn('Port 8000 is occupied but backend identity/origin does not match', ps)
        self.assertIn("status='DEGRADED'", ps)
        self.assertIn('plc_write_enabled=$false', ps)
        self.assertIn('auto_motion_enabled=$false', ps)
        self.assertIn("$modeAllowed = ($Mode -ne 'REMOTE_REAL_READ_ONLY')", ps)
        self.assertNotIn('gateway.main', ps)
        self.assertIn('--camera-released-confirmed', vision)

    def test_programmatic_vision_start_reuses_gui_locally_and_headless_remotely(self):
        entry = (ROOT/'run_vision.py').read_text(encoding='utf-8')
        implementation = (ROOT/'vision'/'standalone.py').read_text(encoding='utf-8')
        powershell = (ROOT/'START_BLISTER_SYSTEM.ps1').read_text(encoding='utf-8')
        self.assertIn("parser.add_argument('--headless'", entry)
        self.assertIn("parser.add_argument('--gui-auto-live'", entry)
        self.assertIn("parser.add_argument('--basler-live'", entry)
        self.assertIn("parser.add_argument('--camera-released-confirmed'", entry)
        self.assertIn('return run_headless_basler_live(stop_request_path=args.launcher_stop_file)', entry)
        self.assertIn('return gui_main(auto_start_live=True, stop_request_path=args.launcher_stop_file)', entry)
        self.assertIn('run_with_process_identity', entry)
        self.assertIn("$visionExecutable = $VisionPythonWindowed", powershell)
        self.assertIn("'--gui-auto-live'", powershell)
        self.assertIn("'--headless'", powershell)
        self.assertIn('-RedirectStandardOutput', powershell)
        self.assertIn('-RedirectStandardError', powershell)
        self.assertIn("$health.state -eq 'ERROR'", powershell)
        self.assertIn('error_message=$(', powershell)
        self.assertIn('CANONICAL_RUNTIME_ERROR code=', powershell)
        self.assertIn('$canonicalBaselineRuntimeSessionId', powershell)
        self.assertIn('$expectedCanonicalRuntimeSessionId', powershell)
        self.assertIn('CANONICAL_SESSION_CHANGED_UNEXPECTEDLY', powershell)
        self.assertIn('$state.canonical_runtime_session_id=$health.runtime_session_id', powershell)
        self.assertIn('session = VisionSession(snapshot_sink=runtime)', implementation)

    def test_stale_or_dead_coordinator_never_leaves_visible_starting(self):
        old = (datetime.now(timezone.utc)-timedelta(seconds=30)).isoformat()
        state = dict(status='STARTING', updated_at_utc=old, coordinator={'pid':123},
                     services={'camera':'STREAMING','plc_connection':'CONNECTED'},
                     telemetry={'object_uid':'old','model':'old','fps':10})
        dead = launcher.visible_state(state, alive=lambda _: False)
        self.assertEqual(dead['status'], 'COORDINATOR_EXITED')
        self.assertEqual(dead['services']['camera'], 'STALE')
        self.assertEqual(dead['services']['plc_connection'], 'STALE')
        self.assertIsNone(dead['telemetry']['object_uid'])
        stalled = launcher.visible_state(state, alive=lambda _: True)
        self.assertEqual(stalled['status'], 'COORDINATOR_STALE')

    def test_fresh_state_is_not_rewritten_by_gui(self):
        state = dict(status='STARTING', updated_at_utc=datetime.now(timezone.utc).isoformat(),
                     coordinator={'pid':123})
        self.assertIs(launcher.visible_state(state, alive=lambda _: False), state)


if __name__ == '__main__': unittest.main()
