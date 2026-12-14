import {call,post} from "../api.js";
import {toast} from "../ui.js";

let session=null;
const storage="xxb.stand.paired.v1";
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const freshId=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,"0")).join("");
const rpc=async(op,args={},auth=localStorage.getItem(storage))=>
  (await call("/mc/action",{method:"POST",body:{action:201,op,auth,...args},signal:AbortSignal.timeout(900)})).data;

function report(text,bad=false){
  let box=document.getElementById("holdStatus");
  if(!box){
    box=document.createElement("div");
    box.id="holdStatus";box.setAttribute("role","status");
    box.style.cssText="position:fixed;z-index:120;bottom:8vh;left:50%;transform:translateX(-50%);width:min(620px,92vw);border-radius:14px;padding:14px 18px;box-shadow:0 6px 28px #0002;color:white;font-size:15px;line-height:1.6;display:flex;gap:14px;align-items:center";
    box.innerHTML='<span style="flex:1"></span><button style="border:1px solid #fff8;border-radius:9px;background:transparent;color:white;cursor:pointer;padding:8px 12px"></button>';
    document.body.append(box);
  }
  box.style.background=bad?"#933719":"#145950";
  box.firstChild.textContent=text;
  box.lastChild.textContent=session?"零力矩":"关闭";
  box.lastChild.onclick=()=>session?release():box.remove();
}
function cancel(){session=null;document.getElementById("holdStatus")?.remove()}
window.addEventListener("xxb-stop",cancel);
window.addEventListener("pagehide",()=>{
  if(!session)return;
  cancel();
  fetch("/api/v1/mc/estop",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}",keepalive:true}).catch(()=>{});
});
async function release(){
  cancel();
  try{toast((await post("/mc/action",{action:1})).message,"ok")}
  catch{report("卸力未确认，请立即切断舵机电源。",true)}
}
export async function pair(code){
  try{
    await rpc("inspect",{},code);
    localStorage.setItem(storage,code);
    report("浏览器已配对，未启动动作。先固定支架、双脚离地，手离开关节。点击位控站立后全身 20 轴回到站姿并保持，零力矩或急停可卸力。");
  }catch{report("配对失败，请检查控制台地址和机器人连接。",true)}
}
export async function hold(){
  if(session)return;
  if(location.origin!=="http://radxa-zero3.local:8000")return report("请使用 http://radxa-zero3.local:8000/ 打开原控制台。",true);
  if(!localStorage.getItem(storage))return report("请先打开 Mac 上的「小小白控制台配对.html」，此浏览器只需配对一次。",true);
  const id=session=freshId();
  let sent=false;
  try{
    const d=await rpc("inspect");
    if(session!==id)return;
    const b=d.bench;
    const reason=b.fault?"卸力未确认，请立即断电":b.axis?"其他动作进行中":b.reason;
    if(reason){cancel();report(reason,true);return}
    report("全身 20 轴从当前位置缓慢回中，请保持悬空，随时可点零力矩或急停。");
    sent=true;
    await rpc("latch",{id,key:b.nonce,stamp:d.t});
    let last="";
    while(session===id){
      const now=await rpc("inspect");
      if(session!==id)return;
      const state=now.bench;
      if(state.owner!==id){
        cancel();
        report(state.msg||"站立未启动，请检查控制台状态。",true);
        return;
      }
      const count=now.motors.length===20&&!now.errors?.length
        ? now.motors.filter(m=>m.torque===1).length : null;
      const line=(count===null?"上力数量待确认":"实测上力 "+count+"/20")+" · "+state.msg;
      if(last!==line){last=line;report(line)}
      await rpc("pulse",{id});
      await wait(220);
    }
  }catch(e){
    if(session!==id)return;
    cancel();
    if(!sent){report(e.message,true);return}
    try{
      const d=await rpc("inspect");
      if(d.bench.owner===id)await post("/mc/estop",{});
      const after=await rpc("inspect");
      if(after.motors.length===20&&after.motors.every(m=>!m.torque)&&!after.bench.axis&&!after.bench.fault){
        report(after.bench.msg||"已停止，全部卸力",true);return
      }
    }catch{}
    report("连接异常，未确认卸力，请立即断电。",true);
  }
}
