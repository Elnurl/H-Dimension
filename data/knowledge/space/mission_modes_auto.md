# Mission Modes (auto-exported from STDMS tab FSM)

Generated for RAG space store. Do not edit by hand — Rebuild Knowledge refreshes this file.

# Tab: Solar Array Monitorng On This Data C:\Users\Elnu — Mission Modes
- tab_id: `4442bd02-b767-448b-b880-401c8c65e99d`
- current_mission_mode: **nominal**

## nominal (threshold_scale: 1)
- Normal operations
- All deviations against base thresholds are anomalies

## eclipse (threshold_scale: 1.5)
- Eclipse — thermal swings expected
- TCS WARNING / thermal swing → mode-normal (expected in eclipse)
- Solar panel / battery telemetry deviation may be expected

## maneuver (threshold_scale: 2)
- Maneuver — vibration / transient spikes expected
- ADCS / vibration transients → often mode-normal

## safe_mode (threshold_scale: 0.5)
- Safe mode — tighter sensitivity
- Tighter sensitivity (scale < 1); escalate warnings faster

---

# Tab: Based On This Document Create — Mission Modes
- tab_id: `6311ea51-5f8c-40e8-87c0-520806390b52`
- current_mission_mode: **nominal**

## nominal (threshold_scale: 1)
- Normal operations
- All deviations against base thresholds are anomalies

## eclipse (threshold_scale: 1.5)
- Eclipse — thermal swings expected
- TCS WARNING / thermal swing → mode-normal (expected in eclipse)
- Solar panel / battery telemetry deviation may be expected

## maneuver (threshold_scale: 2)
- Maneuver — vibration / transient spikes expected
- ADCS / vibration transients → often mode-normal

## safe_mode (threshold_scale: 0.5)
- Safe mode — tighter sensitivity
- Tighter sensitivity (scale < 1); escalate warnings faster

---

# Tab: Test Mintoring — Mission Modes
- tab_id: `048ea8bd-577c-439e-b82b-5551dffe5160`
- current_mission_mode: **nominal**

## nominal (threshold_scale: 1)
- Normal operations
- All deviations against base thresholds are anomalies

## eclipse (threshold_scale: 1.5)
- Eclipse — thermal swings expected
- TCS WARNING / thermal swing → mode-normal (expected in eclipse)
- Solar panel / battery telemetry deviation may be expected

## maneuver (threshold_scale: 2)
- Maneuver — vibration / transient spikes expected
- ADCS / vibration transients → often mode-normal

## safe_mode (threshold_scale: 0.5)
- Safe mode — tighter sensitivity
- Tighter sensitivity (scale < 1); escalate warnings faster

---
