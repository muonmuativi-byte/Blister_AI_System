"""V1.6 OFFLINE AUTO DATA TEST only. No --live option, no socket creation."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
from gateway.plc.result_mailbox import MailboxWriter,Sender,encode_record,TX
from gateway.plc.result_mailbox_sim import SimulatedMailbox


def fixture(label,index=0,generation='g1'):
    uid=lambda text:str(uuid5(NAMESPACE_URL,'SIMULATED-V16/'+text))
    return dict(source_mode='SIMULATED_TEST',test_mode=True,quality_label=label,
                vision_session_id=uid('session'),tracking_generation=uid(generation),
                object_uid=uid(f'{generation}/object/{index}'),handoff_timestamp_ns=1000000000+index,
                handoff_clock_id='SIMULATED_HOST_TEST_CLOCK',
                calibration_status='PROVISIONAL',sync_status='UNSYNCHRONIZED',
                encoder_at_capture=None,machine_ready=False,pick_target=None)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--simulate',action='store_true')
    p.add_argument('--start-sequence',type=int,default=1)
    args=p.parse_args(argv)
    if not 1<=args.start_sequence<=2**32-4:p.error('start-sequence must allow four uint32 records')
    records=[fixture(label,i) for i,label in enumerate(('OK','MISSING','BROKEN','WRONG_MODEL'))]
    if not args.simulate:
        words=encode_record(records[0],args.start_sequence,1,1)
        print(json.dumps(dict(mode='DRY_RUN',address_status='PROPOSED_SIMULATION_ONLY',
            write_frame_hex=MailboxWriter().write(TX,words[:63]).hex(' '),live_available=False)))
        return 0
    out=Path(__file__).resolve().parents[1]/'.runtime/result_handoff'/datetime.now(timezone.utc).strftime('SIMULATED-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    plc=SimulatedMailbox();sender=Sender(MailboxWriter(plc,'SIMULATED'),out/'journal.jsonl')
    sender.next_sequence=args.start_sequence
    results=[];vectors=[];previous=None
    for record in records:
        sender.enqueue(record);results.append(sender.drain_one())
        words=next(e['words'] for e in reversed(sender.history) if e['state']=='PREPARED')
        vectors.append(dict(sequence=results[-1]['sequence'],tx_words=words,ack_words=plc.ack_words(),
            changed_addresses=[] if previous is None else [TX+i for i in range(64) if words[i]!=previous[i]],
            unchanged_addresses=[] if previous is None else [TX+i for i in range(64) if words[i]==previous[i]]))
        previous=words
    report=dict(evidence='SIMULATED_TEST',records=records,results=results,
                accepted_count=plc.accepted_count,machine_ready=False,pick_target=None,
                motion='LOCKED',live_verified=False)
    (out/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (out/'mc-packets.json').write_text(json.dumps(plc.packets,indent=2),encoding='utf-8')
    (out/'word-vectors.json').write_text(json.dumps(vectors,indent=2),encoding='utf-8')
    print(json.dumps(dict(output=str(out),delivered=sum(r['state']=='DELIVERED' for r in results),
                          accepted_count=plc.accepted_count,evidence='SIMULATED_TEST')))
    return 0 if all(r['state']=='DELIVERED' for r in results) else 1


if __name__=='__main__':raise SystemExit(main())
