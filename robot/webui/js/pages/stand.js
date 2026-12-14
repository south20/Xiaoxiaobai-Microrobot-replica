import { call, post } from "../api.js";

export function openStand(){
  if(document.querySelector("#standPanel"))return;
  const dialog=document.createElement("dialog");
  dialog.id="standPanel";
  dialog.style.cssText="width:min(490px,94vw);border:1px solid #dce3ef;border-radius:18px;background:white;color:#15293e;padding:22px;line-height:1.6";
  dialog.innerHTML=`
  <div style="display:flex;align-items:center;justify-content:space-between"><b style="font-size:20px">位控站立 · 201</b><button class="btn sm" id="exit">关闭</button></div>
  <p id="phase" style="color:#245ed3;font-weight:600">正在检查授权…</p>
  <p id="reading"></p>
  <p style="background:#f1f5fa;border-radius:10px;padding:12px" id="hint"></p>
  <p id="result" role="status" style="color:#ac4610"></p>
  <label><input id="ack" type="checkbox" disabled autocomplete="off"> 支架承担整机重量，关节无遮挡，手已离开，可随时断电</label>
  <div style="display:flex;gap:10px;margin:16px 0"><button id="press" disabled style="flex:1;touch-action:none;user-select:none;-webkit-user-select:none;background:#205adc;color:white;border:none;border-radius:10px;min-height:48px;font-size:16px">按住执行</button>
  <button id="kill" style="border:none;border-radius:10px;background:#cf353b;color:white;padding:0 16px">急停卸力</button></div>
  <small>无主动平衡。松开、Esc、切换窗口会请求停止。异常或卸力未确认请立即断电。</small>`;
  document.body.append(dialog);dialog.showModal();
  const q=id=>dialog.querySelector('#'+id),press=q("press"),ack=q("ack");
  const local=location.origin==="http://127.0.0.1:18000";
  let job=null,plan=null,notice="",pollTimer,stopped=false,prevKey="",last=0;
  const abort=new AbortController();
  const rpc=async (op,args={})=>(await call("/mc/action",{method:"POST",body:{action:201,op,...args},signal:AbortSignal.timeout(650)})).data;
  function stop(){
    if(!job)return;
    job=null;plan=null;ack.checked=false;press.disabled=true;
    rpc("stop").catch(()=>{notice="停止指令未确认，请立即断电";q("result").textContent=notice});
  }
  function close(){
    stop();stopped=true;clearTimeout(pollTimer);abort.abort();dialog.close();dialog.remove();
  }
  q("exit").onclick=close;
  dialog.oncancel=e=>{e.preventDefault();close()};
  q("kill").onclick=async()=>{
    stop();ack.checked=false;press.disabled=true;plan=null;
    notice="正在请求全部卸力…";q("result").textContent=notice;
    try{notice=(await post("/mc/estop",{source:"console"})).message}
    catch{notice="卸力未确认，请立即断电"}
    q("result").textContent=notice;
  };
  for(const n of ["blur","pointerup","pointercancel","pagehide","hashchange"])window.addEventListener(n,stop,{signal:abort.signal});
  document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()},{signal:abort.signal});
  press.onlostpointercapture=stop;
  press.oncontextmenu=e=>e.preventDefault();
  ack.onchange=()=>{press.disabled=!ack.checked||!plan};
  press.onpointerdown=async e=>{
    if(!e.isPrimary||e.button!==0||job||!plan||!ack.checked||press.disabled||performance.now()-last>600)return;
    e.preventDefault();press.setPointerCapture(e.pointerId);
    const current=job={...plan,id:crypto.randomUUID().replaceAll("-",""),support:true};
    notice="";ack.disabled=true;
    try{
      await rpc(current.op,current);
      while(job===current){
        await new Promise(r=>setTimeout(r,85));
        if(job===current)await rpc("beat",{id:current.id,key:current.key});
      }
    }catch{if(job===current)stop()}
  };
  async function poll(){
    try{
      const d=await rpc("status");
      if(stopped)return;
      const b=d.bench;
      if(job&&(!b.key||job.key!==b.key)){job=null;ack.checked=false}
      if(prevKey!==b.key){ack.checked=false;prevKey=b.key}
      const stage=[0,1,2].find(k=>!b.passed[k])??3;
      const hold=stage===3&&(b.short_ok||!!b.passed[3]);
      const ids=b.stages[stage];
      const far=d.motors.filter(m=>ids.includes(m.id)&&b.outside?.includes(m.id));
      const why=b.fault?"卸力未确认，请立即断电":!b.key?"授权已结束。请在 Mac 重新打开「启动位控站立.command」。":
        b.axis?"执行中，禁止接触关节":b.reason||(far.length?"起始位置超出标定窗口，请卸力后摆近中位 · "+far.map(m=>m.id+" 号 "+m.deg+"° → "+b.home[m.id-1]+"°").join("，"):
        d.motors.some(m=>m.volt<6.9||m.volt>7.8)?"电压偏离测试范围":"");
      q("phase").textContent=hold?"位控站立 · 按住保持，最长 10 秒":"悬空预检 "+(stage+1)+"/4 · "+b.labels[stage];
      q("reading").textContent=d.motors.length+"/20 在线 · "+d.motors.filter(m=>m.torque).length+" 轴有力矩 · "+(d.motors.length?Math.min(...d.motors.map(m=>m.volt))+" V":"无数据");
      q("hint").textContent=why||(hold?"在支架保护下保持模型站姿，不可放手让机器人独站。":"双脚离地，按住至通过，保持 0.7 秒后自动卸力。");
      q("result").textContent=notice||b.msg;
      plan=why?null:{stage,key:b.key,op:hold?"stand":"stance"};
      if(!plan&&!job)ack.checked=false;
      ack.disabled=!plan||!!job;
      press.disabled=!job&&(!ack.checked||!plan);
      press.textContent=job?"松开卸力":hold?"按住站立":"按住验证 · "+b.labels[stage];
      press.style.opacity=press.disabled?".42":"1";
      last=performance.now();
    }catch{
      stop();plan=null;ack.checked=false;ack.disabled=press.disabled=true;
      q("hint").textContent="连接中断，无法确认卸力。如正在动作，请立即断电。";
    }
    if(!stopped)pollTimer=setTimeout(poll,140);
  }
  if(local)poll();
  else{
    q("phase").textContent="请使用本机授权控制台";
    q("hint").textContent="在 Mac 双击「启动位控站立.command」，输入瑞莎 SSH 密码，保持终端打开。在自动打开的控制台再次点击位控站立。此页面仍可急停。";
    q("reading").innerHTML='<a href="http://127.0.0.1:18000/#motion" target="_blank" rel="noopener">已启动授权？打开本机控制台 ↗</a>';
  }
}
