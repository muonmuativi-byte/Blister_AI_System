import json
from pathlib import Path
import subprocess
import time
import unittest
from uuid import uuid4

import RUN_BLISTER_SYSTEM as gui_launcher


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT/'START_BLISTER_SYSTEM.ps1'


class SystemLauncherTests(unittest.TestCase):
    def test_validate_only_has_no_runtime_or_hardware_start(self):
        result = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass',
            '-File',str(LAUNCHER),'-ValidateOnly','-NoBrowser'], cwd=ROOT,
            text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('[VALIDATION ONLY]',result.stdout)
        self.assertIn('No database, network, camera, PLC, backend, browser or Vision process was started.',result.stdout)

    def test_static_safety_and_approved_entrypoints(self):
        text=LAUNCHER.read_text(encoding='utf-8')
        self.assertIn("scripts\\start_scada_backend.ps1",text)
        self.assertIn("run_vision.py",text)
        self.assertIn("best.pt",text)
        self.assertIn("detection_roi_v1.json",text)
        self.assertNotIn('gateway.main',text)
        self.assertNotIn('M510',text)
        self.assertNotIn('M540',text)
        self.assertNotIn('M699',text)
        self.assertNotIn('M670',text)
        self.assertIn('plc_write_enabled=$false',text)
        self.assertIn('auto_motion_enabled=$false',text)

    def test_atomic_status_replace_is_valid_and_readable_during_updates(self):
        target=ROOT/'.runtime'/f'launcher-atomic-test-{uuid4()}.json'
        command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(LAUNCHER),
                 '-AtomicJsonSelfTestPath',str(target),'-AtomicJsonSelfTestIterations','100']
        process=subprocess.Popen(command,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        revisions=[]; invalid=[]
        while process.poll() is None:
            if target.exists():
                value=gui_launcher.read_state(target)
                if value is None: invalid.append('GUI bounded reader returned no valid JSON')
                else: revisions.append(value['revision'])
            time.sleep(.005)  # GUI polls at 1 Hz; leave realistic delete-share windows.
        stdout,stderr=process.communicate(timeout=5)
        try:
            self.assertEqual(process.returncode,0,stdout+stderr)
            self.assertFalse(invalid,invalid)
            final=json.loads(target.read_text(encoding='utf-8-sig'))
            self.assertEqual(final['revision'],100)
            self.assertTrue(revisions)
        finally:
            target.unlink(missing_ok=True)

    def test_lifecycle_contract_has_one_active_writer_and_graceful_vision_stop(self):
        text=LAUNCHER.read_text(encoding='utf-8')
        self.assertIn('coordinator remains authoritative writer',text)
        self.assertIn('STOP_SESSION_MISMATCH',text)
        self.assertIn('STOP_RECOVERY_LOCKED',text)
        self.assertIn('[GRACEFUL] Requesting VisionSession stop',text)
        self.assertIn('Wait-VisionProcessIdentity',text)
        self.assertIn('Stop-OwnedProcessTree',text)
        self.assertIn('--launcher-identity-token',text)
        self.assertIn('$visionExecutable $sessionId $visionWrapperRecord',text)
        self.assertIn('--launcher-stop-file',text)
        self.assertIn('VISION_EXITED_DURING_',text)
        self.assertIn('VISION_START_TIMEOUT',text)
        self.assertIn("$health.state -eq 'RUNNING'",text)
        self.assertIn('$frameProgressFresh',text)
        self.assertIn('$plcProgressFresh',text)
        self.assertNotIn('[IO.File]::Replace($temporary, $Path, $null)',text)


if __name__ == '__main__': unittest.main()
