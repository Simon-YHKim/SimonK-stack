import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const chromePath = process.env.CHROME_BIN || (process.platform === 'win32'
  ? 'C:/Program Files/Google/Chrome/Application/chrome.exe' : '/usr/bin/google-chrome');
const htmlPath = process.argv[2];
const outputPrefix = process.argv[3];
if (!htmlPath || !outputPrefix) throw new Error('Usage: node interactive-smoke.mjs <template.html> <output-prefix>');

const sample = {
  TASK_TITLE: '격리 후보 브라우저 검증', WRITTEN_KST: '2026-09-29 01:50',
  UPDATED_KST: '', SESSION: 'Codex 로컬 검증', GRADE: 'S',
  REPO_NAME: 'SimonK-stack', BRANCH: 'feat/skill-context-budget-260925', DURATION: '15분',
  WHAT: '구독 범위 내에서 v22 후보를 검증했다.',
  WHY: '설치 전 기능과 안전 경계를 확인하기 위해서다.',
  STATUS: '테스트는 통과했고 설치는 보류 중이다.',
  EXEC_SUMMARY_BULLETS: ['모델·Bot 호출 없음', '설치 준비 플래그는 false'],
  HAS_TERMS: true, TERMS: [{ term: '후보', meaning: '사용자 설치 전의 격리된 패키지' }],
  HAS_DECISIONS: true, DECISIONS: [{ phase: '검증', decision: '설치 보류', reasoning: '남은 게이트 미충족' }],
  HAS_PHASES: true, PHASES: [{ n: '1', duration: '5분', name: '패키지 확인', body: '영수증을 대조했다.' }],
  HAS_DIFF: true, DIFF_GROUPS: [{ area: '문서', files: '2', added: '41', removed: '2' }],
  COMMITS: 'da26231 docs: record v22 isolated candidate verification',
  HAS_VERIFICATION: true,
  VERIFICATIONS: [{ check: 'browser', status_class: 'ok', status: '통과', details: '실제 브라우저 상호작용' }],
  HAS_PERSPECTIVES: false, PERSPECTIVES: [],
  HAS_NEXTUP: true, NEXTUP: [{ label: '구조 결정', desc: 'Codex 오버레이 기본 catalog 영수증 일치' }],
  RAW_COMMIT_LOG: 'da26231 docs: record v22 isolated candidate verification',
  RAW_FILE_LIST: 'README.md\ndocs/INSTALL.md',
};
const escapeHtml = value => String(value).replace(/[&<>"']/g, ch => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[ch]);
function renderBlock(input, context) {
  const section = /{{#([A-Za-z_]+)}}([\s\S]*?){{\/\1}}/g;
  let output = input;
  while (section.test(output)) {
    section.lastIndex = 0;
    output = output.replace(section, (_, name, body) => {
      const value = context[name];
      if (Array.isArray(value)) return value.map(item => renderBlock(body,
        item && typeof item === 'object' ? { ...context, ...item } : { ...context, '.': item })).join('');
      return value ? renderBlock(body, context) : '';
    });
  }
  return output.replace(/{{([^{}]+)}}/g, (_, name) => escapeHtml(context[name] ?? ''));
}
const fixturePath = `${outputPrefix}-fixture.html`;
const source = readFileSync(htmlPath, 'utf8').replace(/<!--[\s\S]*?-->/g, '');
const rendered = renderBlock(source, sample);
if (rendered.includes('{{')) throw new Error('Unrendered template marker remains');
writeFileSync(fixturePath, rendered);

// fetch/WebSocket refuse the WHATWG Fetch "bad ports". Chrome's port 0 takes an OS
// ephemeral port, and Windows may hand those out in sequence from a range that
// includes them (e.g. 1024-15000), so such a start is retried on a fresh profile.
const BAD_PORTS = new Set([1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566,
  6665, 6666, 6667, 6668, 6669, 6679, 6697, 10080]);
const MAX_STARTS = 8;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
let chrome;
const exited = () => chrome.exitCode !== null || chrome.signalCode !== null;
const waitExit = ms => exited() ? Promise.resolve(true) : new Promise(resolve => {
  const timer = setTimeout(() => resolve(false), ms);
  chrome.once('exit', () => { clearTimeout(timer); resolve(true); });
});
// Kill Chrome with its helper processes (they hold profile files). Each taskkill
// is time-bounded. It also exits non-zero when a helper exits while it walks the
// tree, so a failed pass is retried once, then the parent is killed directly.
// Its status never counts as success: that takes the parent's observed exit
// here and the profile removal below.
const killTree = () => {
  if (process.platform !== 'win32') {
    try { process.kill(-chrome.pid, 'SIGKILL'); } catch { chrome.kill('SIGKILL'); }
    return;
  }
  for (let pass = 1; pass <= 2; pass++) {
    const kill = spawnSync('taskkill', ['/T', '/F', '/PID', String(chrome.pid)],
      { stdio: 'ignore', windowsHide: true, timeout: 5000 });
    if (!kill.error && kill.status === 0) return;
    console.error(`taskkill pass ${pass} failed: ${kill.error?.code ?? `exit ${kill.status}`}`);
  }
  chrome.kill('SIGKILL');
};
const stopTree = async () => {
  if (!exited()) killTree();
  return waitExit(10000);
};
// Removing a profile proves no Chrome process (parent or orphaned helper) still
// holds it open. Windows refuses (EPERM) for a moment while killed helpers are
// torn down, and rmSync's own retries skip that error, so retry to a deadline.
const removeProfile = async dir => {
  for (const deadline = Date.now() + 10000; ; await sleep(250)) {
    try {
      rmSync(dir, { recursive: true, force: true });
      return true;
    } catch (error) {
      if (Date.now() < deadline) continue;
      console.error(`Chrome profile still in use (${error.code}): ${dir}`);
      return false;
    }
  }
};
// Each launch gets a new, empty profile, so no rerun or retry can read an old
// marker. The port and browser path come only from this launch's marker.
const profiles = [];
const BROWSER_PATH = /^\/devtools\/browser\/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const start = async () => {
  const profile = mkdtempSync(`${outputPrefix}-profile-`);
  profiles.push(profile);
  chrome = spawn(chromePath, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
    '--disable-background-networking', '--disable-sync', '--disable-extensions',
    '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0',
    `--user-data-dir=${profile}`, 'about:blank',
  ], { windowsHide: true, stdio: 'ignore', detached: process.platform !== 'win32' });
  const marker = join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 100; i++) {
    if (exited()) throw new Error(`Chrome exited: ${chrome.exitCode}`);
    // Not written yet, still held open (EBUSY) or mid-write: trust only a complete
    // "<port>\n/devtools/browser/<uuid>" marker.
    try {
      const [port, path = ''] = readFileSync(marker, 'utf8').split('\n');
      if (/^[0-9]+$/.test(port) && BROWSER_PATH.test(path.trim())) {
        return { port: Number(port), browserPath: path.trim() };
      }
    } catch (error) {
      if (!['ENOENT', 'EBUSY', 'EPERM'].includes(error.code)) throw error;
    }
    await sleep(100);
  }
  throw new Error('Chrome CDP port missing');
};

let socket, send, result, closing = false, cleanupFailed = false;
try {
  let endpoint;
  for (let attempt = 1; ; attempt++) {
    endpoint = await start();
    if (!BAD_PORTS.has(endpoint.port)) break;
    if (attempt >= MAX_STARTS || !await stopTree()) throw new Error(`Chrome kept choosing blocked port ${endpoint.port}`);
  }
  socket = new WebSocket(`ws://127.0.0.1:${endpoint.port}${endpoint.browserPath}`);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let nextId = 0;
  const pending = new Map();
  const exceptions = [];
  const requests = [];
  socket.onmessage = event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Runtime.exceptionThrown') {
      exceptions.push(message.params?.exceptionDetails?.text || 'runtime exception');
      return;
    }
    if (message.method === 'Network.requestWillBeSent') {
      requests.push(message.params?.request?.url || '');
      return;
    }
    if (!message.id || !pending.has(message.id)) return;
    const { resolve, reject, timer } = pending.get(message.id);
    clearTimeout(timer);
    pending.delete(message.id);
    if (message.error) reject(new Error(`${message.error.code}: ${message.error.message}`));
    else resolve(message.result || {});
  };
  let sessionId = null;  // page session; null sends to the browser itself
  send = (method, params = {}, session = sessionId) => new Promise((resolve, reject) => {
    const id = ++nextId;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out`)); }, 10000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ id, method, params, ...(session ? { sessionId: session } : {}) }));
  });
  const { targetInfos } = await send('Target.getTargets');
  const page = targetInfos.find(target => target.type === 'page');
  if (!page) throw new Error('Chrome page target missing');
  ({ sessionId } = await send('Target.attachToTarget', { targetId: page.targetId, flatten: true }));
  const evaluate = async expression => {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  };
  const screenshot = async suffix => {
    const result = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    writeFileSync(`${outputPrefix}-${suffix}.png`, Buffer.from(result.data, 'base64'));
  };
  let checkCount = 0;
  const check = (name, value) => {
    if (!value) throw new Error(`FAIL ${name}`);
    checkCount++;
    console.log(`PASS ${name}`);
  };

  await send('Page.enable');
  await send('Runtime.enable');
  await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 375, height: 900, deviceScaleFactor: 1, mobile: true });
  await send('Page.navigate', { url: pathToFileURL(fixturePath).href });
  for (let i = 0; i < 50; i++) {
    if (await evaluate('document.readyState === "complete" && document.documentElement.classList.contains("js")')) break;
    await sleep(100);
  }
  check('script startup', await evaluate('document.documentElement.classList.contains("js")'));
  check('populated fixture', await evaluate('document.querySelector("h1").textContent === "격리 후보 브라우저 검증" && !document.body.textContent.includes("{{")'));
  check('initial summary tab', await evaluate('!document.querySelector("#panel-summary").hidden && document.querySelector("#panel-detail").hidden && document.querySelector("#tab-summary").getAttribute("aria-selected") === "true"'));
  await screenshot('mobile-summary');
  check('mobile has no horizontal overflow', await evaluate('document.documentElement.scrollWidth <= window.innerWidth'));

  await evaluate('document.querySelector("#tab-detail").click()');
  check('detail tab click', await evaluate('document.querySelector("#panel-summary").hidden && !document.querySelector("#panel-detail").hidden && document.querySelector("#tab-detail").getAttribute("aria-selected") === "true"'));
  await screenshot('mobile-detail');
  await evaluate('document.querySelector("#tab-detail").dispatchEvent(new KeyboardEvent("keydown", {key:"ArrowLeft", bubbles:true}))');
  check('tab keyboard navigation', await evaluate('!document.querySelector("#panel-summary").hidden && document.activeElement.id === "tab-summary"'));

  await evaluate(`(() => {
    const node = document.querySelector('[data-memo="요약 · 무엇을"] p').firstChild;
    const range = document.createRange(); range.selectNodeContents(node);
    const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    document.dispatchEvent(new MouseEvent('mouseup', {bubbles:true}));
  })()`);
  await sleep(100);
  check('selection memo affordance', await evaluate('!document.querySelector("#memo-float").hidden'));
  await evaluate('document.querySelector("#memo-float").click()');
  check('memo capture and panel', await evaluate('document.querySelector("#memo-count").textContent === "1" && !document.querySelector("#memo-panel").hidden && document.querySelector("#memo-list blockquote").textContent.includes("v22")'));
  await screenshot('mobile-memo');
  await evaluate(`(() => { const t=document.querySelector('#memo-list textarea'); t.value='설치 게이트 유지'; t.dispatchEvent(new Event('input',{bubbles:true})); })()`);
  check('memo local persistence', await evaluate('document.querySelector("#memo-store").textContent.includes("브라우저") && Object.keys(localStorage).some(k => k.startsWith("simonk-memo:"))'));
  await evaluate('document.querySelector("#memo-close").click()');
  check('memo close restores focus', await evaluate('document.querySelector("#memo-panel").hidden && document.activeElement.id === "memo-toggle"'));

  await send('Page.reload', { ignoreCache: true });
  for (let i = 0; i < 50; i++) {
    if (await evaluate('document.readyState === "complete" && document.documentElement.classList.contains("js")')) break;
    await sleep(100);
  }
  check('memo survives reload', await evaluate('document.querySelector("#memo-count").textContent === "1" && document.querySelector("#memo-list textarea").value === "설치 게이트 유지"'));
  await evaluate('document.querySelector("#memo-toggle").click()');
  await evaluate(`(() => {
    Object.defineProperty(navigator, 'clipboard', {value:{writeText:()=>Promise.reject(new Error('denied'))}, configurable:true});
    document.execCommand=()=>false;
    document.querySelector('#memo-copy').click();
  })()`);
  await sleep(100);
  check('copy fallback exposes prompt', await evaluate('!document.querySelector("#memo-out").hidden && document.querySelector("#memo-out").value.includes("설치 게이트 유지") && document.querySelector("#memo-status").textContent.includes("직접 복사")'));

  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }] });
  check('dark palette applied', await evaluate('getComputedStyle(document.body).backgroundColor === "rgb(15, 14, 26)"'));
  check('desktop has no horizontal overflow', await evaluate('document.documentElement.scrollWidth <= window.innerWidth'));
  await screenshot('desktop-dark');

  await evaluate('window.dispatchEvent(new Event("beforeprint"))');
  await send('Emulation.setEmulatedMedia', { media: 'print' });
  check('print expands detail', await evaluate('[...document.querySelectorAll("details")].every(d=>d.open) && getComputedStyle(document.querySelector(".banner")).display === "none" && getComputedStyle(document.querySelector("#panel-detail")).display === "block"'));
  const pdf = await send('Page.printToPDF', { printBackground: true });
  check('browser PDF generated', Buffer.from(pdf.data, 'base64').subarray(0, 5).toString() === '%PDF-');
  check('no external requests', requests.every(url => url.startsWith('file:') || url.startsWith('about:') || url.startsWith('data:')));
  check('no JavaScript exceptions', exceptions.length === 0);
  result = { status: 'passed', checks: checkCount, exceptions, request_count: requests.length, screenshots: ['mobile-summary', 'mobile-detail', 'mobile-memo', 'desktop-dark'], pdf_bytes: Buffer.from(pdf.data, 'base64').length, fixture: fixturePath };
} finally {
  // Close gracefully first: killing Chrome mid-shutdown orphans helpers that keep
  // profile files (Network/Cookies) locked. Browser.close is acknowledged before
  // Chrome exits, so wait for the exit, then fall back to killing the tree.
  if (chrome && !exited() && send && socket?.readyState === WebSocket.OPEN) {
    closing = true;
    await Promise.race([send('Browser.close', {}, null).catch(() => {}), sleep(2000)]);
  }
  if (socket?.readyState === WebSocket.OPEN) socket.close();
  if (chrome && !await waitExit(closing ? 10000 : 0) && !await stopTree()) cleanupFailed = true;
  // Even after the parent exits, a helper may still hold the profile: every
  // profile must be removable before anything is reported as passed.
  for (const dir of profiles) if (!await removeProfile(dir)) cleanupFailed = true;
}
if (cleanupFailed) throw new Error('Chrome did not exit or release its profile');
// Written only once Chrome and its helpers are gone.
writeFileSync(`${outputPrefix}-result.json`, JSON.stringify(result, null, 2));
