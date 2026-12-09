import { expect, test } from "@playwright/test";
const origin = process.env.LESSA_TEST_ORIGIN ?? "http://127.0.0.1:18765";

test("public navigation, routes, and account availability survive reload", async ({ page }) => {
  const failedAssets: string[] = [];
  page.on("response", (response) => { if (response.status() >= 400 && response.request().resourceType() !== "document") failedAssets.push(response.url()); });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Get curious. See it click." })).toBeVisible();
  await page.getByRole("navigation", { name: "Product", exact: true }).getByRole("link", { name: "Features" }).click();
  await expect(page.getByRole("heading", { name: "Features", exact: true })).toBeVisible();
  for (const route of ["features", "how-it-works", "subjects", "demo", "privacy", "terms", "login", "signup"]) {
    expect((await page.goto(`/${route}/`))?.status()).toBe(200);
    expect((await page.reload())?.status()).toBe(200);
    await expect(page.locator("h1")).toHaveCount(1);
  }
  await expect(page.getByText("New learner accounts aren’t open yet.")).toBeVisible();
  await page.getByRole("link", { name: "Open learning app" }).click();
  await expect(page).toHaveURL(/\/app\/$/);
  expect(failedAssets).toEqual([]);
});

test("autoplay, pause, manual steps, and replay stay local", async ({ page }) => {
  const unexpected: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== origin || /^\/(api|ws)\b/.test(url.pathname)) {
      unexpected.push(url.pathname);
      return route.abort();
    }
    return route.continue();
  });
  await page.addInitScript(() => {
    Object.defineProperty(navigator.mediaDevices, "getUserMedia", {
      value: () => { document.documentElement.dataset.microphoneRequested = "true"; throw new Error("Preview requested a microphone"); },
    });
  });
  const sockets: string[] = [];
  page.on("websocket", (socket) => sockets.push(socket.url()));
  await page.clock.install();
  await page.goto("/demo/");
  await expect(page.getByRole("button", { name: "Pause" })).toBeVisible();
  const progress = page.getByRole("progressbar", { name: "Lesson progress" });
  await page.clock.runFor(3000);
  await expect(progress).toHaveAttribute("value", "2");
  await page.getByRole("button", { name: "Pause" }).click();
  await page.clock.runFor(8000);
  await expect(progress).toHaveAttribute("value", "2");
  await page.getByRole("button", { name: "Next step" }).click();
  await expect(progress).toHaveAttribute("value", "3");
  await page.getByRole("button", { name: "Replay" }).click();
  await expect(progress).toHaveAttribute("value", "1");
  expect(unexpected).toEqual([]);
  expect(sockets).toEqual([]);
  expect(await page.locator("html").getAttribute("data-microphone-requested")).toBeNull();
});

test("reduced motion and mobile branching", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 320, height: 780 });
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Play", exact: true })).toBeVisible();
  for (const width of [320, 390, 768]) {
    await page.setViewportSize({ width, height: 780 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  }
  await page.setViewportSize({ width: 320, height: 780 });
  await page.locator(".mobile-nav summary").click();
  await page.getByRole("navigation", { name: "Product mobile" }).getByRole("link", { name: "Product demo" }).click();
  await expect(page.getByRole("heading", { name: "Try the classroom" })).toBeVisible();
  for (let i = 0; i < 5; i++) await page.getByRole("button", { name: "Next step" }).click();
  await page.getByRole("button", { name: "AB", exact: true }).click();
  await page.getByRole("button", { name: "Next step" }).click();
  await expect(page.getByText("That choice uses appearance.", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Next step" }).click();
  await expect(page.getByText("Next, identify the hypotenuse in a rotated triangle.")).toBeVisible();
  await page.getByRole("button", { name: "Replay" }).click();
  await expect(page.getByRole("button", { name: "Play", exact: true })).toBeVisible();
  for (let i = 0; i < 5; i++) await page.getByRole("button", { name: "Next step" }).click();
  await page.getByRole("button", { name: "AC", exact: true }).click();
  await page.getByRole("button", { name: "Next step" }).click();
  const preview = page.getByRole("region", { name: "Interactive product preview" });
  await expect(preview.getByText("You identified the hypotenuse", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Next step" }).click();
  await expect(preview.getByText("Next, try finding the missing side", { exact: false })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test("sample waits for an answer and offers a workspace after completion", async ({ page }) => {
  await page.clock.install();
  await page.goto('/demo/');
  const progress = page.getByRole('progressbar', { name: 'Lesson progress' });
  await expect(page.getByRole('button', { name: 'Pause', exact: true })).toBeVisible();
  for (let value = 2; value <= 6; value++) {
    await page.clock.runFor(2500);
    await expect(progress).toHaveAttribute('value', String(value));
  }
  await expect(page.getByText('Your turn. Take your time.')).toBeVisible();
  await expect(progress).toHaveAttribute('value', '6');
  await page.clock.runFor(20000);
  await expect(progress).toHaveAttribute('value', '6');
  await page.getByRole('button', { name: 'AC', exact: true }).click();
  await page.getByRole('button', { name: 'Next step' }).click();
  await page.getByRole('button', { name: 'Next step' }).click();
  await expect(page.getByRole('link', { name: 'Create your learning workspace' })).toHaveAttribute('href', '/signup/');
  await page.getByRole('button', { name: 'Replay' }).click();
  for (let i = 0; i < 5; i++) await page.getByRole('button', { name: 'Next step' }).click();
  await page.getByRole('button', { name: 'Skip question' }).click();
  await expect(page.getByText('Example answer: AC, because it’s opposite the right angle.')).toBeVisible();
  await page.getByRole('button', { name: 'Previous step' }).click();
  await page.getByRole('button', { name: 'AB', exact: true }).click();
  await page.getByRole('button', { name: 'Previous step' }).click();
  await page.getByRole('button', { name: 'Skip question' }).click();
  await page.getByRole('button', { name: 'Next step' }).click();
  await page.getByRole('button', { name: 'Next step' }).click();
  await expect(page.getByRole('region', { name: 'Interactive product preview' }).getByText('Next, try finding the missing side', { exact: false })).toBeVisible();
});

test("the lesson transcript and account entry work without JavaScript", async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false });
  try {
    await page.goto(`${origin}/demo/`);
    await page.keyboard.press("Tab");
    const skip = page.getByRole("link", { name: "Skip to content" });
    await expect(skip).toBeFocused();
    await expect(skip).toHaveCSS("outline-style", "solid");
    await page.keyboard.press("Enter");
    await expect(page.getByRole("main")).toBeFocused();
    const transcript = page.getByText("Read the sample lesson", { exact: true });
    await transcript.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByText("Teacher Next, try finding the missing side", { exact: false })).toBeVisible();
    await page.getByRole("link", { name: "Log in", exact: true }).first().click();
    await expect(page.getByRole("heading", { name: "Log in", exact: true })).toBeVisible();
  } finally {
    await page.close();
  }
});

test("Flutter bundle, REST ownership, and an authenticated scripted socket share the origin", async ({ page, request }) => {
  expect((await request.get("/health")).ok()).toBeTruthy();
  expect((await request.get("/app/deep-link")).ok()).toBeTruthy();
  expect((await request.get("/app/missing.js")).status()).toBe(404);
  expect((await request.get("/not-a-route")).status()).toBe(404);
  expect((await request.post("/app/deep-link")).status()).toBe(405);
  expect((await request.get("/ws/missing")).status()).toBe(404);
  await page.goto("/app/");
  await expect(page.locator("base")).toHaveAttribute("href", "/app/");
  await expect(page.locator("flutter-view").first()).toBeAttached({ timeout: 25000 });
  await page.reload();
  await expect(page.locator("flutter-view").first()).toBeAttached({ timeout: 25000 });
  expect((await request.get("/api/threads")).status()).toBe(401);
  const session = await request.post("/api/demo/sign-in", { data: { email: "ananya.sharma@lessa.demo", password: "local-synthetic-only" } });
  expect(session.ok()).toBeTruthy();
  const { token } = await session.json();
  const saved = await request.post("/api/threads", { headers: { Authorization: `Bearer ${token}` }, data: { topic_id: "pythagoras" } });
  expect(saved.ok()).toBeTruthy();
  const { id } = await saved.json();
  const events = await page.evaluate(({ token, id }) => new Promise<string[]>((resolve, reject) => {
    const socket = new WebSocket(`ws://${location.host}/ws/lesson?mode=demo&thread_id=${id}`, ["lessa.v1", `session.${token}`]);
    const events: string[] = [];
    socket.onerror = () => reject(new Error("Lesson upgrade failed"));
    socket.onmessage = ({ data }) => {
      const event = JSON.parse(data);
      events.push(event.type);
      if (event.type === "connected") socket.send(JSON.stringify({ type: "user_text", text: "Teach the Pythagorean theorem" }));
      if (event.type === "turn_complete") { socket.close(); resolve(events); }
    };
  }), { token, id });
  expect(events).toContain("whiteboard");
});
