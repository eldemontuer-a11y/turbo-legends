import fs from 'node:fs';
import { buildSpec } from './src/dsl/build.js';
import { AudioEngine } from './src/audio/core.js';
import { SCRIPTS, applyEvent, encodeWav } from './src/audio/exporter.js';
const spec=buildSpec(fs.readFileSync(process.argv[2],'utf8'));
const rate=48000, eng=new AudioEngine(spec,rate,2);
// Keep only the tailpipe bus, no manifold, intake, cabin or mechanical sound.
eng.mute.fill(1); eng.mute[1]=0; eng.env.mode='chase';
// Full throttle dyno sweep using the upstream exporter.
const script=SCRIPTS.dynoPull(spec,850);
const n=Math.ceil(script.seconds*rate), L=new Float32Array(n), R=new Float32Array(n), bl=new Float32Array(128),br=new Float32Array(128);
const ev=script.events.slice().sort((a,b)=>a.t-b.t);
let k=0, peak=0, sum=0, maxRpm=0; const trace=[];
for(let i=0;i<n;i+=128){
 const t=i/rate; while(k<ev.length&&ev[k].t<=t)applyEvent(eng,ev[k++]);
 eng.render(bl,br);
 const count=Math.min(128,n-i);
 L.set(bl.subarray(0,count),i);R.set(br.subarray(0,count),i);
 for(let j=0;j<count;j++){if(!Number.isFinite(bl[j])||!Number.isFinite(br[j]))throw Error('nonfinite sample');peak=Math.max(peak,Math.abs(bl[j]),Math.abs(br[j]));sum+=bl[j]*bl[j];}
 const rpm=eng.sim.mech.omega*30/Math.PI;maxRpm=Math.max(maxRpm,rpm);
 if(i%24000===0 || i%48000<128) trace.push({t:+t.toFixed(2),rpm:Math.round(rpm),throttle:eng.sim.ctl.throttle});
}
if(peak<1e-5)throw Error('silent result');
fs.writeFileSync(process.argv[3],Buffer.from(encodeWav([L,R],rate)));
const report={duration:n/rate,rate,physicsRate:rate*2,peak,rms:Math.sqrt(sum/n),maxRpm,trace,mode:'tailpipe only, original ICE solver; ARY approximation'};
fs.writeFileSync(process.argv[3]+'.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));
