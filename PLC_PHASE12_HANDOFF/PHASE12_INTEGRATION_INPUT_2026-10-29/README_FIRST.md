# Phase 12 → PC Vision Gateway | 2026-10-29

Three source files are user-provided handoff, printed GX Works2 Ladder, and GXW project. The PDF includes MC UDP configuration on page 12; mailbox V2 around pages 30–158; Direct Demo job intake via D210..D213 and M510/M540 on page 165; simulation motion request M640/D260..D265 and M699/D270/M650 on page 166; M670 simulation completion on page 167.

## Verified scope
- The handoff reports a GX Simulator2 one-job loop PASS for Job 108, class 2.
- Prior hardware exercise tested PC→PLC Direct Demo, NOT end-to-end Mailbox V2→Phase12 motion.
- Multiple sequential jobs, actual camera→Job, physical QD75MH4 motion DONE, emergency stop and safety interlocks are not accepted.
- Do not assume this GXW is the version installed on physical PLC.

## Phase09A caveat
This bundle DOES NOT contain phase09a_build_jobs.py, phase09a_detections_demo.json, phase09a_jobs.json, MAILBOX_PROTOCOL.md, or MAILBOX_V1_6.csv. Find these in the real project or obtain them from the PLC specialist. Do not invent a replacement mailbox protocol or mark a simulation job as real camera evidence.

## Source role
- `BLISTER_PHASE12_TO_WEB_SCADA_HANDOFF_2026-10-29.md`: operator-reported PASS, caveats, and map.
- `pr_29_Phase12.pdf`: GX Works2 print of 167 pages, visually reviewable logic; not a live PLC runtime trace.
- `pr_29_Phase12.gxw`: native project, use GX Works2 for build/verify. Do not edit native bytes outside supported GX Works2 tools.

## Integration plan
1. Connect REAL Vision observations (existing vision/job_observation.py) to a Job builder with explicit data validity.
2. Match Phase09A contract and official Mailbox V2 schema from actual source files.
3. Prove multi-job in software/GX Simulator2 and document Mailbox V2→Direct Demo bridge; do NOT bypass for live control.
4. Keep physical motion blocked pending safety, MACHINE/TCP calibration, exposure↔encoder clock synchronization, and axis DONE/interlocks acceptance.
