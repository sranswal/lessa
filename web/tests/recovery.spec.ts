import { test, expect, type Page } from '@playwright/test';
import { spawn, type ChildProcess } from 'node:child_process';
import { mkdtemp, readFile, writeFile, unlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { resolve, join } from 'node:path';
import { register, enableFlutterAccessibility, tapFlutter, capture, playLesson } from './classroom_helpers';

test.skip(process.env.LESSA_RECOVERY_TEST !== 'true', 'Owns a disposable local backend process.');
const repo = resolve(__dirname, '../..');
const origin = 'http://127.0.0.1:18770';
const headers = { Origin: origin };
let directory: string;
let server: ChildProcess;
async function start() {
  const python = process.env.LESSA_TEST_PYTHON ?? (process.platform === 'win32'
    ? resolve(repo, 'backend/.venv/Scripts/python.exe') : 'python3');
  server = spawn(python,
    ['tests/recovery_server.py', directory, '18770'], {
      cwd: resolve(repo, 'backend'), windowsHide: true,
      env: { ...process.env, PYTHONPATH: resolve(repo, 'backend'), PYTHON_DOTENV_DISABLED: '1' },
      stdio: ['ignore', 'ignore', 'pipe'],
    });
  server.stderr?.on('data', data => process.stderr.write(data));
  await expect.poll(async () => {
    try { return (await fetch(`${origin}/health`)).ok; } catch { return false; }
  }, { timeout: 20_000 }).toBe(true);
}
async function stop() {
  if (!server || server.exitCode !== null || server.signalCode !== null) return;
  await new Promise<void>(resolve => { server.once('exit', () => resolve()); server.kill('SIGKILL'); });
}
async function ask(page: Page, text: string) {
  const composer = page.getByRole('textbox', { name: 'Type a question' });
  // Traverse Flutter's focus tree rather than force-clicking its mirrored DOM
  // textarea, which can focus the mirror without activating the editing client.
  for (let attempt = 0; attempt < 40; attempt++) {
    await page.keyboard.press('Tab');
    if (await composer.evaluate(el => el === document.activeElement)) break;
  }
  await expect(composer).toBeFocused();
  await page.keyboard.press('Control+A');
  // Insert one input event so Flutter's asynchronous editing-state updates
  // cannot overwrite a partially typed prefix. Keep the exact-value assertion
  // before submitting; the keyboard-accessibility test below still types keys.
  await page.keyboard.insertText(text);
  await expect(composer).toHaveValue(text);
  await page.keyboard.press('Enter');
}
test.beforeEach(async ({ page }) => {
  let occupied = false;
  try { occupied = (await fetch(`${origin}/health`)).ok; } catch { /* port is free */ }
  if (occupied) throw new Error('Recovery port already has a server; refusing to use it');
  directory = await mkdtemp(join(tmpdir(), 'lessa-recovery-'));
  await start();
  await page.addInitScript(() => {
    const w = window as any;
    w.lessonSockets = [];
    window.WebSocket = class extends WebSocket {
      constructor(url: string | URL, protocols?: string | string[]) {
        super(url, protocols);
        if (new URL(url.toString(), location.href).pathname === '/ws/lesson') w.lessonSockets.push(this);
      }
    };
  });
});
test.afterEach(stop);

test('saved recap is keyboard accessible, read-only and continues without a generated turn', async ({ page }, info) => {
  await register(page, info, 'Recap learner', 'recap@fixture.test', false);
  const thread = await (await page.request.post('/api/threads', { headers, data: { topic_id: 'pythagoras' } })).json();
  await playLesson(page, thread.id);
  const saved = await (await page.request.get(`/api/threads/${thread.id}`)).json();
  expect(saved.recap.excerpts.length).toBe(2);
  await page.reload();
  await enableFlutterAccessibility(page);
  await tapFlutter(page, 'Continue lesson');
  await expect(page.getByText('Saved lesson recap', { exact: true })).toBeVisible();
  const quick = page.getByRole('button', { name: 'Quick Recap', exact: true });
  // Use actual Tab traversal and Enter, rather than force-clicking semantics.
  let reached = false;
  for (let n = 0; n < 35; n++) {
    await page.keyboard.press('Tab');
    reached = await quick.evaluate(el => el === document.activeElement || el.contains(document.activeElement));
    if (reached) break;
  }
  expect(reached).toBe(true);
  await page.keyboard.press('Enter');
  await expect(page.getByRole('button', { name: 'Close recap' })).toBeVisible();
  await expect(page.getByText(/Saved teacher response:/)).toBeVisible();
  const ax = await page.context().newCDPSession(page);
  const tree = await ax.send('Accessibility.getFullAXTree');
  expect(tree.nodes.some(node => node.name?.value === 'Close recap' && !node.ignored)).toBe(true);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Close recap' })).toHaveCount(0);
  for (const width of [640, 320]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(async () => {
      await quick.scrollIntoViewIfNeeded();
      await expect(quick).toBeVisible();
    }).toPass({ timeout: 5000 });
    await tapFlutter(page, 'Quick Recap');
    const close = page.getByRole('button', { name: 'Close recap' });
    await close.scrollIntoViewIfNeeded();
    const box = await close.boundingBox();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(width);
    await page.keyboard.press('Escape');
  }
  await page.setViewportSize({ width: 1280, height: 900 });
  await tapFlutter(page, 'Practice');
  await expect(page.getByRole('button', { name: /See results|Next question/ })).toBeVisible();
  // Reload abandons the unsubmitted practice; it must not manufacture evidence.
  await page.reload();
  await enableFlutterAccessibility(page);
  await tapFlutter(page, 'Continue lesson');
  await tapFlutter(page, 'Continue');
  const composer = page.getByRole('textbox', { name: 'Type a question' });
  await expect(composer).toBeFocused();
  await expect(page.getByText('Saved lesson recap', { exact: true })).toHaveCount(0);
  const resumed = await (await page.request.get(`/api/threads/${thread.id}`)).json();
  expect(resumed.messages).toEqual(saved.messages);
  expect(resumed.board).toEqual(saved.board);
  expect(resumed.recap).toEqual(saved.recap);
});

test('keyboard classroom controls, semantic alternatives and narrow reflow', async ({ page }, info) => {
  test.setTimeout(process.env.LESSA_MANUAL_ACCESSIBILITY ? 900_000 : 90_000);
  await register(page, info, 'Accessibility learner', 'accessibility@fixture.test', false);
  await page.request.post('/api/threads', { headers, data: { topic_id: 'pythagoras' } });
  await page.reload();
  await enableFlutterAccessibility(page);
  await tapFlutter(page, 'Continue lesson');
  await tapFlutter(page, 'Start scripted demo');
  const composer = page.getByRole('textbox', { name: 'Type a question' });
  await expect(composer).toBeVisible();
  const traversal = [];
  let found = false;
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press('Tab');
    traversal.push(await page.evaluate(() => ({ tag: document.activeElement?.tagName,
      label: document.activeElement?.getAttribute('aria-label'), role: document.activeElement?.getAttribute('role') })));
    if (await composer.evaluate(el => el === document.activeElement || el.contains(document.activeElement))) { found = true; break; }
  }
  console.log('Keyboard traversal to composer', traversal);
  expect(found).toBe(true);
  await capture(page, info, 'keyboard-composer-focus');
  await page.keyboard.type('Explain Pythagoras');
  await page.keyboard.press('Enter');
  await expect(page.getByText(/Right triangle\. a = 3/)).toBeVisible();
  await expect(page.getByText('a² + b² = c²', { exact: false }).first()).toBeVisible();
  await page.emulateMedia({ reducedMotion: 'reduce' });
  for (const width of [640, 320, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(page.getByRole('heading', { name: 'Whiteboard', exact: true })).toBeVisible();
    await expect(async () => {
      await composer.scrollIntoViewIfNeeded();
      await expect(composer).toBeVisible();
      const box = await composer.boundingBox();
      expect(box!.x).toBeGreaterThanOrEqual(0);
      expect(box!.x + box!.width).toBeLessThanOrEqual(width);
    }).toPass({ timeout: 5000 });
    await capture(page, info, `reflow-${width}`);
  }
  await page.setViewportSize({ width: 1280, height: 900 });
  if (process.env.LESSA_MANUAL_ACCESSIBILITY) {
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Emulation.clearDeviceMetricsOverride');
    console.log('NATIVE_ACCESSIBILITY_READY', directory);
    await expect.poll(async () => {
      const label = await readFile(join(directory, 'capture-zoom'), 'utf8').catch(() => '');
      if (/^(200|400|100)$/.test(label)) {
        const metrics = await page.evaluate(() => ({ width: innerWidth, height: innerHeight, dpr: devicePixelRatio,
          documentWidth: document.documentElement.scrollWidth }));
        console.log('NATIVE_ZOOM_METRICS', label, metrics);
        await capture(page, info, `native-zoom-${label}`);
        if (process.env.LESSA_SCREENSHOT_DIR) await writeFile(join(process.env.LESSA_SCREENSHOT_DIR, `zoom-${label}.json`), JSON.stringify(metrics));
        await unlink(join(directory, 'capture-zoom'));
      }
      return readFile(join(directory, 'manual-finished'), 'utf8').catch(() => '');
    },
      { timeout: 800_000, intervals: [1000] }).toBe('done');
  }
});

test('subject navigation cancels the previous classroom and preserves its snapshot', async ({ page }, info) => {
  await register(page, info, 'Switching learner', 'switching@fixture.test', false);
  const thread = await (await page.request.post('/api/threads', { headers, data: { topic_id: 'pythagoras' } })).json();
  await page.reload();
  await enableFlutterAccessibility(page);
  await tapFlutter(page, 'Continue lesson');
  const frames: any[] = [];
  page.on('websocket', socket => socket.on('framereceived', ({ payload }) => {
    if (typeof payload === 'string') frames.push(JSON.parse(payload));
  }));
  await tapFlutter(page, 'Start scripted demo');
  await expect.poll(() => frames.some(e => e.type === 'connected')).toBe(true);
  await writeFile(join(directory, 'pause'), 'before_completion');
  await ask(page, 'Explain the triangle');
  await expect.poll(() => frames.some(e => e.type === 'whiteboard')).toBe(true);
  const saved = await (await page.request.get(`/api/threads/${thread.id}`)).json();
  await tapFlutter(page, 'End Class');
  await tapFlutter(page, /Physics.* /s);
  await unlink(join(directory, 'pause'));
  await tapFlutter(page, 'Start Learning');
  await expect(page.getByRole('textbox', { name: 'Type a question' })).toBeVisible();
  await page.evaluate(() => {
    const old = (window as any).lessonSockets[0];
    for (const event of [
      { type: 'assistant_transcript', text: 'Obsolete Mathematics caption' },
      { type: 'audio_out', data: 'AAA=', sample_rate: 24000 },
      { type: 'whiteboard', version: 1, action: 'heading', text: 'Obsolete Mathematics board', id: 'obsolete', revision: 9999 },
      { type: 'turn_complete' },
    ]) old.dispatchEvent(new MessageEvent('message', { data: JSON.stringify(event) }));
  });
  await expect(page.getByText(/Obsolete Mathematics/)).toHaveCount(0);
  const catalog = await (await page.request.get('/api/catalog')).json();
  const physics = catalog.find((s: any) => s.id === 'physics');
  await expect(page.getByRole('group', { name: physics.teacher.name, exact: true })).toBeVisible();
  await capture(page, info, 'physics-after-switch');
  await tapFlutter(page, 'End Class');
  await tapFlutter(page, 'All subjects');
  await tapFlutter(page, /Mathematics.*Maya Rao/s);
  for (let i = 0; i < 2; i++) {
    await page.getByRole('button', { name: 'Continue Learning', exact: true }).dblclick({ force: true });
    await expect(page.getByRole('textbox', { name: 'Type a question' })).toBeVisible();
    expect(await page.evaluate(() => (window as any).lessonSockets.filter((s: WebSocket) => s.readyState === 1).length)).toBe(1);
    const restored = await (await page.request.get(`/api/threads/${thread.id}`)).json();
    expect(restored.board).toEqual(saved.board);
    expect(restored.messages).toEqual(saved.messages);
    await capture(page, info, 'mathematics-after-switch');
    await tapFlutter(page, 'End Class');
    if (i === 0) {
      await tapFlutter(page, 'All subjects');
      await tapFlutter(page, /Physics.* /s);
      await page.getByRole('button', { name: 'Continue Learning', exact: true }).dblclick({ force: true });
      await expect(page.getByRole('group', { name: physics.teacher.name, exact: true })).toBeVisible();
      await expect(page.getByRole('textbox', { name: 'Type a question' })).toBeVisible();
      expect(await page.evaluate(() => (window as any).lessonSockets.filter((s: WebSocket) => s.readyState === 1).length)).toBe(1);
      await tapFlutter(page, 'End Class');
      await tapFlutter(page, 'All subjects');
      await tapFlutter(page, /Mathematics.*Maya Rao/s);
    }
  }
  // End Class awaits the server acknowledgement and transport close before
  // navigating back. A click completes before that asynchronous teardown.
  await expect(page.getByRole('button', { name: 'Continue Learning', exact: true })).toBeVisible({ timeout: 10_000 });
  await expect.poll(() => page.evaluate(() =>
    (window as any).lessonSockets.filter((s: WebSocket) => s.readyState !== WebSocket.CLOSED).length),
  { timeout: 10_000, message: 'All lesson sockets close after End Class' }).toBe(0);
});

for (const point of ['before_commit', 'after_commit', 'before_completion', 'interrupted']) {
  test(`process crash restores committed classroom: ${point}`, async ({ page }, info) => {
    await register(page, info, 'Recovery learner', `recovery-${point}@fixture.test`, false);
    const response = await page.request.post('/api/threads', { headers, data: { topic_id: 'pythagoras' } });
    const thread = await response.json();
    await page.reload();
    await enableFlutterAccessibility(page);
    await tapFlutter(page, 'Continue lesson');
    const frames: any[] = [];
    page.on('websocket', socket => socket.on('framereceived', ({ payload }) => {
      if (typeof payload === 'string') frames.push(JSON.parse(payload));
    }));
    await tapFlutter(page, 'Start scripted demo');
    await expect.poll(() => frames.some(e => e.type === 'connected')).toBe(true);
    await ask(page, 'Explain Pythagoras');
    await expect.poll(() => frames.some(e => e.type === 'turn_complete')).toBe(true);
    const baseline = await (await page.request.get(`/api/threads/${thread.id}`)).json();
    expect(baseline.messages.length).toBeGreaterThan(0);
    frames.length = 0;
    await writeFile(join(directory, 'pause'), point === 'interrupted' ? 'before_completion' : point);
    await ask(page, 'Explain more about this triangle');
    if (point === 'interrupted') {
      await expect.poll(() => frames.some(e => e.type === 'whiteboard')).toBe(true);
      await tapFlutter(page, 'Explain simpler');
      await expect.poll(() => frames.some(e => e.type === 'turn_started' && e.turn_id === 3)).toBe(true);
    }
    await expect.poll(async () => readFile(join(directory, 'reached'), 'utf8').catch(() => '')).not.toBe('');
    const stoppedAt = Date.now();
    await stop();
    await expect(page.getByRole('group', { name: 'Maya Rao', exact: true })
      .getByText(/Connection lost\. Reconnect to load saved work/)).toBeVisible();
    await capture(page, info, `restart-${point}-disconnected`);
    await unlink(join(directory, 'pause'));
    await start();
    const saved = await (await page.request.get(`/api/threads/${thread.id}`)).json();
    if (point === 'before_commit') expect(saved.board).toEqual(baseline.board);
    else expect(saved.board.revision).toBeGreaterThan(baseline.board.revision);
    expect(saved.messages.slice(0, baseline.messages.length)).toEqual(baseline.messages);
    const boundary = frames.length;
    await tapFlutter(page, 'Reconnect scripted chat');
    await expect.poll(() => frames.slice(boundary).some(e => e.type === 'connected')).toBe(true);
    const restored = frames.slice(boundary).find(e => e.type === 'connected');
    expect(restored.board).toEqual(saved.board);
    const again = await (await page.request.get(`/api/threads/${thread.id}`)).json();
    expect(again.messages).toEqual(saved.messages);
    await page.evaluate(() => {
      const old = (window as any).lessonSockets[0];
      for (const event of [{ type: 'assistant_transcript', text: 'Obsolete recovery caption' },
        { type: 'turn_complete' }]) old.dispatchEvent(new MessageEvent('message', { data: JSON.stringify(event) }));
    });
    await expect(page.getByText('Obsolete recovery caption')).toHaveCount(0);
    await ask(page, 'Explain again after restart');
    await expect.poll(() => frames.slice(boundary).some(e => e.type === 'turn_complete')).toBe(true);
    await capture(page, info, `restart-${point}-restored`);
    const metrics = { point, restartToInteractionMs: Date.now() - stoppedAt,
      baselineRevision: baseline.board.revision, restoredRevision: saved.board.revision,
      savedMessages: saved.messages.length, browser: page.context().browser()?.version() };
    console.log('Process restart to restored interaction', metrics);
    await info.attach('restart-metrics', { body: JSON.stringify(metrics), contentType: 'application/json' });
    if (process.env.LESSA_SCREENSHOT_DIR) await writeFile(join(process.env.LESSA_SCREENSHOT_DIR, `restart-${point}.json`), JSON.stringify(metrics, null, 2));
  });
}
