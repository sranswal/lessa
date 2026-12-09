import { expect, type Page, type TestInfo } from "@playwright/test";
import { join } from "node:path";
const password = "synthetic-browser-password";
export async function capture(page: Page, info: TestInfo, name: string) {
  const target = process.env.LESSA_SCREENSHOT_DIR;
  if (!target) return;
  await page.evaluate(() => document.fonts.ready);
  const path = join(target, "lessa-identity-" + name + ".png");
  await page.screenshot({ path, fullPage: true });
  await info.attach(name, { path, contentType: "image/png" });
}

export async function followMail(page: Page, email: string) {
  const response = await page.request.get("/api/fixture/mail", { params: { email } });
  expect(response.ok()).toBeTruthy();
  const { token_hash, type } = await response.json();
  await page.goto("/verify/#" + new URLSearchParams({ token_hash, type }).toString());
  await page.getByRole("button", { name: "Continue with this link" }).click();
}

export async function register(page: Page, info: TestInfo, name: string, email: string, screenshots: boolean) {
  await page.goto("/");
  await page.locator(".hero").getByRole("link", { name: "Create an account" }).click();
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

export async function enableFlutterAccessibility(page: Page) {
  const placeholder = page.locator("flt-semantics-placeholder");
  await expect(placeholder).toBeAttached();
  await placeholder.dispatchEvent("click");
}

export async function tapFlutter(page: Page, name: string | RegExp) {
  await page.getByRole("button", { name, exact: true }).click({ force: true, timeout: 8_000 });
}

export async function playLesson(page: Page, thread: string) {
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

