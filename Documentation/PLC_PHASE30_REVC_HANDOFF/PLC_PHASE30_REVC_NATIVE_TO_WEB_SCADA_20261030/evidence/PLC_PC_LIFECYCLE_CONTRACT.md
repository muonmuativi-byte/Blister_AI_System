# PLC ↔ PC lifecycle contract — Revision C status and blocked terminal API

## Decision

Mailbox transport ACK, execution acceptance, motion completion and terminal
job outcome are distinct events.  The existing `D3461..D3466`,
`D3472..D3535`, and `D3540..D3603` are useful diagnostics but are **not an
approved Web SCADA terminal API**.  They cannot prove a non-torn, non-missable,
durable stream over fast jobs or reconnects.

No new addresses are assigned in Revision C because native Cross Reference and
known GOT/HMI/network accesses were not supplied.  Address allocation and Web
integration are therefore `BLOCKED` pending the approval gate below.

## Existing diagnostic words

All `D` words are unsigned 16-bit unless stated.  A 32-bit field is low word
first, then high word.

| Device | Direction | Current meaning | Validity/limit |
|---|---|---|---|
| D3461 | PLC→PC read | bridge state: 0,10,30,40,50,60,70,80,90,900 | live, may change each scan |
| D3462 | PLC→PC read | bridge error code | live diagnostic |
| D3463 | PLC→PC read | execution queue count 0..4 | live diagnostic |
| D3464 | PLC→PC read | local 16-bit handle | not full identity |
| D3465 | PLC→PC read | outcome 0 none, 1 normal verified DONE, 2 externally confirmed DONE, 3 CANCELLED, 4 retry-not-started | copied before the terminal publisher in the scan; not atomic with snapshot |
| D3466 | PLC→PC read | recovery 0 normal, 1 boot, 2 quarantine, 3 boot+quarantine, 4 engineering HOLD | live diagnostic |
| D3472..D3535 | PLC→PC read | active 64-word snapshot | overwritten when a new head latches; no version |
| D3540..D3603 | PLC→PC read | latest terminal or reconciled identity snapshot | single latest slot; no event sequence/ACK/journal |

Full snapshot offsets are: +0 magic, +1 schema version, +2 mode, +3 source,
+4..5 sequence32, +6..7 epoch32, +8..9 sender token, +10 class, +16..39
Object UID/UUID area, +44..45 repeated sequence32, +49 validity flags,
+50..57 geometry, +58..60 calibration/sync, +61..62 CRC32, +63 commit.
The exact authoritative semantics remain the Mailbox V2 sender contract.

Revision C normal terminal publication is ordered `BMOV D3100 D3540 K64`,
`MOV K1 D3199`, `MOV D3185 D3198`.  D3198 is local diagnostic commit-last and
is not exposed as a retained, unique PC event sequence.  This ordering fixes
the PLC source race but does not solve missed events.

## Required terminal-event protocol before address allocation

The approved implementation must provide a retained journal, not merely one
latest slot.  Each record requires:

| Field | Type | Owner/direction | Rule |
|---|---|---|---|
| protocol_version | U16 | PLC→PC | fixed schema identifier |
| event_generation | U32 low/high | PLC→PC | changes only under an explicit reset/recovery contract; never inferred from transport ACK |
| event_sequence | U32 low/high | PLC→PC | retained, monotonic, nonzero; one increment per terminal record |
| event_kind | U16 enum | PLC→PC | 1 VERIFIED_DONE, 2 DONE_CONFIRMED, 3 CANCELLED, 4 QUARANTINED; ACCEPTED is a different channel/event |
| outcome/error | U16/U16 | PLC→PC | terminal outcome and reason |
| identity | 64 words | PLC→PC | immutable complete Mailbox snapshot |
| publish_commit | U32 | PLC→PC, written last | equals event_sequence only after all fields are stable |
| ack_generation/ack_sequence | U32+U32 | PC→PLC | advances only after PC durably stores and validates the complete record |

PLC publication order: reserve journal slot; write commit=0; copy metadata and
all 64 identity words; write kind/outcome; write event generation/sequence;
write `publish_commit=event_sequence` last.  The PLC must not overwrite or
retire an unacknowledged slot.  When journal capacity is reached, it must apply
backpressure before accepting another execution job.

PC consumption: read commit A; reject zero; read all fields and 64 words; read
commit B; accept only when A=B=event_sequence and generation is consistent;
validate identity/CRC; commit durably under key
`(event_generation,event_sequence,epoch32,sequence32,ObjectUID)`; then write
ACK.  On reconnect, the PC resumes from its durable ACK and the PLC replays all
unacknowledged records.  Duplicate replay is idempotent; sequence gaps are a
fault, not silently skipped.

On PLC restart, unacknowledged records and producer/consumer indices must be
retained and validated.  If retention cannot be proven, M896/HOLD remains set
and operator/PC reconciliation is mandatory.  A restart must never translate
to VERIFIED_DONE, clear a journal, or replay unknown motion.

## Address and ownership approval gate

Before implementation, export the native GX Cross Reference for all programs,
obtain GOT/HMI tag and MC Protocol write lists, confirm latch/retentive ranges,
and assign sole PLC/PC writers.  Only then allocate the journal, indices,
generation, commit and ACK devices and update `REV_C_DEVICE_MAP.csv`.  Until
that evidence exists, Web SCADA may display the existing diagnostics but must
not consume them as a reliable terminal event stream.

