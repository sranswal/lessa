import Link from "next/link";
import { Preview, Transcript } from "./preview";
import { Closing, Features, Subjects, Trust, Workflow } from "./sections";

export default function Home() {
  return <>
    <section className="hero"><div className="shell hero-grid">
      <div className="hero-copy"><p className="eyebrow">Where learning comes alive</p><h1>Get curious.<br /><em>See it click.</em></h1>
        <p>Talk through ideas with a visual AI teacher. Watch the whiteboard come alive, then practice what you need next.</p>
        <div className="button-row"><Link href="/signup/" className="button primary">Start learning</Link><Link href="/demo/" className="button secondary">Try the classroom</Link></div>
        <p className="hero-note">Try a sample lesson without signing in.</p>
      </div>
      <div><Preview /><Transcript /></div>
    </div></section>
    <Features /><Workflow /><Subjects /><Trust /><Closing />
  </>;
}
