// Offline authoring interchange diagnostic; does not replace Blender or the prepared pipeline.
// node walk-interchange.mjs UAL1.glb Suit.glb human-motion-candidate.json candidate.glb
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function walkInterchange(sourceBytes,targetBytes,pins,hash) {
  // Isolated source-interchange proof only. No engine, Blender or prepared admission.
  const check=(v,m)=>{if(!v)throw Error(m)};
  const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
  const dec=b=>decodeURIComponent(Array.from(b,x=>"%"+x.toString(16).padStart(2,"0")).join(""));
  const enc=s=>{let v=encodeURIComponent(s),out=[];for(let i=0;i<v.length;i++){if(v[i]==="%"){out.push(parseInt(v.slice(i+1,i+3),16));i+=2}else out.push(v.charCodeAt(i))}return Uint8Array.from(out)};
  const parse=b=>{const d=new DataView(b.buffer,b.byteOffset,b.byteLength);check(b.length>=28&&d.getUint32(0,true)===0x46546c67&&d.getUint32(4,true)===2&&d.getUint32(8,true)===b.length,"GLB header");
    const j=d.getUint32(12,true),k=20+j;check(j%4===0&&k+8<=b.length&&d.getUint32(16,true)===0x4e4f534a,"JSON chunk");
    const l=d.getUint32(k,true);check(l%4===0&&k+8+l===b.length&&d.getUint32(k+4,true)===0x004e4942,"BIN chunk");
    const doc=JSON.parse(dec(b.subarray(20,k)));check(doc.buffers.length===1&&!doc.buffers[0].uri&&doc.buffers[0].byteLength<=l&&l-doc.buffers[0].byteLength<=3,"embedded buffer");return {doc,bin:b.subarray(k+8)};
  };
  function floats(g,id,type) {const a=g.doc.accessors[id],v=g.doc.bufferViews[a.bufferView],n={SCALAR:1,VEC4:4}[type];check(n&&a.type===type&&a.componentType===5126&&!a.sparse&&v.buffer===0&&Number.isInteger(a.count)&&a.count>0,"float accessor");
    const off=(v.byteOffset||0)+(a.byteOffset||0), stride=v.byteStride||n*4,last=off+(a.count-1)*stride+n*4;
    check(off>=0&&stride>=n*4&&off%4===0&&last<=(v.byteOffset||0)+v.byteLength&&last<=g.doc.buffers[0].byteLength,"accessor bounds");
    const d=new DataView(g.bin.buffer,g.bin.byteOffset,g.bin.byteLength);return Array.from({length:a.count},(_,i)=>Array.from({length:n},(_,j)=>{let x=d.getFloat32(off+i*stride+j*4,true);check(Number.isFinite(x),"nonfinite");return x}));
  }
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), norm=q=>{const n=Math.hypot(...q);check(n>0&&Number.isFinite(n),"quaternion");return q.map(x=>x/n)},inv=q=>[-q[0],-q[1],-q[2],q[3]],mul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
  const angle=(a,b)=>2*Math.acos(Math.min(1,Math.abs(dot(norm(a),norm(b)))))*180/Math.PI;
  const slerp=(a,b,t)=>{a=norm(a);b=norm(b);let c=dot(a,b);if(c<0){b=b.map(x=>-x);c=-c}if(c>0.9995)return norm(a.map((x,i)=>x*(1-t)+b[i]*t));const th=Math.acos(Math.min(1,c)),k=Math.sin(th);return norm(a.map((x,i)=>(Math.sin((1-t)*th)*x+Math.sin(t*th)*b[i])/k))};
  const parents=doc=>{let p=Array(doc.nodes.length).fill(-1);for(let i=0;i<doc.nodes.length;i++)for(const c of doc.nodes[i].children||[]){check(c>=0&&c<p.length&&p[c]===-1,"parent ambiguity");p[c]=i}return p};
  const locals=doc=>doc.nodes.map(n=>{check(!n.matrix,"matrix node unsupported");return norm(n.rotation||[0,0,0,1])});
  const worlds=(p,q)=>{let w=Array(q.length),active=new Set();const visit=i=>{if(w[i])return w[i];check(!active.has(i),"cycle");active.add(i);w[i]=p[i]===-1?q[i]:norm(mul(visit(p[i]),q[i]));active.delete(i);return w[i]};for(let i=0;i<q.length;i++)visit(i);return w};
  const nameMap=(doc,ids)=>{let m=new Map();for(const id of ids){const n=doc.nodes[id]?.name;check(n&&!m.has(n),"joint name ambiguity");m.set(n,id)}return m};
  for(const [label,b] of [["source",sourceBytes],["target",targetBytes]])check(b.length===pins[label].bytes&&hash(b)===pins[label].sha256,label+" identity");
  const source=parse(sourceBytes),target=parse(targetBytes),sd=source.doc,td=target.doc;
  check(sd.skins.length===1&&td.skins.length===4&&!(td.animations||[]).length,"skin/animation inventory");
  const sj=sd.skins[0].joints,tj=td.skins[0].joints;check(sj.length===65&&tj.length===49&&td.skins.every(s=>equal(s.joints,tj)),"joint inventory");
  const sm=nameMap(sd,sj),tm=nameMap(td,tj),pairs=Object.entries(pins.mapping.target_to_source).map(([t,s])=>[tm.get(t),sm.get(s)]);
  check(pairs.length===49&&pairs.every(([t,s])=>t!==undefined&&s!==undefined)&&new Set(pairs.map(x=>x[0])).size===49&&new Set(pairs.map(x=>x[1])).size===49,"mapping");
  const sp=parents(sd),tp=parents(td),sr=locals(sd),tr=locals(td),sw=worlds(sp,sr),tw=worlds(tp,tr),map=new Map(pairs);
  for(const [t,s] of pairs)if(map.has(tp[t]))check(map.get(tp[t])===sp[s],"mapped parent");
  const clip=sd.animations.filter(a=>a.name==="Walk_Loop");check(clip.length===1,"exact clip");
  const tracks=new Map();
  for(const c of clip[0].channels)if(c.target.path==="rotation"){const node=c.target.node,a=clip[0].samplers[c.sampler];check(!tracks.has(node)&&(a.interpolation||"LINEAR")==="LINEAR","rotation channel");const times=floats(source,a.input,"SCALAR").map(x=>x[0]),q=floats(source,a.output,"VEC4");check(times.length===41&&q.length===41&&times.every((t,i)=>t>=0&&(i===0||t>times[i-1]))&&q.every(x=>Math.abs(Math.hypot(...x)-1)<1e-5),"rotation keys");tracks.set(node,{times,q});}
  check(tracks.size===65&&pairs.every(([,s])=>tracks.has(s)),"rotation coverage");
  const times=tracks.get(pairs[0][1]).times;check(Array.from(tracks.values()).every(x=>equal(x.times,times)),"shared native times");
  // Preserve all source target bytes and structures; only append an animation buffer.
  const doc=JSON.parse(JSON.stringify(td)),binParts=[target.bin];let binLen=target.bin.length;
  function append(values,type){const width=type==="SCALAR"?1:4,b=new Uint8Array(values.length*width*4),d=new DataView(b.buffer);values.forEach((v,i)=>{check(v.length===width,"width");v.forEach((x,j)=>d.setFloat32((i*width+j)*4,x,true))});const vi=doc.bufferViews.length;doc.bufferViews.push({buffer:0,byteOffset:binLen,byteLength:b.length});binParts.push(b);binLen+=b.length;let a={bufferView:vi,componentType:5126,count:values.length,type};if(type==="SCALAR"){a.min=[values[0][0]];a.max=[values.at(-1)[0]]}const ai=doc.accessors.length;doc.accessors.push(a);return ai}
  const input=append(times.map(t=>[t]),"SCALAR"),animation={name:"Walk_Loop",samplers:[],channels:[]};
  for(const [t,s] of pairs){const C=norm(mul(inv(tw[t]),sw[s])),Ci=inv(C);let prev=null;
    const out=tracks.get(s).q.map(x=>{const D=mul(inv(sr[s]),norm(x));let q=norm(mul(tr[t],mul(C,mul(D,Ci))));if(prev&&dot(q,prev)<0)q=q.map(x=>-x);prev=q;return q});
    const output=append(out,"VEC4"),si=animation.samplers.length;animation.samplers.push({input,output,interpolation:"LINEAR"});animation.channels.push({sampler:si,target:{node:t,path:"rotation"}});
  }
  doc.animations=[animation];doc.buffers[0].byteLength=binLen;
  const j=enc(JSON.stringify(doc)),jl=Math.ceil(j.length/4)*4,total=28+jl+binLen,output=new Uint8Array(total),dv=new DataView(output.buffer);
  dv.setUint32(0,0x46546c67,true);dv.setUint32(4,2,true);dv.setUint32(8,total,true);dv.setUint32(12,jl,true);dv.setUint32(16,0x4e4f534a,true);output.fill(32,20,20+jl);output.set(j,20);dv.setUint32(20+jl,binLen,true);dv.setUint32(24+jl,0x004e4942,true);let pos=28+jl;for(const b of binParts){output.set(b,pos);pos+=b.length}
  // Independent readback of serialized float32 tracks and preserved target structures.
  const verify=bytes=>{const g=parse(bytes),d=g.doc;check(equal(g.bin.subarray(0,target.bin.length),target.bin),"original BIN changed");
    const restored=JSON.parse(JSON.stringify(d));delete restored.animations;if("animations" in td)restored.animations=td.animations;restored.accessors=restored.accessors.slice(0,td.accessors.length);restored.bufferViews=restored.bufferViews.slice(0,td.bufferViews.length);restored.buffers[0].byteLength=td.buffers[0].byteLength;check(JSON.stringify(restored)===JSON.stringify(td),"original JSON structure changed");
    check(d.animations.length===1&&d.animations[0].channels.length===49&&d.animations[0].name==="Walk_Loop","output animation inventory");
    let oq=new Map(),unit=0,seam=0;for(const c of d.animations[0].channels){const a=d.animations[0].samplers[c.sampler];check(c.target.path==="rotation"&&map.has(c.target.node)&&!oq.has(c.target.node)&&a.interpolation==="LINEAR","output channel");const t=floats(g,a.input,"SCALAR").map(x=>x[0]),q=floats(g,a.output,"VEC4");check(equal(t,times)&&q.length===t.length,"native key times changed");for(const v of q)unit=Math.max(unit,Math.abs(Math.hypot(...v)-1));seam=Math.max(seam,angle(q[0],q.at(-1)));oq.set(c.target.node,q)}
    check(unit<2e-7&&seam<0.001,"float32 norms or seam");
    let maxResidual=0,samples=0;for(let k=0;k<2*times.length-1;k++){const a=Math.floor(k/2),b=Math.min(a+1,times.length-1),f=k%2/2;const sq=sr.slice(),tq=tr.slice();for(const [id,x] of tracks)sq[id]=slerp(x.q[a],x.q[b],f);for(const [id,q] of oq)tq[id]=slerp(q[a],q[b],f);const ss=worlds(sp,sq),tt=worlds(tp,tq);for(const [t,s] of pairs){maxResidual=Math.max(maxResidual,angle(mul(ss[s],inv(sw[s])),mul(tt[t],inv(tw[t]))));samples++}}
    check(maxResidual<0.001,"serialized world-rest delta residual");
    return {channels:oq.size,keys:oq.size*times.length,source_key_times:times.length,readback_joint_samples:samples,duration_seconds:times.at(-1),max_quaternion_norm_error:unit,max_loop_seam_deg:seam,max_global_rest_delta_residual_deg:maxResidual,original_bin_bytes:target.bin.length,original_buffer_sha256:hash(target.bin),preserved_skins:td.skins.length,preserved_accessors:td.accessors.length,preserved_meshes:td.meshes.length};
  };
  const receipt=verify(output);
  // Mutation checks address serialization, not already-proven source deformation.
  const bad=output.slice();bad[28+jl+Math.floor(target.bin.length/2)]^=1;let rejected=false;try{verify(bad)}catch(e){rejected=true}check(rejected,"changed original BIN accepted");
  rejected=false;try{verify(output.subarray(0,output.length-4))}catch(e){rejected=true}check(rejected,"truncated GLB accepted");
  return {output,receipt:{...receipt,output_bytes:output.length,output_sha256:hash(output),mutations_rejected:2}};
}
const [source,target,pins,out]=process.argv.slice(2);
if(process.argv.length!==6)throw Error("Usage: node walk-interchange.mjs UAL1.glb Suit.glb human-motion-candidate.json candidate.glb");
const hash=b=>createHash("sha256").update(b).digest("hex");
const result=walkInterchange(readFileSync(source),readFileSync(target),JSON.parse(readFileSync(pins,"utf8")),hash);
writeFileSync(out,result.output,{flag:"wx"});
console.log(JSON.stringify(result.receipt,null,2));
