// SPDX-License-Identifier: MIT
// Run with node test.js. No audio device or browser is required.
const assert=require("node:assert/strict");
const {stageMix,wav,analyze,match}=require("./sound.js");
const tone=Float32Array.from({length:48000},(_,i)=>.2*Math.exp(-i/5000)*Math.sin(i*2*Math.PI*440/48000));
const a=analyze(tone);
assert(Math.abs(a.hz[0]-440)<3);
assert(Math.abs(a.t60-.72)<.02);
const pair=match(tone,tone.map(x=>x*.3));
assert(Math.abs(analyze(pair[0]).rms-analyze(pair[1]).rms)<1.e-6);
const sources=["Cuero","Surco"].map((name,i)=>({name,label:name,xyz:[i+1,1,1],samples:tone,gain:1,offset:0}));
const mics=["A","B","A","Room","Overhead"].map((name,i)=>({
    name,part:i<2?sources[0]:sources[i-1],xyz:[1,0,1],on:true,gain:1,pattern:.5,yaw:90,pitch:0
}));
const opt={stage:true,shared:true,bleed:true,room:true,finish:"Timber",size:[6,5,3],route:0};
const mix=()=>stageMix(sources,mics,opt);
assert.equal(mix().channels.length,2);
opt.route=1;
const grouped=mix();
assert.deepEqual(grouped.names,["Cuero","Surco","Stage"]);
opt.route=2;
const split=mix();
assert.equal(split.channels.length,5);
assert.equal(new DataView(wav(split.channels)).getUint16(22,true),5);
for(let i=0;i<tone.length;i++){
    assert(Math.abs(grouped.channels[2][i]-split.channels[3][i]-split.channels[4][i])<1.e-6);
}
opt.room=false;
const direct=mix();
assert.notDeepEqual(direct.channels[0],split.channels[0]);
opt.bleed=false;
const isolated=mix();
assert.notDeepEqual(isolated.channels[0],direct.channels[0]);
opt.coupling=true;
const excited=mix();
assert.notDeepEqual(excited.channels[0],isolated.channels[0]);
assert.deepEqual(excited.channels[2],isolated.channels[2]);
mics[0].yaw=-90;
assert(mix().channels[0].every(x=>Math.abs(x)<1.e-8));
opt.shared=false;
assert.equal(mix().channels.length,3);
console.log("Stage routes, direction, bleed, reflections, coupling, response analysis and matching passed.");
