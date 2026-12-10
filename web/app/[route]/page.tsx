import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Preview, Transcript } from "../preview";
import { Closing, Features, Subjects, Workflow } from "../sections";
import { Account, type AccountPage } from "../account";

const routes = {
  features: "Features", "how-it-works": "How it works", subjects: "Subjects",
  demo: "Try the classroom", login: "Log in", signup: "Start learning",
  privacy: "Privacy", terms: "Terms",
  onboarding: "Set up your learning space", settings: "Your account", recovery: "Recover your account",
  resend: "Resend confirmation",
  verify: "Verify your email", reset: "Choose a new password",
};
type Route = keyof typeof routes;
const accountPages = new Set<string>(["login", "signup", "recovery", "resend", "verify", "reset", "onboarding", "settings"]);
type Props = { params: Promise<{ route: string }> };
const isRoute = (name: string): name is Route => Object.hasOwn(routes, name);

export function generateStaticParams() {
  return Object.keys(routes).map((route) => ({ route }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { route } = await params;
  return isRoute(route) ? { title: routes[route], ...(accountPages.has(route) ? { robots: { index: false }, referrer: "no-referrer" } : {}) } : {};
}

export default async function PublicPage({ params }: Props) {
  const { route } = await params;
  if (!isRoute(route)) notFound();
  if (accountPages.has(route)) {
    return <section className="entry shell"><div className="entry-card">
      <p className="eyebrow">Lessa account</p><h1>{routes[route]}</h1><Account page={route as AccountPage} />
    </div></section>;
  }
  if (route === "privacy" || route === "terms") {
    return <article className="section shell policy"><p className="eyebrow">Current pilot information</p><h1>{routes[route]}</h1>
      {route === "privacy" ? <>
        <h2>Public preview</h2><p>The lesson uses fictional examples and works without signing in. It uses no microphone, analytics, or AI provider requests.</p>
        <h2>Your learning workspace</h2><p>When accounts are enabled, Lessa saves your profile preferences, class messages, whiteboards and practice results so you can return to your learning. Scripted deployments use demo chat; live deployments enable provider-backed lessons. Local test fixtures use synthetic accounts and a separate database.</p>
        <h2>Account controls</h2><p>You can update preferences, log out or request account deletion from <a href="/settings/">account settings</a>. Deletion ends account access and removes classes, preferences and assessments from the application. Retained backups follow the operator’s retention policy; this page does not promise an immediate backup purge.</p>
        <h2>Voice and video</h2><p>When live teaching is enabled, voice or text and lesson context are sent to Gemini to generate responses. Video mode sends teacher audio to LiveAvatar for animation and uses LiveKit to deliver video. Microphone access requires your browser permission. Selecting a preference alone does not start a live session.</p>
      </> : <>
        <h2>Access</h2><p>The public sample lesson needs no account. Where signup is enabled, personal workspaces are part of a limited pilot for adults aged 18 or older. Studying Class 10 material does not change that age requirement.</p>
        <h2>Current experience</h2><p>Available classroom modes depend on this deployment. Scripted chat uses prepared examples; live lessons use AI providers and may make mistakes. Check important answers. Saved language and classroom-mode preferences do not start voice or video sessions.</p>
        <h2>Using explanations</h2><p>Explanations can contain errors. Check important answers and use Lessa for learning and practice. The pilot does not guarantee educational outcomes.</p>
      </>}
      <a href="/demo/">Open the classroom preview</a>
    </article>;
  }
  if (route === "demo") return <section className="section shell demo-page"><div className="section-heading"><h1>Try the classroom</h1><p>Explore a sample Mathematics lesson, answer a check, and see what Lessa recommends next.</p></div><Preview /><Transcript /></section>;
  return <><div className="section shell route-heading"><h1>{routes[route]}</h1></div>{route === "features" ? <Features /> : route === "subjects" ? <Subjects /> : <Workflow />}<Closing /></>;
}
