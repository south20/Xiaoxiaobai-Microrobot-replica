"""Headless MuJoCo test, no robot IO."""
from debug.headless_deploy_check import MuJoCoController, trunk_projected_gravity
from moves.stand_handoff import StandWalkPreview, HandoffError, distance
from moves.move import MotorCommand
from constants import MOTOR_TO_ID, NEUTRAL_POSE, KP_DEFAULT, KP_RL
from observer import Observer, Observation
from input.input_source import UserInput
import math, tempfile
from pathlib import Path


def run(index, delayed, walking_gain):
    xml = Path("src/model/mjcf/scene.xml")
    weld = '<equality><weld body1="trunk" relpose="0 0 -0.30 1 0 0 0"/></equality>'
    with tempfile.NamedTemporaryFile(mode="w",suffix=".xml",dir=xml.parent) as tmp:
        tmp.write(xml.read_text().replace("</mujoco>",weld+"</mujoco>"))
        tmp.flush()
        sim = MuJoCoController(tmp.name, initial_pose=NEUTRAL_POSE, root_z=.30,
                           use_bam=True, delay_act_steps=2*delayed, delay_vel_ticks=delayed,
                           delay_gyro_ticks=3*delayed, delay_quat_ticks=4*delayed)
    observer = Observer(sim)
    for _ in range(15):
        observer.read_state(.02)
        sim.sync_write_goal_position([MOTOR_TO_ID[k] for k in NEUTRAL_POSE], list(NEUTRAL_POSE.values()))
    walk = StandWalkPreview()
    if walking_gain == 'walk':
        walk._controller = sim
    prior = NEUTRAL_POSE
    peak = 0
    done = None
    speed = 0.0
    lag = 0.0
    for i in range(250):
        st = observer.read_state(.02)
        st.time_s = i*.02
        obs = Observation(st, UserInput(active_moves={'walk'}, walk_agent=index,
                                      velocity=dict(vx=.05 if i < 160 else 0.,vy=0.,vtheta=0.)))
        if isinstance(walking_gain, int):
            u = min(1., i / 60)
            gain = round(KP_DEFAULT + (walking_gain - KP_DEFAULT) * u*u*(3-2*u))
            sim.sync_write_kp(list(MOTOR_TO_ID.values()), [gain]*len(MOTOR_TO_ID))
        command = MotorCommand()
        try:
            if i == 0:
                walk.on_start(obs, command)
            else:
                walk.step(obs, command)
        except HandoffError as exc:
            return i, str(exc), peak
        q = command.target_angles
        peak = max(peak, math.degrees(distance(q, prior)))
        lag = max(lag, math.degrees(distance(q, st.motor_positions)))
        speed = max(speed, walk.policy_velocity[0])
        if done is None:
            assert speed == 0.
            if walk.transition.done:
                done = i
        sim.sync_write_goal_position([MOTOR_TO_ID[k] for k in q], list(q.values()))
        prior = q
        if trunk_projected_gravity(sim._model,sim._data)[2] > -.5 or sim._data.qpos[2] < .10:
            return i, 'fell', peak
    assert done and peak <= .700001 and lag <= 4.000001
    assert abs(speed-.05) < 1e-5 and abs(walk.policy_velocity[0]) < 1e-5
    return done, 'completed', peak, lag, speed, walk.policy_velocity[0]


if __name__ == '__main__':
    for index in [0,1]:
        for delay in [0,1]:
            for walking_gain in ['stand', 'walk', KP_RL, 200, 250, 300, 350]:
                result = run(index,delay,walking_gain)
                print(index+1,delay,walking_gain,result)
                if walking_gain == 'stand':
                    assert result[1] == 'completed'
