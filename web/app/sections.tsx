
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
      <article className="feature violet"><div className="card-art waveform" aria-hidden="true">{[20, 34, 17, 46, 65, 45, 68, 51, 25, 40, 18, 28].map((height, index) => <i key={index} style={{height}} />)}</div><h3>Follow the explanation</h3><p>Connect a question to an explanation you can see. The current pilot uses scripted chat; live voice is available only in authorized development.</p></article>
      <article className="feature cream"><div className="card-art chalk-note" aria-hidden="true"><span>y = 2x + 1</span><span>Find the slope</span></div><h3>Watch ideas take shape</h3><p>The teacher can draw, label and highlight ideas on a visual whiteboard as the explanation develops.</p></article>
      <article className="feature mint"><div className="card-art study-note" aria-hidden="true"><span>✓</span><div><strong>Understanding checked</strong><small>Next up · Targeted practice</small></div></div><h3>Practice what comes next</h3><p>Mathematics diagnostics and assessments inform practice, mastery estimates and revision. Saved classes let you pick up where you left off.</p></article>
    </div>
  </section>;
}

export function Workflow() {
  return <section className="workflow"><div className="section shell"><div className="section-heading"><p className="eyebrow">How it works</p><h2>One question starts the lesson.</h2><p>As you practice, Lessa uses the answers you’ve demonstrated to suggest what to try or revisit.</p></div>
    <ol className="cycle">{[
      ["Start with a question", "Choose a topic you want to understand. Our sample starts with a right-angled triangle.", "Why is this the longest side?"],
      ["See the idea take shape", "Follow the diagram and explanation together, one step at a time.", "3² + 4² = 5²"],
      ["Try it. Then build on it.", "Answer a quick check and see the next practice suggestion. In your workspace, return to saved classes.", "Your turn → Your next practice"],
    ].map(([title, description, example], index) => <li key={title}><span className="step-number">0{index + 1}</span><div className={`step-example step-example-${index}`} aria-hidden="true">{index === 1 && <svg viewBox="0 0 140 80"><path d="M20 10 V65 H120 Z M20 53 H32 V65" /></svg>}<span>{example}</span></div><h3>{title}</h3><p>{description}</p></li>)}</ol>
    <a className="text-cta" href="/demo/">Walk through the sample lesson <span aria-hidden="true">→</span></a>
  </div></section>;
}

export function Subjects() {
  return <section className="section shell"><div className="section-heading"><p className="eyebrow">Subjects</p><h2>Find your next question.</h2></div><div className="subject-grid">
    {subjects.map(([mark, title, description, type]) => <article className="subject" key={title}><span aria-hidden="true" className="subject-mark">{mark}</span><h3>{title}</h3><p>{description}</p><small>{type}</small></article>)}
  </div></section>;
}

export function Trust() {
  return <section className="trust shell"><div><h2>Know what happens to your work.</h2><p>This preview uses a scripted lesson and asks for no microphone or account. In the learning app, saved conversations, boards and practice help you resume. AI explanations can be wrong. Live access for school-age learners is pending provider and privacy review.</p></div><a className="button secondary" href="/privacy/">Read about privacy</a></section>;
}

export function Closing() {
  return <section className="closing shell"><div><p className="eyebrow">One small question. A clearer idea.</p><h2>Make your next<br />“why?” click.</h2><p>Start with a visual Mathematics lesson. No account needed.</p></div><div className="button-row"><a className="button primary" href="/demo/">Try a sample lesson <span aria-hidden="true">↗</span></a><a className="button secondary" href="/signup/">Create an account</a></div></section>;
}

export function Questions() {
  return <section className="section shell questions"><div className="section-heading"><p className="eyebrow">Before you start</p><h2>A little clarity.</h2><p>What to expect from Lessa today.</p></div><div className="faq-list">
    {[
      ["Do I need an account to try Lessa?", "No. The public sample lesson works without an account or microphone. Create an account to use your personal learning workspace in the limited adult pilot."],
      ["Is this a live AI conversation?", "The public sample and current hosted pilot use scripted teaching. Live voice and video are available only in separately authorized development setups."],
      ["What can I study?", "Mathematics includes a structured Class 10 curriculum. Physics, Chemistry and Programming have open-topic classrooms, rather than equivalent structured courses. Accounts are currently for adults 18 and older."],
      ["Can I come back to my work?", "The learning workspace saves classes, whiteboards and practice so you can return later. The account-free sample is a preview and does not save personal learning progress."],
    ].map(([question, answer]) => <details key={question}><summary>{question}</summary><p>{answer}</p></details>)}
  </div></section>;
}
