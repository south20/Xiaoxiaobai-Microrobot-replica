"""Offline only. PYTHONPATH=src python src/debug/check_stand_handoff.py samples.json"""
import csv
import json
import math
import sys
from pathlib import Path


def guard(event, args):
    if event == 'open' and str(args[0]).startswith(('/dev/tty', '/dev/i2c', '/dev/serial')):
        raise PermissionError('No device access in replay')


sys.addaudithook(guard)
import onnxruntime as ort
from constants import NEUTRAL_POSE
from moves.move import MotorCommand
from moves.stand_handoff import HandoffError, StandHandoff, StandWalkPreview, distance
from observer import Observation


def observe(row, index):
    obs = Observation()
    obs.user_input.active_moves = {'walk'}
    obs.user_input.walk_agent = index
    state = obs.robot_state
    state.motor_positions = {row['names'][m['id']-1]: math.radians(m['deg']) for m in row['motors']}
    state.motor_velocities = dict.fromkeys(NEUTRAL_POSE, 0.)
    acc = row['imu']['acc']
    state.projected_gravity = [-v / math.hypot(*acc) for v in acc]
    state.gyro = list(map(math.radians, row['imu']['gyro']))
    state.supply_voltage = 7.2
    return obs


def test_reject():
    q = NEUTRAL_POSE.copy()
    key = next(iter(q))
    for bad in [{}, {**q,key:math.nan}, {**q,key:math.radians(106)}]:
        try:
            StandHandoff(bad, 0.)
        except HandoffError:
            continue
        raise AssertionError('invalid start accepted')
    for t, actual, target in [(.12,q,q),(.02,{**q,key:.3},q),(.02,q,{**q,key:math.nan})]:
        try:
            StandHandoff(q,0).advance(actual,target,t)
        except HandoffError:
            continue
        raise AssertionError('invalid tick accepted')


def check(samples, index, out):
    model = StandWalkPreview()
    raw_peaks, steps, ends = [], [], []
    for row in samples:
        obs = observe(row,index)
        q = obs.robot_state.motor_positions
        cmd = MotorCommand()
        model.on_start(obs,cmd)
        assert cmd.target_angles == q
        obs.robot_state.time_s = .02
        cmd = MotorCommand()
        model.step(obs,cmd)
        raw = model.raw_target
        raw_peaks.append(math.degrees(distance(q,raw)))
        steps.append(math.degrees(distance(q,cmd.target_angles)))
        # Fixed target with ideal tracking isolates the interpolation and its endpoints.
        ramp = StandHandoff(q,0)
        peak = 0.
        for i in range(1,151):
            v = ramp.advance(q,raw,i*.02)
            peak = max(peak,math.degrees(distance(q,v)))
            q = v
            if ramp.done:
                break
        assert ramp.done and distance(q,raw)<1e-7 and peak <= .700001
        ends.append(i)
        out.writerow([index+1,row['t'],raw_peaks[-1],steps[-1],peak,i])
    print('MODEL',index+1,'samples',len(samples),'peak raw / first step',max(raw_peaks),max(steps),'fixed ticks',max(ends))
    for mode in ['static','ideal']:
        obs = observe(samples[0],index)
        obs.user_input.velocity['vx'] = .05
        model.on_start(obs,MotorCommand())
        peak = 0.
        for i in range(1,151):
            state = obs.robot_state
            state.time_s = .02*i
            cmd = MotorCommand()
            before = model.transition.last
            try:
                model.step(obs,cmd)
            except HandoffError as exc:
                assert mode == 'static' and 'stalled' in str(exc)
                print(mode,i,str(exc))
                break
            assert model.policy_velocity[0] == 0
            peak = max(peak,math.degrees(distance(before,cmd.target_angles)))
            assert peak <= .700001
            if mode == 'ideal':
                state.motor_positions = cmd.target_angles.copy()
            if model.transition.done:
                print(mode,'blend finished',i,'peak',peak)
                assert mode != 'static'
                break
        else:
            raise AssertionError('timeout')


if __name__ == '__main__':
    test_reject()
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    factory = ort.InferenceSession
    ort.InferenceSession = lambda path: factory(path,sess_options=options)
    samples = json.loads(Path(sys.argv[1]).read_text())
    with Path(sys.argv[2]).open('w') as handle:
        writer = csv.writer(handle)
        writer.writerow('model t raw_deg first_deg fixed_peak_deg fixed_ticks'.split())
        for index in (0,1):
            check(samples,index,writer)
