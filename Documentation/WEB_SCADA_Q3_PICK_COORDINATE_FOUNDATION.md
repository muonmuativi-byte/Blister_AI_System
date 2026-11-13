# WEB SCADA Q3 — VISION TO PICK COORDINATE FOUNDATION

Status: **READ-ONLY FOUNDATION OFFLINE VALIDATED; PHYSICAL CALIBRATION NOT VALIDATED**.

Q3 adds no camera owner, PLC client, writer, Job dispatch, or motion path. The
existing VisionSession remains the only producer; Canonical publishes one
read-only target preview and Web SCADA renders that normalized contract.

## Existing calibration evidence

The Vision default is
`.runtime/camera_calibration/reprint/P1-A-20261016-132546/board-plane.json`:

- schema `cam-cal-01/v1`, calibration ID
  `9b9d6c46-b2a3-426b-b618-c633b9e94244`
- source REAL, setup `P1-A-20261016-132546`, 1280×960
- frame `BOARD`, units mm, origin corner 0, +X corner 0→1, +Y corner 0→15
- status `UNVALIDATED`, `calibration_valid=false`, `machine_ready=false`
- no embedded intrinsics; distortion `NOT_EVALUATED`; no independent validation
- fit-only RMS 0.051955 mm and max 0.151368 mm on the same 135 grid points

Those fit residuals are not physical accuracy. A later six-control diagnostic
ended `VALIDATION_FAILED`: RMS 0.640585 mm and max 0.886487 mm. CAM-CAL-04 also
records a physical checkerboard geometry conflict; no approved refit followed.
The project therefore has a real provisional pixel→BOARD homography, but no
validated pixel→CONVEYOR/MACHINE/TCP chain.

The stored Q2 live session confirms the practical boundary. Across 3,852
confirmed object observations, zero had `board_mm` and zero passed the
calibration ROI. The blister location was outside the small checkerboard fitted
region. A real stored example is
`.runtime/q3_pick_target/real-live-stored-preview.json`: UID
`2491bab5-7329-53ca-89a9-49c9c24ed2a4`, frame 2, pixel
`[530.3529,545.6961]`, age 125 ms, while BOARD/world/TCP remain null and
`target_valid=false`.

## Read-only Pick Target contract

`vision/pick_target.py` emits `pick-target-preview/v1` with session,
generation, Object UID, frame/capture identity, original-image pixel point,
calibration identity/status, BOARD/world/TCP fields, freshness and reason
codes. The current pixel point is explicitly
`PARENT_BBOX_CENTER_DIAGNOSTIC_NOT_TCP`; it is not an approved suction point.

BOARD values are exposed only when the snapshot says the same calibration is
`VALIDATED_BOARD_ONLY`, image size matches, the current confirmed object passes
the validated calibration region, optional BOARD workspace, and timing age
gate. Conveyor/world and TCP remain null because their transforms do not exist.
Encoder-at-capture remains null. `target_valid`, `eligible_for_motion`,
`plc_write_enabled`, and `production_dispatch_enabled` remain false in Q3.

VisionSession now copies immutable calibration metadata into each persisted
snapshot. Canonical attaches the target to `camera.pick_target`. The existing
Vision panel shows UID, pixel point, BOARD value only when valid, calibration,
age, and reason codes. It has no write/motion button.

## Physical calibration acceptance procedure

Use Windows PowerShell in `D:\Blister_AI_System`; do not start Launcher, camera,
PLC, or motion from this procedure. Operator captures images separately with
the approved Basler setup.

1. Resolve checkerboard geometry conflict by repeated physical measurements.
   Record inner-corner pitch/span, instrument, resolution and uncertainty. Mark
   the physical corner corresponding to index 0, +X and +Y.
2. Lock and record camera serial, lens, focus, aperture, mounting, orientation,
   1280×960 acquisition, crop/binning and working-plane height. Any change gets
   a new setup revision.
3. Capture 15–25 original 1280×960 intrinsic images of one verified board,
   distributed across center/edges and tilted on both axes. Reject incomplete,
   blurred, clipped or duplicate views; never use display screenshots.
4. Fit/review intrinsics with the existing `python -B -m vision.calibration
   intrinsics` command in `CAM_CAL_01.md`. Select the RMS limit from the pick
   error budget before fitting; verify K/distortion stability across subsets.
5. Put a verified flat board at the actual blister feature plane. Capture a
   separate plane image and run existing `plane` with the accepted intrinsics.
   Review the numbered overlay and physically confirm origin/+X/+Y.
6. Capture a different validation image. Measure at least six independent
   controls, spread across the intended pick area and different from fit-grid
   points. Record `u,v,x_mm,y_mm`, instrument and uncertainty; do not derive
   expected mm from the homography.
7. Choose RMS/max mm acceptance limits from suction-cup size, mechanical
   repeatability and the total error budget. Run existing `validate`; accept
   only REAL `VALIDATED_BOARD_ONLY` with passed independent controls.
8. Repeat controls at actual blister height and across the full intended
   workspace. Only then configure the read-only BOARD workspace gate. A valid
   BOARD calibration still does not establish MACHINE/TCP.
9. With motion disabled, measure at least three non-collinear BOARD↔MACHINE
   points plus independent check points after HOME. Record axis sign, units,
   origin, revision and residuals. Separately measure TCP offset and Z
   approach/pick planes. Do not infer these from the checkerboard H.

## Data required from the PLC/Motion handoff

- approved MACHINE coordinate frame after HOME: origin, +X/+Y/+Z, units and
  transform revision
- XYZ actual-position semantics, word/type/scaling, atomicity, update period,
  timestamp/clock quality, HOME/ready/alarm states and travel/soft limits
- TCP definition and measured tool/suction offset, approach/pick/clearance Z,
  allowed XY/Z pick workspace and repeatability evidence
- Axis 4 actual encoder source, sign, count width/rollover, mm/count, epoch,
  atomic capture/timestamp, interpolation policy and measured belt/product slip
- identity-bound request/accepted/active/done/rejected/cancel lifecycle, queue
  capacity/backpressure and distinction between Mailbox receipt ACK and motion
  completion
- PLC-owned interlock, vacuum, conveyor-settled/flying-pick and fault recovery
  conditions; no address is inferred by Q3

## Offline validation

- New Pick Target tests: 7 PASS.
- Canonical focused suite: 9 PASS plus one expected OpenCV skip in project env;
  together with Pick Target, 16 PASS/1 skip in the 17-test invocation.
- Approved Vision environment: calibration 28 PASS, physical-control guards 11
  PASS, Vision Standalone 24 PASS, Pick Target 7 PASS.
- Dashboard: 97 PASS using direct Node invocation. `node --test` could not spawn
  its child under this Windows sandbox (`EPERM`); the same file ran directly.
- Calibration suites cover wrong resolution, missing validation, outside region,
  singular/nonfinite/horizon homography and synthetic-only validity. Synthetic
  fixtures do not establish real camera accuracy.

No hardware was opened. No PLC packet, write, Mailbox transaction, motion job,
production dispatch, model/ROI/tracker/queue-policy change, commit or reset was
performed.
