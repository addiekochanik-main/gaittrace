export const SAMPLE_COLUMNS = ["timestamp_ms","ax","ay","az","gx","gy","gz","host_elapsed_s","sample_index","device_sequence","host_unix_s","condition","seq_gap_before","seq_status"];
export const EVENT_COLUMNS = ["event_index","host_unix_s","host_elapsed_s","event","condition","last_device_sequence","last_timestamp_ms","samples_so_far","note"];
export function decode(v) {
  if(v.byteLength !== 20) throw Error("Expected 20-byte IMU packet");
  return {seq:v.getUint32(0,true),ts:v.getUint32(4,true),axes:[...Array.from({length:3},(_,i)=>v.getInt16(8+i*2,true)/1000),...Array.from({length:3},(_,i)=>v.getInt16(14+i*2,true)/10)]};
}
export function makeTracker(){return {samples:0,missing_sequences:0,gap_events:0,duplicates:0,out_of_order:0,sequence_resets:0,disconnects:0,condition_samples:{},first_timestamp_ms:null,last_timestamp_ms:null,lastSeq:null,expectReset:false};}
export function sample(t,p,host,start,condition){
  let gap=0,status="ok";
  if(t.lastSeq!==null){
    if(t.expectReset && p.seq<=t.lastSeq){status="reset";t.sequence_resets++}
    else if(p.seq===t.lastSeq){status="duplicate";t.duplicates++}
    else if(p.seq<t.lastSeq){status="out_of_order";t.out_of_order++}
    else if(p.seq>t.lastSeq+1){gap=p.seq-t.lastSeq-1;status="gap";t.missing_sequences+=gap;t.gap_events++}
  }
  t.expectReset=false;
  if(!["duplicate","out_of_order"].includes(status))t.lastSeq=p.seq;
  t.first_timestamp_ms??=p.ts;t.last_timestamp_ms=p.ts;
  t.condition_samples[condition]=(t.condition_samples[condition]||0)+1;
  return [p.ts,...p.axes,host-start,t.samples++,p.seq,host,condition,gap,status];
}
export function stats(t,start,end){
  const d=t.samples>1?Math.max(0,(t.last_timestamp_ms-t.first_timestamp_ms)/1000):0;
  const {lastSeq,expectReset,...out}=t;
  return {...out,duration_device_s:d,duration_host_s:Math.max(0,end-start),rate_hz:d?(t.samples-1)/d:0,loss_percent:t.samples?100*t.missing_sequences/(t.samples+t.missing_sequences):0};
}
