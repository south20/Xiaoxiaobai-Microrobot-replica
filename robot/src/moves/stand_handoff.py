"""Experimental stand-to-walk handoff. Angles in radians, times in seconds.

For offline evaluation only. The rate and error limits are test parameters,
not qualified servo limits. Do not use on transitions from other moves.
"""
import math

from constants import NEUTRAL_POSE, OBSERVATION_DOF_ORDER
from moves.walk import WalkMove


class HandoffError(RuntimeError):
    pass


def check_pose(q):
    if q.keys() != NEUTRAL_POSE.keys() or not all(map(math.isfinite, q.values())):
        raise HandoffError("incomplete or nonfinite pose")


def distance(a, b):
    return max(abs(a[k] - b[k]) for k in a)


class StandHandoff:
    def __init__(self, measured, now):
        check_pose(measured)
        if not math.isfinite(now) or distance(measured, NEUTRAL_POSE) > math.radians(4):
            raise HandoffError("not at calibrated stand")
        self.start = dict(measured)
        self.last = dict(measured)
        self.time = self.begin = now
        self.elapsed = 0.0
        self.stalls = {}
        self.done = False

    def advance(self, measured, target, now):
        check_pose(measured)
        check_pose(target)
        target = {k: float(q) for k, q in target.items()}
        dt = now - self.time
        if not 0 < dt <= .1 or (not self.done and now - self.begin > 3.0):
            raise HandoffError("stale sample or handoff timeout")
        if distance(measured, self.last) > math.radians(6):
            raise HandoffError("joint tracking lost")
        # Never make up missed frames with a bigger position step.
        dt = min(dt, .02)
        self.elapsed += dt
        self.time = now
        u = 1.0 if self.elapsed >= 1.2 - 1e-9 else self.elapsed / 1.2
        weight = u**3 * (10 - 15*u + 6*u*u)
        limit = math.radians(35) * dt
        out = {}
        lead = math.radians(4)
        for k, q in self.start.items():
            desired = target[k] if u == 1 else q + (target[k] - q) * weight
            # Cap the lead relative to encoder feedback even after the blend.
            err = desired - measured[k]
            if abs(err) > lead:
                desired = measured[k] + math.copysign(lead,err)
            if abs(self.last[k] - measured[k]) >= math.radians(3.5):
                since, origin = self.stalls.setdefault(k, (now, measured[k]))
                if abs(measured[k] - origin) > math.radians(.3):
                    self.stalls.pop(k)
                elif now - since >= .4:
                    raise HandoffError(f"stalled joint: {k}")
            else:
                self.stalls.pop(k, None)
            delta = desired - self.last[k]
            out[k] = desired if abs(delta) <= limit else self.last[k] + math.copysign(limit, delta)
        if distance(measured, out) > lead + 1e-8:
            raise HandoffError("feedback and rate limits incompatible")
        self.last = out.copy()
        # Only the blend ends. Keep both bounds throughout the preview.
        self.done = u == 1
        return out


class StandWalkPreview(WalkMove):
    """Exercise the actual walk model without attaching a hardware controller."""
    head_idle = False

    def __init__(self):
        super().__init__(controller=None)
        self.transition = None

    def on_start(self, obs, command):
        state = obs.robot_state
        self.transition = StandHandoff(state.motor_positions, state.time_s)
        self._last_action = [0.0] * len(self._last_action)
        self._last_t = None
        self._phase_step = 0.0
        self._stroke_rate = 1.0
        super().on_start(obs, command)
        command.target_angles = self.transition.start.copy()

    def command_velocity(self, obs):
        if not self.transition.done:
            return (0.0, 0.0, 0.0)
        return super().command_velocity(obs)

    def step(self, obs, command):
        state = obs.robot_state
        if obs.user_input.active_moves != {"walk"}:
            raise HandoffError("stand handoff requires exclusive walk")
        gravity = state.projected_gravity
        if len(gravity) != 3 or not all(map(math.isfinite, gravity)) or gravity[2] > self._projected_gravity_z_threshold:
            raise HandoffError("invalid or fallen posture")
        super().step(obs, command)
        self.raw_target = command.target_angles.copy()
        command.target_angles = self.transition.advance(state.motor_positions, command.target_angles, state.time_s)
        # Feed back the action actually delivered, not the unclipped proposal.
        self._last_action = [(command.target_angles[k] - self._default_pose[k]) / self.action_scale
                                 for k in OBSERVATION_DOF_ORDER]
