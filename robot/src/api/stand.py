"""Narrow loopback bridge. Never start the general motion scheduler."""
import hashlib, hmac
import http.client
import json
from pathlib import Path
from api.protocol import ApiError, CommonState, Reason

MARK=Path('/run/xxb-monitor/stand.active')

def call(method,path,payload=None,timeout=.55,paired=False):
    conn=http.client.HTTPConnection('127.0.0.1',8010,timeout=timeout)
    try:
        conn.request(method,path,json.dumps(payload) if payload is not None else None,
                     {'Host':'127.0.0.1:18010','Origin':'http://127.0.0.1:18010',
                      'X-XXB':'paired' if paired else 'release' if path=='/release' else 'bench','Content-Type':'application/json'})
        res=conn.getresponse()
        data=res.read()
        if res.status>=400: raise ValueError('rejected')
        return json.loads(data) if data else {}
    finally:
        conn.close()

def request(req,body):
    if body.get('op') in ('inspect','latch','pulse'):
        secret=body.get('auth')
        digest=Path('/etc/xxb-stand.sha256')
        if (not req.client or req.host.lower()!='radxa-zero3.local:8000'
                or req.origin.lower()!='http://radxa-zero3.local:8000'
                or not isinstance(secret,str) or len(secret)!=64 or not digest.is_file()
                or not hmac.compare_digest(hashlib.sha256(secret.encode()).hexdigest(),digest.read_text().strip())):
            raise ApiError('请先在此浏览器完成站立配对',CommonState.INVALID,Reason.ACTION,403)
        try:
            if body['op']=='inspect':
                d=call('GET','/live',paired=True)
                d['bench'].pop('key',None)
                return d
            job={k:body.get(k) for k in ('id','key','stamp')}
            return call('POST','/paired',dict(job,action=body['op']),paired=True)
        except (OSError,ValueError,http.client.HTTPException):
            raise ApiError('站立请求已结束或连接异常',CommonState.FAILURE,Reason.HARDWARE)
    if req.client!='127.0.0.1' or req.host!='127.0.0.1:18000' or req.origin!='http://127.0.0.1:18000':
        raise ApiError('请在 Mac 打开「启动位控站立.command」进入授权控制台', CommonState.INVALID, Reason.ACTION)
    try:
        op=body['op']
        if op=='status': return call('GET','/live')
        if op not in ('stand','stance','beat','stop'): raise ValueError()
        job={k:body.get(k) for k in ('id','key','stage','support')}
        return call('POST','/bench',dict(job,action=op,console=True))
    except (OSError,ValueError,KeyError,http.client.HTTPException):
        raise ApiError('指令未确认，请检查授权和实时状态。若未卸力请立即断电',CommonState.FAILURE,Reason.HARDWARE)

def release():
    try:
        call('POST','/release',timeout=2.2)
        return
    except (OSError,ValueError,http.client.HTTPException): pass
    try:
        from hardware_profile import MOTOR_UART
        from hd1910 import HD1910
        bus=HD1910(MOTOR_UART,1000000,.028)
        try: bus.release_all_verified()
        finally: bus.port.close()
    except Exception:
        raise ApiError('20 轴卸力未确认，请立即切断舵机电源',CommonState.FAILURE,Reason.HARDWARE)
