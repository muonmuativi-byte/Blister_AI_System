"""Offline-only Mailbox V2 protocol smoke tests. No PLC or network access.

Run from any directory:
    py -3.10 mailbox_v2_offline_mock_test.py D:\\Blister_AI_System

Requires the existing project's gateway.plc.mc_udp/result_mailbox modules.
This is NOT a PLC commissioning or motion-safety test.
"""
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
sys.path.insert(0, str(root))

import struct
import time
from unittest.mock import patch
from uuid import uuid4

from gateway.plc import result_mailbox as mb
from gateway.plc.mc_udp import MCReadError, MCMailboxUDPExchange


class FakePLC:
    """In-process MC 3E responder; never opens a network socket."""
    def __init__(self, *, ready=1, bad_crc=False, wrong_sequence=False, fail_write=False):
        self.ready = ready
        self.bad_crc = bad_crc
        self.wrong_sequence = wrong_sequence
        self.fail_write = fail_write
        self.epoch, self.lease, self.count = 101, 6, 3
        self.stage = [0] * 64
        self.writes = []
        self.reads = 0
        self.committed = False

    def ack(self):
        words = [mb.MAGIC, mb.VERSION, self.ready, 1 if self.committed else 0] + [0] * 12
        mb.put32(words, 4, self.epoch)
        mb.put32(words, 6, self.lease)
        mb.put32(words, 12, self.count)
        if self.committed:
            seq = mb.get32(self.stage, 4)
            mb.put32(words, 8, seq + int(self.wrong_sequence))
            mb.put32(words, 10, mb.get32(self.stage, 61))
        mb.put32(words, 14, mb.crc(words[:14]))
        if self.bad_crc:
            words[14] ^= 1
        return words

    def __call__(self, frame):
        # Run the real production allowlist validator over every fake request.
        MCMailboxUDPExchange._validate_request(frame)
        address = int.from_bytes(frame[15:18], 'little')
        count = int.from_bytes(frame[19:21], 'little')
        is_write = frame[11:13] == b'\x01\x14'
        if is_write:
            if self.fail_write:
                raise MCReadError('mocked write response failure')
            data = list(struct.unpack('<' + 'H' * count, frame[21:]))
            self.writes.append((address, data))
            if address == 1000:
                self.stage[:63] = data
            elif address == 1063:
                self.stage[63] = data[0]
                if data[0]:
                    self.committed = True
                    self.count += 1
            body = b'\x00\x00'
        else:
            self.reads += 1
            body = b'\x00\x00' + struct.pack('<16H', *self.ack())
        return b'\xd0\x00' + bytes.fromhex('00 ff ff 03 00') + struct.pack('<H', len(body)) + body


def fixture():
    return dict(source_mode='SIMULATED_TEST', test_mode=True, quality_label='OK',
                vision_session_id=str(uuid4()), tracking_generation=str(uuid4()),
                object_uid=str(uuid4()), handoff_timestamp_ns=time.time_ns(),
                calibration_status='PROVISIONAL', sync_status='UNSYNCHRONIZED',
                encoder_at_capture=None, machine_ready=False, pick_target=None,
                pocket_ok=None, pocket_empty=None, pocket_wrong=None)


def main():
    def check(name, condition):
        print(f"{name}: {'PASS' if condition else 'FAIL'}")
        if not condition:
            raise AssertionError(name)

    # A direct assertion that even an accidental socket call stops immediately.
    with patch('socket.socket', side_effect=AssertionError('NETWORK ACCESS FORBIDDEN')):
        record = fixture()
        words = mb.encode_record(record, 1, 101, 6)
        check('FRAME_64_CRC_SOURCE_COMMIT', len(words) == 64 and words[3] == 1
              and mb.crc(words[:61]) == mb.get32(words, 61) and words[63] == 2)

        plc = FakePLC()
        result = mb.send_one_test_transaction(plc, record, 1, ack_timeout_s=0.1)
        check('VALID_ACK_AND_COMMIT_LAST', result['state'] == 'ACK_VALID'
              and [a for a, _ in plc.writes] == [1063, 1000, 1063]
              and plc.writes[-1][1] == [2] and plc.reads >= 4)

        plc = FakePLC(ready=0)
        result = mb.send_one_test_transaction(plc, record, 1, ack_timeout_s=0.1)
        check('NOT_READY_NO_WRITES', result['state'] == 'BLOCKED_NOT_READY'
              and not plc.writes)

        plc = FakePLC(bad_crc=True)
        try:
            mb.send_one_test_transaction(plc, record, 1, ack_timeout_s=0.1)
        except ValueError:
            rejected = True
        else:
            rejected = False
        check('CORRUPT_PREFLIGHT_ACK_REJECTED_NO_WRITES', rejected and not plc.writes)

        plc = FakePLC(fail_write=True)
        result = mb.send_one_test_transaction(plc, record, 1, ack_timeout_s=0.1)
        check('WRITE_FAILURE_UNCERTAIN_NO_RETRY',
              result['state'] == 'UNCERTAIN_WRITE_RESPONSE' and not plc.writes)

        plc = FakePLC(wrong_sequence=True)
        result = mb.send_one_test_transaction(plc, record, 1, ack_timeout_s=0.1)
        check('WRONG_ACK_SEQUENCE_NO_RESEND',
              result['state'] == 'UNCERTAIN_ACK_TIMEOUT'
              and [a for a, _ in plc.writes] == [1063, 1000, 1063])

    print('RESULT: 6/6 PASS; OFFLINE ONLY; SOCKETS BLOCKED')


if __name__ == '__main__':
    main()
