// The pictures of the walkthroughs. Each scene is a list of moments: what the screen shows, and what the
// finger or the mouse does there. make.js turns them into GIFs. They are simplified drawings, not screenshots.

const row = (...c) => `<div class="row">${c.join('')}</div>`;
const btn = (text, t, kind = 'go') => `<div class="btn ${kind}" ${t ? 'data-t' : ''}>${text}</div>`;
const field = (label, value, t) => `<div class="label">${label}</div><div class="field" ${t ? 'data-t' : ''}>${value || '&nbsp;'}</div>`;
const toggle = (on, t) => `<div class="toggle ${on ? 'on' : ''}" ${t ? 'data-t' : ''}><i></i></div>`;
const done = (text, more = '') => `<div class="done"><div class="tick">✓</div><h2>${text}</h2>${more && `<p>${more}</p>`}</div>`;
const face = size => `<img src="mascot.svg" style="width:${size}px;height:${size}px">`;
const TYPE = text => `<span class="type">${text}</span>`;
const DOTS = '••••••••••••••••';

const phone = body => `<div class="phone"><div class="notch"></div>${body}</div>`;
const page = (title, body) => phone(`<div class="bar"><span class="back">←</span>${title}</div>${body}`);
const appRow = row(face(40), '<div><b>DayGoof</b><small>2.2.0</small></div>');
const dialog = (icon, text, yes, no, press) => phone(`<div class="behind">${face(110)}</div><div class="shade"></div>
  <div class="dialog"><div class="icon">${icon}</div><p>${text}</p>${btn(yes, press, 'soft')}${btn(no, false, 'soft')}</div>`);

const web = (address, body) => `<div class="window"><div class="top"><i></i><i></i><i></i><span>${address}</span></div><div class="page">${body}</div></div>`;
const term = body => `<div class="window dark"><div class="top"><i></i><i></i><i></i><span>Terminal</span></div><pre>${body}</pre></div>`;
const side = (items, now, body, t) => `<div class="split"><nav>${items.map(i => `<div class="${i === now ? 'now' : ''}" ${i === t ? 'data-t' : ''}>${i}</div>`).join('')}</nav><div>${body}</div></div>`;

// A made-up QR code: it can't be scanned.
const qr = size => {
  let s = 7, out = '';
  const eye = (x, y) => `<rect x="${x}" y="${y}" width="7" height="7"/><rect x="${x + 1}" y="${y + 1}" width="5" height="5" fill="#fff"/><rect x="${x + 2}" y="${y + 2}" width="3" height="3"/>`;
  for (let y = 0; y < 21; y++) for (let x = 0; x < 21; x++) {
    s = (s * 1103515245 + 12345) % 2147483648;
    if ((x < 8 && y < 8) || (x > 12 && y < 8) || (x < 8 && y > 12)) continue;
    if (s % 100 < 48) out += `<rect x="${x}" y="${y}" width="1.02" height="1.02"/>`;
  }
  return `<svg class="qr" width="${size}" height="${size}" viewBox="-2 -2 25 25"><rect x="-2" y="-2" width="25" height="25" fill="#fff"/>${out}${eye(0, 0)}${eye(14, 0)}${eye(0, 14)}</svg>`;
};

const switchPage = (title, text) => [
  { see: page(title, `${appRow}<div class="set"><span>${text}</span>${toggle(false, true)}</div>`), tap: 1 },
  { see: page(title, `${appRow}<div class="set"><span>${text}</span>${toggle(true)}</div>`).replace('class="back"', 'class="back" data-t'), tap: 1, wait: 0.5 },
  { see: phone(done('Allowed', 'Back in DayGoof')), wait: 1.4 },
];

const neon = ['Projects', 'Branches', 'Settings'], cloud = ['Domains', 'Networking', 'Security'], rend = ['Events', 'Logs', 'Environment'];
const dir = '<s>~/What-to-do-now/server $</s> ';

module.exports = {
  // ---- on the phone
  'allow-notifications': { mouse: 'finger', moments: [
    { see: dialog('🔔', 'Allow <b>DayGoof</b> to send you notifications?', 'Allow', 'Don’t allow', true), tap: 1 },
    { see: phone(done('Allowed', 'DayGoof can show its alarms')), wait: 1.4 }] },
  'allow-exact': { mouse: 'finger', moments: switchPage('Alarms &amp; reminders', 'Allow setting alarms and reminders') },
  'allow-fullscreen': { mouse: 'finger', moments: switchPage('Full screen notifications', 'Allow full screen notifications') },
  'allow-battery': { mouse: 'finger', moments: [
    { see: dialog('🔋', 'Let <b>DayGoof</b> always run in the background?', 'Allow', 'Don’t allow', true), tap: 1 },
    { see: phone(done('Allowed', 'Battery saving can’t stop an alarm')), wait: 1.4 }] },
  'lock-and-ring': { mouse: 'finger', moments: [
    { see: phone(`<div class="behind">${face(120)}</div>${btn('Ring in 10 seconds', true)}`), tap: 1 },
    { see: `<div class="side" data-t></div>${phone('<div class="center"><p>Now lock your phone</p></div>')}`, tap: 1 },
    { see: `<div class="side"></div>${phone('<div class="off"></div>')}`, wait: 1.1 },
    { see: phone(`<div class="ring"><div class="shake">${face(96)}</div><h1>9:00</h1><p>This is a test alarm</p>${btn('Done', true, 'white')}</div>`), tap: 1, wait: 1.4 },
    { see: phone(done('It works', 'Your phone rings, even when it’s locked')), wait: 1.4 }] },
  'scan-code': { mouse: 'finger', moments: [
    { see: `<div class="duo"><div class="window"><div class="top"><i></i><i></i><i></i></div><div class="page mid"><b>Scan this with your phone</b>${qr(150)}</div></div>${phone('<div class="center"><p>Open the camera</p></div>')}</div>`, wait: 1.3 },
    { see: phone(`<div class="cam">${qr(130)}<em></em></div><div class="chip" data-t>🔗 Open the link</div>`), tap: 1 },
    { see: phone(`<div class="center">${face(84)}<h2>Connect this phone</h2>${btn('Open DayGoof', true, 'white')}</div>`), tap: 1 },
    { see: phone(`<div class="center">${face(84)}<h2>Connect to your server?</h2>${btn('Connect', true)}</div>`), tap: 1 },
    { see: phone(done('Connected', 'Your plan is on this phone')), wait: 1.4 }] },

  // ---- on the PC
  'claude-key': { moments: [
    { see: term(`<s>$</s> ${TYPE('claude setup-token')}`), type: 1.4, wait: 0.4 },
    { see: web('claude.ai', `<div class="center"><h2>Claude Code wants to use your Claude plan</h2>${btn('Authorize', true)}</div>`), tap: 1 },
    { see: term(`<s>$</s> claude setup-token\n\n<g>✓ Your key is ready</g>\n\n<mark data-t>sk-ant-oat01-••••••••••••••••••••</mark>\n\n<s>Copy it now. It is shown only once.</s>`), tap: 1, wait: 0.3 },
    { see: term(`<s>$</s> claude setup-token\n\n<g>✓ Your key is ready</g>\n\n<mark class="sel">sk-ant-oat01-••••••••••••••••••••</mark>\n\n<g>Copied</g>`), wait: 1.6 }] },
  'docker': { moments: [
    { see: web('docker.com/products/docker-desktop', `<div class="center"><h2>Docker Desktop</h2><p>Runs the DayGoof server on your PC</p>${btn('Download', true)}</div>`), tap: 1 },
    { see: `<div class="window"><div class="top"><i></i><i></i><i></i><span>Docker Desktop</span></div><div class="page"><div class="center"><h2>Starting…</h2><div class="load"><i></i></div></div></div></div>`, wait: 1.3 },
    { see: `<div class="window"><div class="top"><i></i><i></i><i></i><span>Docker Desktop</span></div><div class="page"><div class="center">${done('Docker is ready', 'Look for “Engine running” in the corner')}</div><div class="corner">● Engine running</div></div></div>`, wait: 1.8 }] },
  'tailscale': { moments: [
    { see: `<div class="duo"><div class="window"><div class="top"><i></i><i></i><i></i><span>Tailscale</span></div><div class="page mid"><b>Your PC</b>${btn('Sign in', true)}</div></div>${phone('<div class="center"><b>Your phone</b><p>Tailscale</p></div>')}</div>`, tap: 1 },
    { see: `<div class="duo"><div class="window"><div class="top"><i></i><i></i><i></i><span>Tailscale</span></div><div class="page mid"><b>Your PC</b><g>● Connected</g></div></div>${phone(`<div class="center"><b>Your phone</b><p>Same account</p>${btn('Sign in', true)}</div>`)}</div>`, tap: 1 },
    { see: `<div class="duo"><div class="window"><div class="top"><i></i><i></i><i></i><span>Tailscale</span></div><div class="page mid"><b>Your PC</b><g>● Connected</g></div></div><div class="wire"></div>${phone('<div class="center"><b>Your phone</b><g>● Connected</g></div>')}</div>`, wait: 1.8 }] },
  'download-code': { moments: [
    { see: web('github.com/Space-Fighter/What-to-do-now', `<h3>What-to-do-now</h3>${row('<div class="grow"></div>', btn('Code ▾', true))}<div class="list"><div>📁 app</div><div>📁 server</div><div>📁 render</div></div>`), tap: 1 },
    { see: web('github.com/Space-Fighter/What-to-do-now', `<h3>What-to-do-now</h3>${row('<div class="grow"></div>', btn('Code ▾'))}<div class="menu"><div>Clone</div><div data-t>⬇ Download ZIP</div></div>`), tap: 1 },
    { see: `<div class="window"><div class="top"><i></i><i></i><i></i><span>Downloads</span></div><div class="page"><div class="list"><div>🗜 What-to-do-now.zip</div><div class="new">📁 What-to-do-now</div></div><p>Unpack the file. That’s all.</p></div></div>`, wait: 1.8 }] },
  'run-setup': { moments: [
    { see: term(`${dir}${TYPE('python setup_pc.py "Sam" Asia/Kolkata')}`), type: 2, wait: 0.4 },
    { see: term(`${dir}python setup_pc.py "Sam" Asia/Kolkata\n\nPaste the key from “claude setup-token”.\nIt stays invisible.\nKey: ▏`), wait: 1.2 },
    { see: term(`${dir}python setup_pc.py "Sam" Asia/Kolkata\n\n<g>✓</g> Key saved\n\nBuilding and starting…\n<s>The first time takes several minutes.</s>`), wait: 1.4 },
    { see: `<div class="window dark"><div class="top"><i></i><i></i><i></i><span>Terminal</span></div><div class="split"><pre><g>✓ Done.</g>\nThe chat works:\nClaude answered.\n\nScan this with\nyour phone:</pre><div class="mid">${qr(150)}</div></div></div>`, wait: 2 }] },
  'tunnel': { moments: [
    { see: web('dash.cloudflare.com', side(cloud, 'Domains', '<h3>Domains</h3><div class="list"><div>🌐 daygoof.com</div></div>', 'Networking')), tap: 1 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `<h3>Tunnels</h3><p>Connect your PC without opening your router.</p>${btn('Create a tunnel', true)}`)), tap: 1 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `<h3>Name your tunnel</h3>${field('Name', TYPE('daygoof'))}${btn('Create', true)}`)), type: 0.6, tap: 1 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `<h3>Choose Docker</h3><code>docker run … tunnel run --token <mark data-t>eyJhIjoi••••••••••••</mark></code><p>Copy only the part after --token.</p>`)), tap: 1, wait: 0.3 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `<h3>Choose Docker</h3><code>docker run … tunnel run --token <mark class="sel">eyJhIjoi••••••••••••</mark></code><p><g>Copied. The setup asks for it.</g></p>`)), wait: 1.6 }] },
  'hostname': { moments: [
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `<h3>daygoof</h3><p>Published applications: none yet</p>${btn('Add a published application', true)}`)), tap: 1 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `${field('Hostname', TYPE('daygoof.com'))}${field('Service', '')}`)), type: 0.8, wait: 0.2 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', `${field('Hostname', 'daygoof.com')}${field('Service', TYPE('http://server:8000'))}${btn('Save', true)}`)), type: 1.1, tap: 1 },
    { see: web('dash.cloudflare.com', side(cloud, 'Networking', done('Saved', 'daygoof.com leads to your PC'))), wait: 1.8 }] },
  'neon': { moments: [
    { see: web('console.neon.tech', side(neon, 'Projects', `<h3>Projects</h3><p>A free database for your plan.</p>${btn('New project', true)}`)), tap: 1 },
    { see: web('console.neon.tech', side(neon, 'Projects', `${field('Project name', TYPE('daygoof'))}${field('Region', 'Singapore')}${btn('Create', true)}`)), type: 0.6, tap: 1 },
    { see: web('console.neon.tech', side(neon, 'Projects', `<h3>daygoof</h3><p>Your database is ready.</p>${btn('Connect', true)}`)), tap: 1 },
    { see: web('console.neon.tech', side(neon, 'Projects', `<h3>Connection string</h3><code>postgresql://me:••••@ep-cool.neon.tech/neondb</code>${btn('Copy', true)}`)), tap: 1, wait: 0.2 },
    { see: web('console.neon.tech', side(neon, 'Projects', `<h3>Connection string</h3><code><mark class="sel">postgresql://me:••••@ep-cool.neon.tech/neondb</mark></code>${btn('Copied ✓')}`)), wait: 1.6 }] },
  'render-deploy': { moments: [
    { see: web('dashboard.render.com', `<h3>New Blueprint: daygoof</h3>${field('DATABASE_URL', '', true)}${field('CLAUDE_CODE_OAUTH_TOKEN', '')}`), tap: 1 },
    { see: web('dashboard.render.com', `<h3>New Blueprint: daygoof</h3>${field('DATABASE_URL', DOTS)}${field('CLAUDE_CODE_OAUTH_TOKEN', '', true)}`), tap: 1 },
    { see: web('dashboard.render.com', `<h3>New Blueprint: daygoof</h3>${field('DATABASE_URL', DOTS)}${field('CLAUDE_CODE_OAUTH_TOKEN', DOTS)}${btn('Deploy Blueprint', true)}`), tap: 1 },
    { see: web('dashboard.render.com', `<h3>daygoof</h3><p>Building…</p><div class="load"><i></i></div>`), wait: 1.3 },
    { see: web('dashboard.render.com', `<h3>daygoof <span class="live">● Live</span></h3><p>Your address:</p><code>https://daygoof.onrender.com</code>`), wait: 1.8 }] },
  'device-key': { moments: [
    { see: web('dashboard.render.com', side(rend, 'Events', '<h3>daygoof <span class="live">● Live</span></h3><p>https://daygoof.onrender.com</p>', 'Environment')), tap: 1 },
    { see: web('dashboard.render.com', side(rend, 'Environment', `<h3>Environment</h3>${field('DEVICE_KEY', DOTS)}${btn('Copy', true)}`)), tap: 1 },
    { see: web('daygoof.onrender.com', `<div class="center">${face(64)}<h2>Your server is running</h2>${field('Device key', '', true)}</div>`), tap: 1, wait: 0.1 },
    { see: web('daygoof.onrender.com', `<div class="center">${face(64)}<h2>Your server is running</h2>${field('Device key', DOTS)}${btn('Show the code', true)}</div>`), tap: 1 },
    { see: web('daygoof.onrender.com', `<div class="center"><h2>Scan this with your phone</h2>${qr(180)}</div>`), wait: 2 }] },
};
