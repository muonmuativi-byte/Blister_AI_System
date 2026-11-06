from uuid import uuid4
from pathlib import Path
import unittest
from scripts.plc_integration_preflight import run_preflight, main


class PreflightTests(unittest.TestCase):
    def test_pass_still_blocks_live_and_preserves_existing_output(self):
        tmp=Path('.runtime/plc_integration_preflight/tests')/uuid4().hex
        out=Path(tmp)/'new'
        result=run_preflight(out)
        self.assertEqual(result['offline_status'],'PASS')
        self.assertEqual(result['live_status'],'BLOCKED')
        self.assertEqual(result['counts']['BLOCKED'],6)
        self.assertFalse(result['hardware_connected'])
        with self.assertRaises(FileExistsError):run_preflight(out)

    def test_missing_golden_is_fail_not_pass(self):
        tmp=Path('.runtime/plc_integration_preflight/tests')/uuid4().hex
        result=run_preflight(Path(tmp)/'new',golden=Path(tmp)/'missing')
        self.assertEqual(result['offline_status'],'FAIL')
        self.assertGreater(result['counts']['FAIL'],0)
        self.assertEqual(result['live_status'],'BLOCKED')

    def test_live_cli_not_available(self):
        with self.assertRaises(SystemExit) as caught:main(['--live'])
        self.assertEqual(caught.exception.code,2)


if __name__=='__main__':unittest.main()
