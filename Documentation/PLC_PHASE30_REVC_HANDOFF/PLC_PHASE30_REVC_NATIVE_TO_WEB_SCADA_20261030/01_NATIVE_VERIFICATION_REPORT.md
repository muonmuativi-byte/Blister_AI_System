# Phase 30 Revision C — Native evidence validation, 30/10/2026

## Scope and decision

**HANDOFF_READY_FOR_WEB_SCADA_OFFLINE_MOCK = YES.**

**PRODUCTION_FINAL = NO.** GXW binary itself, native compile/Check Program logs, simulator traces, CPU retentivity, GOT/HMI/external MC writer lists and durable terminal journal are not in this handoff.

The operator reports a successful GX Works2 **Rebuild All and Compile, zero errors**. The screenshot shows `pr_30_PhaseMAIN_revC.gxw`, Q04UDEH, `Write MAIN 3449 Step`. These are **operator-reported compilation** and screen evidence, not an independently received native compile log, nor an available GXW binary.

## Independent CSV compare

- Candidate CSV SHA-256: `7A0B75ABD5BEA9E8F1C454FD3A68EF2CDB60DF54D3F7632394ED80FF397B271F`.
- GX-export CSV SHA-256: `191D52EE157BB9C5A29ED2D439CC0E574E2A921DA677C6ED7DDB25775D3B0687`.
- **1,471 vs 1,471 normalized IL instructions**.
- **1,471/1,471 opcode + operands + order match exactly** (no found semantic IL difference when ignoring step addresses).
- Numeric step comparison is different: Candidate `END` at step **3445**, GX export `END` at step **3448**. Screenshot displays **3449 Step** in total.
- Original `compare_gx_export.py` prints `normalized_equal=False` because it compares numeric steps as part of the tuple. **Do not report original normalized_equal=True.**
- Step offsets change at the following instruction indexes: 0, 1191, 1215, 1253, 1264, 1276. Details in `03_IL_STEP_OFFSET_DIAGNOSTICS.csv`; full 1471-row comparison in `04_IL_FULL_COMPARISON.csv`.
- Around changes, candidate and GX export retain identical instructions/operands, but step-width accounting changes around an `ANDD=` and three `OUT Txxx Dxxxx` timer instructions. Exact compiler encoding was not independently inspected; treat the divergence as a documented native numbering effect, not proof of equivalent CPU behavior.

## PDF evidence

- GX Works2 Ladder PDF: **174 pages**, dated 30/10/2026, shows MAIN `END` at **3448** on last page.
- GX Works2 Cross Reference PDF: **70 pages**, dated 30/10/2026, header says `All Device/Label`, `Entire project`; final page lists `MAIN` through step **3446**.
- Both PDFs are native-format exports supplied by the operator, matching GX-export step range. The Cross Reference does not include external GOT/HMI/MC write lists; it cannot prove ownership outside this project.
- Source includes the offline simulation enable rung `M400 AND M401 AND /SM402 AND /M303 -> M300` at step 467 through 471. **This is not production motion isolation. No live PLC download.**

## Source model checks

- Independently reran `python -m unittest discover -s tests -v`: **15/15 PASS** (7 RevB regressions, 8 RevC State80 regression). These are Python model tests only.
- Prior 24/24 structural checks are part of the frozen Revision C source evidence, not a native PLC runtime qualification.

## Web SCADA integration permission now

- Allowed: audit backend, implement the PLC interface adapter against the existing Mailbox V2 spec, build idempotent local durable DB/outbox, test FULL retry/reconnect, mock diagnostic polling and recovery UI without actual PLC writes.
- Provisional read-only diagnostic ranges: D3461..D3466, D3472..D3535, D3540..D3603; no terminal DONE production attribution. D1470 and D3184 are separate receipt/queue counters.
- Terminal event journal is **NOT allocated / NOT approved**. Device names in legacy static map are descriptive, not authoritative writes/retentive addresses.
- **Never treat Mailbox ACCEPTED_TEST, local M867, D3465 or D3540..D3603 as a durable physical VERIFIED_DONE event.**

## Outstanding PLC handoff artifacts

1. Original saved **GXW RevC binary**, from the same project as PDFs and CSV (not supplied here).
2. Rebuild All / Check Program **error + warning log**, and project CPU/device/latch parameter export.
3. GX Simulator2 test evidence including scan traces, FULL/retry, 5/10 jobs, reset and recovery.
4. GOT/HMI/network and external MC writer access lists; cross-reference ownership clearance.
5. Approved retained journal/terminal sequence/ACK device allocation, production motion feedback and safety validation.

This package supplements, rather than overwrites, the previously sent Web SCADA RevC provisional handoff. Do not replace the PLC-PC lifecycle contract with guesses.
