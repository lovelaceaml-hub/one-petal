'use strict';
// Play the two private movies in sequence with a separate, visible, official
// player between them. The browser never draws the online video into a canvas.
const byId = id => document.getElementById(id);
const main = byId('screen'), arrival = byId('arrival'), back = byId('return');
const reels = [arrival, back];
const lengthChoice = byId('length');
const state = () => document.body.dataset.state;
const message = text => { byId('status').textContent = text; };
const show = (id, shown) => { byId(id).hidden = !shown; };
let current, player, playerAPI, generation = 0, mouseTimer, statusTimer;
let captions = false, waiting = false, requestPlay, removeWatch;
const VIDEO = 'RY3l-WpwWO8';

function controls() {
  const next = document.fullscreenElement ? 'Leave fullscreen' : 'Enter fullscreen';
  byId('full').title = next;
  byId('full').setAttribute('aria-label', next);
  main.classList.add('controls');
  clearTimeout(mouseTimer);
  if (state() === 'reel' && current && !current.paused) {
    mouseTimer = setTimeout(() => main.classList.remove('controls'), 1800);
  }
}
main.addEventListener('pointermove', controls);
document.addEventListener('fullscreenchange', controls);
byId('full').hidden = !document.fullscreenEnabled;
byId('full').onclick = async function () {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await main.requestFullscreen();
    this.blur();
  } catch { message('Use your browser’s fullscreen command.'); }
};
function stage(name, movie = null) {
  ++generation;
  clearTimeout(statusTimer);
  waiting = false;
  requestPlay = null;
  removeWatch?.();
  removeWatch = null;
  const old = player;
  player = undefined;
  if (old) { try { old.destroy(); } catch { /* removing the iframe also stops playback */ } }
  byId('socket').replaceChildren();
  current = movie;
  document.body.dataset.state = name;
  for (const reel of reels) {
    if (reel !== movie) reel.pause();
    reel.hidden = reel !== movie;
    reel.controls = reel === movie;
    if (reel.textTracks[0]) reel.textTracks[0].mode = captions ? 'showing' : 'hidden';
  }
  const start = name === 'start', onTV = name === 'tv';
  show('cover', start);
  show('options', start);
  show('foot', start);
  show('wall', onTV);
  show('home', !start);
  show('continue', onTV);
  show('captions', !onTV);
  for (const id of ['retry','source','resume']) show(id, false);
  message('');
  controls();
  return generation;
}
function home(label = 'Play film') {
  stage('start');
  byId('play').querySelector('span').textContent = label;
  for (const reel of reels) if (reel.readyState) reel.currentTime = 0;
}
byId('home').onclick = () => home();
lengthChoice.onchange = () => show('duration', lengthChoice.value !== 'all');
function applyCaptions() {
  byId('captions').setAttribute('aria-pressed', String(captions));
  for (const reel of reels) {
    if (reel.textTracks[0]) reel.textTracks[0].mode = captions ? 'showing' : 'hidden';
  }
}
byId('captions').onclick = () => { captions = !captions; applyCaptions(); };

async function playMovie(reel, startAt = 0) {
  const token = stage('reel', reel);
  if (reel.currentTime !== startAt) reel.currentTime = startAt;
  if (reel === arrival) back.preload = 'auto';
  async function attempt() {
    if (token !== generation) return;
    try {
      await reel.play();
    } catch (err) {
      if (token !== generation || err.name === 'AbortError') return;
      if (err.name === 'NotAllowedError') {
        message('Press Play to continue with sound.');
        show('resume', true);
        requestPlay = attempt;
      } else {
        message('The local film could not load. Keep both MP4s beside this player.');
      }
    }
  }
  await attempt();
}
for (const reel of reels) {
  reel.addEventListener('playing', () => {
    if (current !== reel) { reel.pause(); return; }
    show('resume', false);
    message('');
    controls();
  });
  reel.addEventListener('pause', controls);
  reel.textTracks.onchange = () => {
    if (current !== reel || !reel.textTracks[0]) return;
    const on = reel.textTracks[0].mode === 'showing';
    if (on !== captions) { captions = on; applyCaptions(); }
  };
  reel.addEventListener('error', () => {
    if (current === reel) message('Could not read a reel. Check the film folder.');
  });
}
arrival.onended = () => { if (current === arrival && arrival.ended) enterTV(); };
back.onended = () => { if (current === back && back.ended) home('Replay film'); };
byId('play').onclick = () => playMovie(arrival);
byId('visit').onclick = () => playMovie(arrival, 89.5);
byId('continue').onclick = () => playMovie(back);
byId('resume').onclick = () => requestPlay?.();
byId('retry').onclick = () => enterTV();
document.addEventListener('keydown', event => {
  if (!current || event.defaultPrevented || event.metaKey || event.ctrlKey ||
      event.altKey || event.target.closest('input,select,button,a,video,iframe')) return;
  if (event.code === 'Space') {
    event.preventDefault();
    if (current.paused) current.play().catch(() => {});
    else current.pause();
  }
});

function getAPI() {
  if (window.YT?.Player) return Promise.resolve(window.YT);
  if (playerAPI) return playerAPI;
  playerAPI = new Promise((resolve, reject) => {
    const tag = document.createElement('script');
    tag.src = 'https://www.youtube.com/iframe_api';
    const fail = () => {
      tag.remove();
      clearTimeout(timer);
      playerAPI = null;
      reject(new Error('YouTube API unavailable'));
    };
    const timer = setTimeout(fail, 12000);
    tag.onerror = fail;
    window.onYouTubeIframeAPIReady = () => {
      clearTimeout(timer);
      resolve(window.YT);
    };
    document.head.appendChild(tag);
  });
  return playerAPI;
}
// Only load the API after the viewer starts the screening. No external video
// exists until the previous picture has ended and the TV itself is visible.
arrival.addEventListener('playing', () => getAPI().catch(() => {}));

async function enterTV() {
  const token = stage('tv');
  const active = () => token === generation && state() === 'tv';
  function failure(detail) {
    if (!active()) return;
    clearTimeout(statusTimer);
    waiting = false;
    removeWatch?.();
    show('resume', false);
    message(detail);
    show('retry', true);
    show('source', true);
  }
  if (location.protocol === 'file:') {
    failure('Open with Play One Petal.py to enable the official player.');
    return;
  }
  message('Connecting to WE DO…');
  statusTimer = setTimeout(() => failure('Check your connection or click the television.'), 16000);
  let YT;
  try { YT = await getAPI(); }
  catch { failure('The official player could not load.'); return; }
  if (!active()) return;
  const clip = {videoId: VIDEO, startSeconds: 0};
  if (lengthChoice.value === '10') clip.endSeconds = 10;
  const target = document.createElement('div');
  byId('socket').appendChild(target);
  let ready = false, started = false;
  function cue() {
    if (!ready || started || !active() || !waiting || document.hidden) return;
    const r = byId('socket').getBoundingClientRect();
    const visible = Math.max(0, Math.min(r.bottom,innerHeight)-Math.max(r.top,0)) *
                    Math.max(0, Math.min(r.right,innerWidth)-Math.max(0,r.left));
    if (r.height < 200 || r.width < 200 || visible < r.height * r.width * .55) {
      message('Show the whole TV or rotate your device to play the introduction.');
      return;
    }
    waiting = false;
    try {
      player.loadVideoById(clip);
    } catch { failure('Click the TV to play WE DO.'); }
  }
  const valid = () => active() && waiting;
  removeWatch = () => {
    document.removeEventListener('visibilitychange', refresh);
    window.removeEventListener('resize', refresh);
    window.removeEventListener('scroll', refresh);
  };
  function refresh() {
    if (valid()) cue();
    if (!valid()) removeWatch?.();
  }
  try {
    player = new YT.Player(target, {
      width: '100%', height: '100%',
      host: 'https://www.youtube-nocookie.com',
      videoId: VIDEO,
      playerVars: {
        playsinline:1, controls:1, origin:location.origin, rel:0,
        ...(clip.endSeconds ? {end:clip.endSeconds} : {})
      },
      events:{
        onReady() {
          if (!active()) return;
          ready = true;
          clearTimeout(statusTimer);
          waiting = true;
          message('WE DO');
          document.addEventListener('visibilitychange', refresh);
          window.addEventListener('resize', refresh);
          window.addEventListener('scroll', refresh);
          refresh();
        },
        onStateChange(event) {
          if (!active()) return;
          if (event.data === YT.PlayerState.PLAYING) {
            started = true;
            waiting = false;
            clearTimeout(statusTimer);
            for (const id of ['resume','retry','source']) show(id, false);
            message('WE DO');
          }
          if (event.data === YT.PlayerState.ENDED && started) playMovie(back);
        },
        onAutoplayBlocked() {
          if (!active()) return;
          clearTimeout(statusTimer);
          message('Press Play or click the TV to start WE DO.');
          requestPlay = () => { if (active()) player.playVideo(); };
          show('resume', true);
        },
        onError() {
          failure('YouTube could not play WE DO here.');
        }
      }
    });
  } catch { failure('The official player is unavailable.'); }
}
// Do not leave a detached video running after a reader navigates away.
window.addEventListener('pagehide', () => {
  if (current) current.pause();
  if (state() === 'tv') home();
});
applyCaptions();
controls();
