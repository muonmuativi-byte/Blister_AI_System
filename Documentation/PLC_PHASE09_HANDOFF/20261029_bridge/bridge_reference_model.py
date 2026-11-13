"""OFFLINE REFERENCE MODEL, not Mitsubishi GXW/Ladder or a PLC client.

- Never opens a socket; never writes hardware.
- Consumes CSV fixture TX/ACK vectors for model-level acceptance tests.
- ACK_RECEIVED, SIM_MOTION_DONE and JOB_DONE are distinct events.
- All queue/trigger semantics here are a DESIGN PROPOSAL, not proof of GX Simulator2.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from pathlib import Path
import csv
import struct
import zlib


def u32(low, high):
    return low | (high << 16)


def crc_words(words):
    return zlib.crc32(struct.pack('<' + 'H'*len(words), *words)) & 0xFFFFFFFF


def load_vectors(path):
    rows = list(csv.DictReader(Path(path).open(encoding='utf-8-sig', newline='')))
    results = {}
    for key in ('Seq101','Seq102','Seq103','Seq104'):
        fields = {int(row['Device'][1:]): int(row[key]) for row in rows}
        results[key] = (
            [fields[n] for n in range(1000, 1064)],
            [fields[n] for n in range(1100, 1116)],
        )
    return results


def check_envelope(tx, ack):
    if len(tx) != 64 or len(ack) != 16 or not all(isinstance(v,int) and 0 <= v <= 0xffff for v in tx+ack):
        return 'BAD_SIZE_OR_WORD'
    seq = u32(tx[4],tx[5])
    if tx[0] != 0xB116 or tx[1] != 2 or seq == 0 or u32(tx[44],tx[45]) != seq:
        return 'BAD_SCHEMA'
    if tx[63] != seq % 65535 + 1:
        return 'BAD_COMMIT'
    if crc_words(tx[:61]) != u32(tx[61],tx[62]):
        return 'BAD_TX_CRC'
    if ack[0] != 0xB116 or ack[1] != 2 or crc_words(ack[:14]) != u32(ack[14],ack[15]):
        return 'BAD_ACK_CRC_OR_SCHEMA'
    if u32(tx[6],tx[7]) != u32(ack[4],ack[5]):
        return 'EPOCH_MISMATCH'
    if u32(ack[8],ack[9]) != seq or u32(ack[10],ack[11]) != u32(tx[61],tx[62]):
        return 'ACK_NOT_MATCHING_TX'
    return 'MATCH'


@dataclass(frozen=True)
class SimJob:
    seq: int
    obj_uuid_words: tuple[int, ...]
    class_code: int
    tx_crc: int


class OfflineBridge:
    """Requires explicit simulator authorization. Never models real motor feedback."""
    def __init__(self, *, isolated_simulator=False, max_jobs=4, timeout_ticks=3):
        self.isolated_simulator = isolated_simulator
        self.max_jobs = max_jobs  # proposed Job queue, INDEPENDENT of PLC 4-slot receipt cache
        self.timeout_ticks = timeout_ticks
        self.queue = deque()
        self.receipts = {}
        self.uuid_to_seq = {}
        self.active = None
        self.ticks_active = 0
        self.fault = None
        self.events = []

    def ingest(self, tx, ack):
        verdict = check_envelope(tx,ack)
        if verdict != 'MATCH':
            self.events.append(('REJECT_ENVELOPE',verdict))
            return verdict
        seq = u32(tx[4],tx[5])
        crc = u32(tx[61],tx[62])
        uuid = tuple(tx[32:40])
        if seq in self.receipts:
            if self.receipts[seq] == crc:
                self.events.append(('DUPLICATE_RECEIPT',seq))
                return 'DUPLICATE_NO_NEW_JOB'
            self.events.append(('SEQUENCE_CONFLICT',seq))
            return 'SEQUENCE_CONFLICT'
        if uuid in self.uuid_to_seq:
            self.events.append(('IDENTITY_DUPLICATE',seq))
            return 'IDENTITY_DUPLICATE'
        if ack[3] != 1:  # ACK ACCEPTED_TEST: not Motion DONE
            self.events.append(('ACK_NOT_ACCEPTED',seq,ack[3]))
            return 'ACK_NOT_ACCEPTED'
        if tx[2] != 1 or tx[3] != 1 or tx[11] != 1 or tx[13] != 0 or tx[49] != 0:
            return 'TEST_SCHEMA_OR_VALIDITY_REJECTED'
        if not self.isolated_simulator:
            self.events.append(('RECEIPT_ONLY_NO_AUTO',seq))
            return 'RECEIPT_ONLY_NO_AUTO'
        if self.fault:
            return 'BRIDGE_FAULT_LOCKED'
        if len(self.queue) + int(self.active is not None) >= self.max_jobs:
            return 'JOB_QUEUE_FULL'
        if tx[10] not in (1,2,3,4):
            return 'UNKNOWN_CLASS'
        # The model records identity only after a successful simulated queue insertion.
        self.receipts[seq] = crc
        self.uuid_to_seq[uuid] = seq
        self.queue.append(SimJob(seq,uuid,tx[10],crc))
        self.events.append(('ACK_ACCEPTED_TEST',seq))
        self.events.append(('SIM_JOB_QUEUED',seq))
        return 'SIM_JOB_QUEUED'

    def dispatch(self):
        if not self.isolated_simulator or self.fault or self.active is not None or not self.queue:
            return 'NO_DISPATCH'
        self.active = self.queue.popleft()
        self.ticks_active = 0
        if self.active.class_code == 1:
            self.events.append(('BYPASS_OK_NO_PICK',self.active.seq))
            self.events.append(('JOB_DONE_SIM',self.active.seq))
            self.active = None
            return 'BYPASS_OK_NO_PICK'
        self.events.append(('SIM_MOTION_REQUEST',self.active.seq))
        return 'SIM_MOTION_REQUEST'

    def signal_simulated_motion_done(self, seq):
        # This method cannot represent QD75MH4/servo DONE.
        if self.fault or self.active is None or self.active.seq != seq:
            return 'IGNORED_NO_MATCHING_ACTIVE'
        self.events.append(('SIM_MOTION_DONE',seq))
        self.events.append(('JOB_DONE_SIM',seq))
        self.active = None
        self.ticks_active = 0
        return 'JOB_DONE_SIM'

    def tick(self):
        if self.active is None:
            return 'NO_ACTIVE_JOB'
        self.ticks_active += 1
        if self.ticks_active >= self.timeout_ticks:
            self.fault = 'SIM_MOTION_TIMEOUT'
            self.events.append(('FAULT',self.active.seq,self.fault))
            return 'FAULT_LOCKED'
        return 'ACTIVE'

    def reset_without_replay(self):
        self.queue.clear()
        self.active = None
        self.fault = None
        self.ticks_active = 0
        # RECEIPT/IDENTITY ledger deliberately retained; no automatic retry/motion.
        self.events.append(('RESET_NO_AUTOMATIC_REPLAY',))
