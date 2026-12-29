// A workspace report can use the matching comparison built beside it.
// Recording filenames stay in the instrument's ignored directory.
function loadLocalComparison(media) {
  if (media.binary !== current.binary || media.protocol !== current.protocol) return;
  const validation = current.validation || {};
  if (Object.keys(media.validation).length !== Object.keys(validation).length ||
      Object.keys(validation).some(key => media.validation[key] !== validation[key])) return;

  clipRoot = 'private/comparison/audio/';
  clips = media.clips;
  solos = media.solos;
  blind = media.blind?.previous === lab?.previous?.binary ? media.blind : undefined;
  byId('showBlind').hidden = !blind;
  paired = true;
  const edition = byId('edition');
  document.title = document.title.replace(edition.textContent, media.edition);
  edition.textContent = media.edition;
  byId('playbackHelp').textContent = media.help;
  display();
}

if (location.protocol === 'file:' || ['localhost','127.0.0.1','[::1]'].includes(location.hostname)) {
  const local = document.createElement('script');
  local.src = 'private/comparison/audio/checkout.js';
  document.head.append(local);
}
