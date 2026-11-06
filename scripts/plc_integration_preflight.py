"""Offline V1.6.1 checks only. No LIVE option, PLC connection or camera import.

Exit 0 means local checks passed; LIVE gates remain BLOCKED independently.
Reuse the existing codec, sender, simulator and negative regression tests.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from gateway.plc.result_mailbox import MailboxWriter, Sender, TX, ACK, crc, get32
from gateway.plc.result_mailbox_sim import SimulatedMailbox
from scripts.result_handoff_demo import fixture

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / '.runtime/result_handoff/SIMULATED-20261023T052709824989Z/word-vectors.json'
LIVE_BLOCKERS = {
    'GXW_NETWORK_REVIEW': 'New GXW + whole-program Ladder/IL export and compile evidence pending.',
    'DEVICE_MAP_GOT_REFRESH': 'All 80 words, staging, indirect/block writers, GOT and Auto Refresh not approved.',
    'MOTION_ISOLATION': 'Old handoff M26/M200/Y81 and D200 -> M14/M17/M22/M23/M24 remain blockers until disproved by new project.',
    'PLC_VALIDATE_ACK': 'CRC, commit ownership, receipt/epoch/lease/queue implementation not verified in GXW.',
    'GX_SIMULATOR_ACCEPTANCE': 'Python simulator is not GX Works2 Ladder validation.',
    'LIVE_WRITE_APPROVAL': 'No approved live sender/owner lock or operator WRITE authorization; no LIVE option.',
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run_preflight(output, *, golden=GOLDEN):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    gates = []

    def gate(name, fn):
        try:
            details = fn()
            gates.append(dict(gate=name, status='PASS', evidence=details))
        except Exception as exc:
            gates.append(dict(gate=name, status='FAIL', error=f'{type(exc).__name__}: {exc}'))

    # Defense in depth: even an accidental network call in reused tests fails.
    with patch('socket.socket', side_effect=RuntimeError('PREFLIGHT_OFFLINE_NO_SOCKET')):
        plc = SimulatedMailbox()
        sender = Sender(MailboxWriter(plc, 'SIMULATED'), output/'journal.jsonl')
        sender.next_sequence = 101
        vectors = []

        def vectors_check():
            expected = json.loads(Path(golden).read_text(encoding='utf-8'))
            for i, label in enumerate(('OK', 'MISSING', 'BROKEN', 'WRONG_MODEL')):
                sender.enqueue(fixture(label, i))
                result = sender.drain_one()
                require(result['state']=='DELIVERED', str(result))
                words = next(e['words'] for e in reversed(sender.history) if e['state']=='PREPARED')
                ack = sender.writer.read_ack()
                require(len(words)==64 and len(ack)==16, 'Word counts')
                require(words==expected[i]['tx_words'] and ack==expected[i]['ack_words'], 'Golden vector mismatch')
                require(crc(words[:61])==get32(words,61) and crc(ack[:14])==get32(ack,14), 'CRC mismatch')
                vectors.append(dict(sequence=101+i, tx_words=words, ack_words=ack, result=result['state']))
            require(plc.accepted_count==4, 'Accepted count must be four')
            return dict(delivered=4, evidence='SIMULATED_TEST', golden=str(golden))

        gate('VECTORS_101_104_CRC_ACK', vectors_check)

        def packets_check():
            require(len(vectors)==4, 'Vector gate prerequisite failed')
            writes=[]
            for encoded in plc.packets:
                p=bytes.fromhex(encoded)
                require(p[:2]==b'\x50\x00' and int.from_bytes(p[7:9],'little')==len(p)-9, '3E framing')
                command=p[11:15];address=int.from_bytes(p[15:18],'little');count=int.from_bytes(p[19:21],'little')
                require(p[18]==0xa8, 'Only D word devices')
                if command==b'\x01\x14\x00\x00':
                    require(TX<=address and address+count-1<=TX+63, 'Write outside TX')
                    writes.append((address,count,p[21:].hex()))
                else:
                    require(command==b'\x01\x04\x00\x00' and address==ACK and count==16, 'Read outside ACK')
            require(len(writes)==12, 'Expected three writes per successful record')
            for i in range(4):
                group=writes[i*3:i*3+3]
                require([(a,n) for a,n,_ in group]==[(1063,1),(1000,63),(1063,1)], 'COMMIT-last order')
                require(group[0][2]=='0000', 'Invalidate first')
                require(group[2][2]==vectors[i]['tx_words'][63].to_bytes(2,'little').hex(), 'Publish exact token')
            return dict(binary_3e=True, simulated_packets=len(plc.packets), writes=12, actual_network_requests=0)

        gate('BINARY_3E_ALLOWLIST_COMMIT_LAST', packets_check)

        # Each existing negative test is a separate report gate, not a new protocol model.
        suite=unittest.defaultTestLoader.loadTestsFromName('tests.test_result_mailbox.MailboxTests')
        for test in suite:
            def run_case(test=test):
                stream=io.StringIO()
                result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.TestSuite([test]))
                require(result.wasSuccessful() and result.testsRun==1 and not result.skipped, stream.getvalue())
                return dict(test=test.id(), tests=1, source='EXISTING_OFFLINE_REGRESSION')
            gate(test.id().split('.')[-1],run_case)

    for name,reason in LIVE_BLOCKERS.items():
        gates.append(dict(gate=name,status='BLOCKED',reason=reason,scope='REAL_PLC'))
    report=dict(schema='plc-integration-preflight/v1.6.1', generated_utc=datetime.now(timezone.utc).isoformat(),
        offline_status='FAIL' if any(g['status']=='FAIL' for g in gates) else 'PASS', live_status='BLOCKED',
        hardware_connected=False, machine_ready=False, schema_changed=False, gates=gates,
        counts={s:sum(g['status']==s for g in gates) for s in ('PASS','FAIL','BLOCKED')},
        source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
            ('gateway/plc/mc_udp.py','gateway/plc/result_mailbox.py','gateway/plc/result_mailbox_sim.py','scripts/result_handoff_demo.py','tests/test_result_mailbox.py')})
    (output/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (output/'word-vectors.json').write_text(json.dumps(vectors,indent=2),encoding='utf-8')
    (output/'mc-packets-SIMULATED.json').write_text(json.dumps(plc.packets,indent=2),encoding='utf-8')
    (output/'REPORT.md').write_text('# OFFLINE preflight — '+report['offline_status']+' / LIVE BLOCKED\n\n'+
        '\n'.join(f"- {g['status']}: {g['gate']} — {g.get('reason',g.get('error','local simulation only'))}" for g in gates),encoding='utf-8')
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,help='New output directory; existing directory is never overwritten')
    args=parser.parse_args(argv)
    out=args.output or ROOT/'.runtime/plc_integration_preflight'/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    report=run_preflight(out)
    print(json.dumps(dict(output=str(out.resolve()),offline_status=report['offline_status'],live_status='BLOCKED',counts=report['counts'])))
    return 0 if report['offline_status']=='PASS' else 1


if __name__=='__main__':
    raise SystemExit(main())
