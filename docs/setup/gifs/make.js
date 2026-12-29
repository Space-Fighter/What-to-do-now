// Turns the scenes into GIFs: node docs/setup/gifs/make.js [names]. Needs Playwright and ffmpeg.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const scenes = require('./scenes');

const root = path.join(__dirname, '../../..'), out = path.join(root, 'app/assets/guides');
const FPS = 10, W = 480, H = 340, SHARP = 1.5;
const MOVE = 0.55, PRESS = 0.3, REST = 0.35;
const font = (n, w) => `@font-face{font-family:P;font-weight:${w};src:url(data:font/ttf;base64,${fs.readFileSync(path.join(root, `app/node_modules/@expo-google-fonts/poppins/${n}/Poppins_${n}.ttf`)).toString('base64')})}`;
const mascot = 'data:image/svg+xml;base64,' + fs.readFileSync(path.join(root, 'docs/logo/mascot.svg')).toString('base64');

const css = `${font('400Regular', 400)}${font('600SemiBold', 700)}
*{box-sizing:border-box;margin:0}body{width:${W}px;height:${H}px;overflow:hidden;background:#123A4A;font:400 15px/1.4 P;color:#17212b;position:relative}
#stage{position:absolute;inset:0;display:grid;place-items:center}
h1{font-size:54px;line-height:1.1}h2{font-size:19px;line-height:1.3}h3{font-size:18px;margin-bottom:8px}p{color:#52636b}small{display:block;color:#6d7d84;font-size:12px}s{text-decoration:none;color:#8aa0a8}g{color:#0b8f64;font-weight:700}
.row{display:flex;align-items:center;gap:12px}.grow{flex:1}
.btn{display:inline-block;margin-top:14px;padding:9px 20px;border-radius:22px;font-weight:700;background:#10b981;color:#04150e;text-align:center}
.btn.soft{display:block;margin-top:8px;background:#dcefe8}.btn.white{background:#fff;color:#111}
.label{font-size:13px;margin-top:8px;color:#52636b}.field{height:36px;padding:6px 12px;border:1.5px solid #b9c7cc;border-radius:9px;background:#fff;text-align:left;overflow:hidden;min-width:250px}
.phone{position:relative;width:270px;height:372px;margin-top:56px;border:7px solid #0a1519;border-bottom:0;border-radius:36px 36px 0 0;background:#f3f7f7;overflow:hidden;padding:34px 18px 0}
.notch{position:absolute;top:9px;left:50%;width:62px;height:14px;margin-left:-31px;border-radius:8px;background:#0a1519;z-index:9}
.bar{font-weight:700;font-size:16px;margin-bottom:18px;white-space:nowrap}.back{display:inline-block;width:30px;font-size:19px}
.set{display:flex;align-items:center;gap:12px;margin-top:20px;padding:14px;border-radius:16px;background:#e1ebec}.set span{flex:1}
.toggle{width:50px;height:29px;border-radius:15px;background:#9fb0b6;padding:3px}.toggle i{display:block;width:23px;height:23px;border-radius:50%;background:#fff}.toggle.on{background:#10b981;padding-left:24px}
.behind{display:grid;place-items:center;padding-top:26px}.phone>.btn{display:block}.shade{position:absolute;inset:0;background:#0008}
.dialog{position:absolute;left:12px;right:12px;top:44px;padding:16px;border-radius:24px;background:#fff;text-align:center}.dialog p{color:#17212b}.icon{font-size:26px}
.center,.mid{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:6px}.center{min-height:220px;height:100%}.phone .center{height:250px}
.done{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:200px;text-align:center;gap:4px}.phone .done{height:250px}.tick{width:62px;height:62px;border-radius:50%;background:#10b981;color:#fff;font-size:34px;line-height:62px;margin-bottom:8px}
.off{position:absolute;inset:0;background:#000}.side{position:absolute;z-index:3;left:371px;top:150px;width:9px;height:46px;border-radius:0 5px 5px 0;background:#0a1519}
.ring{position:absolute;inset:0;padding-top:28px;background:#1a2f38;color:#fff;text-align:center}.ring p{color:#d5e0e3}
.window{width:440px;height:296px;border-radius:14px;background:#f7fafa;overflow:hidden;box-shadow:0 14px 34px #0005}
.top{height:34px;display:flex;align-items:center;gap:6px;padding:0 12px;background:#dde6e8;font-size:13px;color:#52636b}.top i{width:10px;height:10px;border-radius:50%;background:#a9bac0}.top span{margin-left:8px}
.page{position:relative;height:262px;padding:18px}.dark{background:#0d1a20;color:#e8f1f2}.dark .top{background:#1d3039;color:#a9bcc1}.dark g{color:#38d6a2}
pre{font:14px/1.55 ui-monospace,'DejaVu Sans Mono',monospace;padding:16px;white-space:pre-wrap}mark{background:none;color:inherit;font-weight:700}mark.sel{background:#10b98155}
code{display:block;font:13px/1.6 ui-monospace,'DejaVu Sans Mono',monospace;padding:10px 12px;border-radius:9px;background:#e1ebec;word-break:break-all}
.split{display:grid;grid-template-columns:118px 1fr;gap:18px;height:100%}.split nav div{padding:7px 10px;border-radius:9px;font-size:13px}.split nav .now{background:#d3e9e1;font-weight:700}.dark .split{grid-template-columns:1fr 1fr;height:262px}
.list div{padding:8px 12px;border-bottom:1px solid #d5dfe2}.list{margin:10px 0}.list .new{background:#d3e9e1;font-weight:700}
.menu{position:absolute;right:18px;top:104px;width:190px;border-radius:12px;background:#fff;box-shadow:0 8px 22px #0003;padding:6px}.menu div{padding:9px 12px;font-weight:700}
.load{width:200px;height:9px;margin-top:14px;border-radius:5px;background:#d5dfe2;overflow:hidden}.load i{display:block;height:100%;width:calc(var(--p)*100%);background:#10b981}
.corner{position:absolute;left:18px;bottom:12px;color:#0b8f64;font-size:13px;font-weight:700}.live{color:#0b8f64;font-size:14px}
.duo{display:flex;align-items:flex-end;gap:22px}.duo .window{width:230px;height:236px;margin-bottom:52px}.duo .page{height:202px;gap:10px}.duo .phone{width:176px;height:270px;margin:70px 0 0;padding:26px 10px 0}.duo .phone .center{height:180px;min-height:0}
.wire{position:absolute;left:248px;top:150px;width:36px;height:5px;border-radius:3px;background:#10b981}
.cam{position:absolute;inset:0 0 96px;display:grid;place-items:center;background:#33454d}.cam em{position:absolute;width:166px;height:166px;border:4px solid #ffd23f;border-radius:18px}
.chip{position:absolute;left:36px;right:36px;bottom:112px;padding:9px;border-radius:20px;background:#ffd23f;text-align:center;font-weight:700}
#hand{position:absolute;left:0;top:0;z-index:20}#wave{position:absolute;width:44px;height:44px;margin:-22px;border-radius:50%;border:4px solid #ff7a1a;z-index:19}`;

const HANDS = {
  arrow: '<svg width="26" height="32" viewBox="0 0 26 32"><path d="M2 2v23l6-5 4 10 5-2-4-10h8z" fill="#111" stroke="#fff" stroke-width="2"/></svg>',
  finger: '<svg width="40" height="40" viewBox="0 0 40 40" style="margin:-20px"><circle cx="20" cy="20" r="15" fill="#ff7a1a" fill-opacity=".55" stroke="#fff" stroke-width="3"/></svg>',
};

function draw({ see, hand, t, total, type, tapAt, tap, from }) {  // runs in the page
  if (window.now !== see) { document.getElementById('stage').innerHTML = see; window.now = see; window.full = document.querySelector('.type')?.textContent; }
  const typed = document.querySelector('.type');
  if (typed) typed.textContent = type ? window.full.slice(0, Math.ceil(window.full.length * Math.min(1, t / type))) + (t < type ? '▏' : '') : window.full;
  document.body.style.setProperty('--p', Math.min(1, t / total));
  const shake = document.querySelector('.shake');
  if (shake) shake.style.transform = `rotate(${Math.round(t * 10) % 2 ? 9 : -9}deg)`;
  const box = document.querySelector('[data-t]')?.getBoundingClientRect();
  const to = tap && box ? { x: box.x + Math.min(box.width / 2, 120), y: box.y + box.height / 2 } : from;
  const k = tap ? Math.min(1, Math.max(0, (t - (tapAt - 0.55)) / 0.5)) : 0, ease = k * k * (3 - 2 * k);
  const x = from.x + (to.x - from.x) * ease, y = from.y + (to.y - from.y) * ease;
  const h = document.getElementById('hand'), pressed = tap && t >= tapAt;
  h.innerHTML = tap ? hand : ''; h.style.transform = `translate(${x}px,${y}px) scale(${pressed ? 0.86 : 1})`;
  const w = document.getElementById('wave');
  w.style.display = pressed ? 'block' : 'none'; w.style.left = `${x}px`; w.style.top = `${y}px`; w.style.transform = `scale(${0.5 + Math.min(0.3, t - tapAt) * 2})`;
  return to;
}

async function make(browser, name) {
  const { mouse = 'arrow', moments } = scenes[name];
  const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: SHARP });
  const tab = await context.newPage();
  await tab.setContent(`<style>${css}</style><div id="stage"></div><div id="wave"></div><div id="hand"></div>`);
  await tab.evaluate(() => Promise.all([document.fonts.load('400 15px P'), document.fonts.load('700 15px P')]));
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'gif-'));
  let n = 0, from = { x: W * 0.72, y: H * 0.86 };
  for (const [i, m] of moments.entries()) {
    const see = m.see.replaceAll('mascot.svg', mascot), type = m.type ?? 0;
    const tapAt = type + REST + MOVE, total = (m.tap ? tapAt + PRESS : type) + (m.wait ?? 0) + (i === moments.length - 1 ? 0.8 : 0);
    let to = from;
    for (let f = 0; f < Math.round(total * FPS); f++) {
      to = await tab.evaluate(draw, { see, hand: HANDS[mouse], t: f / FPS, total, type, tapAt, tap: !!m.tap, from });
      await tab.screenshot({ path: path.join(temp, `${String(n++).padStart(4, '0')}.png`) });
    }
    from = to;
  }
  // Plays three times and stops on the last picture. -loop 2 means: two more times.
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(temp, '%04d.png'), '-vf',
    'split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', '-loop', '2', path.join(out, `${name}.gif`)]);
  fs.rmSync(temp, { recursive: true });
  await context.close();
  console.log(name, n / FPS, 's', Math.round(fs.statSync(path.join(out, `${name}.gif`)).size / 1024), 'KB');
}

(async () => {
  const names = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(scenes);
  const browser = await chromium.launch();
  fs.mkdirSync(out, { recursive: true });
  const queue = [...names];
  await Promise.all(Array.from({ length: 4 }, async () => { while (queue.length) await make(browser, queue.shift()); }));
  await browser.close();
})();
