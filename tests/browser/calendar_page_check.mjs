// Browser check for the release calendar page (docs/calendar.html). Run by hand when the page changes.
//
// tests/test_calendar_page.py pins the page's house rules as text. It cannot open a browser, so how the page
// behaves is checked here: every state at 320, 390 and 1360 px in both themes, the week grid at tablet widths,
// touch targets, focus, the failure messages, an old file, a file read after midnight, and made-up rows the real
// file does not hold today. CI does not run this file: it needs a browser, and the repo's tests are standard
// library only.
//
// Run it from the repo root. It serves docs/ itself on 127.0.0.1, reads nothing outside this machine and stops
// its server when it ends:
//
//   PLAYWRIGHT=/path/to/node_modules/playwright/index.mjs node tests/browser/calendar_page_check.mjs
//
// PLAYWRIGHT  where the Playwright package is, when `playwright` does not resolve from this folder.
// CAL_DOCS    the folder to serve (default: docs/ beside this repo's tests/).
// CAL_OUT     a folder for screenshots (default: none are taken). Look at them; a pass here is not a design review.
//
// It prints {shots, problems, notes} and exits 1 when there is a problem. Every expectation comes from the
// calendar.json it serves, so it keeps working as the file is rebuilt.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT || 'playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DOCS = path.resolve(process.env.CAL_DOCS || path.join(HERE, '..', '..', 'docs'));
const OUT = process.env.CAL_OUT || null;
const TYPES = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png' };

const real = JSON.parse(fs.readFileSync(path.join(DOCS, 'calendar.json'), 'utf8'));
const TZ = real.time_zone;
const AS_OF = new Date(real.as_of);
const dayIn = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' });
const TODAY = dayIn.format(AS_OF);
const FRESH = new Date(AS_OF.getTime() + 60 * 1000);           // one minute after the file was built
const STALE = new Date(AS_OF.getTime() + 3 * 24 * 3600 * 1000); // three days after
// Five minutes into the next day in the file's time zone: under 26 hours old, but its day is no longer today.
let NEXT_DAY = new Date(AS_OF);
while (dayIn.format(NEXT_DAY) === TODAY) NEXT_DAY = new Date(NEXT_DAY.getTime() + 5 * 60 * 1000);
NEXT_DAY = new Date(NEXT_DAY.getTime() + 5 * 60 * 1000);
const roster = new Set(real.channels.map((c) => c.key));
const drawable = real.entries.filter((e) => roster.has(e.channel) && e.day >= real.window.from && e.day <= real.window.to);

const SIZES = [{ w: 320, h: 640, phone: true }, { w: 390, h: 844, phone: true }, { w: 1360, h: 900, phone: false }];
const SCHEMES = ['light', 'dark'];
const problems = [];
const notes = [];
let shots = 0;
let BASE = '';

const note = (s) => notes.push(s);
const bad = (tag, s) => problems.push(tag + ': ' + s);
// One part of the check. When the page is broken enough to stop it, that is a problem and the other parts still run.
async function step(tag, fn) {
  try { await fn(); } catch (e) { bad(tag, 'the check could not finish: ' + String(e && e.message).split('\n')[0]); }
}

function serve() {
  const server = http.createServer((req, res) => {
    const file = path.join(DOCS, path.normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, ''));
    if (!file.startsWith(DOCS) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end('not found'); return; }
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

async function newPage(browser, size, scheme, { now = FRESH, route = null, touch = size.phone } = {}) {
  const ctx = await browser.newContext({
    viewport: { width: size.w, height: size.h }, colorScheme: scheme,
    isMobile: size.phone, hasTouch: touch, deviceScaleFactor: size.phone ? 2 : 1,
  });
  const page = await ctx.newPage();
  page.setDefaultTimeout(30000); // generous: a busy machine made 10 s clicks time out with nothing wrong on the page
  page._errs = [];
  page.on('console', (m) => { if (m.type() === 'error') page._errs.push('console: ' + m.text()); });
  page.on('pageerror', (e) => page._errs.push('pageerror: ' + e.message));
  // Nothing leaves this machine: a request to anywhere else is a problem, and is refused.
  await page.route('**/*', (r) => { if (r.request().url().startsWith(BASE)) return r.fallback(); page._errs.push('outside request: ' + r.request().url()); return r.abort(); });
  await page.clock.setFixedTime(now);
  if (route) await page.route('**/calendar.json', route);
  await page.goto(BASE + '/calendar.html');
  return page;
}
const json = (body) => (r) => r.fulfill({ status: 200, contentType: 'application/json', body: typeof body === 'string' ? body : JSON.stringify(body) });

// No console error, no sideways scroll, no small tap target on touch, and rows whose parts do not collide or wrap.
async function audit(page, tag, { touch = false, allowLoadError = false } = {}) {
  let errs = page._errs.slice();
  if (allowLoadError) errs = errs.filter((e) => !/Failed to load resource/.test(e));
  if (errs.length) bad(tag, 'errors: ' + errs.join(' | '));
  const r = await page.evaluate((touch) => {
    const out = { sideways: null, small: [], overlap: [], wrapped: [], cut: [] };
    for (const row of document.querySelectorAll('.rowbtn')) {
      if (row.closest('[hidden]')) continue;
      const key = row.getAttribute('data-key');
      const pill = row.querySelector('.pillcell').getBoundingClientRect();
      const l1 = row.querySelector('.l1');
      const fmt = l1.querySelector('.fmt');
      const t = row.querySelector('.t');
      if (fmt.getBoundingClientRect().right > pill.left + 0.5 || l1.scrollWidth > l1.clientWidth + 1 || t.getBoundingClientRect().right > l1.getBoundingClientRect().left + 0.5) out.overlap.push(key);
      if (t.getBoundingClientRect().height > parseFloat(getComputedStyle(t).lineHeight) * 1.5 || t.scrollWidth > t.clientWidth + 1) out.wrapped.push(key + ' "' + t.textContent + '"');
      if (fmt.scrollWidth > fmt.clientWidth + 1) out.cut.push(key + ' "' + fmt.textContent + '"');
    }
    const de = document.documentElement;
    if (de.scrollWidth > window.innerWidth || document.body.scrollWidth > window.innerWidth) out.sideways = de.scrollWidth + '/' + document.body.scrollWidth + ' > ' + window.innerWidth;
    if (touch) {
      for (const n of document.querySelectorAll('button, a[href], summary, input, select, [role="button"]')) {
        if (n.closest('[inert]') || n.closest('[hidden]')) continue;
        const b = n.getBoundingClientRect();
        if (!b.width && !b.height) continue;
        if (getComputedStyle(n).visibility === 'hidden') continue;
        if (b.height < 43.5 || b.width < 43.5) out.small.push((n.id || n.getAttribute('data-key') || n.getAttribute('data-fkey') || n.className) + ' "' + n.textContent.trim().slice(0, 24) + '" ' + Math.round(b.width) + 'x' + Math.round(b.height));
      }
    }
    return out;
  }, touch);
  if (r.sideways) bad(tag, 'sideways scroll ' + r.sideways);
  if (r.small.length) bad(tag, 'tap targets under 44px: ' + r.small.join('; '));
  if (r.overlap.length) bad(tag, r.overlap.length + ' rows where the time, format and status run into each other, e.g. ' + r.overlap.slice(0, 3).join(', '));
  if (r.wrapped.length) bad(tag, r.wrapped.length + ' time cells on more than one line, e.g. ' + r.wrapped.slice(0, 3).join(', '));
  if (r.cut.length) bad(tag, r.cut.length + ' format chips cut, e.g. ' + r.cut.slice(0, 3).join(', '));
}

async function shot(page, tag, opts = {}) {
  if (!OUT) return;
  await page.screenshot({ path: path.join(OUT, tag + '.png'), ...opts });
  shots += 1;
}
const ready = (page) => page.waitForSelector('#content:not([hidden])', { timeout: 10000 });
const activeKey = (page) => page.evaluate(() => { const a = document.activeElement; return a ? (a.getAttribute('data-key') || a.getAttribute('data-fkey') || a.id || a.tagName) : null; });
const todayWords = (page) => page.evaluate(() => [...document.querySelectorAll('.tag, .daybtn .dw, #today-btn, .tile .l, table.week thead th')].map((n) => n.textContent).filter((s) => /today/i.test(s)));
const sideways = (page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
// Show one row of the agenda, opening Earlier or the day's open slots when the row is folded away.
async function reveal(page, entry) {
  if (await page.locator('#v-agenda').isVisible()) await page.click('#v-agenda');
  if (entry.day < TODAY && (await page.locator('.earlier[data-open="false"]').count())) await page.click('[data-key="earlier"]');
  const show = page.locator('[data-key="show:' + entry.day + '"][aria-expanded="false"]');
  if (entry.status === 'open' && (await show.count())) await show.click();
  return page.locator('[data-key="row:' + entry.id + '"]');
}

async function run() {
  const server = await serve();
  BASE = 'http://127.0.0.1:' + server.address().port;
  if (OUT) fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const far = drawable.find((e) => e.status === 'published' && e.slot_at && Math.abs(e.offset_minutes) > 30 && /^https:/.test(e.url || ''));
  const missed = drawable.find((e) => e.status === 'missed');
  const needy = drawable.some((e) => ['missed', 'late', 'held'].includes(e.status));

  for (const size of SIZES) for (const scheme of SCHEMES) await step(size.w + '-' + scheme, async () => {
    const t = size.w + '-' + scheme;
    const touch = { touch: size.phone };
    let page = await newPage(browser, size, scheme);
    await ready(page);

    // 1. default view
    await shot(page, t + '-01-default');
    await audit(page, t + ' default', touch);
    const hd = await page.evaluate(() => { const h = document.querySelector('.bar h1'); const s = document.querySelector('.strip'); const n = document.querySelector('.daybtn.now'); const sb = s ? s.getBoundingClientRect() : null; const nb = n ? n.getBoundingClientRect() : null; return { cut: h.scrollWidth > h.clientWidth, lines: Math.round(document.querySelector('.bar').getBoundingClientRect().height), nowIn: !s || !n || (nb.left >= sb.left - 1 && nb.right <= sb.right + 1) }; });
    if (hd.cut) bad(t, 'header title is cut');
    if (hd.lines > 50) bad(t, 'header bar wrapped to ' + hd.lines + 'px when fresh');
    if (!hd.nowIn) bad(t, 'day strip does not show the checked day');
    const fresh = await page.textContent('#fresh');
    if (!/^Checked .+ \(1 minute ago\) · /.test(fresh)) bad(t, 'fresh line reads: ' + fresh);
    if (await page.locator('#fresh.stale').count()) bad(t, 'fresh file shown as stale');
    if ((await page.textContent('#today-btn')) !== 'Today') bad(t, 'a fresh file read on its own day does not say Today');
    const view = await page.evaluate(() => ({ week: !document.getElementById('weekview').hidden, seg: !!document.getElementById('view-seg').offsetParent }));
    if (size.phone && (view.week || view.seg)) bad(t, 'phone shows the week grid or the view switch');
    if (!size.phone && !view.week) bad(t, 'computer with a mouse does not default to Week');
    if (size.phone && (await page.locator('.daybtn[aria-current="date"]').count()) !== 1) bad(t, 'the day strip does not mark today');

    // 2. filter sheet
    await page.click('#filter-btn');
    await page.waitForSelector('#sheet:not([hidden])');
    const st = await page.evaluate(() => ({ inert: document.getElementById('page').inert, locked: getComputedStyle(document.body).overflow, inside: document.getElementById('sheet').contains(document.activeElement), modal: document.getElementById('sheet').getAttribute('aria-modal'), labelled: !!document.getElementById(document.getElementById('sheet').getAttribute('aria-labelledby')) }));
    if (!st.inert || st.locked !== 'hidden' || !st.inside || st.modal !== 'true' || !st.labelled) bad(t, 'filter sheet state ' + JSON.stringify(st));
    await shot(page, t + '-02-filter');
    await audit(page, t + ' filter sheet', touch);
    await page.keyboard.press('Escape');
    if (!(await page.locator('#sheet').isHidden())) bad(t, 'Escape did not close the filter sheet');
    if ((await activeKey(page)) !== 'filter') bad(t, 'focus after Escape is ' + (await activeKey(page)));
    const un = await page.evaluate(() => ({ inert: document.getElementById('page').inert, locked: getComputedStyle(document.body).overflow }));
    if (un.inert || un.locked === 'hidden') bad(t, 'page still inert or locked after close');

    // 3. Needs attention, through the sheet
    await page.click('#filter-btn');
    await page.click('#sheet [data-fkey="show-attention"]');
    if ((await activeKey(page)) !== 'show-attention') bad(t, 'focus lost after picking in the sheet: ' + (await activeKey(page)));
    const pressed = await page.locator('#sheet .radio button[aria-pressed="true"]').count();
    if (pressed !== 1) bad(t, 'Show is not single-choice: ' + pressed + ' pressed');
    await page.click('#sheet [data-fkey="apply"]');
    await page.waitForSelector('#sheet', { state: 'hidden' });
    if ((await activeKey(page)) !== 'filter') bad(t, 'focus after Show results is ' + (await activeKey(page)));
    if (size.phone && (await page.locator('.earlier[data-open="false"]').count())) await page.click('[data-key="earlier"]');
    await shot(page, t + '-03-attention');
    await audit(page, t + ' needs attention', touch);
    const att = await page.evaluate(() => [...document.querySelectorAll('.rowbtn .pill, .mini .sr')].map((n) => n.textContent.trim()));
    if (att.some((s) => s === 'Open slot')) bad(t, 'Needs attention shows open slots');
    if (needy && size.phone && !att.length) bad(t, 'Needs attention shows nothing');
    await page.close();

    // 4. detail sheets
    page = await newPage(browser, size, scheme);
    await ready(page);
    if (far) {
      const opener = await reveal(page, far);
      await opener.click();
      await page.waitForSelector('#sheet:not([hidden])');
      await shot(page, t + '-04-detail');
      await audit(page, t + ' detail sheet', touch);
      const dt = await page.locator('#sheet dt').allTextContents();
      for (const k of ['Status', 'Channel', 'Format', 'Day', 'Slot', 'Went public', 'Against the slot', 'Source', 'Checked']) if (!dt.includes(k)) bad(t, 'detail lacks ' + k + ' (has ' + dt.join(',') + ')');
      const link = page.locator('#sheet a.btn');
      if ((await link.count()) !== 1 || (await link.getAttribute('href')) !== far.url || (await link.getAttribute('rel')) !== 'noopener noreferrer') bad(t, 'detail link wrong');
      if (await page.locator('#sheet .roomcard').count()) bad(t, 'writers room card shown with no room_session');
      await page.keyboard.press('Escape');
      if ((await activeKey(page)) !== 'row:' + far.id) bad(t, 'focus after closing detail is ' + (await activeKey(page)));
    }
    if (missed) {
      await (await reveal(page, missed)).click();
      await page.waitForSelector('#sheet:not([hidden])');
      await shot(page, t + '-04b-detail-missed');
      await audit(page, t + ' detail sheet, missed', touch);
      if (await page.locator('#sheet a.btn').count()) bad(t, 'a missed slot has a link');
      await page.mouse.click(5, 5); // the scrim
      if (!(await page.locator('#sheet').isHidden())) bad(t, 'tapping the scrim did not close the sheet');
    }
    await page.close();

    // 5. everything unfolded: the page holds exactly the file's rows
    page = await newPage(browser, size, scheme);
    await ready(page);
    if (!size.phone) { await page.click('#v-agenda'); await shot(page, t + '-05a-agenda'); await audit(page, t + ' agenda', touch); }
    const folded = await page.locator('.rowbtn').count();
    if (await page.locator('[data-key="earlier"]').count()) {
      await page.click('[data-key="earlier"]');
      await page.waitForSelector('.earlier[data-open="true"] .inner');
      if ((await activeKey(page)) !== 'earlier') bad(t, 'focus after opening Earlier is ' + (await activeKey(page)));
      await page.locator('[data-key="earlier"]').scrollIntoViewIfNeeded();
      await shot(page, t + '-05-earlier');
      await audit(page, t + ' earlier opened', touch);
    }
    const showBtns = await page.locator('.openrow button[aria-expanded="false"]').count();
    for (let i = 0; i < showBtns; i++) await page.locator('.openrow button[aria-expanded="false"]').first().click();
    const rows = await page.locator('.rowbtn').count();
    if (rows !== drawable.length) bad(t, 'rows drawn ' + rows + ' != entries in the file ' + drawable.length);
    const nil = await page.locator('#next-in-line li').count();
    if (nil !== real.next_in_line.length) bad(t, 'next in line ' + nil + ' != ' + real.next_in_line.length);
    const untracked = real.channels.filter((c) => !c.platforms.some((p) => p.tracked !== 'none')).length;
    const ntHead = untracked ? await page.textContent('#nt-h') : '';
    if (untracked && !ntHead.startsWith(untracked + ' of ' + real.channels.length + ' channel')) bad(t, 'not tracked heading: ' + ntHead);
    await audit(page, t + ' all open slots shown', touch);
    if (size.w === 390 && scheme === 'light') note('rows: ' + folded + ' with Earlier and open slots folded, ' + rows + ' with everything shown (the file has ' + real.entries.length + ' entries); next in line ' + nil + '; ' + ntHead);
    if (nil) { await page.locator('#next-in-line').scrollIntoViewIfNeeded(); await shot(page, t + '-05c-next-in-line'); }
    if (untracked) { await page.locator('#not-tracked').scrollIntoViewIfNeeded(); await shot(page, t + '-05d-not-tracked'); }
    await page.click('#today-btn');
    const before = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    await page.click('#theme-btn');
    const after = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    if (before === after) bad(t, 'theme button did not change the theme');
    await audit(page, t + ' theme flipped', touch);
    await page.close();

    // 6. week grid
    if (!size.phone) {
      page = await newPage(browser, size, scheme);
      await ready(page);
      await page.waitForSelector('table.week');
      const heads = await page.locator('table.week thead th').allTextContents();
      if (heads.length !== 8 || heads.filter((h) => h.startsWith('Today, ')).length !== 1) bad(t, 'week heads: ' + heads.join(' | '));
      const marks = await page.locator('.mini .mo').allTextContents();
      if (!marks.every((m) => /^[+−]\d+h$/.test(m))) bad(t, 'offset markers: ' + marks.slice(0, 6).join(','));
      await shot(page, t + '-06-week');
      await audit(page, t + ' week', touch);
      const cell = page.locator('.mini').first();
      if (await cell.count()) {
        const key = await cell.getAttribute('data-key');
        await cell.click();
        await page.waitForSelector('#sheet:not([hidden])');
        await page.keyboard.press('Escape');
        if ((await activeKey(page)) !== key) bad(t, 'focus after closing a week cell is ' + (await activeKey(page)));
      }
      await page.click('[data-key="wk-prev"]');
      if ((await activeKey(page)) !== 'wk-prev') bad(t, 'focus after earlier week is ' + (await activeKey(page)));
      await shot(page, t + '-06b-week-earlier');
      await audit(page, t + ' week earlier', touch);
      if (size.w === 1360 && scheme === 'light') note('week markers seen: ' + [...new Set(marks)].join(' '));
      await page.close();
    }

    // 7. the file can't be loaded, and Try again by keyboard
    page = await newPage(browser, size, scheme, { route: (r) => r.abort() });
    await page.waitForSelector('#msg h2');
    const ftxt = await page.textContent('#msg');
    if (!/can't be shown right now/.test(ftxt) || !/could not be loaded/.test(ftxt)) bad(t, 'failure text: ' + ftxt);
    const hid = await page.evaluate(() => ['today-btn', 'filter-btn', 'content'].map((id) => document.getElementById(id).hidden));
    if (hid.includes(false)) bad(t, 'failure state leaves controls or content showing ' + hid);
    await shot(page, t + '-07-failure');
    await audit(page, t + ' failure', { ...touch, allowLoadError: true });
    await page.focus('[data-key="retry"]');
    await page.keyboard.press('Enter');
    await page.waitForSelector('#msg h2');
    if ((await activeKey(page)) !== 'retry') bad(t, 'focus after a failed Try again is ' + (await activeKey(page)));
    await page.unroute('**/calendar.json');
    await page.focus('[data-key="retry"]'); // so the check goes on even when the focus above was lost
    await page.keyboard.press('Enter');
    await ready(page);
    if ((await activeKey(page)) !== 'filter') bad(t, 'focus after a good Try again is ' + (await activeKey(page)));
    await page.close();
  });

  // The week grid on a narrow computer or a tablet: the grid scrolls inside its own box, never the page.
  for (const w of [768, 860, 1024]) await step(w + '-week', async () => {
    const size = { w, h: 900, phone: false };
    const page = await newPage(browser, size, 'light');
    await ready(page);
    await page.click('#v-week');
    await page.waitForSelector('table.week');
    const over = await sideways(page);
    if (over > 0) bad(w + '-week', 'the page scrolls sideways by ' + over + 'px in the Week view');
    await shot(page, w + '-light-06-week');
    await audit(page, w + ' week', {});
    await page.close();
  });

  // A tablet in portrait with touch: the computer layout, and every tap target still 44 px.
  await step('820-touch', async () => {
    const size = { w: 820, h: 1180, phone: false };
    const page = await newPage(browser, size, 'light', { touch: true });
    await ready(page);
    if (!(await page.evaluate(() => matchMedia('(pointer: coarse)').matches))) note('820 touch: this browser did not report a coarse pointer, so the tap-target pass ran on the mouse sizes');
    await audit(page, '820-touch agenda', { touch: true });
    await page.click('#v-week');
    await audit(page, '820-touch week', { touch: true });
    await shot(page, '820-touch-week');
    await page.close();
  });

  // Other failure states, an old file, a file read after midnight and made-up rows, at three sizes.
  for (const [size, scheme] of [[SIZES[1], 'light'], [SIZES[2], 'dark'], [SIZES[0], 'dark']]) await step(size.w + '-' + scheme + ' states', async () => {
    const t = size.w + '-' + scheme;
    const touch = { touch: size.phone };
    let page = await newPage(browser, size, scheme, { route: json('<html>not json') });
    await page.waitForSelector('#msg h2');
    if (!/not valid JSON/.test(await page.textContent('#msg'))) bad(t, 'not-JSON text: ' + (await page.textContent('#msg')));
    await audit(page, t + ' not json', touch);
    await page.close();

    page = await newPage(browser, size, scheme, { route: json({ ...real, schema_version: '2.0.0' }) });
    await page.waitForSelector('#msg h2');
    if (!/reads version 1 .* says version 2\.0\.0/.test(await page.textContent('#msg'))) bad(t, 'major-version text: ' + (await page.textContent('#msg')));
    await shot(page, t + '-08-major-version');
    await audit(page, t + ' major version', touch);
    await page.close();

    page = await newPage(browser, size, scheme, { route: (r) => r.fulfill({ status: 404, body: 'no' }) });
    await page.waitForSelector('#msg h2');
    if (!/could not be loaded/.test(await page.textContent('#msg'))) bad(t, '404 text');
    await page.close();

    page = await newPage(browser, size, scheme, { route: json({ schema_version: '1.4.0', entries: 'x' }) });
    await page.waitForSelector('#msg h2');
    if (!/missing parts/.test(await page.textContent('#msg'))) bad(t, 'shape text');
    await audit(page, t + ' shape', touch);
    await page.close();

    // a later minor version with fields the page doesn't know still draws
    page = await newPage(browser, size, scheme, { route: json({ ...real, schema_version: '1.7.0', future_field: { a: 1 }, entries: real.entries.map((e, i) => ({ ...e, extra: i })) }) });
    await ready(page);
    await audit(page, t + ' minor version', touch);
    await page.close();

    // The device clock never moves a status: the same rows and statuses whatever the clock says.
    const statuses = async (now) => { const p = await newPage(browser, size, scheme, { now }); await ready(p); if (!size.phone) await p.click('#v-agenda'); if (await p.locator('[data-key="earlier"]').count()) await p.click('[data-key="earlier"]'); const out = await p.evaluate(() => [...document.querySelectorAll('.rowbtn')].map((n) => n.getAttribute('data-key') + '=' + n.querySelector('.pill').textContent + '@' + n.querySelector('.t').textContent).join('|')); await p.close(); return out; };
    const base = await statuses(FRESH);
    for (const now of [NEXT_DAY, STALE, new Date(AS_OF.getTime() - 2 * 24 * 3600 * 1000)]) if ((await statuses(now)) !== base) bad(t, 'a status or time changed with the device clock at ' + now.toISOString());

    // old: three days after as_of
    page = await newPage(browser, size, scheme, { now: STALE });
    await ready(page);
    const stale = await page.textContent('#fresh');
    if (!/Out of date\. Last checked .+, 3 days ago/.test(stale) || !(await page.locator('#fresh.stale').count())) bad(t, 'stale text: ' + stale);
    if ((await todayWords(page)).length) bad(t, 'stale page still says Today: ' + (await todayWords(page)).join(' | '));
    if (await page.evaluate(() => { const h = document.querySelector('.bar h1'); return h.scrollWidth > h.clientWidth; })) bad(t, 'stale: header title is cut');
    await shot(page, t + '-09-stale');
    await audit(page, t + ' stale', touch);
    await page.close();

    // read after midnight in the file's time zone: under 26 hours old, but its day is not today any more
    page = await newPage(browser, size, scheme, { now: NEXT_DAY });
    await ready(page);
    if ((await todayWords(page)).length) bad(t, 'after midnight the file\'s day is still called Today: ' + (await todayWords(page)).join(' | '));
    if ((await page.textContent('#today-btn')) !== 'Day checked') bad(t, 'after midnight the button reads ' + (await page.textContent('#today-btn')));
    if (await page.locator('[aria-current="date"]').count()) bad(t, 'after midnight a day is still marked as the current date');
    const nextDay = await page.textContent('#fresh');
    if ((await page.locator('#fresh.stale').count()) || !/as they stood then/.test(nextDay)) bad(t, 'after-midnight fresh line: ' + nextDay);
    await shot(page, t + '-09b-next-day');
    await audit(page, t + ' next day', touch);
    await page.close();

    // a made-up file with the rows the real file doesn't hold today
    const e0 = drawable.find((e) => e.status === 'open' && e.slot_at && e.day > TODAY);
    const old = drawable.find((e) => e.day < TODAY && e.slot_at);
    if (!e0 || !old) { note(t + ': no future open slot or no earlier slot row in the file, so the made-up rows were skipped'); return; }
    const at = (day, hh) => day + 'T' + hh + ':00:00Z';
    const extra = [
      { ...e0, id: 'x:sched', status: 'scheduled', source: 'youtube_studio', title: 'A private title', title_public: false, approval: { state: 'awaiting', by: null, at: null } },
      { ...e0, id: 'x:notneeded', slot: null, slot_at: null, status: 'scheduled', source: 'by_hand', title: 'No approval needed here', approval: { state: 'not_needed' } },
      { ...e0, id: 'x:unknown', slot: null, slot_at: null, status: 'scheduled', source: 'by_hand', title: 'Approval not recorded', approval: { state: 'unknown' } },
      { ...e0, id: 'x:held', slot: null, slot_at: null, status: 'held', source: 'ledger', title: 'A held part', reason: 'What-If missing', ref: 'part-x' },
      { ...e0, id: 'x:plan', slot: null, slot_at: null, status: 'planned', source: 'ledger', title: 'A planned part', room_session: { id: 'wr-made-up', points: 6, score_10: 8.6 } },
      { ...e0, id: 'x:down', day: TODAY, at: at(TODAY, '15'), slot: null, slot_at: null, status: 'taken_down', source: 'youtube_public', title: 'Gone again' },
      { ...e0, id: 'x:new', day: TODAY, at: at(TODAY, '16'), slot: null, slot_at: null, status: 'archived', format: 'post', platform: 'instagram', source: 'marketiz', title: '<img src=x onerror=alert(1)> & <b>bold</b>' },
      { ...e0, id: 'x:unk', day: TODAY, at: at(TODAY, '17'), slot: null, slot_at: null, status: 'published', source: 'youtube_public', title: 'No time on record', flags: ['time_unknown'], url: 'javascript:alert(1)' },
      { ...e0, id: 'x:ghost', slot: null, slot_at: null, channel: 'not-on-the-roster', status: 'published', title: 'Should not show' },
      { ...e0, id: 'x:outside', slot: null, slot_at: null, day: '2031-01-01', at: '2031-01-01T15:00:00Z', status: 'held', title: 'Held outside the window', reason: 'not in this window' },
      { ...old, id: 'x:badslot', slot: null, slot_at: '2026-12-22T25:61:00Z', status: 'published', source: 'youtube_public', title: 'A slot time that is not a time', video_id: null, url: null },
    ];
    const kept = real.entries.filter((e) => e.id !== e0.id);
    page = await newPage(browser, size, scheme, { route: json({ ...real, next_in_line: [], entries: kept.concat(extra) }) });
    await ready(page);
    if (!size.phone) await page.click('#v-agenda');
    const heldTile = await page.textContent('[data-key="t-held"] .v');
    const heldWanted = String(kept.filter((e) => e.status === 'held' && roster.has(e.channel)).length + 1);
    if (heldTile !== heldWanted) bad(t, 'the Held tile counts ' + heldTile + ', wanted ' + heldWanted + ' (a held row outside the window must not count)');
    // a row that can't be fully drawn sits in the folded Earlier box: opening it must not blank the page
    await page.click('[data-key="earlier"]');
    if (!(await page.locator('[data-key="row:x:badslot"]').count()) || !(await page.locator('.earlier .rowbtn').count())) bad(t, 'opening Earlier with a bad slot time drew nothing');
    const body = await page.textContent('#agenda');
    for (const want of ['Title not public yet', 'waiting for your OK', 'no approval needed', 'Held: What-If missing', 'Picked by the writers\' room', 'Was public, now private or removed', 'Archived', 'No time', '<img src=x onerror=alert(1)> & <b>bold</b>']) if (!body.includes(want)) bad(t, 'made-up file: missing "' + want + '"');
    for (const not of ['A private title', 'Should not show', 'Held outside the window']) if (body.includes(not)) bad(t, 'made-up file: shows "' + not + '"');
    if (await page.locator('#agenda img, #agenda b').count()) bad(t, 'file text was read as markup');
    const line = (id) => page.locator('[data-key="row:' + id + '"] .ex').textContent();
    if (!/no approval needed$/.test(await line('x:notneeded'))) bad(t, 'not_needed row reads: ' + (await line('x:notneeded')));
    if (!/waiting for your OK$/.test(await line('x:unknown'))) bad(t, 'unknown-approval row reads: ' + (await line('x:unknown')));
    for (const [id, want] of [['x:notneeded', /No approval needed/], ['x:unknown', /waiting for your OK/], ['x:sched', /Waiting for your OK/]]) {
      await page.locator('[data-key="row:' + id + '"]').click();
      const sheetText = await page.textContent('#sheet');
      if (!want.test(sheetText)) bad(t, id + ': the detail sheet does not say the same as the row: ' + sheetText.slice(0, 400));
      await page.keyboard.press('Escape');
    }
    await page.locator('[data-key="row:x:plan"]').click();
    await page.waitForSelector('#sheet .roomcard');
    await shot(page, t + '-10-room-card');
    await audit(page, t + ' room card', touch);
    await page.keyboard.press('Escape');
    await page.locator('[data-key="row:x:unk"]').click();
    if (await page.locator('#sheet a.btn').count()) bad(t, 'a javascript: url became a link');
    await page.keyboard.press('Escape');
    await page.locator('[data-key="row:x:sched"]').scrollIntoViewIfNeeded();
    await shot(page, t + '-10b-made-up-rows');
    await audit(page, t + ' made-up rows', touch);
    // Needs attention: a row that needs no approval is not in it; one with no approval recorded is.
    await page.click('#filter-btn');
    await page.click('#sheet [data-fkey="show-attention"]');
    await page.click('#sheet [data-fkey="apply"]');
    if (await page.locator('[data-key="row:x:notneeded"]').count()) bad(t, 'a row that needs no approval is under Needs attention');
    if (!(await page.locator('[data-key="row:x:unknown"]').count())) bad(t, 'a row with no approval recorded is not under Needs attention');
    const everything = (await page.textContent('body')).toLowerCase();
    for (const phrase of ['will go public', 'goes public', 'going public', 'publishes at', 'auto-publish', 'autopublish']) if (everything.includes(phrase)) bad(t, 'wording: "' + phrase + '" on the page');
    await page.close();
  });

  // reduced motion: scrolling to a day is instant
  await step('reduced-motion', async () => {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce', isMobile: true, hasTouch: true });
    const page = await ctx.newPage();
    await page.clock.setFixedTime(FRESH);
    await page.goto(BASE + '/calendar.html');
    await ready(page);
    await page.click('[data-key="strip:' + real.window.to + '"]');
    await page.waitForFunction(() => window.scrollY > 200, null, { timeout: 3000 }).catch(() => note('reduced motion: the last day is too near the top to scroll to'));
    const tr = await page.evaluate(() => { const c = document.querySelector('.earlier .caret'); return c ? getComputedStyle(c).transitionDuration : '0s'; });
    if (tr !== '0s') bad('reduced-motion', 'transition still ' + tr);
    await ctx.close();
  });

  // the dashboard's one link leads to the page and back (requests that leave this machine are refused)
  for (const size of [SIZES[1], SIZES[2]]) await step('dashboard-' + size.w, async () => {
    const ctx = await browser.newContext({ viewport: { width: size.w, height: size.h }, colorScheme: 'dark', isMobile: size.phone, hasTouch: size.phone });
    const page = await ctx.newPage();
    await page.route('**/*', (r) => (r.request().url().startsWith(BASE) ? r.continue() : r.abort()));
    await page.clock.setFixedTime(FRESH);
    await page.goto(BASE + '/index.html');
    const links = page.locator('a[href="calendar.html"]');
    if ((await links.count()) !== 1) { bad('dashboard-' + size.w, 'links to the calendar: ' + (await links.count())); await ctx.close(); return; }
    const hd = await page.evaluate(() => { const bar = document.querySelector('header .bar'); const a = document.querySelector('a[href="calendar.html"]'); const withLink = Math.round(bar.getBoundingClientRect().height); a.style.display = 'none'; const without = Math.round(bar.getBoundingClientRect().height); a.style.display = ''; return { withLink, without }; });
    // A note, not a problem: on a computer the dashboard's header row is full, so one more link wraps it.
    // Whether to accept that or make room is the dashboard owner's call.
    note('dashboard ' + size.w + ': header bar is ' + hd.withLink + 'px tall with the link and ' + hd.without + 'px without it');
    if (OUT) { await page.screenshot({ path: path.join(OUT, size.w + '-dashboard-link.png'), clip: { x: 0, y: 0, width: size.w, height: 220 } }); shots += 1; }
    await links.first().click();
    await page.waitForURL('**/calendar.html');
    await ready(page);
    if (!(await page.locator('.rowbtn, .mini').count()) && drawable.length) bad('dashboard-' + size.w, 'calendar reached from the dashboard drew nothing');
    await page.locator('footer.foot a[href="index.html"]').click();
    await page.waitForURL('**/index.html');
    await ctx.close();
  });

  await browser.close();
  await new Promise((resolve) => server.close(resolve));
  console.log(JSON.stringify({ shots, problems, notes }, null, 1));
  process.exit(problems.length ? 1 : 0);
}
run().catch((e) => { console.error('SCRIPT FAILED', e); process.exit(2); });
