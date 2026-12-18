import {initializeApp} from "https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js";
import {getAuth,onAuthStateChanged,signInWithEmailAndPassword,signOut} from "https://www.gstatic.com/firebasejs/13.5.1/firebase-auth.js";
import {getFirestore,collection,doc,query,orderBy,limitToLast,onSnapshot,getDocsFromServer,writeBatch} from "https://www.gstatic.com/firebasejs/13.5.1/firebase-firestore.js";
import {decode,makeTracker,sample,stats,SAMPLE_COLUMNS,EVENT_COLUMNS} from "./cloud-core.js";

const firebaseConfig = {
  apiKey: "AIzaSyA1OC38XRGimu5U5-ksvbCzqf8m9nsT7Hg",
  authDomain: "gaittrace.firebaseapp.com",
  projectId: "gaittrace",
  storageBucket: "gaittrace.firebasestorage.app",
  messagingSenderId: "923923315688",
  appId: "1:923923315688:web:d1d24a0b15346a899c425d"
};
const app=initializeApp(firebaseConfig),auth=getAuth(app),db=getFirestore(app);
const $=id=>document.getElementById(id);
const now=()=>Date.now()/1000;
const conditions={normal:["Normal","#70f3c1"],slow:["Slow","#5b9dff"],brisk:["Brisk","#ff7b87"],standing:["Standing","#ffd27a"],transition:["Transition","#b6a0ff"],unlabeled:["Unlabeled","#7d89a6"]};
let user,device,characteristic,active,ending=false,condition="unlabeled",preview=makeTracker(),rows=[],latestPacket=0;
let sessionUnsub,chunkUnsub,remoteMetaUnsub,remoteId=null,pending=0,failed=0,localFailure=false,cloudSessions=[],storage,backupMap=new Map(),saveChain=Promise.resolve();
const message=(s,bad=false)=>{$("message").textContent=s;$("message").className=bad?"warning":"good"};
const sessionRef=id=>doc(db,"users",user.uid,"sessions",id);
const sessionCollection=()=>collection(db,"users",user.uid,"sessions");
const batchCollection=id=>collection(sessionRef(id),"batches");
function openBackup(){
 return new Promise((res,rej)=>{const req=indexedDB.open("gaittrace-cloud-v1",1);
 req.onupgradeneeded=()=>req.result.createObjectStore("records",{keyPath:"key"});
 req.onsuccess=()=>res(req.result);req.onerror=()=>rej(req.error);});
}
function localPut(entries){
 return new Promise((res,rej)=>{const tx=storage.transaction("records","readwrite");for(const e of entries)tx.objectStore("records").put(e);tx.oncomplete=res;tx.onabort=()=>rej(tx.error);tx.onerror=()=>rej(tx.error);});
}
function localAll(){return new Promise((res,rej)=>{const req=storage.transaction("records").objectStore("records").getAll();req.onsuccess=()=>res(req.result.filter(r=>r.uid===user.uid));req.onerror=()=>rej(req.error);});}
const localEntry=(id,kind,data,index=0)=>({key:[user.uid,id,kind,index].join("/"),uid:user.uid,id,kind,index,data});
function syncDisplay(){$("sync").textContent=failed?"Retry needed":pending?pending+" pending":"Synced";if(!active&&!pending&&!failed&& !remoteId)$("sync").textContent="Synced";}
async function refreshBackups(){
 if(!storage||!user)return;
 const all=await localAll();backupMap=new Map();
 for(const r of all){if(!backupMap.has(r.id))backupMap.set(r.id,{batches:[]});const b=backupMap.get(r.id);if(r.kind==="meta")b.meta=r.data;else b.batches.push(r.data);}
 const select=$("backupList"),selected=select.value;select.replaceChildren(new Option("Select a backup",""));
 for(const [id,b] of [...backupMap].reverse())if(b.meta)select.add(new Option(id+" · "+b.meta.status,id));
 if(backupMap.has(selected))select.value=selected;
}
function sendBatch(meta,chunk){
 // Firestore queues writes while offline. The independent local backup is written first.
 const w=writeBatch(db);
 if(chunk)w.set(doc(batchCollection(meta.session_id),String(chunk.index).padStart(8,"0")),chunk);
 w.set(sessionRef(meta.session_id),meta);
 pending++;syncDisplay();
 return w.commit().then(()=>{pending--;syncDisplay();},e=>{pending--;failed++;syncDisplay();message("Cloud upload failed: "+e.message+". Your local backup can be retried.",true);throw e;});
}
function queueSave(meta,chunk){
 const entries=[localEntry(meta.session_id,"meta",meta)];
 if(chunk)entries.push(localEntry(meta.session_id,"batch",chunk,chunk.index));
 saveChain=saveChain.then(async()=>{try{await localPut(entries)}catch(e){localFailure=true;message("Local backup failed: "+e.message+". Stop and export while the page is open.",true);$("backupStatus").textContent="Local storage failure — do not rely on this recording."}
   // Start upload only after the local write attempt; do not wait on network.
   sendBatch(meta,chunk).catch(()=>{});
 }).catch(e=>message(e.message,true));
 return saveChain;
}
function flush(finalStatus=null){
 if(!active)return Promise.resolve();
 const s=active;
 const chunk=(s.buffer.length||s.events.length)?{index:s.index++,samples:s.buffer.map(r=>Object.fromEntries(SAMPLE_COLUMNS.map((k,i)=>[k,r[i]]))),events:s.events.map(r=>Object.fromEntries(EVENT_COLUMNS.map((k,i)=>[k,r[i]])))}:null;
 s.buffer=[];s.events=[];
 const meta={...s.meta,stats:stats(s.tracker,s.start,now()),batch_count:s.index,status:finalStatus||"recording"};
 if(finalStatus){meta.ended_at=new Date().toISOString();if(finalStatus!=="complete")meta.exclude_from_analysis=true;}
 return queueSave(meta,chunk);
}
function event(name,note=""){
 if(!active)return;
 const s=active,h=now();s.events.push([s.eventIndex++,h,h-s.start,name,condition,s.tracker.lastSeq??"",s.tracker.last_timestamp_ms??"",s.tracker.samples,note]);
}
function setCondition(c){condition=c;for(const b of $("conditions").children)b.classList.toggle("active",b.dataset.condition===c);if(active)event("condition_change");}
for(const [id,[label,color]] of Object.entries(conditions)){const b=document.createElement("button");b.textContent=label;b.dataset.condition=id;b.style.setProperty("--cc",color);b.onclick=()=>setCondition(id);$("conditions").append(b);}setCondition(condition);
function controls(){
 const connected=!!device?.gatt?.connected;
 $("connect").disabled=!!active||connected||ending;$("disconnect").disabled=!connected||!!active;
 $("start").disabled=!storage||!connected||!latestPacket||Date.now()-latestPacket>3000||!!active||ending||!!remoteId;
 $("stop").disabled=!active||ending;$("logout").disabled=!!active||ending||pending>0;
 $("monitor").disabled=!!active||ending;
 for(const id of ["participant","stype","notes"])$(id).disabled=!!active||ending;
}
function receive(ev){
 try{
 const p=decode(ev.target.value);latestPacket=Date.now();const h=now();
 let r;if(active){r=sample(active.tracker,p,h,active.start,condition);active.buffer.push(r);}else r=sample(preview,p,h,h,condition);
 if(!remoteId){rows.push(r);if(rows.length>400)rows.shift();}
 }catch(e){message(e.message,true);}
}
async function connect(){
 try{
 if(!navigator.bluetooth)throw Error("Web Bluetooth unavailable. Use Bluefy on iPhone.");
 if(remoteId)stopMonitor();
 $("bleStatus").textContent="Scanning…";
 device=await navigator.bluetooth.requestDevice({filters:[{name:"GaitTrace-V2"}],optionalServices:["6e400001-b5a3-f393-e0a9-e50e24dcca9e"]});
 device.addEventListener("gattserverdisconnected",onDisconnect,{once:true});
 const server=await device.gatt.connect(),service=await server.getPrimaryService("6e400001-b5a3-f393-e0a9-e50e24dcca9e");
 characteristic=await service.getCharacteristic("6e400003-b5a3-f393-e0a9-e50e24dcca9e");
 characteristic.addEventListener("characteristicvaluechanged",receive);await characteristic.startNotifications();
 preview=makeTracker();rows=[];latestPacket=0;$("bleStatus").textContent="Connected — waiting for samples.";
 }catch(e){device?.gatt?.disconnect();$("bleStatus").textContent="Not connected";message("Bluetooth: "+e.message,true);}controls();
}
async function onDisconnect(){
 latestPacket=0;characteristic?.removeEventListener("characteristicvaluechanged",receive);$("bleStatus").textContent="Wearable disconnected.";
 if(active){active.tracker.disconnects++;event("ble_disconnected");await stop("interrupted");message("BLE disconnected; partial session saved locally and queued to cloud. Start a new trial after reconnecting.",true);}controls();
}
function start(){
 if($("start").disabled)return;
 const p=$("participant").value,type=$("stype").value;
 const date=new Date(),stamp=date.toISOString().replace(/[-:]/g,"").replace("T","_").slice(0,15);
 const id=p+"_"+stamp+"_"+Math.random().toString(36).slice(2,8)+"_"+type;
 const s=now();failed=0;localFailure=false;
 if(type==="baseline")setCondition("normal");else setCondition("unlabeled");
 rows=[];active={start:s,index:0,eventIndex:0,buffer:[],events:[],tracker:makeTracker(),meta:{session_id:id,participant_id:p,session_type:type,source:"wearable",status:"recording",notes:$("notes").value,exclude_from_analysis:false,started_at:date.toISOString(),started_unix:s,ended_at:null,app_version:"cloud-1.0",protocol:{packet_format:"<II6h",packet_size:20,accel_scale:1000,gyro_scale:10},calibration_reference:"hardware/analysis/v2/calibration/gyro_calibration.json",calibration_applied_to_saved_data:false}};
 event("recording_started","type="+type);flush();
 $("recordStatus").textContent="Recording · "+id;controls();
}
async function stop(status="complete"){
 if(!active||ending)return;
 ending=true;event("recording_stopped",status==="complete"?"user_stop":status);
 const id=active.meta.session_id, saved=flush(status);active=null;controls();
 await saved;ending=false;await refreshBackups().catch(e=>message(e.message,true));$("backupList").value=id;
 $("recordStatus").textContent=localFailure?"Stopped — backup failure, inspect cloud before leaving.":"Stopped — local backup saved; check cloud status before closing.";
 controls();
}
$("connect").onclick=connect;$("disconnect").onclick=()=>device?.gatt.disconnect();$("start").onclick=start;$("stop").onclick=()=>stop();
setInterval(()=>{if(active)flush()},2000);
function stopMonitor(){
 chunkUnsub?.();remoteMetaUnsub?.();chunkUnsub=remoteMetaUnsub=null;remoteId=null;rows=[];preview=makeTracker();$("chartSource").textContent="Local Bluetooth preview";$("monitor").textContent="Monitor selected";controls();
}
function monitor(){
 if(remoteId){stopMonitor();return;}
 const id=$("sessionList").value;if(!id||active)return;
 if(device?.gatt?.connected){message("Disconnect this device from Bluetooth before monitoring remotely.",true);return;}
 remoteId=id;$("monitor").textContent="Stop monitoring";$("chartSource").textContent="Cloud · "+id;rows=[];
 remoteMetaUnsub=onSnapshot(sessionRef(id),s=>{if(s.exists()){const m=s.data();$("remoteStatus").textContent=m.status+" · "+(s.metadata.fromCache?"cached":"cloud");showStats(m.stats||{});}},e=>message(e.message,true));
 chunkUnsub=onSnapshot(query(batchCollection(id),orderBy("index"),limitToLast(10)),s=>{rows=s.docs.flatMap(d=>d.data().samples.map(r=>SAMPLE_COLUMNS.map(k=>r[k]))).slice(-400);},e=>message(e.message,true));controls();
}
$("monitor").onclick=monitor;
function showStats(s){$("count").textContent=s.samples||0;$("rate").textContent=s.rate_hz?Number(s.rate_hz).toFixed(2)+" Hz":"—";$("missing").textContent=s.missing_sequences||0;}
function plot(id,offset){
 const el=$(id),w=el.clientWidth||320,h=190,scale=Math.min(2,devicePixelRatio||1);
 if(el.width!==Math.round(w*scale)||el.height!==h*scale){el.width=Math.round(w*scale);el.height=h*scale;}
 const c=el.getContext("2d");c.setTransform(scale,0,0,scale,0,0);c.clearRect(0,0,w,h);
 const data=rows.slice(-335),left=48,top=10,bottom=h-20,right=w-10;
 const vals=data.flatMap(r=>r.slice(offset,offset+3));let lo=vals.length?Math.min(...vals):0,hi=vals.length?Math.max(...vals):1;
 if(hi-lo<(offset===1?.1:5)){const mid=(lo+hi)/2,d=offset===1?.05:2.5;lo=mid-d;hi=mid+d;}
 c.font="11px sans-serif";c.fillStyle="#9ba9c6";c.strokeStyle="#34435d";
 for(let i=0;i<=4;i++){const y=top+(bottom-top)*i/4;c.beginPath();c.moveTo(left,y);c.lineTo(right,y);c.stroke();c.fillText((hi-(hi-lo)*i/4).toFixed(offset===1?2:0),2,y+4)}
 const t0=data[0]?.[0]||0,t1=data.at(-1)?.[0]||t0,dt=Math.max(1,t1-t0);
 ["#ff7b87","#70f3c1","#78e6ff"].forEach((color,i)=>{c.strokeStyle=color;c.lineWidth=1.6;c.beginPath();data.forEach((r,j)=>{const x=left+(right-left)*(r[0]-t0)/dt,y=bottom-(bottom-top)*(r[offset+i]-lo)/(hi-lo);if(!j||r[0]<data[j-1][0])c.moveTo(x,y);else c.lineTo(x,y);});c.stroke();});
 c.fillStyle="#9ba9c6";c.fillText("0 s",left,bottom+14);c.fillText((dt/1000).toFixed(1)+" s",Math.max(left,right-35),bottom+14);
}
setInterval(()=>{if(!user)return;if(!remoteId){const t=active?.tracker||preview;showStats(stats(t,active?.start||now(),now()));if(device?.gatt?.connected)$("bleStatus").textContent=Date.now()-latestPacket<3000?"GaitTrace-V2 streaming":"Connected — waiting for packets";}plot("acc",1);plot("gyro",4);controls();},250);
function download(meta,batches){
 const sorted=[...batches].sort((a,b)=>a.index-b.index),samples=sorted.flatMap(b=>b.samples),events=sorted.flatMap(b=>b.events);
 const complete=sorted.length===meta.batch_count&&samples.length===meta.stats.samples&&sorted.every((b,i)=>b.index===i);
 if(!complete)message("Download is partial: not all expected data is available.",true);
 if(!complete||meta.status==="recording")meta={...meta,status:"interrupted",exclude_from_analysis:true,interruption_reason:"partial export"};
 const blob=new Blob([JSON.stringify({format:"gaittrace-cloud-v1",meta,samples,events})],{type:"application/json"});
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=meta.session_id+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
$("exportLocal").onclick=async()=>{await saveChain;await refreshBackups();const b=backupMap.get($("backupList").value);if(b?.meta)download(b.meta,b.batches);else message("Select a local backup first.",true);};
$("exportCloud").onclick=async()=>{try{const id=$("sessionList").value,m=cloudSessions.find(x=>x.session_id===id);if(!m)throw Error("Select a session first.");const docs=await getDocsFromServer(query(batchCollection(id),orderBy("index")));download(m,docs.docs.map(d=>d.data()));}catch(e){message(e.message,true);}};
$("retry").onclick=async()=>{
 try{if(active||ending||pending)throw Error("Stop recording and wait for pending uploads first.");await refreshBackups();const b=backupMap.get($("backupList").value);if(!b?.meta)throw Error("Select a backup first.");if(b.meta.status==="recording"){b.meta={...b.meta,status:"interrupted",exclude_from_analysis:true,interruption_reason:"browser closed before stop"};}
 failed=0;const sorted=b.batches.sort((a,b)=>a.index-b.index);
 // Reusing the same document IDs makes retries idempotent.
 for(const chunk of sorted)await sendBatch(b.meta,chunk);
 if(!sorted.length)await sendBatch(b.meta,null);
 message("Backup uploaded.");}catch(e){message(e.message,true);}
};
$("loginForm").onsubmit=async e=>{e.preventDefault();try{await signInWithEmailAndPassword(auth,$("email").value,$("password").value);$("password").value="";}catch(e){message("Sign-in failed: "+e.message,true);}};
$("logout").onclick=()=>{if(!active&&!ending&&!pending)signOut(auth)};
onAuthStateChanged(auth,async u=>{
 user=u;sessionUnsub?.();stopMonitor();
 $("login").hidden=!!u;$("workspace").hidden=!u;
 if(!u){device?.gatt?.disconnect();return;}
 $("identity").textContent=u.email||"Signed in";message("Signed in.");
 try{storage=await openBackup();await refreshBackups();}catch(e){storage=null;message("Local backup unavailable; recording disabled: "+e.message,true);}
 sessionUnsub=onSnapshot(query(sessionCollection(),orderBy("started_unix","desc")),snap=>{
 cloudSessions=snap.docs.map(d=>d.data());const select=$("sessionList"),selected=select.value;select.replaceChildren(new Option("Select a session",""));for(const m of cloudSessions)select.add(new Option(m.session_id+" · "+m.status,m.session_id));if(cloudSessions.some(m=>m.session_id===selected))select.value=selected;
 $("remoteStatus").textContent=snap.metadata.fromCache?"Cached sessions":"Cloud connected";
 },e=>message("Cloud permissions or network: "+e.message,true));controls();
});
window.addEventListener("beforeunload",e=>{if(active||pending||ending){e.preventDefault();e.returnValue="";}});
