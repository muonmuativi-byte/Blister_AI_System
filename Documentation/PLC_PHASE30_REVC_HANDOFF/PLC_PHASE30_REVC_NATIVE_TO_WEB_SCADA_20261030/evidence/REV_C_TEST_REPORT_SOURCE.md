# Revision C test report

Date: 2026-10-30.  No test below is promoted above the evidence class actually
executed.

| Test | Evidence class | Result | Evidence |
|---|---|---|---|
| frozen input hashes | SOURCE_STATIC | PASS | `candidate_checks_revC.json` |
| Revision C structural invariants | SOURCE_STATIC | PASS 24/24 | `logs/verify_revC.log` |
| frozen RevB negative State80 suite | SOURCE_STATIC/SCAN_HARNESS | EXPECTED_FAIL, 5/8 cases expose defect | `logs/revB_state80_negative.log` |
| Candidate C State80/reset suite | SOURCE_STATIC/SCAN_HARNESS | PASS 8/8 | `logs/revC_state80.log` |
| preserved Revision B abstract regressions | ABSTRACT_MODEL | PASS 7/7 | `logs/revB_invariants.log` |
| deterministic build run 1 vs run 2 | SOURCE_STATIC | PASS, byte-identical | `logs/deterministic_build.log` |
| full static analyzer | SOURCE_STATIC | COMPLETED; 1471 instructions, 1353 devices | `static_revC/summary.json` |
| new device allocation vs RevB | SOURCE_STATIC | PASS, none | `candidate_checks_revC.json` |
| 10 complete 64-word Mailbox vectors generated | SOURCE_STATIC | GENERATED_NOT_RUN | `GXSIM_MAILBOX_VECTORS_10x64.csv` |
| GX Works2 Read from CSV/Rebuild All/Check Program | GX_NATIVE | NOT_RUN | native GUI gate unavailable |
| normalized GX re-export equality | GX_NATIVE | NOT_RUN | awaiting native export |
| native Cross Reference | GX_NATIVE | NOT_RUN | awaiting GX Works2 export |
| Ladder PDF from accepted project | GX_NATIVE | NOT_RUN | awaiting GX Works2 print/export |
| 5/10 frames, FULL/retry, duplicate/stale, BUSY | GX_SIMULATOR | NOT_RUN | `REV_C_GXSIM_TEST_PLAN.md` |
| State80 active reset/HOLD/cold restart/event consistency | GX_SIMULATOR | NOT_RUN | `REV_C_GXSIM_TEST_PLAN.md` |
| QD75 motion feedback and safety | HARDWARE | NOT_RUN | separate commissioning gate |

## Scan-sensitive cases actually executed

The harness interprets the generated bridge IL from Step 2639 onward.  It is
not a Q CPU emulator.  Candidate C passed: first State80 not ready; reset one
scan before; reset same scan; reset one scan after verified DONE plus explicit
reconcile; late M671/M898; class 1 and class 2 release readiness; State90
single retirement; and cold-start fail-closed preservation.  Frozen RevB fails
the five cases that depend on preventing entry-triggered/under-reset DONE.

## Limits

The Python model does not prove GX instruction acceptance, exact Q CPU timing,
timer bases, retentivity, external writers or hardware feedback.  Static audit
still reports unresolved intelligent-module instruction semantics and cannot
see GOT/HMI/network/force access.  Overall acceptance remains **NOT FINAL**.

