// Private pages have a recorded anchor. Public trials contain synthesized audio only.
const listeningTest = (() => {
  const player = new Audio();
  const preview = document.querySelector('#vstPlayer audio');
  const memory = new Map();
  let persistent = true;
  let active = null;
  let sequence = 0;
  function stop() {
    ++sequence;
    player.pause();
    if (active) active.setAttribute('aria-pressed', 'false');
    active = null;
  }
  preview.addEventListener('play', stop);
  function load(key) {
    if (memory.has(key)) return memory.get(key);
    try {
      const stored = JSON.parse(localStorage.getItem(key));
      if (stored && Array.isArray(stored.votes)) return stored;
    } catch { persistent = false; }
    return {votes: []};
  }
  function save(key, record) {
    memory.set(key, record);
    try {
      localStorage.setItem(key, JSON.stringify(record));
    } catch { persistent = false; }
  }
  function show(view, state) {
    const {blind, lab, current, paired, clipRoot, index, velocity, pool, download} = state;
    if (!blind || !lab.previous) {
      view.innerHTML = '<p>Blind listening becomes available after a second measured build and a listening render.</p>';
      return;
    }
    const clipKey = paired && pool === 'session' ? 'session-' + velocity : velocity;
    const files = blind.tracks[index][clipKey];
    // A new reference inventory can reuse the same binary and note numbers.
    // Keep those votes separate, including in a browser hosting several reports.
    const inventory = Object.entries(current.validation || {}).sort().flat().join('/');
    const key = ['pulso-blind',current.plugin,current.protocol,inventory,
      blind.previous,current.binary,paired?'reference':'preference'].join('/');
    const record = load(key);
    const trialKey = [index,velocity,pool].join('/');
    if (!record.order) record.order = {};
    if (!(trialKey in record.order)) {
      record.order[trialKey] = crypto.getRandomValues(new Uint8Array(1))[0] & 1;
      save(key, record);
    }
    const first = record.order[trialKey];
    const labels = paired ? ['Reference','A','B'] : ['A','B'];
    const indices = {Reference:2, A:first, B:1-first};
    let voted = record.votes.find(v => v.trial === trialKey);
    const versions = [blind.previous,current.binary];
    const revisions = [lab.previous.revision,current.revision];
    const question = paired ? 'Which take sounds closer to the recording?' : 'Which take do you prefer?';
    view.innerHTML = `<div class="lab-trial"><h3>${question}</h3>
      <p>${paired ? 'Play the reference, then audition both versions.' : 'Audition both versions. The recorded anchor is available in the local comparison.'}
      The order of A and B is randomized. All takes use the same velocity and matched stereo energy.</p>
      <div class="lab-controls">${labels.map(label =>
        `<button class="trial-play" data-listen="${label}" aria-pressed="false">▶ ${label}</button>`).join('')}</div>
      <div class="trial-choices">${['A','B','Tie'].map(choice =>
        `<button data-vote="${choice}" disabled>${choice==='Tie'?'No preference':'Choose '+choice}</button>`).join('')}</div>
      <div id="trialStatus" role="status"></div>
      <div class="lab-controls"><button id="nextTrial">Next stroke →</button><button id="voteDownload">Export votes ↓</button></div>
      <small id="voteCount"></small></div>`;
    const heard = new Set();
    const message = view.querySelector('#trialStatus');
    const choices = [...view.querySelectorAll('[data-vote]')];
    function results(vote) {
      const tally = versions.map(id => record.votes.filter(v => v.chosenBinary === id).length);
      const ties = record.votes.length - tally[0] - tally[1];
      const storage = persistent ? 'Saved in this browser.' : 'Stored for this page session only.';
      const count=record.votes.length;
      view.querySelector('#voteCount').textContent = count + (count===1?' vote · ':' votes · ') + storage;
      view.querySelector('#voteDownload').disabled = !record.votes.length;
      if (vote) {
        const version = i => (i ? 'current' : 'earlier') + ' (' + revisions[i].slice(0,8) + ')';
        const answer = vote.choice === 'Tie' ? 'No preference' : 'You chose ' + vote.choice;
        message.textContent = `${answer}. A was ${version(first)}. B was ${version(1-first)}. Total votes · Earlier ${tally[0]} · Current ${tally[1]} · Ties ${ties}.`;
        choices.forEach(button => {button.disabled = true;});
      }
    }
    results(voted);
    for (const button of view.querySelectorAll('[data-listen]')) {
      button.onclick = async () => {
        stop();
        preview.pause();
        const token = sequence;
        const label = button.dataset.listen;
        active = button;
        button.setAttribute('aria-pressed','true');
        player.src = clipRoot + files[indices[label]];
        player.onended = () => {
          if (token !== sequence) return;
          stop();
          heard.add(label);
          button.classList.add('heard');
          if (!voted && heard.size === labels.length) {
            choices.forEach(choice => {choice.disabled=false;});
            message.textContent = 'All takes played. Choose A, B or no preference.';
          }
        };
        const failed = () => {
          if (token !== sequence) return;
          stop();
          message.textContent = 'Audio unavailable. Check the trial files.';
        };
        player.onerror = failed;
        try { await player.play(); } catch { failed(); }
      };
    }
    for (const button of choices) {
      button.onclick = () => {
        if (record.votes.some(v => v.trial === trialKey) || heard.size !== labels.length) return;
        const choice = button.dataset.vote;
        const vote = {
          trial:trialKey, product:current.plugin, time:new Date().toISOString(),
          protocol:current.protocol, inventory:current.validation?.[pool] || current.protocol,
          preset:current.cases[index].preset, source:current.cases[index].source,
          reference:current.cases[index].reference, note:current.cases[index].note, velocity, pool,
          clips:Object.fromEntries(labels.map(label=>[label,files[indices[label]]])),
          task:paired?'reference':'preference', choice, versions, revisions, first,
          chosenBinary:choice==='Tie'?null:versions[indices[choice]]
        };
        voted = vote;
        record.votes.push(vote);
        save(key,record);
        results(vote);
      };
    }
    view.querySelector('#voteDownload').onclick = () => download('votes', record.votes);
    const next = view.querySelector('#nextTrial');
    const candidates = current.cases.map((_,i)=>(index+i+1)%current.cases.length).filter(i =>
      current.cases[i].verified===current.cases[index].verified &&
      !record.votes.some(v=>v.trial===[i,velocity,pool].join('/')) && i!==index);
    next.disabled = !candidates.length;
    next.onclick = () => state.select(candidates[0], velocity);
  }
  return {show, stop};
})();
