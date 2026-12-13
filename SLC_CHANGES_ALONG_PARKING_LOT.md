# SLC Changes Along with Parking Lot

### Driver Override During SLC Confirmation and Driver Override — IMPLEMENTED
**All cases applied only when Speed Limit Controller toggle is ON.**

---

#### 1 Cruise Not Engaged + Confirm Toggle OFF/ON - DEFAULT UI SHOWS

- Cruise not engaged, toggle OFF/ON, limit 55 → UI Sign: 55 MPH, Max/HUD: N/A, Banner: No.
   - Limit changes 55→70 → UI Sign: 70 MPH, Max/HUD: N/A, Banner: No.

**Behavior:** Cruise not engaged → no UI Max/HUD (cruise not set). Speed limit sign shows new limit immediately. No confirmation banner regardless of diff size. Applies regardless of toggle state.

---

#### 2 Cruise Not Engaged — SET engages to speed limit

- Cruise not engaged, limit 55 → UI Sign: 55 MPH, Max/HUD: N/A, Banner: No.
   - Press SET → Max/HUD: 55 MPH (cruise set to speed limit plus offset), Cruise engaged, Banner: No.
- Cruise not engaged, no speed limit (none available) → UI Sign: N/A, Max/HUD: N/A.
   - Press SET → Max/HUD: current vehicle speed (e.g. 45 MPH), Cruise engaged, Banner: No.
- Cruise not engaged, limit below the low-speed floor (e.g. 20 MPH imperial / 20 KM/H metric) → UI Sign: 20 MPH, Max/HUD: N/A.
   - Press SET → Max/HUD: current vehicle speed (e.g. 45 MPH), not the low limit, Cruise engaged, Banner: No.
- Cruise disengaged, limit 55 → Press SET → Max/HUD: 55 MPH (cruise set to speed limit plus offset), Cruise re-engaged, Banner: No.

**Behavior:** pressing SET sets cruise speed to the speed limit plus offset when Set Speed Limit toggle is enabled; if Set Speed Limit toggle is disabled, or no speed limit is available, cruise speed is set to current vehicle speed. Confirmation only applies while cruise is engaged; while disengaged the controller simply tracks the current limit, so SET uses the limit in effect now and no stale or pending target from before the disengagement can be re-applied.
**Low-speed floor:** a speed limit below 25 MPH (imperial) or 25 KM/H (metric) is recorded as the selected limit/sign (source of truth) but is not auto-applied as a cruise target — the car keeps its current set speed — and SET falls back to current vehicle speed. The UI sign still shows the limit; a limit exactly at the floor is used. The floor never limits the driver's own +/- set speed. The previous-limit fallback only stores usable (>= floor) limits.
**Override not marked:** SET pressed while cruise not engaged does NOT mark driver override active.

---

#### 3 Cruise Not Engaged — RES engages to prev max and marks override active

- Cruise never engaged → press RES → **Alert: "Press Set to Engage"** (resumeBlocked), cruise not engaged.
- Cruise previously engaged at 45 MPH, then disengaged (max preserved), current limit 55 → press RES → Max/HUD: 45 MPH (previous max restored), UI Sign: 55 MPH, Driver override: **Active**, Banner: No.
   - Limit changes 55→60 while override active → Banner: **Yes** (regardless of the confirm toggle). Max gated at 45.
      - `+` Accept → override cleared, Max/HUD: 60 MPH. Subsequent limit changes use the normal confirm-toggle behavior with the 10 MPH / 10 KM/H diff threshold.
      - `-` Deny → override stays active, Max/HUD: 45 MPH (held); later limit changes prompt again.
   - Further limit changes while the override is active and unanswered keep prompting regardless of diff size or toggle.
- Cruise previously at 45 MPH, disengaged, current limit still 45 → press RES → Max/HUD: 45 MPH, Driver override: **Active** (RES always marks an override, even when the restored max equals the limit), so a later limit change still prompts.

**Behavior:** RES restores the previous set speed (the preserved max) and marks driver override active, even when the confirm toggle is OFF and even when the restored speed equals the current limit. The restored speed is held (it does not snap to the current limit); the UI sign continues to show the actual limit. While this override is active, ANY speed limit change shows an accept/deny prompt regardless of diff size or toggle. Accept clears the override and sets the max to the new limit; from then on changes use the normal confirm-toggle behavior (≤10 MPH / ≤10 KM/H auto-applies, larger prompts when the toggle is ON). Deny keeps the overridden speed and the override active. If cruise was never set (no previous max), RES alerts "Press Set to Engage" and does not engage. SET, by contrast, uses the limit in effect now and does not mark an override.

---

#### 4 Cruise Engaged + Confirm Toggle OFF — No Driver Override

- Cruise engaged, toggle OFF, engage at limit 55 → UI Sign: 55 MPH, Max/HUD: 55 MPH, Banner: No.
   - Limit changes 55→70 (over 10 MPH) → UI Sign: 70 MPH, Max/HUD: 70 MPH (auto-applied), Banner: No.

**Behavior:** Toggle OFF → all changes auto-apply with no confirmation banner, regardless of diff size. UI Max follows the speed limit.

---

#### 5 Cruise Engaged + Confirm Toggle OFF — Driver Override Active (+/-)

- Driver presses `+` 5x → cruise 75 MPH (limit 55) → UI Sign: 55 MPH, Max/HUD: 75 MPH (driver override), Banner: No.
   - Limit changes 55→80 (over 10 MPH / 10 KM/H) while override active → UI Sign: 80 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes**.
      - `+` Accept → override cleared, Max/HUD: 80 MPH.
         - Limit changes 80→70 (10 MPH) → UI Sign: 70 MPH, Max/HUD: 70 MPH (auto-applied, toggle OFF).
      - `-` Deny → override stays, Max/HUD: 75 MPH (held).
         - Limit changes 80→70 (10 MPH) → UI Sign: 70 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes** (override active forces banner).
- Driver presses `-` while engaged at limit 30 → cruise 24 MPH → UI Sign: 30 MPH, Max/HUD: 24 MPH (override below the limit and below the 25 floor), Banner: No.

**Behavior:** Driver override via `+`/`-`: driver's set speed becomes an override that can exceed or drop below the speed limit (including below the low-speed floor). Override persists until accept/deny/timeout. Override active → ANY speed limit change triggers confirmation banner regardless of diff size or toggle state. Accept clears override and sets cruise to new limit. Deny keeps override active at override speed. The SET/RES initialization is adopted as the baseline set speed on engagement, so a `+`/`-` press shortly after engaging is recognized as an override instead of being reverted, while SET/RES itself is not mistaken for an override. Each `+`/`-` press steps immediately in display units (mph/kph) from the value shown, so `+` and `-` both move a full increment even when the synced set speed is off-grid (e.g. 72.4 kph for 45 mph) and the first press is never dropped.

---

#### 6 Cruise Engaged + Confirm Toggle ON — No Driver Override

- Cruise engaged, toggle ON, engage at limit 45 → UI Sign: 45 MPH, Max/HUD: 45 MPH, Banner: No.
   - Limit changes 45→50 (10 MPH or less, or 10 KM/H or less in metric) → UI Sign: 50 MPH, Max/HUD: 50 MPH (auto-applied), Banner: No.
   - Limit changes 50→70 (over 10 MPH / 10 KM/H) → UI Sign: 70 MPH, Max/HUD: 50 MPH (gated), Banner: **Yes**.
      - `+` Accept → Max/HUD: 70 MPH. Limit change during pending banner cancels banner; new limit auto-applies if ≤10 MPH (≤10 KM/H metric), otherwise shows confirmation banner again.
      - `-` Deny → Max/HUD: 50 MPH. Limit change during pending banner cancels banner; new limit auto-applies if ≤10 MPH (≤10 KM/H metric), otherwise shows confirmation banner again.

**Behavior:** Toggle ON → changes of 10 MPH or less (10 KM/H or less in metric) auto-apply with no banner; larger changes require confirmation prompt. During prompt, UI Max stays gated at old confirmed limit while speed limit sign shows new limit immediately. A new limit change while a confirmation banner is pending cancels the current banner; if the new diff is within the threshold it auto-applies, otherwise a new confirmation banner is shown. Accept applies new limit; Deny keeps old limit.

---

#### 7 Cruise Engaged + Confirm Toggle ON — Driver Override Active (+/-)

- Driver presses `+` 5x → cruise 75 MPH (limit 70) → UI Sign: 70 MPH, Max/HUD: 75 MPH (driver override), Banner: No.
   - Limit changes 70→80 (10 MPH / 10 KM/H) while override active → UI Sign: 80 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes** (override active forces banner).
      - `+` Accept → override cleared, Max/HUD: 80 MPH. Limit change during pending banner cancels banner; new limit auto-applies if within threshold (≤10 MPH / ≤10 KM/H), otherwise shows confirmation banner again.
      - `-` Deny → override stays, Max/HUD: 75 MPH (held). Limit change during pending banner forces a new confirmation banner regardless of diff size (override still active).
   - Waiting (no action) while override active → UI Sign: Latest limit, Max/HUD: Override speed (held), Banner: **Yes**.
      - `+` Accept → Max/HUD: New Limit.
      - `-` Deny → Max/HUD: Override Held.
   - Timeout (30s) while override active → UI Sign: Latest limit, Max/HUD: Override speed (held), Banner: **Yes → Deny**.
      - Timeout → Deny → Max/HUD: Override speed (held).

**Behavior:** Driver override via `+`/`-`: driver's set speed becomes an override that can exceed or drop below the speed limit (including below the low-speed floor). Override active → ANY speed limit change triggers confirmation banner regardless of diff size or confirm toggle state. A new limit change while a confirmation banner is pending forces a new confirmation banner regardless of diff size (override remains active). Accept clears override and sets cruise to new limit. Deny keeps override active at override speed. Timeout (30s) → same as deny → override stays active.

---

#### 8 Cruise Engaged + Cancel / Brake Pedal Disengage

- Cruise engaged at 65 MPH with override active at 75 MPH → press Cancel or brake → Cruise disengaged.
   - driver override reset to False.
   - cruise max preserved at the overridden speed (75 MPH), kept for RES restore.
   - Max/HUD: N/A (cruise not set).
- After the disengage above → press RES → Max/HUD: 75 MPH (the preserved overridden set speed is restored), Cruise re-engaged, Banner: No. SLC then continues to follow the confirmed speed limit as usual.

**Behavior:** Cancel/brake disengages cruise (existing openpilot behavior). The driver override flag is reset, but the current set speed (the overridden speed) is stored and preserved so RES restores it.

---

### Summary Rules

1. **Driver override via `+`/`-` buttons**: While engaged, `+`/`-` adjust the set speed (becoming an override that can exceed or drop below the speed limit, including below the low-speed floor), or accept/deny only when a confirmation is actually pending. A mere "speed limit changed" alert does not consume the buttons. Override persists until accept/deny/timeout.
2. **Banner trigger when override active**: ANY speed limit change triggers confirmation banner (regardless of diff size or confirm toggle state).
3. **Banner trigger when no override**: Confirmation only when toggle ON **and** diff > 10 MPH (imperial) / 10 KM/H (metric); otherwise auto-applies.
4. **Accept**: Driver override cleared, cruise set to new limit.
5. **Deny**: Driver override stays active, cruise stays at override speed.
6. **Timeout (30s)**: Same as deny → override stays active.
7. **SET (SLC ON)**: Sets cruise to speed limit plus offset. If no speed limit available, sets to current vehicle speed. A speed limit below 25 MPH (imperial) / 25 KM/H (metric) is recorded as the raw limit/sign but is not auto-applied as a cruise target — the car keeps its current set speed — and SET falls back to current vehicle speed; the sign still shows the limit. Confirmation only applies while engaged; while disengaged the controller tracks the limit directly, so SET uses the limit in effect now and is never treated as a deny.
8. **RES**: Restores the previous cruise set speed (the preserved max) and marks driver override active, even with the confirm toggle OFF and even when the restored speed equals the limit; holds it rather than snapping to the limit. While active, ANY limit change prompts accept/deny regardless of toggle; accept clears the override and resumes the normal confirm-toggle behavior (≤10 MPH / ≤10 KM/H auto, larger prompts when ON); deny keeps the override active. If cruise was never set, alerts "Press Set to Engage".
9. **Engagement latch**: The SET/RES initialization is adopted as the baseline set speed, so pressing `+`/`-` right after engaging is recognized as an override, while SET/RES itself is never mistaken for one.
10. **Cancel/Brake**: Disengages cruise, resets driver override flag. The current set speed (the overridden speed, if an override was active) is preserved for RES.

---

### Verification Approach (Simulation)

The override logic spans two loops running at different rates: the cruise/set-speed handling at 100 Hz and the speed-limit controller at model rate (20 Hz). Timing races between those loops were the main source of the intermittent behavior, so the changes were validated with two deterministic harnesses that drive the **actual modules** (not re-implementations) through the scenarios above.

1. **Speed Limit Controller harness.** Loads the real controller source and advances a frame-by-frame clock: a 100 Hz loop applies SET/RES, handles `+`/`-` presses (including the brief hold that lets the controller observe a change) and re-syncs the set speed; a 20 Hz loop runs limit selection, confirmation, and override detection. It models limit changes, button presses/releases, accept/deny, waiting, timeout, disengage, and the low-speed floor in both units. Result: **54/54 checks passed**, covering sections 1 and 4–8, including the below-limit override and the below-floor record-but-do-not-apply behavior.

2. **SET/RES harness.** Loads the real cruise helper and exercises the actual initialization routine for SET and RES, including the low-speed-floor fallback and restored-speed behavior. Result: **10/10 checks passed**, covering sections 2 and 3.

Both harnesses assert the observable outcomes from the scenarios: the UI sign value, the HUD/UI max (commanded set speed), whether a confirmation banner is active, whether the override is held or cleared, and the speed restored after re-engage. Because they run the real code against a deterministic clock, each passing scenario is reproducible rather than dependent on wall-clock timing.

Limitation: this verifies logic and inter-process timing behavior, not on-road longitudinal response or vehicle-specific button timing. A short bench/on-road pass is still recommended to confirm the three tunable timing windows (the brief set-speed hold and the two override cooldown windows).

---

### Route Analysis Notes

Findings from the captured drive (`6c4a3bea`), used to drive this round of fixes:

- **UI sign vs set speed:** `frogpilotPlan.slcSpeedLimit` (the sign) stays at the actual limit while an override is active; the restored/overridden set speed is published separately as `frogpilotPlan.slcOverriddenSpeed` and `frogpilotPlan.vCruise`. Example after RES restored a 40 mph set speed with a 55 mph limit: the route shows `sign=24.587` (55 mph) and `ov=17.778` (40 mph). So the SLC data keeps the sign correct. The sign value is the actual selected road limit (`raw_speed_limit`), independent of the low-speed floor (the floor only gates the auto-apply, not the selected limit/target). The override no longer clears `slcSpeedLimitSource` (it keeps the real limit source) so a source-gated HUD keeps drawing the sign; that clear was added in `d6494137dd` and has been removed. If the on-road HUD still draws the override in/near the limit sign, that is a HUD rendering issue (the on-road HUD is a prebuilt binary whose source is not in this repository).
- **First +/- press dropped / + and - asymmetric:** the set speed is stored from `plan_v * 3.6` (e.g. 72.4 kph = 45 mph). The kph-grid snap made `-` move only ~0.4 kph (below the 0.15 m/s override latch tolerance) while `+` jumped a full step, so `-` looked like a no-op until it happened to start from an aligned value, and the sync reset it between presses. Fixed by stepping in display units (mph/kph), anchored on the displayed integer, so both `+` and `-` move a full increment from the shown value (45→40/50, 60→55/65, 40→35/45 I; 60→55/65, 55→50/60 metric).
- **No-limit / below-floor SET false override:** with the previous-limit fallback active, the fallback target (`target > 0` while the sign is `0`) made a SET-to-vehicle-speed look like an override, so the overridden speed (e.g. 25) was published and could appear in the limit sign. Fixed by only treating an engagement as an override when a usable, displayed limit exists (`target >= low speed floor` and the sign `current_speed_limit >= low speed floor`). SET with no limit or with a below-floor limit now stays `overridden_speed = 0`.
- **Speed dips while overridden:** `frogpilotPlan.vCruise` dropping below the held override through a turn is the Curve Speed Controller (`csc_ctrl=1`), not the Speed Limit Controller.

---

### Verification Commands

The harnesses are local validation scripts (not committed to the repository). They were run with:

```sh
cd /tmp/kilo && python3 slc_sim.py
cd /tmp/kilo && python3 set_res_test.py
```

Expected output:

```text
=== SLC harness ===
Summary: 54 / 54 passed
=== SET/RES harness (real VCruiseHelper) ===
Summary: 10 / 10 passed
```
