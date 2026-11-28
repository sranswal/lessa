import Link from "next/link";

const subjects = [
  ["𝑥²", "Mathematics", "Class 10 Mathematics includes 14 structured chapters, quizzes and targeted practice.", "Structured curriculum"],
  ["ϕ", "Physics", "Talk through ideas like forces and motion with diagrams and open questions.", "Open-topic teaching"],
  ["⚗", "Chemistry", "Explore a concept or ask for a visual explanation in an open class.", "Open-topic teaching"],
  ["⌘", "Programming", "Discuss code, logic and algorithms at your own pace.", "Open-topic teaching"],
] as const;

export function Features() {
  return <section className="section shell" id="features">
    <div className="section-heading"><p className="eyebrow">The learning experience</p><h2>See it. Say it. Make it stick.</h2><p>Move from a question to an explanation you can see and a next step you can use.</p></div>
    <div className="feature-grid">
      <article className="feature violet"><div className="card-art waveform" aria-hidden="true">{[20, 34, 17, 46, 65, 45, 68, 51, 25, 40, 18, 28].map((height, index) => <i key={index} style={{height}} />)}</div><h3>Talk it through</h3><p>Ask a follow-up out loud or switch to text. Live voice is available in authorized development. Teaching-language validation is in progress.</p></article>
      <article className="feature cream"><div className="card-art chalk-note" aria-hidden="true"><span>y = 2x + 1</span><span>Find the slope</span></div><h3>Watch ideas take shape</h3><p>The teacher can draw, label and highlight ideas on a visual whiteboard as the explanation develops.</p></article>
      <article className="feature mint"><div className="card-art study-note" aria-hidden="true"><span>✓</span><div><strong>Understanding checked</strong><small>Next up · Targeted practice</small></div></div><h3>Practice what comes next</h3><p>Mathematics diagnostics and assessments inform practice, mastery estimates and revision. Saved classes let you pick up where you left off.</p></article>
    </div>
  </section>;
}

export function Workflow() {
  return <section className="workflow"><div className="section shell"><div className="section-heading"><p className="eyebrow">How it works</p><h2>One question starts the lesson.</h2><p>As you practice, Lessa uses the answers you’ve demonstrated to suggest what to try or revisit.</p></div>
    <ol className="cycle">{[
      ["Ask", "Start with what you’re curious about."],
      ["Understand", "See the idea drawn and explained."],
      ["Practice", "Try an example and explain your reasoning."],
      ["Remember", "Return to a saved class or a due review."],
      ["Adapt", "Get a next step informed by your work."],
    ].map(([title, description]) => <li key={title}><h3>{title}</h3><p>{description}</p></li>)}</ol>
  </div></section>;
}

export function Subjects() {
  return <section className="section shell"><div className="section-heading"><p className="eyebrow">Subjects</p><h2>Find your next question.</h2></div><div className="subject-grid">
    {subjects.map(([mark, title, description, type]) => <article className="subject" key={title}><span aria-hidden="true" className="subject-mark">{mark}</span><h3>{title}</h3><p>{description}</p><small>{type}</small></article>)}
  </div></section>;
}

export function Trust() {
  return <section className="trust shell"><div><h2>Know what happens to your work.</h2><p>This preview uses a scripted lesson and asks for no microphone or account. In the learning app, saved conversations, boards and practice help you resume. AI explanations can be wrong. Live access for school-age learners is pending provider and privacy review.</p></div><Link className="button secondary" href="/privacy/">Read about privacy</Link></section>;
}

export function Closing() {
  return <section className="closing shell"><h2>Ready to see it in action?</h2><div className="button-row"><Link className="button primary" href="/demo/">Try the classroom</Link><Link className="button secondary" href="/login/">Log in</Link></div></section>;
}
