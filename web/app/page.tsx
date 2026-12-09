import { Preview, Transcript } from "./preview";
import { Closing, Features, Subjects, Trust, Workflow, Questions } from "./sections";

export default function Home() {
  return <>
    <section className="hero"><div className="shell hero-grid">
      <div className="hero-copy"><p className="eyebrow">Where learning comes alive</p><h1>Get curious.<br /><em>See it click.</em></h1>
        <p>Make sense of Mathematics, one visual explanation at a time. See an idea drawn out, try a question, and discover what to practice next.</p>
        <div className="button-row"><a href="/demo/" className="button primary">Try a sample lesson <span aria-hidden="true">↗</span></a><a href="/signup/" className="button secondary">Create an account</a></div>
        <p className="hero-note">Sample lesson: no account, microphone or setup.</p>
        <p className="pilot-note">Current pilot: scripted chat · Accounts for adults 18+</p>
      </div>
      <div><Preview /><Transcript /></div>
    </div></section>
    <Workflow /><Features /><Subjects /><Questions /><Trust /><Closing />
  </>;
}
