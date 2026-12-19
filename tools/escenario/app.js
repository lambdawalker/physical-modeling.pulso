// SPDX-License-Identifier: MIT
"use strict";
const $=id=>document.getElementById(id);
const message=s=>$("status").textContent=s;
function action(fn){
    return async()=>{try{await fn();}catch(e){message(e.message);}};
}
const click=(id,fn)=>$(id).onclick=action(fn);
function el(tag,parent,text=""){
    const x=document.createElement(tag);x.textContent=text;parent.append(x);return x;
}
const native={};
for(const [name,pcm] of Object.entries(nativePCM)){
    const b=atob(pcm);
    native[name]=Float32Array.from({length:b.length/2},(_,i)=>
        ((b.charCodeAt(i*2)|b.charCodeAt(i*2+1)<<8)<<16>>16)/32768);
    for(const id of ["addSource","native"])el("option",$(id),name);
}
let context,playing;
function stop(){if(playing)playing.stop();playing=null;}
async function play(tracks){
    stop();
    context??=new AudioContext({sampleRate:RATE});
    await context.resume();
    const buf=context.createBuffer(tracks.length,tracks[0].length,RATE);
    tracks.forEach((x,i)=>buf.copyToChannel(x,i));
    playing=context.createBufferSource();playing.buffer=buf;
    playing.connect(context.destination);playing.start();
}
async function decode(file){
    const buf=await new OfflineAudioContext(1,1,RATE).decodeAudioData(await file.arrayBuffer());
    if(buf.duration>20)throw Error("Use an excerpt of 20 seconds or less.");
    const x=new Float32Array(buf.length);
    for(let j=0;j<buf.numberOfChannels;j++){
        const v=buf.getChannelData(j);
        for(let i=0;i<x.length;i++)x[i]+=v[i]/buf.numberOfChannels;
    }
    analyze(x);
    return x;
}
click("stop",stop);
const options={stage:true,free:true,shared:true,bleed:true,coupling:false,room:true,
    patterns:false,size:[9,7,4],finish:"Timber",route:0};
let parts=[],mics=[],selected,serial=0;
function mic(name,part,xyz,pitch,yaw,pattern,gain){
    return {name,part,xyz,pitch,yaw,pattern,gain,on:true};
}
function add(name,x,y,offset){
    if(parts.length===10)throw Error("This stage holds ten instruments.");
    const p={name,label:name+" "+(++serial),xyz:[x,y,Math.min(1,options.size[2])],
        samples:native[name],gain:1,offset,on:true};
    parts.push(p);
    mics.push(mic("A",p,[x-.38,y-.30,1.36],-37,38,.5,1),
              mic("B",p,[x+.48,y,1.46],-44,180,.63,.45));
    mics.at(-1).on=false;selected=p;
}
add("Cuero",2,3,0);add("Foundry",4.5,4.2,.25);add("Semilla",7,3,.125);
$("addSource").value="Dueto";
mics.push(mic("Overhead",null,[4.5,3,3.1],-90,0,.5,.7),mic("Room",null,[4.5,.75,1.6],0,90,0,.6));
function group(x){return x.part===undefined?x.label:(x.part?.label||"Stage")+" · "+x.name;}
const all=()=>[...parts,...mics];
const constrain=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
const live=()=>parts.filter(p=>p.on);
function position(x,d,val){
    const old=x.xyz[d];x.xyz[d]=constrain(val,.05,options.size[d]-.05);
    for(const m of mics)if(m.part===x)position(m,d,m.xyz[d]+x.xyz[d]-old);
}
function toggle(parent,name,obj,key,onchange,disabled=false){
    const label=el("label",parent),box=el("input",label);
    box.type="checkbox";box.checked=obj[key];box.disabled=disabled;
    label.append(name);box.onchange=()=>{obj[key]=box.checked;onchange();};
    return label;
}
function number(parent,name,v,min,max,change,locked=false){
    const box=el("input",el("label",parent,name));
    Object.assign(box,{type:"number",value:+v.toFixed(2),min,max,step:"any",disabled:locked});
    box.onchange=()=>{change(constrain(+box.value,min,max));refresh();};
}
function refresh(){
    $("pick").replaceChildren();$("members").replaceChildren();
    all().forEach(x=>el("option",$("pick"),group(x)).selected=x===selected);
    parts.forEach(p=>toggle($("members"),p.label,p,"on",refresh));
    const p=selected,isMic=p.part!==undefined;
    const locked=isMic?!options.free:!options.stage;
    const editor=$("editor");editor.replaceChildren();
    const grid=el("div",editor);grid.className="numbers";
    ["X · m","Y · m","Height · m"].forEach((name,d)=>number(grid,name,p.xyz[d],.05,options.size[d]-.05,v=>position(p,d,v),locked));
    number(grid,"Gain",p.gain,0,2,v=>p.gain=v);
    if(isMic){
        number(grid,"Yaw °",p.yaw,-180,180,v=>p.yaw=v,locked);
        number(grid,"Pitch °",p.pitch,-90,90,v=>p.pitch=v,locked);
        const row=el("div",editor);row.className="row";
        toggle(row,"Active",p,"on",refresh);
        const pattern=el("select",row);pattern.ariaLabel="Polar pattern";
        for(const [i,n] of ["Omni","Cardioid","Supercardioid","Figure 8"].entries()){
            const o=el("option",pattern,n);o.value=[0,.5,.63,1][i];o.selected=+o.value===p.pattern;
        }
        pattern.onchange=()=>{p.pattern=+pattern.value;refresh();};
    }else{
        number(grid,"Start · s",p.offset,0,8,v=>p.offset=v);
        const row=el("div",editor);row.className="row";
        const file=el("input",el("label",row,"Load stem"),"");
        file.parentNode.className="file";file.type="file";file.accept="audio/*";
        file.onchange=action(async()=>{p.samples=await decode(file.files[0]);p.file=file.files[0].name;refresh();});
        el("button",row,"Restore").onclick=()=>{p.samples=native[p.name];p.file="";refresh();};
        el("small",editor,p.file||"Native performance · 2 s");
    }
    $("remove").disabled=isMic||parts.length===1;
    const sw=$("switches");sw.replaceChildren();
    for(const [key,name] of Object.entries({stage:"Shared stage",free:"Free placement",shared:"Room + overhead",bleed:"Bleed",coupling:"Ensemble resonance",room:"Room geometry",patterns:"3D pickup patterns"})){
        const l=toggle(sw,name,options,key,refresh,!options.stage&&!["stage","free","patterns"].includes(key));
        l.style.display="block";l.style.marginBottom="4px";
    }
    $("size").replaceChildren();
    ["Width · m","Depth · m","Height · m"].forEach((n,d)=>number($("size"),n,options.size[d],3,25,v=>{
        options.size[d]=v;for(const x of all())position(x,d,x.xyz[d]);
    },!options.room));
    $("finish").disabled=!options.room;
    $("route").disabled=!$("record").checked;
    if($("route").disabled)$("route").selectedIndex=0;
    options.route=$("route").selectedIndex;
    const groups=mics.filter(m=>m.on&&(m.part?m.part.on:options.shared&&options.stage))
        .map(m=>options.route===2?group(m):m.part?.label||"Stage");
    $("bands").textContent=options.route?[...new Set(groups)].map((n,i)=>(i+1)+" "+n).join("  /  "):"Stereo mix · all active microphones";
    draw();
}
$("pick").onchange=()=>{selected=all()[$("pick").selectedIndex];refresh();};
for(const n of Object.keys(roomTypes))el("option",$("finish"),n);
$("finish").value=options.finish;
$("finish").onchange=()=>options.finish=$("finish").value;
$("route").onchange=$("record").onchange=refresh;
click("add",()=>{add($("addSource").value,options.size[0]*(.25+Math.random()*.5),options.size[1]*.6,0);refresh();});
click("remove",()=>{parts=parts.filter(p=>p!==selected);mics=mics.filter(m=>m.part!==selected);selected=parts[0];refresh();});
function render(solo=false){
    const sources=solo&&selected.part===undefined?[selected]:live();
    if(!sources.length)throw Error("Enable an instrument in Ensemble.");
    const pickups=solo&&selected.part!==undefined?[{...selected,on:true}]:mics;
    return stageMix(sources,pickups,options);
}
click("play",()=>play(render().stereo));
click("solo",()=>play(render(true).stereo));
click("export",()=>{
    const take=render(),link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([wav(take.channels)],{type:"audio/wav"}));
    link.download="Pulso-Escenario.wav";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),60000);
    message("WAV channel order · "+take.names.join(" / "));
});

// Orthographic view. Dragging inverts the projection at the object's current height.
const scene=$("scene"),g=scene.getContext("2d");
let yaw=-.27,tilt=.55,zoom=1,drag=null,points=[],scale;
function draw(){
    const w=scene.clientWidth,h=scene.clientHeight;
    if(!w||!h)return;
    scene.width=w*devicePixelRatio;scene.height=h*devicePixelRatio;g.scale(devicePixelRatio,devicePixelRatio);
    const [W,D,H]=options.size, c=Math.cos(yaw),s=Math.sin(yaw);
    scale=zoom*Math.min((w-62)/(W*Math.abs(c)+D*Math.abs(s)),(h-55)/((D*Math.abs(c)+W*Math.abs(s))*Math.sin(tilt)+H*Math.cos(tilt)));
    function project([x,y,z]){
        x-=W/2;y-=D/2;z-=H/2;
        return [w/2+scale*(c*x-s*y),h/2-scale*((s*x+c*y)*Math.sin(tilt)+z*Math.cos(tilt))];
    }
    function line(a,b,color,width=1){
        g.strokeStyle=color;g.lineWidth=width;g.beginPath();g.moveTo(...project(a));g.lineTo(...project(b));g.stroke();
    }
    for(let k=0;k<W;k++)line([k,0,0],[k,D,0],"#273840");
    for(let k=0;k<D;k++)line([0,k,0],[W,k,0],"#273840");
    const corners=[[0,0],[0,D],[W,D],[W,0]];
    for(let i=0;i<4;i++){
        const a=corners[i],b=corners[(i+1)%4];
        for(const z of [0,H])line([...a,z],[...b,z],z?"#263a43":"#46616a");
        line([...a,0],[...a,H],"#2d424c");
    }
    points=[];g.textAlign="center";g.font="600 13px system-ui";
    function instrument(obj){
        const [x,y,z]=obj.xyz;
        function path(points,fill,edge){
            g.beginPath();
            for(const vertex of points)g.lineTo(...project(vertex));
            g.closePath();g.fillStyle=fill;g.fill();
            g.strokeStyle=edge;g.lineWidth=1;g.stroke();
        }
        function solid(offset,profile,sides=16){
            const ring=([height,r])=>Array.from({length:sides},(_,i)=>{
                const a=2*Math.PI*(i+.5)/sides;
                return [x+offset+r*Math.cos(a),y+r*Math.sin(a),z+height];
            });
            let base=ring(profile[0]);
            for(const row of profile.slice(1)){
                const top=ring(row);
                for(let j=0;j<sides;j++){
                    const k=(j+1)%sides;
                    const shade=30+15*Math.sin(j*2*Math.PI/sides+yaw);
                    path([base[j],base[k],top[k],top[j]],"hsl(170 44% "+shade+"%)","#61c6b866");
                }
                base=top;
            }
            path(base,"#a3ebd9","#d8fff4");
        }
        g.save();if(!obj.on)g.globalAlpha=.3;
        switch(obj.name){
            case "Cuero":solid(0,[[-.83,.16],[-.4,.27],[-.14,.28],[0,.24]]);break;
            case "Foundry":solid(0,[[-.44,.34],[0,.13]],4);break;
            case "Chispa":case "Dueto":
                solid(-.19,[[-.27,.16],[0,.19]]);solid(.2,[[-.25,.14],[0,.17]]);break;
            case "Semilla":
                for(const dx of [-.14,.14])solid(dx,[[-.46,.032],[-.21,.035],[-.12,.123],[.04,.1],[.11,.024]],10);
                break;
            case "Madera":for(const dx of [-.11,.11])solid(dx,[[-.43,.063],[.06,.063]],10);break;
            case "Surco":solid(0,[[-.55,.07],[-.45,.14],[0,.12],[.07,.06]]);break;
        }
        g.restore();
    }
    for(const obj of all().filter(o=>o.part!==undefined?o===selected||o.on&&(o.part?o.part.on:options.shared&&options.stage):true)){
        const mic=obj.part!==undefined,[x,y,z]=obj.xyz,[u,v]=project(obj.xyz);
        points.push({u,v,obj});
        const ink=!obj.on?"#76878a":mic?"#ffb568":"#5bdfc5";
        line([x,y,0],obj.xyz,ink+"80",1.5);
        if(mic){
            const a=direction(obj);
            if(options.patterns){
                const right=[-Math.sin(obj.yaw*rad),Math.cos(obj.yaw*rad),0];
                const up=[-a[2]*right[1],a[2]*right[0],Math.cos(obj.pitch*rad)];
                for(let j=0;j<10;j++){
                    g.beginPath();
                    for(let i=0;i<=72;i++){
                        const t=i*Math.PI/36,phi=j*Math.PI/10,r=Math.abs(polarGain(obj,Math.cos(t)))*1.45;
                        g.lineTo(...project(obj.xyz.map((q,k)=>q+r*(a[k]*Math.cos(t)+Math.sin(t)*(right[k]*Math.cos(phi)+up[k]*Math.sin(phi))))));
                    }
                    g.fillStyle="#ffb5680d";g.strokeStyle="#ffb56835";g.fill();g.stroke();
                }
            }
            line(obj.xyz,obj.xyz.map((v,k)=>v+.55*a[k]),ink,2);
        }
        if(mic){g.fillStyle=ink;g.beginPath();g.arc(u,v,5,0,Math.PI*2);g.fill();}
        else instrument(obj);
        if(obj===selected){g.strokeStyle="#fff";g.lineWidth=1.5;g.beginPath();g.arc(u,v,mic?9:15,0,Math.PI*2);g.stroke();}
        const label=mic&&obj.part?obj.name:mic?obj.name:obj.label;
        const y0=v+(mic?22:-27);
        g.strokeStyle="#0e181f";g.lineWidth=4;g.fillStyle=ink;g.strokeText(label,u,y0);g.fillText(label,u,y0);
    }
}
scene.onpointerdown=e=>{
    const hit=points.map(p=>({...p,d:Math.hypot(p.u-e.offsetX,p.v-e.offsetY)})).sort((a,b)=>a.d-b.d)[0];
    const obj=hit?.d<15?hit.obj:null;if(obj)selected=obj;
    drag={x:e.clientX,y:e.clientY,obj};scene.setPointerCapture(e.pointerId);refresh();
};
scene.onpointermove=e=>{
    if(!drag)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    drag.x=e.clientX;drag.y=e.clientY;
    if(!drag.obj){yaw+=dx*.008;tilt=constrain(tilt+dy*.008,.18,1.5);}
    else if(drag.obj.part===undefined?options.stage:options.free){
        const a=dx/scale,b=-dy/scale/Math.sin(tilt),o=drag.obj;
        position(o,0,o.xyz[0]+a*Math.cos(yaw)+b*Math.sin(yaw));
        position(o,1,o.xyz[1]-a*Math.sin(yaw)+b*Math.cos(yaw));
    }
    draw();
};
scene.onlostpointercapture=()=>{drag=null;refresh();};
scene.ondblclick=()=>{yaw=-.27;tilt=.55;zoom=1;draw();};
scene.onwheel=e=>{e.preventDefault();zoom=constrain(zoom*Math.exp(-.001*e.deltaY),.5,4);draw();};
window.addEventListener("resize",draw);
refresh();


// The lab never writes into a plug-in or changes its startup state.
let ref,sim=native[$("native").value],refName,simName=$("native").value,trial,choices=[];
function plot(id,x,name,span){
    if(!x)return;
    const a=analyze(x),canvas=$(id+"Plot"),ctx=canvas.getContext("2d");
    const W=canvas.width,H=canvas.height,img=ctx.createImageData(W,H);
    for(let i=0;i<W;i++){
        const bins=spectrum(x,Math.floor(i*span/W),2048);
        for(let y=0;y<H;y++){
            const value=bins[Math.floor(512*(1-y/H))]/a.peak;
            const v=constrain(1+Math.log10(value+1e-7)/4,0,1);
            const k=(y*W+i)*4;
            img.data[k]=13+Math.pow(v,2)*242;img.data[k+1]=25+v*200;
            img.data[k+2]=33+Math.sin(v*3)*145;img.data[k+3]=255;
        }
    }
    ctx.putImageData(img,0,0);
    ctx.fillStyle="#fff";ctx.font="14px system-ui";
    ctx.fillText("12 kHz",10,20);ctx.fillText("0",10,H-10);ctx.fillText((span/RATE).toFixed(2)+" s",W-65,H-10);
    $(id+"Stats").textContent=name+"  ·  Peaks "+a.hz.join(", ")+" Hz  ·  Estimated T60 "+(a.t60?a.t60.toFixed(3)+" s":"unresolved");
}
function reset(){
    trial=null;choices=[];$("results").textContent="";$("advice").textContent="";
    for(const id of ["a","b","voteA","voteB","reveal"])$(id).disabled=true;
}
function compare(){
    stop();reset();comparePlots();
}
function tab(lab){
    stop();$("lab").hidden=!lab;$("stage").hidden=lab;
    $("stageTab").classList.toggle("on",!lab);$("labTab").classList.toggle("on",lab);
    message("");if(lab)comparePlots();else refresh();
}
function comparePlots(){
    const n=Math.max(ref?.length||0,sim.length);
    plot("ref",ref,refName,n);plot("sim",sim,simName,n);
}
click("stageTab",()=>tab(false));click("labTab",()=>tab(true));
$("native").onchange=()=>{simName=$("native").value;sim=native[simName];compare();};
for(const key of ["ref","sim"]){
    const input=$(key+"File");
    input.onchange=action(async()=>{
        const file=input.files[0],x=await decode(file);
        if(key==="ref"){ref=x;refName=file.name;}
        else{sim=x;simName=file.name;$("native").selectedIndex=-1;}
        input.value="";compare();message("");
    });
}
function requireBoth(){if(!ref)throw Error("Import a reference recording first.");}
click("playRef",()=>{requireBoth();return play([ref]);});click("playSim",()=>play([sim]));
click("suggest",()=>{
    requireBoth();
    const a=analyze(ref),b=analyze(sim),ratio=a.hz[0]/b.hz[0];
    const tips=[];
    if(["Semilla","Surco"].includes(simName)){
        tips.push("Match the motion speed and impact density first. Check shell tone and grip on a single gesture.");
    }else if(ratio>.66&&ratio<1.5){
        const cents=Math.round(1200*Math.log2(ratio));
        tips.push(Math.abs(cents)<10?"Dominant peaks agree within 10 cents.":"Try "+cents+" cents of tuning if these peaks are the same mode.");
        if(["Cuero","Dueto","Chispa"].includes(simName))tips.push("For a membrane mode, try "+Math.round(ratio*ratio*100)+"% of the current tension.");
    }else tips.push("Check the articulation and mode identity before retuning.");
    if(a.t60&&b.t60&&Math.abs(a.t60/b.t60-1)>.1)
        tips.push(a.t60>b.t60?"Reduce damping or grip to lengthen the tail.":"Increase damping or grip to shorten the tail.");
    $("advice").textContent=tips.join(" ");
});
click("newTrial",()=>{
    requireBoth();stop();const pair=match(ref,sim),first=crypto.getRandomValues(new Uint8Array(1))[0]&1;
    trial={pair:[pair[first],pair[1-first]],first,heard:[false,false]};
    $("results").textContent="Trial "+(choices.length+1)+" · Listen to both examples.";
    for(const id of ["a","b"])$(id).disabled=false;
    $("voteA").disabled=$("voteB").disabled=true;
});
for(const [i,s] of ["A","B"].entries()){
    click(s.toLowerCase(),async()=>{
        const t=trial;await play([t.pair[i]]);t.heard[i]=true;
        if(trial===t&&t.heard.every(Boolean))$("voteA").disabled=$("voteB").disabled=false;
    });
    click("vote"+s,()=>{
        stop();choices.push({letter:s,reference:i===trial.first});trial=null;
        $("results").textContent=choices.length+" choices recorded. Start another trial or reveal the results.";
        for(const id of ["a","b","voteA","voteB"])$(id).disabled=true;
        $("reveal").disabled=false;
    });
}
click("reveal",()=>{
    const n=choices.filter(c=>c.reference).length;
    $("results").textContent="Reference "+n+" / Simulation "+(choices.length-n)+" · "+
        choices.map((c,i)=>(i+1)+". "+c.letter+" ("+(c.reference?"reference":"simulation")+")").join(" · ");
});
click("reset",reset);reset();
