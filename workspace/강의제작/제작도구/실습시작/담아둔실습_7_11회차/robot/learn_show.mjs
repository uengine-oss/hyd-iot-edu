// 다리 둘 달린 옆모습 생물이 처음부터 걷기를 배운다(무작위로 조금씩 바꿔 보고 점수 좋은 쪽으로 — ARS). 상벌 식만 바꿔 비교한다.
import load from '@mujoco/mujoco'; import fs from 'node:fs';
const mj=await load();
const leg=(n,x)=>`<body name="${n}t" pos="${x} 0 -.05"><joint name="${n}h" type="hinge" axis="0 -1 0" range="-60 60" damping="1"/><geom type="capsule" fromto="0 0 0 0 0 -.22" size=".035"/><body pos="0 0 -.22"><joint name="${n}k" type="hinge" axis="0 -1 0" range="-100 10" damping="1"/><geom type="capsule" fromto="0 0 0 0 0 -.22" size=".03"/><geom type="capsule" fromto="-.03 0 -.24 .08 0 -.24" size=".025" friction="1.2"/></body></body>`;
const xml=`<mujoco><compiler angle="degree" autolimits="true"/><option timestep="0.01" iterations="8"/><worldbody><geom type="plane" size="50 5 .1" friction="1"/><body name="torso" pos="0 0 .56"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 0 1"/><joint type="hinge" axis="0 -1 0"/><geom type="capsule" fromto="-.22 0 0 .22 0 0" size=".06"/>${leg('a',-.2)}${leg('b',.2)}</body></worldbody><actuator>${['ah','ak','bh','bk'].map(j=>`<motor joint="${j}" gear="25" ctrlrange="-1 1"/>`).join('')}</actuator></mujoco>`;
const m=(mj.MjModel.from_xml_string??mj.MjModel.loadFromXML??mj.MjModel.mj_loadXML).call(mj.MjModel,xml); const d=new mj.MjData(m);
const nq=m.nq,nv=m.nv,na=4,no=nq-1+nv+3,P=no*na; let steps=0;
const rng=(()=>{let s=Number(process.argv[2]||1)>>>0;return()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}})(); const N=()=>Math.sqrt(-2*Math.log(rng()+1e-12))*Math.cos(6.28318*rng());
function run(w,reward,T=5){mj.mj_resetData(m,d);let r=0,up=0,flip=0;const n=T*20;for(let k=0;k<n;k++){const q=d.qpos,v=d.qvel,o=[];for(let i=1;i<nq;i++)o.push(q[i]);for(let i=0;i<nv;i++)o.push(v[i]*0.1);o.push(1,Math.sin(k*.05*6.283*1.5),Math.cos(k*.05*6.283*1.5));
 let e=0;for(let a=0;a<na;a++){let s=0;for(let i=0;i<no;i++)s+=w[a*no+i]*o[i];const u=Math.tanh(s);d.ctrl[a]=u;e+=u*u}
 const x0=d.qpos[0];for(let i=0;i<5;i++)mj.mj_step(m,d);steps+=5;const z=.56+d.qpos[1],p=d.qpos[2];if(Math.abs(p)>1.2)flip++;up+=z;r+=reward({dx:(d.qpos[0]-x0)/.05,z,p,e})}
 return{r,x:d.qpos[0],z:up/n,flip:flip/n}}
const R={'앞으로만 상':s=>s.dx,'앞으로 상 + 넘어지면 벌':s=>s.dx-(Math.abs(s.p)>.6?2:0)-(s.z<.38?1:0),'높이 상(껑충)':s=>s.z*4-Math.abs(s.dx)*.3};

function film(w,T=9){mj.mj_resetData(m,d);const out=[];for(let k=0;k<T*20;k++){const q=d.qpos,v=d.qvel,o=[];for(let i=1;i<nq;i++)o.push(q[i]);for(let i=0;i<nv;i++)o.push(v[i]*0.1);o.push(1,Math.sin(k*.05*6.283*1.5),Math.cos(k*.05*6.283*1.5));for(let a=0;a<na;a++){let s=0;for(let i=0;i<no;i++)s+=w[a*no+i]*o[i];d.ctrl[a]=Math.tanh(s)}
 for(let i=0;i<5;i++){mj.mj_step(m,d);if(i%2===0){const f=[];for(let g=1;g<m.ngeom;g++){const c=d.geom_xpos.slice(g*3,g*3+3),R=d.geom_xmat.slice(g*9,g*9+9),r=m.geom_size[g*3],h=m.geom_size[g*3+1];f.push([c[0]-R[2]*h,c[2]-R[8]*h,c[0]+R[2]*h,c[2]+R[8]*h,r].map(z=>+z.toFixed(3)))}out.push(f)}}}return out}
const 결과=[];결과.push({이름:'배우기 전',상벌:'아직 아무것도 모릅니다',길:film(new Float64Array(P)),초:0});
for(const [이름,rw] of Object.entries(R)){let w=new Float64Array(P);const t0=performance.now();steps=0;const K=16,top=8,sg=.08,lr=.05;let line=[];
 for(let it=0;it<=150;it++){if(it%50===0){const b=run(w,rw);line.push(`${it}번째: ${b.x.toFixed(2)}m/높이${b.z.toFixed(2)}/뒤집힘${(b.flip*100).toFixed(0)}%`)}
  const D=[];for(let k=0;k<K;k++){const e=Float64Array.from({length:P},N);const A=run(w.map((x,i)=>x+sg*e[i]),rw).r,B=run(w.map((x,i)=>x-sg*e[i]),rw).r;D.push({e,A,B,s:Math.max(A,B)})}
  D.sort((a,b)=>b.s-a.s);const u=D.slice(0,top),al=u.flatMap(x=>[x.A,x.B]),mu=al.reduce((a,b)=>a+b)/al.length,sd=Math.sqrt(al.reduce((a,b)=>a+(b-mu)**2,0)/al.length)+1e-6;for(const x of u)for(let i=0;i<P;i++)w[i]+=lr/(top*sd)*(x.A-x.B)*x.e[i]}
 const fin=run(w,rw);결과.push({이름,상벌:이름,길:film(w),초:(performance.now()-t0)/1000,간거리:fin.x,뒤집힘:fin.flip});console.log(`[${이름}] ${((performance.now()-t0)/1000).toFixed(1)}초, 물리 ${(steps/1e6).toFixed(2)}백만 걸음\n   `+line.join(' → '))}

fs.writeFileSync('walk.json',JSON.stringify(결과));console.log('walk.json',결과.length);
