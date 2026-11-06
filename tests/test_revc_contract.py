import json
from pathlib import Path
import unittest
from uuid import uuid4

from gateway.plc.revc_diagnostics import decode_revc_diagnostics
from gateway.plc.result_mailbox import MAGIC, VERSION, crc, put32
from gateway.terminal_journal import DurableTerminalConsumer


def identity(sequence=11, epoch=7):
    words = [0] * 64
    words[:4] = [MAGIC, VERSION, 2, 2]
    put32(words, 4, sequence)
    put32(words, 6, epoch)
    put32(words, 44, sequence)
    put32(words, 61, crc(words[:61]))
    words[63] = (sequence % 65535) + 1
    return words


def event(sequence, generation=3):
    return dict(protocol_version=1, event_generation=generation,
                event_sequence=sequence, event_kind=1, outcome=1, error=0,
                identity_words=identity(10 + sequence))


class RevCContractTests(unittest.TestCase):
    def test_diagnostic_is_explicitly_non_atomic_and_not_terminal(self):
        value = decode_revc_diagnostics([80, 0, 2, 9, 1, 0], [0]*64, [0]*64, 3, 2)
        self.assertEqual(value['source'], 'MOCK_ONLY')
        self.assertFalse(value['atomic'])
        self.assertFalse(value['retained'])
        self.assertFalse(value['terminal_api'])
        self.assertIn('DIAGNOSTIC_OUTCOME_IS_NOT_JOB_DONE', value['warnings'])

    def test_diagnostic_rejects_wrong_width_or_non_u16(self):
        with self.assertRaises(ValueError):
            decode_revc_diagnostics([0]*5, [0]*64, [0]*64, 0, 0)
        with self.assertRaises(ValueError):
            decode_revc_diagnostics([0]*6, [0]*64, [0]*63 + [-1], 0, 0)

    def test_durable_store_replay_gap_and_restart(self):
        folder = Path('.runtime/revc_contract_tests')/uuid4().hex
        folder.mkdir(parents=True)
        path = folder/'terminal.sqlite3'
        try:
            store = DurableTerminalConsumer(path)
            first = store.consume_mock(event(1), commit_a=1, commit_b=1)
            self.assertEqual(first['status'], 'DURABLY_STORED')
            self.assertEqual(store.consume_mock(event(1), commit_a=1, commit_b=1)['status'],
                             'DUPLICATE_REPLAY')
            with self.assertRaisesRegex(ValueError, 'gap'):
                store.consume_mock(event(3), commit_a=3, commit_b=3)
            store.close()
            reopened = DurableTerminalConsumer(path)
            self.assertEqual(reopened.ack(), {'event_generation': 3, 'event_sequence': 1})
            self.assertEqual(reopened.consume_mock(event(2), commit_a=2, commit_b=2)['status'],
                             'DURABLY_STORED')
            reopened.close()
        finally:
            for item in folder.iterdir():
                item.unlink()
            folder.rmdir()

    def test_torn_or_invalid_identity_is_rejected_before_storage(self):
        folder = Path('.runtime/revc_contract_tests')/uuid4().hex
        folder.mkdir(parents=True)
        try:
            store = DurableTerminalConsumer(folder/'terminal.sqlite3')
            with self.assertRaisesRegex(ValueError, 'Torn'):
                store.consume_mock(event(1), commit_a=0, commit_b=1)
            bad = event(1); bad['identity_words'][20] = 1
            with self.assertRaisesRegex(ValueError, 'CRC'):
                store.consume_mock(bad, commit_a=1, commit_b=1)
            self.assertIsNone(store.ack())
            store.close()
        finally:
            for item in folder.iterdir():
                item.unlink()
            folder.rmdir()


if __name__ == '__main__':
    unittest.main()
