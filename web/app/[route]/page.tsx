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
    return <article className="section shell policy"><p className="eyebrow">Local preview information</p><h1>{routes[route]}</h1>
      {route === "privacy" ? <>
        <h2>Public preview</h2><p>The lesson uses fictional examples and works without signing in. It uses no microphone, analytics, or AI provider requests.</p>
        <h2>Learning app</h2><p>The local app can save messages, boards and practice in its configured database. The local sprint setup uses a separate synthetic database. Live modes on separately authorized setups can send voice or text and limited lesson context to a provider. Use synthetic data here.</p>
        <h2>Before public access</h2><p>Account deletion, provider data handling, age eligibility and retention policies need approval before public learner onboarding.</p>
      </> : <>
        <h2>Access</h2><p>This is a local product preview. The sample classroom illustrates how a lesson works. Personal accounts and unrestricted live access are unavailable here.</p>
        <h2>Using explanations</h2><p>AI-generated explanations can contain errors. Check important answers and use the preview for practice. Public service terms will be reviewed before launch.</p>
      </>}
      <a href="/demo/">Open the classroom preview</a>
    </article>;
  }
  if (route === "demo") return <section className="section shell demo-page"><div className="section-heading"><h1>Try the classroom</h1><p>Explore a sample Mathematics lesson, answer a check, and see what Lessa recommends next.</p></div><Preview /><Transcript /></section>;
  return <><div className="section shell route-heading"><h1>{routes[route]}</h1></div>{route === "features" ? <Features /> : route === "subjects" ? <Subjects /> : <Workflow />}<Closing /></>;
}
