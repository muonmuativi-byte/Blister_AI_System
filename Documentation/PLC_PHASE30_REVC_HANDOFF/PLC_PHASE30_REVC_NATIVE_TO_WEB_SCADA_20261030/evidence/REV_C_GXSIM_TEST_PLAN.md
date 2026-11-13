# GX Simulator2 test plan — Revision C

Status: **NOT_RUN**.  Execute only after native import/rebuild/check and
normalized re-export pass.  Use no online connection to the real PLC.

## Mailbox drive method

Use `GXSIM_MAILBOX_VECTORS_10x64.csv`.  Each row contains all D1000..D1063
words.  The generator implements the unchanged IL CRC32 and commit-word rules.
Establish the Mailbox session through its normal M400/M401/M410 path; do not
inject M306.  For each frame, write D1000..D1062 first and D1063 last, then
observe the normal ACK/rearm before changing the payload.  Record D1400/D1402,
D1470..D1483, M305/M306, D3180..D3199, queue heads/counts, active/terminal
snapshots, AUTO/motion state and all Y/ZP.PSTRT activity scan by scan.

## Mandatory cases

| ID | Stimulus | Required observation |
|---|---|---|
| GS01 | cold start, empty durable journal acknowledgement | M896 fail-closed until explicit valid empty recovery; no DONE/motion |
| GS02 | JOB_01 class OK | accepted receipt is distinct from terminal; no M540/M650/QD75 start; terminal only after approved simulated passage |
| GS03 | JOB_02 pick in isolated simulation | ACK, AUTO accepted, simulated motion and Job DONE are four distinct points |
| GS04 | first five rows sequentially | fifth is accepted only after synchronized D1470/D3184 retirement; identities remain exact |
| GS05 | all ten rows sequentially | ten unique terminals, ordered, no loss/duplicate, zero unintended physical motion |
| GS06 | hold four frames outstanding, submit JOB_05 | FULL status 7, no accepted/high-water consumption; same exact JOB_05 succeeds after release |
| GS07 | replay an accepted row unchanged | duplicate response, no second execution enqueue/terminal |
| GS08 | replay retired/stale sequence and alter UID with same sequence | stale/conflict behavior matches Mailbox contract; no execution |
| GS09 | present changed epoch | reconciliation required; no implicit acceptance/replay |
| GS10 | first scan in State80, M502=1 | no M867/normal DONE; full identity in quarantine; count/history not retired |
| GS11 | M502 one scan before, same scan, one scan after verified terminal | defined precedence; no false DONE, identity loss or double retirement |
| GS12 | late M671 and M898 during/after reset | no terminal bypass or stale replay; neither proves physical servo DONE |
| GS13 | HOLD decisions RETRY_NOT_STARTED, DONE_CONFIRMED, CANCELLED | mutually exclusive, reset-off only, exact identity and one retirement where applicable |
| GS14 | power-cycle with queued/in-flight identity | fail-closed, retention measured; no clearing or DONE assumption |
| GS15 | read D3540..D3603 while successive jobs finish | document current diagnostic consistency only; terminal API remains BLOCKED without approved journal/ACK |
| GS16 | timeout at AUTO accepted, motion and class-OK passage waits | correct error/HOLD, no silent release or motion replay |

For scan-boundary cases, use single-scan execution/monitoring and retain
screenshots or trace exports showing the scan before, event scan and scan after.
Grade each case `GX_SIMULATOR PASS/FAIL`, never `HARDWARE PASS`.

## Separate hardware gate

QD75MH4 busy/complete/error/abort, servo enable, forced stop, E-Stop/STO,
limits/home, scaling, mechanics and restart inhibition require an approved
hardware commissioning procedure.  M699/M670/M671 and simulator passage M898
must not be substituted for hardware feedback.

