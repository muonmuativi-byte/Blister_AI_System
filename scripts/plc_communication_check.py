"""Four bounded 0401 reads. Default DRY_RUN; scratch WRITE has no LIVE path."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from gateway.plc.mc_udp import MCBlockReadConfig, MitsubishiMCUDPReader, MCReadError

ROOT=Path(__file__).resolve().parents[1]
RANGES=((400,2),(1100,16),(1400,4),(1480,4))


def run(output, *, live=False, approved=False, scratch=False):
    if live != approved or (scratch and live):
        raise ValueError('Only --live-read with explicit --confirm-read-only is permitted')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    rows=[]
    if scratch:
        result=dict(status='SCRATCH_NOT_APPROVED', live_write_available=False,
            approved_device=None,write_allowlist=[],mc_1401_frame=None,
            reason='New GXW/PDF/CSV/GOT/AutoRefresh cross-reference unavailable; no address invented.',
            future_order=['explicit operator approval and exclusive scratch ownership',
                '0401 read original word and durably log it before any write',
                '1401 write one test word only to the sole approved scratch address',
                '0401 compare exact test word',
                '1401 restore logged original word even if test readback fails',
                '0401 verify restoration; any uncertain write/restore => UNKNOWN, no blind retry'],
            rollback='DESIGN_ONLY; cannot guarantee restore after communication loss; operator reconciliation required')
    else:
        for address,count in RANGES:
            cfg=MCBlockReadConfig('192.168.0.10',5040,f'D{address}','uint16',timeout_seconds=.5,count=count,
                readback_evidence='OPERATOR reports 24-Oct project written/monitoring; range semantics unverified',
                active_open_setting_evidence='Project baseline UDP5040 Binary3E; operator must confirm active endpoint',
                user_approval='CLI operator approves ONLY four named 0401 ranges' if approved else '')
            reader=MitsubishiMCUDPReader(cfg)
            row=dict(device=cfg.device,word_count=count,request_hex=reader.preview().hex(' '),
                status='DRY_RUN',words=None,raw_response_hex=None,end_code=None)
            if live:
                start=time.perf_counter_ns()
                try:row.update(reader.read_once())
                except MCReadError as exc:
                    row.update(status='READ_FAILED',error=str(exc),error_kind=exc.kind,
                        raw_response_hex=exc.raw.hex(' ') if exc.raw is not None else None,
                        end_code=f'0x{exc.end_code:04X}' if exc.end_code is not None else None)
                end=time.perf_counter_ns();row.update(request_start_ns=start,request_end_ns=end,rtt_ms=(end-start)/1e6)
            rows.append(row)
            # Persist each response before continuing, including abnormal raw bytes.
            with (output/'reads.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
            if row['status']=='READ_FAILED':break
            if live and len(rows)<len(RANGES):time.sleep(.5)
        result=dict(status='READ_FAILED' if any(r['status']=='READ_FAILED' for r in rows) else
                    'READ_RESPONSES_RECEIVED_PENDING_GX_COMPARE' if live else 'DRY_RUN',
            source='REAL_OPERATOR_READ' if live else 'OFFLINE_FRAME_PREVIEW',rows=rows,
            scratch_status='SCRATCH_NOT_APPROVED',full_mailbox='BLOCKED',machine_ready=False,
            note='Raw read success does not imply READY, ACK accepted, source freshness or coherent PLC snapshot')
    (output/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live-read',action='store_true');p.add_argument('--confirm-read-only',action='store_true')
    p.add_argument('--scratch-plan',action='store_true')
    a=p.parse_args(argv)
    if a.live_read!=a.confirm_read_only or (a.scratch_plan and a.live_read):p.error('LIVE READ requires matching confirmation; scratch is offline only')
    out=ROOT/'.runtime/plc_communication_check'/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    r=run(out,live=a.live_read,approved=a.confirm_read_only,scratch=a.scratch_plan)
    print(json.dumps(dict(output=str(out),status=r['status'],full_mailbox='BLOCKED')))
    return 1 if r['status']=='READ_FAILED' else 0


if __name__=='__main__':raise SystemExit(main())
