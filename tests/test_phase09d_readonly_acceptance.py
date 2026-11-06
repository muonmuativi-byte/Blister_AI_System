import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

from gateway.plc.mc_udp import MCReadError, MitsubishiMCUDPReader
from scripts.phase09d_readonly_acceptance import READ_ALLOWLIST, run


class Phase09DReadOnlyTests(unittest.TestCase):
    def output(self, label):
        return Path(".runtime/phase09d_readonly_acceptance/tests") / uuid4().hex / label

    def test_dry_run_has_exact_allowlist_and_never_opens_socket(self):
        with patch("gateway.plc.mc_udp.socket.socket", side_effect=AssertionError("no network")):
            result = run(self.output("dry"))
        self.assertEqual(result["status"], "DRY_RUN")
        self.assertEqual(result["attempted_requests"], 0)
        self.assertFalse(result["write_performed"])
        self.assertEqual(
            [(row["device"], row["word_count"]) for row in result["rows"]],
            [(f"D{address}", count) for _, address, count in READ_ALLOWLIST],
        )
        self.assertTrue(all(bytes.fromhex(row["request_hex"])[11:15] == b"\x01\x04\x00\x00"
                            for row in result["rows"]))

    def test_live_requires_separate_confirmation(self):
        with self.assertRaises(ValueError):
            run(self.output("deny-live"), live=True)
        with self.assertRaises(ValueError):
            run(self.output("deny-confirm"), confirmed=True)

    def test_live_reads_each_range_once_and_records_pass(self):
        def response(self):
            return {"status": "VALID_READ_RESPONSE", "end_code": "0x0000",
                    "words": [0] * self.config.word_count,
                    "raw_response_hex": "d0 00", "sender": {"ip": "192.168.0.10", "port": 5040}}
        with patch.object(MitsubishiMCUDPReader, "read_once", autospec=True,
                          side_effect=response) as reader:
            result = run(self.output("pass"), live=True, confirmed=True)
        self.assertEqual(reader.call_count, 5)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["valid_responses"], 5)
        self.assertTrue(all(row["rtt_ms"] is not None for row in result["rows"]))

    def test_failure_is_logged_and_remaining_bounded_reads_continue(self):
        error = MCReadError("timeout", kind="TIMEOUT")
        with patch.object(MitsubishiMCUDPReader, "read_once", side_effect=error) as reader:
            output = self.output("fail")
            result = run(output, live=True, confirmed=True, timeout_seconds=0.1)
        self.assertEqual(reader.call_count, 5)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["valid_responses"], 0)
        rows = [json.loads(line) for line in (output / "reads.jsonl").read_text().splitlines()]
        self.assertTrue(all(row["error_kind"] == "TIMEOUT" for row in rows))


if __name__ == "__main__":
    unittest.main()
