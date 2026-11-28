import { expect, test, type Page, type TestInfo } from "@playwright/test";
import { join } from "node:path";

test.skip(process.env.LESSA_TEST_IDENTITY !== "true", "Requires loopback identity fixture launcher.");
const origin = "http://127.0.0.1:18765";
const password = "synthetic-browser-password";
const nextPassword = "synthetic-browser-reset";
const headers = { Origin: origin };

async function capture(page: Page, info: TestInfo, name: string) {
  const target = process.env.LESSA_SCREENSHOT_DIR;
  if (!target) return;
  await page.evaluate(() => document.fonts.ready);
  const path = join(target, "lessa-identity-" + name + ".png");
  await page.screenshot({ path, fullPage: true });
  await info.attach(name, { path, contentType: "image/png" });
}

async function followMail(page: Page, email: string) {
  const response = await page.request.get("/api/fixture/mail", { params: { email } });
  expect(response.ok()).toBeTruthy();
  const { token_hash, type } = await response.json();
  await page.goto("/verify/#" + new URLSearchParams({ token_hash, type }).toString());
  await page.getByRole("button", { name: "Continue with this link" }).click();
}

async function register(page: Page, info: TestInfo, name: string, email: string, screenshots: boolean) {
  await page.goto("/");
  await page.locator(".hero").getByRole("link", { name: "Start learning" }).click();
  await expect(page).toHaveURL(/\/signup\/$/);
  await page.getByRole("button", { name: "Create account" }).click();
  expect(await page.getByLabel("Email address").evaluate((input: HTMLInputElement) => input.validity.valueMissing)).toBeTruthy();
  if (screenshots) await capture(page, info, "registration");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("status")).toContainText("check your email");
  if (screenshots) {
    await page.getByRole("link", { name: "Resend confirmation" }).click();
    await page.getByLabel("Email address").fill(email);
    await page.getByRole("button", { name: "Resend confirmation" }).click();
    await expect(page.getByRole("status")).toContainText("check your email for a new link");
  }
  await followMail(page, email);
  await expect(page).toHaveURL(/\/onboarding\/$/);
  await page.getByLabel("Display name").fill(name);
  await page.getByRole("checkbox").check();
  if (screenshots) await capture(page, info, "onboarding");
  await page.getByRole("button", { name: "Save and continue" }).click();
  await expect(page.getByText("Step 2 of 5", { exact: false })).toBeVisible();
  await page.reload();
  await expect(page.getByText("Step 2 of 5", { exact: false })).toBeVisible();
  await page.getByLabel("Academic level").selectOption("Class 10");
  await page.getByLabel("Use the structured Class 10 Mathematics curriculum").check();
  await page.getByRole("button", { name: "Save and continue" }).click();
  await page.getByRole("checkbox", { name: "Physics" }).check();
  await page.getByRole("button", { name: "Save and continue" }).click();
  await page.getByLabel("Preferred teaching language").selectOption("hinglish");
  await page.getByRole("button", { name: "Save and continue" }).click();
  await page.getByLabel("Learning goal", { exact: false }).fill("Understand geometry");
  const dashboard = page.waitForResponse((response) => response.url().endsWith("/api/learner") && response.ok(), { timeout: 25_000 });
  await page.getByRole("button", { name: "Go to my dashboard" }).click();
  await expect(page).toHaveURL(/\/app\/$/);
  await expect(page.locator("flutter-view").first()).toBeAttached({ timeout: 25_000 });
  await dashboard;
  const profile = await page.request.get("/api/me");
  expect(profile.ok()).toBeTruthy();
  const data = await profile.json();
  expect(data.name).toBe(name);
  expect(data.activity.saved_lessons).toBe(0);
  expect(data.preferences).toMatchObject({ complete: true, language: "hinglish", curriculum: "class10-math" });
  if (screenshots) {
    await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
    await capture(page, info, "dashboard");
  }
  return data.id as string;
}

async function playLesson(page: Page, thread: string) {
  const events = await page.evaluate((id) => new Promise<string[]>((resolve, reject) => {
    const socket = new WebSocket(`ws://${location.host}/ws/lesson?mode=demo&thread_id=${id}`, ["lessa.v1"]);
    const events: string[] = [];
    socket.onerror = () => reject(new Error("Lesson upgrade failed"));
    socket.onmessage = ({ data }) => {
      const event = JSON.parse(data);
      events.push(event.type);
      if (event.type === "connected") socket.send(JSON.stringify({ type: "user_text", text: "Teach the Pythagorean theorem" }));
      if (event.type === "turn_complete") socket.send(JSON.stringify({ type: "end_lesson" }));
      if (event.type === "lesson_ended") resolve(events);
    };
  }), thread);
  expect(events).toContain("whiteboard");
}

test("isolated browser accounts onboard, restore a lesson, recover and delete", async ({ browser }, info) => {
  test.setTimeout(90_000);
  const first = await browser.newContext({ baseURL: origin });
  const second = await browser.newContext({ baseURL: origin });
  try {
    const a = await first.newPage();
    const b = await second.newPage();
    await a.goto("/app/");
    await expect(a).toHaveURL(/\/login\/$/, { timeout: 25_000 });
    await expect(a.getByRole("button", { name: "Log in", exact: true })).toBeVisible();
    await capture(a, info, "login");
    await a.getByLabel("Email address").fill("missing@fixture.test");
    await a.getByLabel("Password", { exact: true }).fill(password);
    await a.getByRole("button", { name: "Log in", exact: true }).click();
    await expect(a.locator(".account-error")).toContainText("Email or password is incorrect");
    const stamp = Date.now();
    const emailA = `learner-a-${stamp}@fixture.test`;
    const emailB = `learner-b-${stamp}@fixture.test`;
    const idA = await register(a, info, "Learner A", emailA, true);
    const idB = await register(b, info, "Learner B", emailB, false);
    expect(idA).not.toBe(idB);
    const created = await a.request.post("/api/threads", { headers, data: { topic_id: "pythagoras" } });
    expect(created.status()).toBe(201);
    const { id } = await created.json();
    await playLesson(a, id);
    expect((await b.request.get(`/api/threads/${id}/board`)).status()).toBe(404);
    expect(await (await b.request.get("/api/threads")).json()).toEqual([]);
    await a.goto("/settings/");
    await a.getByRole("button", { name: "Log out" }).click();
    await expect(a).toHaveURL(/\/login\/$/);
    await a.getByRole("link", { name: "Forgot your password?" }).click();
    await a.getByLabel("Email address").fill(emailA);
    await a.getByRole("button", { name: "Send recovery link" }).click();
    await expect(a.getByRole("status")).toContainText("password reset link");
    await followMail(a, emailA);
    await a.getByLabel("New password").fill(nextPassword);
    await a.getByRole("button", { name: "Save new password" }).click();
    await expect(a).toHaveURL(/\/login\/$/);
    await a.getByLabel("Email address").fill(emailA);
    await a.getByLabel("Password", { exact: true }).fill(nextPassword);
    await a.getByRole("button", { name: "Log in", exact: true }).click();
    await expect(a).toHaveURL(/\/app\/$/);
    expect((await (await a.request.get(`/api/threads/${id}/board`)).json()).revision).toBeGreaterThan(0);
    await a.goto("/settings/");
    await a.getByLabel("Display name").fill("Returning Learner A");
    await a.getByRole("button", { name: "Save preferences" }).click();
    await expect(a.getByRole("status")).toContainText("Preferences saved");
    await a.getByText("Delete my account", { exact: true }).click();
    await a.getByLabel("Confirm your current password").fill(nextPassword);
    await a.getByLabel("Type DELETE to confirm").fill("DELETE");
    await a.getByRole("button", { name: "Confirm account deletion" }).click();
    await expect(a).toHaveURL(/\/login\/$/);
    expect((await a.request.get("/api/me")).status()).toBe(401);
    expect((await (await b.request.get("/api/me")).json()).id).toBe(idB);
  } finally {
    await first.close();
    await second.close();
  }
});
