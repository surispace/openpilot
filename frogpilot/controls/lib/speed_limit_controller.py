#!/usr/bin/env python3
# PFEIFER - SLC - Modified by FrogAi for FrogPilot
import json
import requests

from concurrent.futures import ThreadPoolExecutor

from openpilot.common.conversions import Conversions as CV
from openpilot.common.realtime import DT_MDL
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.controls.lib.drive_helpers import LOW_SPEED_FLOOR_KPH, LOW_SPEED_FLOOR_MPH
from openpilot.selfdrive.navd.helpers import maxspeed_to_ms

from openpilot.frogpilot.common import frogpilot_variables

MAPBOX_REQUEST_INTERVAL = 5
MAPBOX_RETRY_DELAY = 10

SPEED_LIMIT_CONFIRMATION_TIMEOUT = 30

# Driver override via the +/- buttons.
# The buttons are handled by controlsd at 100 Hz, but this controller runs at
# model rate (20 Hz). Rather than sampling raw button events (which can be
# missed between frames), a driver adjustment is detected by watching the
# driver's set speed diverge from the speed this controller last commanded.
# controlsd holds the adjusted set speed briefly so the divergence is visible
# here (see VCruiseHelper.driver_adjust_hold).
OVERRIDE_LATCH_TIME = 1.0
OVERRIDE_LATCH_TOLERANCE = 0.15  # m/s, ~0.34 mph
OVERRIDE_ENGAGE_COOLDOWN = 0.1  # seconds after engagement (covers SET/RES init)
OVERRIDE_CONFIRMATION_COOLDOWN = 0.5  # seconds after accept/deny

OFFSET_MAP_IMPERIAL = [
  (25, "speed_limit_offset1"),   # 0-24 mph
  (35, "speed_limit_offset2"),   # 25-34
  (45, "speed_limit_offset3"),   # 35-44
  (55, "speed_limit_offset4"),   # 45-54
  (65, "speed_limit_offset5"),   # 55-64
  (75, "speed_limit_offset6"),   # 65-74
  (100, "speed_limit_offset7"),  # 75-99
]

OFFSET_MAP_METRIC = [
  (30, "speed_limit_offset1"),   # 0-29 km/h
  (50, "speed_limit_offset2"),   # 30-49
  (60, "speed_limit_offset3"),   # 50-59
  (80, "speed_limit_offset4"),   # 60-79
  (100, "speed_limit_offset5"),  # 80-99
  (120, "speed_limit_offset6"),  # 100-119
  (141, "speed_limit_offset7"),  # 120-140
]

class SpeedLimitController:
  def __init__(self, FrogPilotVCruise):
    self.frogpilot_planner = FrogPilotVCruise.frogpilot_planner

    self.experimental_mode = False
    self.experimental_mode_dismissed = False
    self.limit_missing = True
    self.mapbox_is_forward = False
    self.mapbox_request_failed = False
    self.mapbox_request_is_forward = False
    self.mapbox_speed_limit_held = False
    self.speed_limit_accepted = False

    self.denied_target = 0
    self.mapbox_next_retry = 0
    self.mapbox_request_way_id = 0
    self.mapbox_speed_limit = 0
    self.mapbox_way_id = 0
    self.map_speed_limit = 0
    self.next_speed_limit = 0
    self.overridden_speed = 0
    self.speed_limit_changed_timer = 0
    self.target = 0
    self.unconfirmed_speed_limit = 0
    self.current_speed_limit = 0

    # Driver override bookkeeping (see update_override)
    self.enable_cooldown = 0
    self.last_published_speed = 0
    self.override_cooldown = 0
    self.override_latch_timer = 0
    self.was_enabled = False

    self.mapbox_future = None
    self.mapbox_position = None

    self.previous_source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]
    self.source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]
    self.unconfirmed_source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]

    self.mapbox_access_token = frogpilot_variables.params.get("MapboxPublicKey", encoding="utf8")
    self.mapbox_requests = json.loads(frogpilot_variables.params.get("MapBoxRequests") or "{}")

    self.mapbox_executor = ThreadPoolExecutor(max_workers=1)
    self.mapbox_session = requests.Session()

    self.previous_target = frogpilot_variables.params.get_float("PreviousSpeedLimit")

  def close(self):
    self.mapbox_executor.submit(self.mapbox_session.close)
    self.mapbox_executor.shutdown(wait=False)

  def invalidate_mapbox(self):
    self.mapbox_is_forward = False
    self.mapbox_speed_limit_held = False

    self.mapbox_speed_limit = 0
    self.mapbox_way_id = 0

    self.mapbox_position = None

  def reset(self):
    self.experimental_mode = False
    self.experimental_mode_dismissed = False
    self.limit_missing = True

    self.denied_target = 0
    self.map_speed_limit = 0
    self.next_speed_limit = 0
    self.overridden_speed = 0
    self.speed_limit_changed_timer = 0
    self.target = 0
    self.unconfirmed_speed_limit = 0
    self.current_speed_limit = 0

    self.enable_cooldown = 0
    self.last_published_speed = 0
    self.override_cooldown = 0
    self.override_latch_timer = 0
    self.was_enabled = False

    self.source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]

    self.invalidate_mapbox()

  @property
  def offset(self):
    if self.frogpilot_toggles.is_metric:
      offset_map = OFFSET_MAP_METRIC
      displayed_speed_limit = round(self.target * CV.MS_TO_KPH)
    else:
      offset_map = OFFSET_MAP_IMPERIAL
      displayed_speed_limit = round(self.target * CV.MS_TO_MPH)

    return next((getattr(self.frogpilot_toggles, offset) for upper_bound, offset in offset_map if 0 < displayed_speed_limit < upper_bound), 0)

  @property
  def confirmation_threshold(self):
    # UI setting "Confirmation Diff Threshold" (0 = any change, else 5-unit steps).
    # The stored value is in displayed units; convert to m/s here.
    threshold = self.frogpilot_toggles.speed_limit_confirmation_threshold
    if self.frogpilot_toggles.is_metric:
      return threshold * CV.KPH_TO_MS
    return threshold * CV.MPH_TO_MS

  @property
  def low_speed_floor(self):
    if self.frogpilot_toggles.is_metric:
      return LOW_SPEED_FLOOR_KPH * CV.KPH_TO_MS
    return LOW_SPEED_FLOOR_MPH * CV.MPH_TO_MS

  @property
  def engage_tolerance(self):
    # One displayed unit; absorbs the integer rounding of the initialized SET
    # speed so SET at the limit is not mistaken for a manual override.
    if self.frogpilot_toggles.is_metric:
      return 1.0 * CV.KPH_TO_MS
    return 1.0 * CV.MPH_TO_MS

  def select_limit(self, limits):
    if self.frogpilot_toggles.speed_limit_priority_highest:
      desired_source = max(limits, key=limits.get, default=frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"])
    elif self.frogpilot_toggles.speed_limit_priority_lowest:
      desired_source = min(limits, key=limits.get, default=frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"])
    else:
      priorities = (
        self.frogpilot_toggles.speed_limit_priority1,
        self.frogpilot_toggles.speed_limit_priority2,
        self.frogpilot_toggles.speed_limit_priority3,
        self.frogpilot_toggles.speed_limit_priority4,
      )

      desired_source = next((source for source in priorities if source in limits), frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"])

    return desired_source, limits.get(desired_source, 0)

  def handle_experimental_mode_press(self, sm):
    if sm["controlsState"].experimentalMode:
      self.experimental_mode_dismissed = self.limit_missing

      frogpilot_variables.params.put_bool_nonblocking("ExperimentalMode", False)
    elif self.experimental_mode_dismissed:
      self.experimental_mode_dismissed = False
    else:
      frogpilot_variables.params.put_bool_nonblocking("ExperimentalMode", True)

  def handle_limit_change(self, desired_source, desired_target, sm):
    if not sm["controlsState"].enabled:
      # Disengaged: there is nobody to accept or deny, and SET/RES decide the
      # actual set speed on engagement. Apply the limit directly and keep no
      # confirmation state, so a pending/denied target can never survive into
      # the next engagement.

      self.denied_target = 0
      self.speed_limit_changed_timer = 0
      self.unconfirmed_speed_limit = 0

      self.source = desired_source
      self.target = desired_target
      return

    # A below-floor limit is recorded as the raw target/sign (source of truth)
    # without a confirmation prompt, but the auto-apply gate in
    # FrogPilotVCruise.update ignores it, so the car keeps its current speed.
    if 0 < desired_target < self.low_speed_floor:
      self.denied_target = 0
      self.speed_limit_changed_timer = 0
      self.unconfirmed_speed_limit = 0
      self.source = desired_source
      self.target = desired_target
      return

    if desired_source == frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"] or self.target == 0:
      confirmation_required = False
      reason = "no_target"
    elif self.overridden_speed > 0:
      confirmation_required = True
      reason = "override_active"
    elif abs(desired_target - self.target) > self.confirmation_threshold + 1e-3:
      confirmation_required = (
        self.frogpilot_toggles.speed_limit_confirmation_lower
        if desired_target < self.target
        else self.frogpilot_toggles.speed_limit_confirmation_higher
      )
      reason = "diff_over_threshold"
    else:
      confirmation_required = False
      reason = "diff_within_threshold"


    speed_limit_accepted = self.speed_limit_accepted
    speed_limit_accepted |= self.frogpilot_planner.accel_pressed and sm["carControl"].longActive

    if not confirmation_required:

      self.denied_target = 0

      self.source = desired_source
      self.target = desired_target

      if desired_source != frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"] and abs(desired_target - self.previous_target) >= 1:
        self.speed_limit_changed_timer = DT_MDL
      else:
        self.speed_limit_changed_timer = 0

      self.unconfirmed_speed_limit = 0
      return

    if abs(desired_target - self.unconfirmed_speed_limit) >= 1:

      self.source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]

      self.speed_limit_changed_timer = DT_MDL

      self.unconfirmed_source = desired_source
      self.unconfirmed_speed_limit = desired_target
      return

    self.speed_limit_changed_timer += DT_MDL

    if speed_limit_accepted:

      self.denied_target = 0
      self.overridden_speed = 0

      self.source = desired_source
      self.target = desired_target

      self.speed_limit_changed_timer = 0
      self.unconfirmed_speed_limit = 0

      # The same +/- buttons are used to accept, so suppress override latching
      # for a moment; otherwise the accept press would immediately re-arm the
      # override from the pre-accept cruise speed.
      self.override_cooldown = OVERRIDE_CONFIRMATION_COOLDOWN
      self.override_latch_timer = 0

    elif self.frogpilot_planner.decel_pressed or self.speed_limit_changed_timer >= SPEED_LIMIT_CONFIRMATION_TIMEOUT:

      self.denied_target = desired_target

      self.speed_limit_changed_timer = 0
      self.unconfirmed_speed_limit = 0

      self.override_cooldown = OVERRIDE_CONFIRMATION_COOLDOWN
      self.override_latch_timer = 0

  def update_limits(self, gps_position, map_match, now, time_validated, v_ego, sm):
    enabled = sm["controlsState"].enabled

    if not self.frogpilot_toggles.speed_limit_controller:
      self.overridden_speed = 0

    # The confirmation state machine only applies while engaged (+/- adjust or
    # accept/deny). While disengaged there is nobody to accept or deny, so drop
    # any pending/denied state and just track the current limit for the sign and
    # for the next SET/RES.
    if not enabled:
      self.denied_target = 0
      self.speed_limit_changed_timer = 0
      self.unconfirmed_speed_limit = 0

    self.update_map_speed_limit(map_match, v_ego)

    limits = {
      frogpilot_variables.SPEED_LIMIT_SOURCES["CAMERA"]: sm["frogpilotSignReading"].speedLimit if sm.alive["frogpilotSignReading"] else 0,
      frogpilot_variables.SPEED_LIMIT_SOURCES["DASHBOARD"]: sm["frogpilotCarState"].dashboardSpeedLimit,
      frogpilot_variables.SPEED_LIMIT_SOURCES["MAP_DATA"]: self.map_speed_limit,
      frogpilot_variables.SPEED_LIMIT_SOURCES["NAVIGATION"]: sm["frogpilotNavigation"].navigationSpeedLimit,
    }
    limits = {source: limit for source, limit in limits.items() if limit >= 1}

    # Feed the raw selected limit as the source of truth. The low-speed floor is
    # applied only at the auto-apply point (FrogPilotVCruise.update), so it does
    # not alter the selected limit here.
    desired_source, desired_target = self.select_limit(limits)
    raw_speed_limit = desired_target

    low_speed_floor = self.low_speed_floor
    low_limit_present = 0 < raw_speed_limit < low_speed_floor

    self.current_speed_limit = raw_speed_limit



    self.update_mapbox_speed_limit(gps_position, map_match, now, time_validated, v_ego, desired_target)

    mapbox_limit_available = self.mapbox_speed_limit >= low_speed_floor

    self.limit_missing = desired_target == 0 and (not mapbox_limit_available or self.mapbox_speed_limit_held)

    if self.frogpilot_planner.experimental_mode_pressed and not self.frogpilot_toggles.conditional_experimental_mode:
      self.handle_experimental_mode_press(sm)

    self.experimental_mode_dismissed &= self.limit_missing
    self.experimental_mode = self.limit_missing and not self.experimental_mode_dismissed and self.frogpilot_toggles.slc_fallback_experimental_mode

    if desired_target == 0:
      previous_limit_available = self.previous_target >= low_speed_floor and self.denied_target != self.previous_target

      if self.unconfirmed_speed_limit:
        desired_source, desired_target = self.unconfirmed_source, self.unconfirmed_speed_limit
      elif mapbox_limit_available:
        desired_source, desired_target = frogpilot_variables.SPEED_LIMIT_SOURCES["MAPBOX"], self.mapbox_speed_limit
      elif self.frogpilot_toggles.slc_fallback_previous_speed_limit and previous_limit_available:
        desired_source, desired_target = self.previous_source, self.previous_target

        if self.denied_target:
          self.source = desired_source
          self.target = desired_target

          self.speed_limit_changed_timer = 0

          self.current_speed_limit = desired_target
          return

    # Hold the last known limit on the sign instead of blanking it when no
    # limit is present for the current location. A real limit (raw or a
    # fallback) always replaces the held value.
    if desired_target > 0:
      self.current_speed_limit = desired_target
    elif self.previous_target >= low_speed_floor:
      self.current_speed_limit = self.previous_target
    else:
      self.current_speed_limit = 0

    if desired_target == 0:
      self.target = 0

      self.speed_limit_changed_timer = 0

      self.source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]
      return

    if self.unconfirmed_speed_limit or self.denied_target:
      self.source = frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"]

    if abs(desired_target - self.target) < 1:
      self.denied_target = 0
      self.unconfirmed_speed_limit = 0

      self.speed_limit_changed_timer = 0

      self.source = desired_source
      self.target = desired_target
    elif abs(desired_target - self.denied_target) < 1:
      if self.target == 0 and self.previous_target >= low_speed_floor:
        self.target = self.previous_target

      self.unconfirmed_speed_limit = 0

      self.speed_limit_changed_timer = 0
      return
    else:
      self.handle_limit_change(desired_source, desired_target, sm)

    # Only a usable (>= floor) target becomes the "previous limit" for the
    # fallback; a below-floor limit must not replace the last valid limit.
    if self.source != frogpilot_variables.SPEED_LIMIT_SOURCES["NONE"] and self.target >= low_speed_floor:
      self.previous_source = self.source

      if self.target != self.previous_target:
        self.previous_target = self.target

        frogpilot_variables.params.put_float_nonblocking("PreviousSpeedLimit", self.target)


  def update_mapbox_speed_limit(self, gps_position, map_match, now, time_validated, v_ego, desired_target):
    if not self.mapbox_access_token or not gps_position or not time_validated or not self.frogpilot_toggles.slc_mapbox_filler:
      self.invalidate_mapbox()
      return

    if self.mapbox_future is not None and self.mapbox_future.done():
      future = self.mapbox_future
      self.mapbox_future = None

      try:
        with future.result() as response:
          if response.status_code in (401, 403):
            self.mapbox_access_token = None
          elif response.status_code == 429:
            self.mapbox_next_retry = int(response.headers.get("X-Rate-Limit-Reset", 0))

          response.raise_for_status()
          if self.mapbox_position is not None:
            payload = response.json()
            tracepoint = payload["tracepoints"][-1]
            matching = payload["matchings"][tracepoint["matchings_index"]]
            maxspeed = matching["legs"][tracepoint["waypoint_index"] - 1]["annotation"]["maxspeed"][-1]

            if maxspeed.get("none") or maxspeed.get("unknown"):
              self.mapbox_speed_limit = 0
            else:
              self.mapbox_speed_limit = maxspeed_to_ms(maxspeed)

            self.mapbox_is_forward = self.mapbox_request_is_forward
            self.mapbox_request_failed = False
            self.mapbox_speed_limit_held = False

            self.mapbox_way_id = self.mapbox_request_way_id
      except (AttributeError, KeyError, IndexError, TypeError, ValueError, requests.RequestException):
        if self.mapbox_request_failed:
          self.mapbox_speed_limit = 0

        self.mapbox_is_forward = False
        self.mapbox_request_failed = True
        self.mapbox_speed_limit_held = True

        self.mapbox_way_id = 0

        self.mapbox_next_retry = max(self.mapbox_next_retry, now.timestamp() + MAPBOX_RETRY_DELAY)

      if not self.mapbox_access_token:
        cloudlog.warning("Mapbox request rejected: authorization failed")
        self.mapbox_position = None
        return

    is_forward = map_match.get("is_forward", False)
    way_id = map_match.get("way_id", 0)

    position = (gps_position["longitude"], gps_position["latitude"], int(now.timestamp()))

    if way_id and way_id == self.mapbox_way_id and is_forward == self.mapbox_is_forward:
      if position[2] - self.mapbox_position[2] >= MAPBOX_REQUEST_INTERVAL:
        self.mapbox_position = position
      return

    if desired_target != 0:
      self.invalidate_mapbox()
      return

    if way_id or self.mapbox_way_id:
      if self.mapbox_way_id and position[2] - self.mapbox_position[2] > MAPBOX_REQUEST_INTERVAL:
        self.mapbox_position = None

      self.mapbox_is_forward = False
      self.mapbox_speed_limit_held = True

      self.mapbox_way_id = 0

    if self.mapbox_future is not None:
      return

    if v_ego < 1 or now.timestamp() < self.mapbox_next_retry:
      self.mapbox_position = None
      return

    if self.mapbox_position is None:
      self.mapbox_position = position
      return

    if position[2] - self.mapbox_position[2] < MAPBOX_REQUEST_INTERVAL:
      return

    month = now.month
    year = now.year

    if self.mapbox_requests.get("month") == month and self.mapbox_requests.get("year", year) == year:
      request_count = self.mapbox_requests.get("total_requests", 0)
    else:
      request_count = 0

    if request_count >= frogpilot_variables.MAPBOX_MONTHLY_REQUEST_LIMIT:
      if "year" not in self.mapbox_requests:
        self.mapbox_requests["year"] = year
        frogpilot_variables.params.put_nonblocking("MapBoxRequests", json.dumps(self.mapbox_requests))

      self.invalidate_mapbox()
      return

    trace = (self.mapbox_position, position)

    self.mapbox_future = self.mapbox_executor.submit(
      self.mapbox_session.get,
      f"https://api.mapbox.com/matching/v5/mapbox/driving/{';'.join(f'{longitude:.6f},{latitude:.6f}' for longitude, latitude, _ in trace)}.json",
      params={
        "access_token": self.mapbox_access_token,
        "annotations": "maxspeed",
        "overview": "full",
        "radiuses": "10;10",
        "timestamps": ";".join(str(timestamp) for _, _, timestamp in trace),
      },
      timeout=10,
    )
    self.mapbox_request_is_forward = is_forward

    self.mapbox_position = position
    self.mapbox_request_way_id = way_id
    self.mapbox_requests = {"month": month, "total_requests": request_count + 1, "year": year}

    frogpilot_variables.params.put_nonblocking("MapBoxRequests", json.dumps(self.mapbox_requests))

  def update_map_speed_limit(self, map_match, v_ego):
    speed_limit_filler = self.frogpilot_planner.speed_limit_filler

    if not map_match:
      self.map_speed_limit = 0
      self.next_speed_limit = 0
      return

    if self.frogpilot_toggles.speed_limit_filler:
      self.map_speed_limit = speed_limit_filler.get_speed_limit((map_match["way_id"], map_match["is_forward"]), map_match["speed_limit"])
    else:
      self.map_speed_limit = map_match["speed_limit"]

    self.next_speed_limit = 0

    for upcoming_speed_limit in map_match["next_speed_limits"]:
      speed_limit = upcoming_speed_limit["speed_limit"]
      if self.frogpilot_toggles.speed_limit_filler:
        speed_limit = speed_limit_filler.get_speed_limit((upcoming_speed_limit["way_id"], upcoming_speed_limit["is_forward"]), speed_limit)

      if speed_limit <= 0 or speed_limit == self.map_speed_limit:
        continue

      self.next_speed_limit = speed_limit

      if self.next_speed_limit > (self.map_speed_limit or self.target or v_ego):
        lookahead = self.frogpilot_toggles.map_speed_lookahead_higher
      else:
        lookahead = self.frogpilot_toggles.map_speed_lookahead_lower

      if upcoming_speed_limit["distance"] < lookahead * v_ego:
        self.map_speed_limit = self.next_speed_limit
      break

  def update_override(self, v_cruise_cluster, v_ego_cluster, sm):
    speed_limit = self.target + self.offset

    enabled = sm["controlsState"].enabled

    self.enable_cooldown = max(0.0, self.enable_cooldown - DT_MDL)
    self.override_cooldown = max(0.0, self.override_cooldown - DT_MDL)
    self.override_latch_timer = max(0.0, self.override_latch_timer - DT_MDL)

    # A fresh engagement initializes the set speed via SET/RES. Adopt that
    # initialized set speed as the last commanded value so the jump from the
    # pre-engagement speed is not mistaken for a manual +/- adjustment, and
    # suppress latching only briefly while the value settles.
    if enabled and not self.was_enabled:
      self.last_published_speed = v_cruise_cluster
      self.enable_cooldown = OVERRIDE_ENGAGE_COOLDOWN
      self.override_latch_timer = 0

      # SET engages at the current limit plus offset, which equals the target,
      # so it keeps following the limit. RES restores the previous set speed
      # (and SET falls back to vehicle speed when no usable limit exists), so
      # that engaged speed differs from the target: hold it as an override so
      # the set-speed sync does not immediately pull it back to the limit.
      # Gate on a usable, displayed limit (not the fallback target or an
      # ignored below-floor limit): with no real limit the sign is 0 and a
      # SET-to-vehicle-speed is not an override. A RES restore is always an
      # override (even when the restored speed equals the limit) so the next
      # limit change prompts until accepted/denied.
      limit_speed = self.target + self.offset
      engage_res = (getattr(self.frogpilot_planner, "last_press_latch", 0) > 0 and
                    getattr(self.frogpilot_planner, "last_press_button", None) == "res")
      usable = self.target >= self.low_speed_floor and self.current_speed_limit >= self.low_speed_floor
      if usable and engage_res:
        self.overridden_speed = v_cruise_cluster
      elif usable and abs(v_cruise_cluster - limit_speed) > self.engage_tolerance:
        self.overridden_speed = v_cruise_cluster
      else:
        self.overridden_speed = 0

    self.was_enabled = enabled

    if not enabled or speed_limit <= 0:
      self.overridden_speed = 0
      self.override_latch_timer = 0
      return

    confirmation_pending = self.unconfirmed_speed_limit > 0 or self.speed_limit_changed_timer > 0

    if confirmation_pending:
      # Preserve the override while a confirmation is pending; the +/- buttons
      # are reserved for accept/deny.
      return

    gas_override = sm["carState"].gasPressed and v_ego_cluster > speed_limit

    # Detect a driver +/- adjustment. The cumulative press counters are used
    # instead of raw buttonEvents so a press is never missed between model-rate
    # updates. A press alone is not enough: SET/RES/accept/deny also press the
    # same buttons. The adjustment is confirmed only when the driver's set
    # speed diverges from the speed this controller last commanded, which
    # controlsd only allows to happen for a real adjustment (it holds the value
    # via driver_adjust_hold). The latch window is refreshed while the value
    # keeps diverging, so long presses and repeated presses are tracked.
    button_override = False
    if self.override_cooldown <= 0 and self.enable_cooldown <= 0:
      if self.frogpilot_planner.accel_pressed or self.frogpilot_planner.decel_pressed:
        self.override_latch_timer = OVERRIDE_LATCH_TIME

      if self.override_latch_timer > 0 and abs(v_cruise_cluster - self.last_published_speed) > OVERRIDE_LATCH_TOLERANCE:
        self.overridden_speed = v_cruise_cluster
        self.override_latch_timer = OVERRIDE_LATCH_TIME
        button_override = True

    if not button_override and gas_override:
      if self.frogpilot_toggles.speed_limit_controller_override_manual:
        self.overridden_speed = max(self.overridden_speed, v_ego_cluster)
        self.overridden_speed = min(self.overridden_speed, v_cruise_cluster)
      elif self.frogpilot_toggles.speed_limit_controller_override_set_speed:
        self.overridden_speed = v_cruise_cluster
      else:
        self.overridden_speed = 0


    # Do not clear overridden_speed here: it persists until accept/deny/timeout
    # (cleared in handle_limit_change on accept, or set to 0 on disengage/reset).
    # Keep self.source as the actual limit source while overridden so the UI
    # limit sign keeps rendering the selected limit (the override is separate).
