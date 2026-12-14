"""No hardware controller. Compare first walk targets on measured static frames."""
import json,sys,math,time
import numpy as np
from ahrs.common.quaternion import Quaternion
from pathlib import Path
from constants import WALK_AGENTS, MOTOR_TO_ID, IMU_MOUNT_QUAT, MOTOR_SIGN
from moves.walk import WalkMove
from moves.move import MotorCommand
from observer import Observation

def replay(frames,agent):
    walk=WalkMove(controller=None,agent_path='src/agents/'+agent)
    rotation=Quaternion(IMU_MOUNT_QUAT).to_DCM().T
    times=[];diff=[]; elapsed=[]
    for f in frames:
        obs=Observation()
        obs.user_input.active_moves={'walk'}
        obs.user_input.velocity=dict(vx=0.,vy=0.,vtheta=0.)
        st=obs.robot_state
        assert not f['errors'] and len(f['motors'])==20
        assert all(m['torque']==1 and not m['status'] for m in f['motors'])
        assert all(MOTOR_TO_ID[n]==i+1 for i,n in enumerate(f['names']))
        # /live angles are already transformed into joint coordinates.
        if Path('/etc/xiaoxiaobai-motor-signs.json').is_file():
            assert all(MOTOR_SIGN[n]==f['sign'][i] for i,n in enumerate(f['names']))
        st.motor_positions={f['names'][m['id']-1]:math.radians(m['deg']) for m in f['motors']}
        st.motor_velocities=dict.fromkeys(st.motor_positions,0.)
        st.supply_voltage=float(np.median([m['volt'] for m in f['motors']]))
        acc=np.array(f['imu']['acc'])
        st.gyro=(rotation@np.radians(f['imu']['gyro'])).tolist()
        st.projected_gravity=(-acc/np.linalg.norm(acc)).tolist()
        walk._last_action=[0.]*len(walk._last_action)
        walk._last_t=None
        st.time_s=0.
        cmd=MotorCommand()
        walk.on_start(obs,cmd)
        st.time_s=.02
        start=time.perf_counter()
        walk.step(obs,cmd)
        elapsed.append(1000*(time.perf_counter()-start))
        times.append(f['t'])
        diff.append([math.degrees(cmd.target_angles[n]-st.motor_positions[n]) for n in f['names'][:18]])
    d=np.array(diff)
    assert np.isfinite(d).all()
    idx=np.unravel_index(np.abs(d).argmax(),d.shape)
    print(agent,len(d),'frames. Sample median ms',round(np.median(np.diff(times))*1000,2),'inference p95 ms',round(np.percentile(elapsed,95),2),'max first target delta deg',round(d[idx],2),'ID',idx[1]+1)
    print('mean deltas by ID 1-18',np.round(d.mean(axis=0),2).tolist())
if __name__=='__main__':
    frames=json.load(open(sys.argv[1]))
    for _,agent in WALK_AGENTS: replay(frames,agent)
