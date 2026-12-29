const instrumentLab = (() => {
  const root = document.getElementById('lab');
  const view = root.querySelector('#labView');
  const menu = root.querySelector('#labCase');
  const velocityMenu = root.querySelector('#labVelocity');
  const tabs = root.querySelector('#labTabs');
  const axes = {
    spectrum:'Spectrum', envelope:'Envelope', attack:'Attack', evolution:'Evolution',
    auditory:'Auditory', peaks:'Peaks', decay:'Decay', dynamics:'Dynamics', variation:'Variation'
  };
  const panels = {
    'Guidance':guidance, 'Difference map':heatmap, 'Resonances':resonances,
    'Sensitivity':sensitivity, 'Velocity':velocityCurve, '30 hits':repeated,
    'Performance & CPU':performanceTests, 'Blind test':listeningTest.show
  };
  let tab='Guidance', state, resize;
  const text = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const number = (v, n=1) => Number.isFinite(v) ? v.toFixed(n) : '—';
  const sign = (v, n=1) => (v>0?'+':'')+number(v,n);
  const tone = v => v<-.00005 ? 'great' : v>.00005 ? 'warn' : '';
  const delta = (v, n=4) => `<span class="${tone(v)}">${sign(v,n)}</span>`;
  const series = (a, n=4) => a.map(v=>number(v,n)).join(' to ');
  const plural = (n, one, more=one+'s') => n+' '+(n===1?one:more);
  const timing = v => v===0 ? 'at the same time' : number(Math.abs(v),Number.isInteger(v)?0:1)+' ms '+(v<0?'earlier':'later');
  const setting = trial => {
    const tools = ['Matched','Wood stick','Steel comb','Wire brush','Nylon pick'];
    const name = v => trial.control==='Scraper type' ? tools[v] : v;
    return name(trial.from)+' → '+name(trial.to);
  };
  const hitName = c => c.preset+' · '+c.reference+' · MIDI '+c.note;
  const link = label => `<button class="lab-link" data-tab="${label}">${label} →</button>`;
  const table = (labels, rows) => `<div class="lab-scroll"><table>
    <thead><tr>${labels.map(v=>`<th scope="col">${v}</th>`).join('')}</tr></thead>
    <tbody>${rows.map(row=>'<tr>'+row.map(v=>`<td>${v}</td>`).join('')+'</tr>').join('')}</tbody></table></div>`;
  const key = (a,b) => `<div class="lab-key"><span class="great">● ${a}</span><span class="caution">● ${b}</span></div>`;
  function download(label, data) {
    const anchor=document.createElement('a');
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    anchor.href=url;
    anchor.download=state.current.plugin+'-'+label+'.json';
    anchor.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function choose(name) {
    if (!panels[name]) return;
    tab=name;
    render();
    tabs.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
  }
  function render() {
    listeningTest.stop();
    resize?.disconnect();
    for (const button of tabs.children) button.setAttribute('aria-pressed',button.textContent===tab);
    view.replaceChildren();
    panels[tab](view,state);
  }
  for (const label of Object.keys(panels)) {
    const b=document.createElement('button');
    b.textContent=label;
    b.onclick=()=>choose(label);
    tabs.append(b);
  }
  view.addEventListener('click', event=>{
    if (event.target.dataset.tab) choose(event.target.dataset.tab);
    if (event.target.dataset.peer) state.select(Number(event.target.dataset.peer),state.velocity);
    const focus=event.target.closest('[data-priority]');
    if (focus) {
      state.select(Number(focus.dataset.priority),Number(focus.dataset.v));
      root.scrollIntoView({block:'start'});
    }
  });
  function show(data) {
    if (!data.lab) return;
    root.hidden=false;
    const {lab,index,pool,velocity,current}=data;
    const detail=lab.cases[index], item=current.cases[index];
    const row=item[pool].find(r=>r.velocity===velocity);
    const hit=detail[pool].hits.find(r=>r.velocity===velocity);
    const patch=lab.patches[detail.patch];
    state={...data,detail,item,hit,row,patch,download};
    menu.replaceChildren();
    const mixed=current.cases.some(c=>c.verified!==item.verified);
    current.cases.forEach((c,i)=>{
      const cohort=mixed ? (c.verified?'Verified · ':'Provisional · '):'';
      menu.add(new Option(cohort+hitName(c),i));
    });
    menu.value=index;
    velocityMenu.replaceChildren(...item[pool].map(r=>new Option('Velocity '+r.velocity,r.velocity)));
    velocityMenu.value=velocity;
    menu.onchange=()=>data.select(+menu.value,velocity);
    velocityMenu.onchange=()=>data.select(index,+velocityMenu.value);
    const cohort=pool==='values'?'Main takes':pool==='check'?'Extra velocities':'Separate session';
    root.querySelector('#labCaption').textContent=cohort+' · '+item.gesture+' · '+detail.evidence+' · '+lab.patches.length+' distinct setups';
    root.querySelector('#labDownload').onclick=()=>download('diagnostics',lab);
    render();
  }
  function priorities(current,lab,item) {
    const rows=current.cases.map((c,i)=>{
      const data=lab.cases[i], best=data.trials[data.best];
      const worst=c.values.reduce((a,b)=>a.distance>b.distance?a:b);
      const confidence=best?.interval?.[1]<0;
      const flag=data.review.length?'Review profile':best?.risks.length?'Shared control':
        !c.verified?'Confirm labels':confidence?'Try setting':'Listen first';
      const floor=c.values.reduce((sum,v)=>sum+.5*v.spectrum_floor+.35*v.envelope_floor,0)/c.values.length;
      const weight=c.distance-floor;
      return {c,i,best,worst,weight,flag};
    }).filter(r=>r.c.verified===item.verified).sort((a,b)=>b.weight-a.weight);
    const content=rows.map(({c,i,best,worst,weight,flag})=>[
      `<button class="lab-link" data-priority="${i}" data-v="${worst.velocity}">${text(c.preset+' · '+c.reference)}</button>`,
      number(c.distance,4),number(weight,4),worst.velocity,flag,
      best?text(best.control)+' '+setting(best):'—',best?delta(best.delta,4):'—'
    ]);
    return `<details class="lab-priority"><summary>Priorities for all ${rows.length} ${item.verified?'verified':'provisional'} strokes</summary>
      <p>Ranked by distance above the recording spread. Select a stroke to inspect its largest velocity mismatch.</p>
      ${table(['Stroke','Distance','Above spread','Velocity','First step','Trial setting','Change'],content)}
      <p class="lab-note">The spread estimate uses within-reference differences in spectrum and envelope. This ranking is a guide. It does not change the score.</p></details>`;
  }
  function changeSummary(current,lab,item,pool,priorSteps) {
    const rows=current.cases.flatMap((c,i)=>{
      const change=lab.cases[i][pool].change;
      return c.verified===item.verified && change ? [{...change,i,c}] : [];
    });
    const mean=rows.reduce((sum,r)=>sum+r.delta,0)/rows.length;
    const down=rows.filter(r=>r.delta<0).length, up=rows.filter(r=>r.delta>0).length;
    const clear=rows.filter(r=>r.interval[1]<0).length, worse=rows.filter(r=>r.interval[0]>0).length;
    const name=pool==='values'?'Main takes':pool==='check'?'Extra velocities':'Separate session';
    const summary=`${name} · ${down} closer · ${up} farther · mean change ${sign(mean,5)}`;
    const velocities=pool==='values' && Number.isFinite(priorSteps?.[0]?.[0]?.distance)
      ?item.values.map(row=>row.velocity):[];
    const changes=({c,i})=>velocities.map((_,j)=>c.values[j].distance-priorSteps[i][j].distance);
    const allSteps=rows.flatMap(changes);
    const count=allSteps.filter(v=>v>.005).length;
    const review=velocities.length?`<p>${allSteps.filter(v=>v<0).length} of ${allSteps.length} individual velocities moved closer. ${count} rose by more than 0.005. Select any velocity change to inspect that hit.</p>`:'';
    const content=rows.sort((a,b)=>b.delta-a.delta).map(({c,i,delta:d,interval})=>[
      `<button class="lab-link" data-peer="${i}">${text(c.preset+' · '+c.reference)}</button>`,
      delta(d,5),...changes({c,i}).map((v,j)=>
        `<button class="lab-link" data-priority="${i}" data-v="${velocities[j]}">${delta(v,5)}</button>`),
      series(interval,5),interval[1]<0?'Below zero':interval[0]>0?'Above zero':'Includes zero'
    ]);
    const anchor=item[pool].at(-1).velocity;
    return `<details class="lab-priority" id="changeSummary">
      <summary>${summary}</summary>
      <p>Compared with <code>${text(lab.previous.revision.slice(0,8))}</code> over ${rows.length} ${item.verified?'verified':'provisional'} strokes. Dynamics use velocity ${anchor} as the anchor. ${pool==='values'?'':'This check stays separate from the main score.'}</p>
      <p>95% paired intervals · ${clear} below zero · ${worse} above zero · ${rows.length-clear-worse} include zero.</p>
      ${review}
      ${table(['Stroke','Change',...velocities.map(v=>'V'+v),'95% paired interval','Range'],content)}
      <p class="lab-note">The mean includes every listed stroke. Each interval describes resampling of the available takes for one stroke. No adjustment for multiple comparisons is applied.</p></details>`;
  }
  function guidance(view, {row,hit,detail,item,current,lab,pool,priorSteps}) {
    const trial=detail.trials[detail.best];
    const a=row.acoustic;
    const peers=detail.peers;
    const conflicts=peers.filter(p=>p.conflict);
    const peak=a.dominant && a.ref_dominant ? sign(a.dominant-a.ref_dominant)+' Hz' : '—';
    const local=hit.map.peak, band=local%lab.hz.length, t=Math.floor(local/lab.hz.length);
    const split=conflicts.length>0;
    const best=trial && pool==='values';
    const suggestion=best ? `<strong class="great">${text(trial.control)} · ${setting(trial)}</strong>
      <p>Measured change ${delta(trial.delta,5)} across the main velocities. ${trial.risks.length ?
        'Review '+plural(trial.risks.length,'other stroke')+' that worsened by more than 0.005.' :
        'No other tested stroke on this patch rose by more than 0.005.'}</p>
      ${trial.interval?`<p class="lab-note">95% interval on the change · ${series(trial.interval,5)}. ${trial.interval[1]<0?'The interval stays below zero.':'The gain may depend on the takes.'}</p>`:''}` :
      pool!=='values' ? '<p>Use these takes to check generalization. Experiment rankings use the main takes.</p>' :
      '<p>No individual control improved at least two velocities and the stroke mean by 0.00025. Inspect the strongest energy difference.</p>';
    const interval=detail[pool].interval;
    view.innerHTML=`<div class="lab-columns">
      <article><h3>What differs at velocity ${row.velocity}</h3>
       <div class="reading">${peak}</div>
       <small>Strongest peak · VST3 minus recording</small>
       <p>The attack peaks ${timing(a.rise-a.ref_rise)}. The VST3 reaches 90% of its energy ${timing(row.tail-row.ref_tail)}.</p>
       <p>${sign(hit.map.db)} dB near ${lab.hz[band]} Hz at ${lab.time[t]}–${lab.time[t+1]} ms.</p>
       ${link('Difference map')}</article>
      <article><h3>${split?'Review the shared profile':'First experiment'}</h3>
       ${split?`<p class="caution">${plural(conflicts.length,'other recording set')} on this MIDI setup sound${conflicts.length===1?'s':''} different. Check the labels and try separate profiles before changing a shared default.</p>`:''}
       ${suggestion}
       ${link('Sensitivity')}</article>
      <article><h3>How much the takes vary</h3>
       <div class="reading">${series(interval)}</div>
       <small>95% bootstrap interval · stroke distance</small>
       <p>At this velocity · ${series(hit.interval)}. ${plural(row.unique_reference_files,'distinct file')} across three recorded takes. Three takes limit precision.</p>
       ${link('30 hits')}</article>
    </div>`;
    const change=detail[pool].change;
    if (change) {
      const [lo,hi]=change.interval;
      const status=hi<0?'Closer across resampled takes':lo>0?'Farther across resampled takes':'Change within take variability';
      view.insertAdjacentHTML('beforeend',`<div class="build-change">
        <div><b>${status}</b> · ${delta(change.delta,5)} against <code>${text(lab.previous.revision.slice(0,8))}</code>
          <p class="lab-note">Stroke distance · 95% paired interval ${series(change.interval,5)} · ${lab.samples.toLocaleString('en-US')} resamples</p>
        </div>${link('Blind test')}</div>`);
    }
    if (peers.length && pool==='values') {
      const rows=peers.map(p=>{
        const c=current.cases[p.peer];
        const v=c[pool].find(v=>v.velocity===row.velocity);
        const title=text(c.preset+' · '+c.reference);
        return [`<button class="lab-link" data-peer="${p.peer}">${title}</button>`,
          number(v.acoustic.ref_dominant,0),v.ref_tail,sign(p.excess,3),
          p.conflict?'<span class="caution">Check profile</span>':'Similar'];
      });
      view.insertAdjacentHTML('beforeend',table(['Same note and controls','Peak Hz','T90 ms','Excess','Mapping'],rows)+
        '<p class="lab-note">Excess compares two main recording sets after allowing for take spread. A flag requires excess above 0.035 at two or more velocities. Verify the gesture before splitting a profile.</p>');
    }
    if(pool==='values') view.insertAdjacentHTML('beforeend',priorities(current,lab,item));
    if(change) view.insertAdjacentHTML('beforeend',changeSummary(current,lab,item,pool,priorSteps));
  }
  function sensitivity(view,{detail,current}) {
    const trials=detail.trials.slice().sort((a,b)=>a.delta-b.delta);
    const rows=trials.map(t=>[
      text(t.control),setting(t),delta(t.delta,5),t.interval?series(t.interval,5):'—',delta(t.sharedDelta,5),
      ...t.velocity.map(v=>delta(v)),...Object.keys(axes).map(k=>delta(t.axes[k]))
    ]);
    view.innerHTML=`<h3>One control at a time</h3>
      <p>The host replayed three takes per velocity with each setting. Green means a smaller gap, red means a larger gap. Shared change averages all tested strokes using that patch and control.</p>
      <div class="lab-controls"><label>Rank by <select aria-label="Rank controls" id="rankControl"></select></label></div>
      <div id="trialTable"></div>
      <p class="lab-note">Tests use main takes at 43, 85 and 113. The paired interval applies to the change in distance. Settings use host units. A zero means no measurable change at the precision shown.</p>`;
    const headers=['Parameter','Setting','Distance','95% interval','Shared','V43','V85','V113',...Object.values(axes)];
    const picker=view.querySelector('select');
    for (let i=2;i<headers.length;i++) if(i!==3) picker.add(new Option(headers[i],i));
    picker.onchange=()=>{
      const col=+picker.value;
      const score=t=>[t.delta,null,t.sharedDelta,...t.velocity,...Object.keys(axes).map(k=>t.axes[k])][col-2]??Infinity;
      const sorted=trials.map((t,i)=>({t,i})).sort((a,b)=>score(a.t)-score(b.t));
      const columns=[0,1,col,...headers.map((_,i)=>i).filter(i=>i>1&&i!==col)];
      const content=table(columns.map(i=>headers[i]),sorted.map(r=>columns.map(i=>rows[r.i][i])));
      const risks=sorted.flatMap(({t})=>t.risks.length ? [
        text(t.control)+' → '+t.to+' increases the distance for '+
        t.risks.map(i=>text(hitName(current.cases[i]))).join(', ')+'.'] : []);
      view.querySelector('#trialTable').innerHTML=content+(risks.length ?
        '<details><summary>Other strokes affected</summary><p>'+risks.join('</p><p>')+'</p></details>':'');
    };
    picker.onchange();
  }
  function heatmap(view,{hit,lab}) {
    view.innerHTML=`<h3>Energy difference · VST3 minus recording</h3>
      <p class="lab-note">Select a cell or use the arrow keys. The time bins widen as the sound fades.</p>
      <div class="lab-controls"><output aria-live="polite"></output>
        <span class="map-key mono">−30<i class="scale"></i>+30 dB</span></div>
      <canvas tabindex="0" class="difference" aria-label="Signed difference in stereo band power, time left to right and frequency increasing upward"></canvas>
      <p class="lab-note">Blue indicates missing energy and orange indicates excess. The map compares median energy across individually normalized takes. Dark cells fall below the −60 dB display gate on both sides. The outline starts at the strongest shape mismatch.</p>`;
    const canvas=view.querySelector('canvas'), output=view.querySelector('output');
    const cols=lab.time.length-1, rows=lab.hz.length;
    const left=54, top=14, bottom=26;
    let dx,dy, selection=hit.map.peak;
    // Stored in time-major order, with the 41 frequency bands contiguous.
    const cell=i=>lab.codes.indexOf(hit.map.grid[i]);
    const clamp=(x,limit)=>Math.max(0,Math.min(limit-1,x));
    function draw(){
      const w=canvas.clientWidth, h=canvas.clientHeight;
      if (!w || !h) return;
      const ratio=window.devicePixelRatio || 1;
      canvas.width=ratio*w;canvas.height=ratio*h;
      const ctx=canvas.getContext('2d');
      ctx.scale(ratio,ratio);
      dx=(w-left-16)/cols;
      dy=(h-top-bottom)/rows;
      for(let i=0;i<rows*cols;i++){
        const code=cell(i);
        if (!code) continue;
        const value=code-31, weight=Math.sqrt(Math.abs(value)/30);
        const rgb=value<0?[85,159,245]:[255,137,95];
        const color=[40,49,57].map((v,n)=>Math.round(v+(rgb[n]-v)*weight));
        ctx.fillStyle='rgb('+color.join(',')+')';
        ctx.fillRect(left+Math.floor(i/rows)*dx,top+(rows-1-i%rows)*dy,dx+.35,dy+.35);
      }
      ctx.fillStyle='#b4c0c8';ctx.font='11px monospace';ctx.textAlign='right';
      for(let r=0;r<rows;r+=5)ctx.fillText(lab.hz[r]+'',left-7,top+(rows-.5-r)*dy+3);
      ctx.textAlign='center';
      const ticks=w<550?[0,100,250,700]:[0,50,100,200,400,700,1000,1300];
      for(const t of ticks)ctx.fillText(t+' ms',left+lab.time.indexOf(t)*dx,h-8);
      const col=Math.floor(selection/rows), row=selection%rows;
      ctx.strokeStyle='#fff';ctx.lineWidth=1.5;
      ctx.strokeRect(left+col*dx,top+(rows-1-row)*dy,dx,dy);
      const value=cell(selection);
      output.textContent=lab.time[col]+'–'+lab.time[col+1]+' ms · '+lab.hz[row]+' Hz · '+
        (value===0?'Below gate':sign(value-31,0)+' dB');
    }
    function point(event) {
      if(!dx)return;
      const rect=canvas.getBoundingClientRect();
      const col=clamp(Math.floor((event.clientX-rect.left-left)/dx),cols);
      const row=rows-1-clamp(Math.floor((event.clientY-rect.top-top)/dy),rows);
      const i=col*rows+row;
      if(i!==selection){selection=i;draw();}
    }
    canvas.onpointermove=point;
    canvas.onpointerdown=point;
    canvas.onkeydown=event=>{
      const step={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[event.key];
      if(!step)return;
      event.preventDefault();
      selection=rows*clamp(Math.floor(selection/rows)+step[0],cols)+clamp(selection%rows+step[1],rows);
      draw();
    };
    resize=new ResizeObserver(draw);
    resize.observe(canvas);
    draw();
  }
  // Numeric time/velocity axes with breaks wherever a mode drops below the gate.
  function trace(lines,unit,xUnit,digits=0){
    const all=lines.flat().filter(([,y])=>Number.isFinite(y));
    if (!all.length) return '<small>No measurements above the noise floor</small>';
    const maxX=Math.max(...all.map(v=>v[0]),1);
    const ys=all.map(v=>v[1]),low=Math.min(...ys),high=Math.max(...ys);
    const pad=Math.max((high-low)*.12,.5);
    const x=v=>60+v*390/maxX;
    const y=v=>155-(v-low+pad)*128/(high-low+2*pad);
    let graph='';
    for (let t=0;t<=4;t++){
      const xx=maxX*t/4, yy=low-pad+(high-low+2*pad)*t/4;
      graph+=`<path stroke="#323f48" d="M60 ${y(yy)}H450"/>
        <text x="52" y="${y(yy)+4}" text-anchor="end">${number(yy,digits)}</text>
        <text x="${x(xx)}" y="173" text-anchor="middle">${Math.round(xx)}</text>`;
    }
    lines.forEach((points,i)=>{
      const color=i?'var(--orange)':'var(--mint)';
      let pen=false, path='', dots='';
      for(const [a,b] of points) {
        if(!Number.isFinite(b)){pen=false;continue;}
        path+=(pen?'L':'M')+x(a)+' '+y(b)+' ';
        dots+=`<circle cx="${x(a)}" cy="${y(b)}" r="3" fill="${color}"><title>${a} ${xUnit} · ${number(b,digits)} ${unit}</title></circle>`;
        pen=true;
      }
      graph+=`<path d="${path}" fill="none" stroke="${color}" stroke-width="2"/>${dots}`;
    });
    return `<svg class="trace" viewBox="0 0 480 184" role="img" aria-label="${unit} over ${xUnit}">
      <text x="60" y="14">${unit}</text><text x="450" y="14" text-anchor="end">${xUnit}</text>${graph}</svg>`;
  }
  function resonances(view,{hit,lab}){
    const modes=hit.modes;
    view.innerHTML=`<h3>Resonances across the strike</h3><p class="lab-note">Only peaks that recur in at least two takes are shown. Broadband shakers and scrapers can have few stable peaks.</p>`;
    if(!modes.length){
      view.insertAdjacentHTML('beforeend','<p>No repeatable peak cleared the noise gate. Compare energy bands for this hit.</p>'+link('Difference map'));
      return;
    }
    const labels=modes.map(([a,b])=>number(a?.hz)+' → '+number(b?.hz)+' Hz');
    view.insertAdjacentHTML('beforeend',`<div class="lab-controls"><label>Peak <select id="modePicker"></select></label></div>
      ${key('VST3','Reference')}<div id="modeCharts"></div>`);
    const picker=view.querySelector('#modePicker');
    labels.forEach((label,i)=>picker.add(new Option(label,i)));
    picker.onchange=()=>{
      const [ref,vst]=modes[picker.value];
      const series=[vst,ref].map(mode=>mode?.points||[]);
      const plot=(axis,unit)=>trace(series.map(points=>points.map((p,i)=>[lab.trackTimes[i],p?.[axis]])),unit,'ms',1);
      const rows=[];
      for(const [name,m] of [['Reference',ref],['VST3',vst]]){
        if (!m) continue;
        const last=m.points.findLastIndex(Boolean), end=m.points[last];
        rows.push([name,number(m.hz),sign(m.db),m.takes,lab.trackTimes[last],last?sign(end[0]-m.points[0][0]):'—',last?sign(end[1]):'—']);
      }
      view.querySelector('#modeCharts').innerHTML=`<div class="lab-columns">
        <article><h4>Pitch drift</h4>${plot(0,'Hz')}</article>
        <article><h4>Decay from onset</h4>${plot(1,'dB')}</article></div>
        ${table(['Source','Peak Hz','Strength dB','Takes','Last ms','Drift Hz','Level Δ dB'],rows)}
        <p class="lab-note">Strength is relative to the loudest peak in the first 80 ms. Traces track local peaks in 40 ms windows. Last time and changes refer to each track’s own final detectable window. Dashes mark missing observations.</p>`;
    };
    picker.onchange();
  }
  function velocityCurve(view,{item,patch}) {
    const sweep=patch.sweep;
    const ref=item.values;
    const anchor=sweep.find(p=>p.velocity===113).level;
    const refAnchor=ref.find(p=>p.velocity===113).ref_db;
    const level=s=>s.count?s.level-anchor:null;
    const drops=[], gaps=[];
    for(let i=1;i<sweep.length;i++){
      const a=sweep[i-1],b=sweep[i];
      if(!a.count || !b.count) continue;
      if(b.level<a.level-1)drops.push(a.velocity+'–'+b.velocity);
      if(Math.abs(Math.log2(b.brightness/a.brightness))>.6)gaps.push(a.velocity+'–'+b.velocity);
    }
    const silent=sweep.filter(v=>!v.count).map(v=>v.velocity);
    const matched = patch.transitions || [];
    const replay = matched.length ? `<h4>Same starting state</h4>
      <p class="lab-note">For each flagged step, two fresh instances played ${matched[0].attempts} strikes each. The rows compare the same strike numbers. A positive level change means the higher velocity played louder.</p>
      ${table(['Step','Level Δ dB','Quieter pairs','Centroid Δ octaves','Jumps > 0.6 octave','Result'],matched.map(t=>{
        const level=t.db < -1, color=Math.abs(t.octaves)>.6;
        const status=t.pairs!==t.attempts?'Missing pairs':level||color?'Persists in median':'Within thresholds';
        const style=level||color||t.pairs!==t.attempts?'warn':'great';
        return [t.lower+'–'+t.upper,sign(t.db,2),t.pairs?t.quieter+' / '+t.pairs:'—',
          sign(t.octaves,2),t.pairs?t.jumps+' / '+t.pairs:'—',
          `<span class="${style}">${status}</span>`];
      }))}` : '';
    view.innerHTML=`<h3>Velocity response · 16 steps</h3>
      ${key('VST3','Main recordings')}
      <div class="lab-columns"><article><h4>Level relative to velocity 113</h4>
      ${trace([sweep.map(v=>[v.velocity,level(v)]),ref.map(v=>[v.velocity,v.ref_db-refAnchor])],'dB','MIDI velocity',1)}</article>
      <article><h4>Spectral centroid</h4>
      ${trace([sweep.map(v=>[v.velocity,v.brightness]),ref.map(v=>[v.velocity,v.ref_centroid])],'Hz','MIDI velocity')}</article></div>
      <p class="lab-note">Recording markers show the three measured velocities. Each VST3 step uses three strikes as player variation advances. Peak is the maximum absolute sample across those strikes.</p>
      <div class="lab-values">
        <span>Level drops above 1 dB · ${drops.join(', ')||'None'}</span>
        <span>Centroid jumps above 0.6 octave · ${gaps.join(', ')||'None'}</span>
        ${silent.length?'<span class="warn">Silent at '+silent.join(', ')+'</span>':''}
      </div>
      ${replay}
      <h4>Sequential sweep</h4>
      ${table(['Velocity','Level dBFS','Centroid Hz','Attack ms','T90 ms','Peak','Hits'],
              sweep.map(v=>[v.velocity,number(v.level),number(v.brightness,0),number(v.attack),number(v.tail,0),number(v.peak,4),v.count]))}`;
  }
  function repeated(view,{detail,patch}) {
    const a=detail.reference, b=patch.repeated;
    const metrics=[['level','Level · dBFS'],['peakHz','Strongest peak · Hz'],['brightness','Centroid · Hz'],['attack','Attack peak · ms'],['tail','T90 · ms']];
    const cell=q=>q ? q.map(v=>number(v)).join(' / ') : '—';
    const width=q=>q ? q[2]-q[0] : null;
    view.innerHTML=`<h3>Repeated hits at velocity 85</h3>
      <p>Each row shows the 10th percentile, median and 90th percentile. Positive differences mean the VST3 varies more across hits.</p>
      ${table(['Measure','Reference · '+a.count,'VST3 · '+b.count,'Spread Δ'],metrics.map(([k,title])=>
          [title,cell(a[k]),cell(b[k]),a[k]&&b[k]?sign(width(b[k])-width(a[k])):'—']))}
      <p>Median distance between takes · Reference <b>${number(a.spread,4)}</b> · VST3 <b>${number(b.spread,4)}</b></p>
      <p class="lab-note">The host repeats one note and velocity 30 times while the player state advances. The smaller reference set gives a rough estimate of natural variation.</p>`;
  }
  function performanceTests(view,{lab,detail,patch}) {
    const p=patch.performance, previous=lab.previous;
    const prior=previous?.machine===lab.machine ? previous.cpu[detail.patch] : null;
    const stop=p.stop<0?'CC123':'MIDI '+p.stop;
    view.innerHTML=`<div class="lab-columns">
      <article><h3>Choke or stop</h3><div class="reading">${sign(p.stopDb)} dB</div>
        <p>${stop} at ${p.stopMs} ms. ${p.stopDb===null?'Too little ring remained to measure.':p.stopDb>0?'More energy remained after the stop. Check the damping response.':'Level change against a free hit, 15–200 ms after stopping.'}</p></article>
      <article><h3>Overlapping strikes</h3><div class="reading">${sign(p.overlapDb)} dB</div>
        <p>Difference from adding two isolated hits ${p.doubleMs} ms apart, relative to their sum. Includes variation, contact and limiting.</p></article>
      <article><h3>Residual energy</h3><div class="reading">${sign(p.residualDb)} dB</div>
        <p>400–1,000 ms after the final strike, relative to the roll. Maximum sample across gestures · ${number(p.peak,4)}.</p></article></div>
      <h3>Roll and alternating strokes</h3>
      ${key('MIDI '+p.note,'Alternating '+p.note+' / '+p.alternate)}
      ${trace([p.roll,p.alternating].map(levels=>levels.map((v,i)=>[i+1,v])),'dBFS','strike',1)}
      <p class="lab-note">Sixteen onsets spaced ${p.gapMs} ms apart at velocity 85. The second sequence alternates hands, bodies or contact strokes according to the instrument. Levels include ringing from earlier impacts.</p>
      <h3 style="margin-top:20px">Processing cost · % of one CPU core</h3>
      ${table(['Workload','Mean','95th percentile','Earlier mean','Change in points'],['idle','roll'].map(k=>{
        const c=p.cpu[k],old=prior?.[k];
        return [k==='idle'?'Idle':'Dense roll',number(c.mean,3),number(c.p95,3),number(old?.mean,3),old?delta(c.mean-old.mean,3):'—'];
      }))}
      <p class="lab-note">${text(lab.machine)} · ${lab.rate} Hz · ${lab.frames} samples per block · median of three passes. Timings cover VST3 processor thread work. Scheduling and CPU frequency can vary. ${prior?'Earlier build '+text(previous.revision.slice(0,8))+'.':'A compatible earlier CPU run is needed for a change.'}</p>`;
  }
  return {show, choose};
})();
