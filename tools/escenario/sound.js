// SPDX-License-Identifier: MIT
"use strict";
const RATE=48000, rad=Math.PI/180;
const length3=v=>Math.hypot(...v), diff=(a,b)=>a.map((v,i)=>v-b[i]);
const direction=m=>[Math.cos(m.yaw*rad)*Math.cos(m.pitch*rad), Math.sin(m.yaw*rad)*Math.cos(m.pitch*rad), Math.sin(m.pitch*rad)];
const polarGain=(m,dot)=>1-m.pattern+m.pattern*dot;
const roomTypes={Curtains:[.18,.18],Timber:[.56,.45],Brick:[.72,.67],Concrete:[.84,.83]};
const resonance={Foundry:750,Cuero:198,Dueto:285,Chispa:335,Madera:1190};
function stageMix(parts, mics, options){
    const dims=options.size;
    const n=Math.max(...parts.map(s=>s.samples.length+Math.round(s.offset*RATE)))+Math.round(.75*RATE);
    const empty=()=>new Float32Array(n);
    const dry=parts.map(p=>{
        const y=empty(), start=Math.round(p.offset*RATE);
        for(let i=0;i<p.samples.length;i++) y[i+start]=p.samples[i]*p.gain;
        return y;
    });
    // Feed forward only. A grain impact can excite a bell but the bell cannot
    // trigger a shake, a scrape or an unbounded acoustic feedback loop.
    const voices=parts.map((p,i)=>{
        if(!options.stage||!options.coupling||!resonance[p.name])return dry[i];
        const y=dry[i].slice(), drive=empty();
        for(let j=0;j<parts.length;j++)if(j!==i){
            const distance=length3(diff(p.xyz,parts[j].xyz)), start=Math.round(distance*RATE/343);
            for(let k=start;k<n;k++)drive[k]+=dry[j][k-start]/(1+distance);
        }
        const w=2*Math.PI*resonance[p.name]/RATE,r=Math.exp(-12/RATE), a=2*r*Math.cos(w);
        let s1=0,s2=0;
        for(let k=0;k<n;k++){
            const z=a*s1-r*r*s2+drive[k]*.0015*Math.sin(w);
            y[k]+=z;s2=s1;s1=z;
        }
        return y;
    });
    const active=mics.filter(m=>m.on && (m.part?parts.includes(m.part):options.shared&&options.stage));
    if(!active.length)throw Error("Turn on at least one microphone.");
    const stereo=[empty(),empty()], stems=new Map();
    const [wall,damping]=roomTypes[options.finish];
    for(const m of active){
        const y=empty(), axis=direction(m);
        const group=m.part?m.part.label:"Stage";
        const name=options.route===1?group:group+" · "+m.name;
        if(options.route && !stems.has(name))stems.set(name,empty());
        for(let j=0;j<parts.length;j++){
            const p=parts[j], v=voices[j];
            if(m.part&&m.part!==p&&(!options.stage||!options.bleed))continue;
            // Direct path plus six first-order image sources. Use different
            // reflection losses for the floor and ceiling.
            for(let side=-1;side<(options.stage&&options.room?6:0);side++){
                const pos=p.xyz.slice(), d=side>>1;
                if(side>=0)pos[d]=(side%2?2*dims[d]:0)-pos[d];
                const vec=diff(pos,m.xyz), dist=Math.max(.05,length3(vec));
                const dot=vec.reduce((s,x,i)=>s+x*axis[i],0)/dist;
                const gain=m.gain*polarGain(m,dot)*(side<0?1:wall*(side===4?.72:1))/(.4+dist);
                const delay=dist*RATE/343,tap=Math.floor(delay), frac=delay-tap;
                const speed=(side<0?1:damping)/(1+.046*dist);
                let state=0;
                for(let i=0;i<n-tap-1;i++){
                    state+=speed*(v[i]-state);
                    y[i+tap]+=gain*(1-frac)*state;
                    y[i+tap+1]+=gain*frac*state;
                }
            }
        }
        const pan=Math.max(0,Math.min(1,m.xyz[0]/dims[0]));
        const l=Math.sqrt(1-pan),r=Math.sqrt(pan), bus=stems.get(name);
        for(let i=0;i<n;i++){
            if(bus)bus[i]+=y[i];
            stereo[0][i]+=y[i]*l;stereo[1][i]+=y[i]*r;
        }
    }
    // A common pad preserves inter-mic levels and phase during export.
    const arrays=[...stereo,...stems.values()];
    let peak=.95;
    for(const x of arrays)for(const v of x)peak=Math.max(peak,Math.abs(v));
    for(const x of arrays)for(let i=0;i<n;i++)x[i]*=.95/peak;
    return {stereo,channels:options.route?[...stems.values()]:stereo,
            names:options.route?[...stems.keys()]:["Left","Right"]};
}
function wav(channels){
    const count=channels.length, stride=count*2, size=channels[0].length*stride;
    const b=new ArrayBuffer(size+44), v=new DataView(b);
    function string(i,s){for(const c of s)v.setUint8(i++,c.charCodeAt(0));}
    const word=(i,x)=>v.setUint16(i,x,true), long=(i,x)=>v.setUint32(i,x,true);
    string(0,"RIFF");long(4,size+36);string(8,"WAVEfmt ");long(16,16);word(20,1);
    word(22,count);long(24,RATE);long(28,RATE*stride);word(32,stride);word(34,16);
    string(36,"data");long(40,size);
    for(let i=0,pos=44;i<channels[0].length;i++)for(const ch of channels){
        v.setInt16(pos,Math.round(Math.min(1,Math.max(-1,ch[i]))*32767),true);pos+=2;
    }
    return b;
}
function spectrum(x,offset,n){
    const re=new Float64Array(n), im=new Float64Array(n);
    for(let i=0,j=0;i<n;i++){
        re[j]=(x[i+offset]||0)*(.5-.5*Math.cos(2*Math.PI*i/n));
        let bit=n>>1;
        while(bit&&(j&bit)){j^=bit;bit>>=1;}
        j|=bit;
    }
    for(let h=1;h<n;h*=2){
        for(let k=0;k<h;k++){
            const c=Math.cos(Math.PI*k/h),s=-Math.sin(Math.PI*k/h);
            for(let a=k,b=k+h;b<n;a+=h*2,b+=h*2){
                const u=re[b]*c-im[b]*s,v=re[b]*s+im[b]*c;
                re[b]=re[a]-u;im[b]=im[a]-v;re[a]+=u;im[a]+=v;
            }
        }
    }
    return re.slice(0,n/2).map((v,i)=>Math.hypot(v,im[i])*4/n);
}
function analyze(x){
    let peak=0, at=0, sum=0;
    for(let i=0;i<x.length;i++){
        if(Math.abs(x[i])>peak){peak=Math.abs(x[i]);at=i;}
        sum+=x[i]*x[i];
    }
    if(peak<.00001)throw Error("The selected clip is silent.");
    const n=16384, bins=spectrum(x,Math.max(0,at-2400),n);
    const peaks=[];
    for(let i=17;i<5000;i++)if(bins[i]>bins[i-1]&&bins[i]>bins[i+1])peaks.push(i);
    peaks.sort((a,b)=>bins[b]-bins[a]);
    const hz=[];
    for(const i of peaks){
        const f=Math.round(i*RATE/n);
        if(hz.every(prev=>Math.abs(prev-f)>30))hz.push(f);
        if(hz.length===4)break;
    }
    // Schroeder integration on the tail following the last strong attack.
    let last=at;
    for(let i=at;i<x.length;i++)if(Math.abs(x[i])>.5*peak)last=i;
    let energy=0;
    for(let i=last;i<x.length;i++)energy+=x[i]*x[i];
    let tail=0, lo, hi;
    for(let i=x.length-1;i>=last;i--){
        tail+=x[i]*x[i];
        if(hi===undefined&&tail>=energy*.0031623)hi=i;
        if(lo===undefined&&tail>=energy*.31623)lo=i;
    }
    return {hz,t60:hi-lo>96?3*(hi-lo)/RATE:null,rms:Math.sqrt(sum/x.length),peak};
}
function match(a,b){
    const x=analyze(a),y=analyze(b);
    const rms=Math.min(.1,.95*x.rms/x.peak,.95*y.rms/y.peak);
    return [a.map(v=>v*rms/x.rms),b.map(v=>v*rms/y.rms)];
}
if(typeof module!=="undefined")module.exports={stageMix,wav,spectrum,analyze,match};
