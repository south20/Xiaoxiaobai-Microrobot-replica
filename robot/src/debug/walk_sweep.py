"""MuJoCo only. Run from xiaoxiaobai with PYTHONPATH=src. No hardware transport."""
import csv
from pathlib import Path
import sys
import numpy as np
import mujoco
from debug.headless_deploy_check import (DEFAULT_MJCF, root_z_on_ground, trunk_projected_gravity,
    MuJoCoController, WalkMove, MotorCommand, Observer, Observation, UserInput)
from constants import MOTOR_TO_ID, NEUTRAL_POSE, WALK_AGENTS

def trial(agent, speed, delayed):
    model = mujoco.MjModel.from_xml_path(str(DEFAULT_MJCF))
    data = mujoco.MjData(model)
    for n,q in NEUTRAL_POSE.items():
        if mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,n)>=0:
            data.joint(n).qpos[0]=q
    ctrl=MuJoCoController(str(DEFAULT_MJCF),initial_pose=dict(NEUTRAL_POSE),
        root_z=root_z_on_ground(model,data)+.002,use_bam=True,delay_act_steps=2,
        delay_vel_ticks=delayed,delay_gyro_ticks=3*delayed,delay_quat_ticks=4*delayed)
    model,data=ctrl._model,ctrl._data
    obs=Observer(ctrl)
    walk=WalkMove(controller=ctrl,agent_path='src/agents/'+agent)
    floor=model.geom('floor').id
    feet=[model.geom(n+'_foot_collision').id for n in ('left','right')]
    pos=[]; air=[]; fall=None; max_goal=0
    for k in range(650):
        state=obs.read_state(.02)
        state.time_s=k*.02
        state.supply_voltage=7.2
        vx=speed if 150<=k<550 else 0.
        inputs=UserInput(active_moves={'walk'},velocity=dict(vx=vx,vy=0.,vtheta=0.))
        cmd=MotorCommand()
        frame=Observation(robot_state=state,user_input=inputs)
        if k==0: walk.on_start(frame,cmd)
        else: walk.step(frame,cmd)
        max_goal=max(max_goal,max(abs(q) for q in cmd.target_angles.values()))
        ctrl.sync_write_goal_position([MOTOR_TO_ID[n] for n in cmd.target_angles],list(cmd.target_angles.values()))
        pos.append(data.qpos[:3].copy())
        touches={int(g) for c in data.contact if floor in c.geom for g in c.geom}
        air.append(all(i not in touches for i in feet))
        if fall is None and (trunk_projected_gravity(model,data)[2]>-.5 or data.qpos[2]<.10):
            fall=round((k+1)*.02,2)
    p=np.array(pos)
    dx,dy=p[549,:2]-p[149,:2]
    return [agent,delayed,speed,round(dx,4),round(dy,4),round(dx/8,4),
            round(float(np.linalg.norm(p[-1,:2]-p[-26,:2]))/.5,4),sum(air[150:550]),
            round(float(np.degrees(max_goal)),1),fall if fall is not None else 'none']

if __name__=='__main__':
    with Path(sys.argv[1]).open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('agent,delayed_sensors,vx_cmd,dx_m,dy_m,forward_mps,last_half_s_speed,no_foot_contact_frames,max_abs_goal_deg,fall_s'.split(','))
        for delay in (0,1):
            for _,name in WALK_AGENTS:
                for speed in (0,.05,.10,.15,.25,.4,.5):
                    row=trial(name,speed,delay)
                    print(row,flush=True)
                    writer.writerow(row)
                    f.flush()
