"use client";

import { useEffect, useState, type FormEvent } from "react";

export type AccountPage = "login" | "signup" | "recovery" | "resend" | "verify" | "reset" | "onboarding" | "settings";
type Config = { managed: boolean; google: boolean; fixture?: boolean };

async function request(path: string, method = "GET", body?: object) {
  const response = await fetch("/api/auth/" + path, {
    method, cache: "no-store",
    ...(body ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}),
  });
  const payload = await response.text();
  const result = payload ? JSON.parse(payload) : {};
  if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Try again shortly.");
  return result;
}

type Draft = {
  name: string; academic_level: string; curriculum: string | null; subjects: string[];
  language: string; mode: string; goal: string; step: number; complete: boolean; adult: boolean;
};

const initial: Draft = {
  name: "", academic_level: "", curriculum: null, subjects: [],
  language: "en", mode: "chat", goal: "", step: 1, complete: false, adult: false,
};
const subjects = [["math", "Mathematics"], ["physics", "Physics"], ["chemistry", "Chemistry"], ["programming", "Programming"]];
const steps = ["Your name", "Academic level", "Subjects", "Teaching language", "Learning preferences"];
const stepHelp = [
  "Choose the name you’d like to see in your workspace.",
  "Choose the level you want to study. You can change this later in settings.",
  "Pick at least one subject. Mathematics offers a structured curriculum; other subjects are open-topic classrooms.",
  "Save your preferred language. Available teaching languages depend on the lesson.",
  "Set a preference and an optional goal. Choose from available modes when you open a class.",
];

function navigate(path: string) {
  if (["/app/", "/onboarding/", "/reset/", "/login/"].includes(path)) window.location.assign(path);
}

export function Account({ page }: { page: AccountPage }) {
  const [config, setConfig] = useState<Config | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [draft, setDraft] = useState(initial);
  const [email, setEmail] = useState("");
  const [ready, setReady] = useState(false);
  const [verification, setVerification] = useState<{ token_hash: string; purpose: string } | null>(null);
  const profilePage = page === "onboarding" || page === "settings";

  useEffect(() => {
    let current = true;
    async function load() {
      try {
        const value = await request("configuration");
        if (!current) return;
        setConfig(value);
        if (!value.managed) return;
        if (new URLSearchParams(location.search).get("status") === "callback-failed") {
          setError("Google sign-in could not be completed. Please try again.");
        }
        if (page === "verify") {
          const fragment = new URLSearchParams(location.hash.slice(1));
          const token = fragment.get("token_hash");
          const purpose = fragment.get("type");
          if (location.hash) history.replaceState(null, "", location.pathname);
          if (token && (purpose === "email" || purpose === "recovery")) setVerification({ token_hash: token, purpose });
          else setError("Open the verification or recovery link from your email.");
        }
        if (profilePage) {
          const data = await request("profile");
          if (!current) return;
          const p = data.preferences;
          if (page === "onboarding" && p.complete) { navigate("/app/"); return; }
          if (page === "settings" && !p.complete) { navigate("/onboarding/"); return; }
          setDraft({
            name: p.consent_at || data.name !== "Learner" ? data.name : "",
            academic_level: data.academic_level, curriculum: p.curriculum,
            subjects: data.enrolled_subjects.map((subject: { id: string }) => subject.id),
            language: p.language, mode: p.mode, goal: data.goal, step: p.step, complete: p.complete, adult: Boolean(p.consent_at),
          });
          setEmail(data.email);
        }
        setReady(true);
      } catch (cause) {
        if (current) setError((cause as Error).message);
      }
    }
    void load();
    return () => { current = false; };
  }, [page, profilePage]);

  async function run(task: () => Promise<void>) {
    setError(""); setNotice(""); setBusy(true);
    try { await task(); }
    catch (cause) { setError((cause as Error).message); }
    finally { setBusy(false); }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    void run(async () => {
      const result = await request(page === "recovery" ? "recover" : page, "POST",
        page === "signup" ? { ...values, adult: values.adult === "on" } : values);
      form.reset();
      if (result.next) navigate(result.next);
      if (result.message) setNotice(result.message);
    });
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const complete = page === "settings" || draft.step === 5;
    if (draft.step === 3 && !draft.subjects.length) { setError("Choose at least one subject."); return; }
    void run(async () => {
      const next = { ...draft, step: complete ? 5 : draft.step + 1, complete };
      await request("profile", "PUT", next);
      setDraft(next);
      if (page === "onboarding" && complete) navigate("/app/");
      else if (page === "settings") setNotice("Preferences saved.");
    });
  }

  function update<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((before) => ({ ...before, [key]: value }));
  }

  if (!config && !error) return <p role="status">Checking account availability…</p>;
  if (!config && error) return <div className="account-message account-error"><p role="alert">We couldn’t load account access. Check your connection and try again.</p><button className="button secondary" type="button" onClick={() => window.location.reload()}>Retry account access</button><p className="entry-link"><a href="/demo/">Explore the sample lesson</a></p></div>;
  if (!config?.managed) return <>
    <p>{page === "signup" ? "New learner accounts aren’t open yet. You can still explore a sample lesson." : "Personal accounts are unavailable here. You can still open the isolated demo workspace."}</p>
    {error && <p role="alert">{error}</p>}
    <div className="button-row account-actions"><a className="button primary" href="/app/">Open learning app</a><a className="button secondary" href="/demo/">Try the classroom</a></div>
  </>;

  return <>
    {config.fixture && <p className="account-message">Local identity fixture. Use synthetic credentials only.</p>}
    {error && <p className="account-message account-error" role="alert">{error}</p>}
    {notice && <p className="account-message" role="status">{notice}</p>}
    {profilePage ? !ready ? error ? <p><a href="/login/">Log in to continue</a></p> : <p role="status">Loading your learning preferences…</p> : <>
      {page === "onboarding" ? <div className="onboarding-progress"><p>Five small steps to make this workspace yours. Each completed step is saved.</p><progress max="5" value={draft.step} aria-label="Onboarding progress" /><p className="step-current">Step {draft.step} of 5 · {steps[draft.step - 1]}</p><ol className="setup-steps" aria-label="Setup steps">{steps.map((label, index) => <li key={label} aria-current={draft.step === index + 1 ? "step" : undefined}><span aria-hidden="true">{index + 1}</span>{label}</li>)}</ol><p>{stepHelp[draft.step - 1]}</p></div> : <div className="settings-intro"><p>Manage how you learn. Changes take effect after you save.</p><p className="account-identity">Signed in as <strong>{email}</strong></p><p className="signup-note">Language and mode preferences are saved. Each classroom shows the modes available on this deployment.</p></div>}
      <form className="account-form" onSubmit={save} aria-busy={busy}>
        {(page === "settings" || draft.step === 1) && <>
          <label>Display name<input value={draft.name} maxLength={80} required onChange={(e) => update("name", e.target.value)} autoComplete="nickname" /></label>
          {page === "onboarding" && <label className="check"><input type="checkbox" checked={draft.adult} required onChange={(e) => update("adult", e.target.checked)} />I’m 18 or older and agree to the limited adult pilot terms.</label>}
        </>}
        {(page === "settings" || draft.step === 2) && <>
          <label>Academic level<select value={draft.academic_level} required onChange={(e) => setDraft({ ...draft, academic_level: e.target.value, curriculum: e.target.value === "Class 10" ? draft.curriculum : null })}>
            <option value="">Choose a level</option>{["Class 10", "Secondary", "Higher education", "Independent learner"].map((level) => <option key={level}>{level}</option>)}
          </select></label>
          {draft.academic_level === "Class 10" && <label className="check"><input type="checkbox" checked={draft.curriculum === "class10-math"} onChange={(e) => setDraft({ ...draft, curriculum: e.target.checked ? "class10-math" : null, subjects: e.target.checked ? [...new Set([...draft.subjects, "math"])] : draft.subjects })} />Use the structured Class 10 Mathematics curriculum</label>}
        </>}
        {(page === "settings" || draft.step === 3) && <fieldset><legend>Subjects</legend>
          <p>Mathematics has a structured Class 10 curriculum. Other subjects are open-topic classrooms.</p>
          {subjects.map(([value, label]) => <label className="check" key={value}><input type="checkbox" checked={draft.subjects.includes(value)} onChange={(e) => setDraft({
            ...draft, subjects: e.target.checked ? [...draft.subjects, value] : draft.subjects.filter((item) => item !== value),
            curriculum: value === "math" && !e.target.checked ? null : draft.curriculum,
          })} />{label}</label>)}
        </fieldset>}
        {(page === "settings" || draft.step === 4) && <label>Preferred teaching language<select value={draft.language} onChange={(e) => update("language", e.target.value)}><option value="en">English</option><option value="hi">Hindi</option><option value="hinglish">Hinglish</option></select><small>Your preference is saved; lesson language support may vary.</small></label>}
        {(page === "settings" || draft.step === 5) && <>
          <label>Preferred classroom mode<select value={draft.mode} onChange={(e) => update("mode", e.target.value)}><option value="chat">Chat</option><option value="voice">Voice</option><option value="video">Video</option></select><small>Choose from the available modes in your classroom.</small></label>
          <label>Learning goal <span>(optional)</span><textarea value={draft.goal} maxLength={400} onChange={(e) => update("goal", e.target.value)} /></label>
        </>}
        <div className="button-row">
          {page === "onboarding" && draft.step > 1 && <button type="button" className="button secondary" disabled={busy} onClick={() => update("step", draft.step - 1)}>Back</button>}
          <button className="button primary" disabled={busy}>{page === "settings" ? "Save preferences" : draft.step === 5 ? "Go to my dashboard" : "Save and continue"}</button>
          {page === "settings" && <a className="button secondary" href="/app/">Back to dashboard</a>}
        </div>
      </form>
      {busy && <p role="status" className="saving-note">Saving your changes…</p>}
      {page === "settings" && <div className="account-actions">
        <button className="button secondary" disabled={busy} onClick={() => void run(async () => { await request("logout", "POST"); navigate("/login/"); })}>Log out</button>
        <details className="deletion"><summary>Delete my account</summary><p>This is permanent. Access ends immediately. Classes, preferences, and assessments are removed; retained backups expire under the operator’s policy. To leave without deleting your work, use Log out instead.</p>
          {config.google && <button className="button secondary account-actions" disabled={busy} onClick={() => void run(async () => {
            const { next } = await request("google?purpose=delete", "POST");
            window.location.assign(next);
          })}>Reauthenticate with Google</button>}
          <form className="account-form" onSubmit={(event) => {
            event.preventDefault();
            const form = event.currentTarget;
            const values = Object.fromEntries(new FormData(form));
            void run(async () => { await request("delete", "POST", { ...values, email }); navigate("/login/"); });
          }}>
            <label>Confirm your current password<input type="password" name="password" maxLength={128} autoComplete="current-password" required={!config.google} /></label>
            <label>Type DELETE to confirm<input name="confirmation" pattern="DELETE" required /></label>
            <button className="button danger" disabled={busy}>Confirm account deletion</button>
          </form>
        </details>
      </div>}
    </> : page === "verify" ? <>
      <p>Confirm the link to verify your address or continue password recovery.</p>
      {verification && <button className="button primary account-actions" disabled={busy} onClick={() => void run(async () => { const result = await request("verify", "POST", verification); navigate(result.next); })}>Continue with this link</button>}
      <p className="entry-link"><a href="/resend/">Request another confirmation</a> · <a href="/recovery/">Request another recovery link</a></p>
    </> : <>
      {page === "recovery" && <p>Enter the email you use for Lessa. If the account can be recovered, we’ll send a link to choose a new password. Check your spam folder too.</p>}
      {page === "resend" && <p>Still waiting for confirmation? Request a fresh email, then open the newest link in your inbox.</p>}
      {page === "reset" && <p>Choose a new password for your next sign-in. Your saved learning stays in your account.</p>}
      {page === "signup" && <><p>Create your individual workspace for the limited adult pilot.</p><ul className="signup-benefits"><li>Return to saved classes</li><li>Keep whiteboards and practice together</li></ul><p className="signup-note">Choose from the available modes in your classroom. After signup, follow the confirmation instructions to set up your workspace.</p></>}
      <form className="account-form" onSubmit={submit}>
        {page !== "reset" && <label>Email address<input name="email" type="email" autoComplete="email" maxLength={254} required /></label>}
        {page !== "recovery" && page !== "resend" && <div className="password-field"><label>{page === "reset" ? "New password" : "Password"}<input name="password" type={showPassword ? "text" : "password"} autoComplete={page === "login" ? "current-password" : "new-password"} aria-describedby={page === "login" ? undefined : "password-guidance"} minLength={page === "login" ? 1 : 10} maxLength={128} required /></label><button type="button" className="password-toggle" aria-pressed={showPassword} onClick={() => setShowPassword(!showPassword)}>{showPassword ? "Hide password" : "Show password"}</button>{page !== "login" && <small id="password-guidance">Use 10–128 characters.</small>}</div>}
        {page === "signup" && <><label className="check"><input name="adult" type="checkbox" required />I’m 18 or older and agree to the limited adult pilot terms.</label><a className="text-cta terms-link" href="/terms/" target="_blank" rel="noopener noreferrer">Read the terms (opens in a new tab)</a></>}
        <button className="button primary" disabled={busy}>{({ login: "Log in", signup: "Create account", recovery: "Send recovery link", resend: "Resend confirmation", reset: "Save new password" })[page]}</button>
      </form>
      {busy && <p role="status" className="saving-note">Please wait while we complete your request…</p>}
      {(page === "recovery" || page === "resend" || page === "reset") && <p className="entry-link"><a href="/login/">Back to log in</a></p>}
      {page === "login" && <p className="entry-link"><a href="/recovery/">Forgot your password?</a> · <a href="/resend/">Resend confirmation</a> · <a href="/signup/">Create an account</a></p>}
      {page === "signup" && <p className="entry-link"><a href="/login/">Already have an account? Log in</a> · <a href="/resend/">Resend confirmation</a></p>}
      {(page === "login" || page === "signup") && config.google && <button className="button secondary account-actions" disabled={busy} onClick={() => void run(async () => {
        const { next } = await request("google", "POST");
        window.location.assign(next);
      })}>Continue with Google</button>}
    </>}
  </>;
}
