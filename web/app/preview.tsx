"use client";

import { useEffect, useRef, useState } from "react";

const lesson = [
  ["Learner", "Why is the hypotenuse the longest side?", "Question"],
  ["Teacher", "Let’s look at what a right triangle can show us.", "Listening"],
  ["Teacher", "I’ll draw two sides that meet at a right angle.", "Drawing"],
  ["Teacher", "The square on each leg adds up to the square on the hypotenuse.", "Explaining"],
  ["Teacher", "Find the side opposite the 90° angle. That’s AC.", "Highlighting"],
  ["Teacher", "In this triangle, which side is the hypotenuse?", "Quick check"],
  ["Learner", "AC, because it’s opposite the right angle.", "Answer"],
  ["Teacher", "You identified the hypotenuse using the angle, even without measuring.", "Learning evidence"],
  ["Teacher", "Next, try finding the missing side when the other two are 5 and 12.", "Next practice"],
] as const;
const last = lesson.length - 1;

export function Preview() {
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [visible, setVisible] = useState(false);
  const [incorrect, setIncorrect] = useState(false);
  const [skipped, setSkipped] = useState(false);
  const [animatedStep, setAnimatedStep] = useState(false);
  const preview = useRef<HTMLElement>(null);

  useEffect(() => {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const stopIfReduced = () => { if (motion.matches) setPlaying(false); };
    const stopIfHidden = () => { if (document.hidden) setPlaying(false); };
    setPlaying(!motion.matches && !document.hidden);
    motion.addEventListener("change", stopIfReduced);
    document.addEventListener("visibilitychange", stopIfHidden);
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting), { threshold: 0.15 });
    if (preview.current) observer.observe(preview.current);
    return () => {
      observer.disconnect();
      motion.removeEventListener("change", stopIfReduced);
      document.removeEventListener("visibilitychange", stopIfHidden);
    };
  }, []);

  useEffect(() => {
    if (!visible || !playing || step === last || step === 5) return;
    const timer = window.setTimeout(() => {
      setAnimatedStep(true);
      setStep(step + 1);
    }, 2350);
    return () => window.clearTimeout(timer);
  }, [step, playing, visible]);

  const [speaker, caption, state] = lesson[step];
  const message = skipped && step === 6 ? "Example answer: AC, because it’s opposite the right angle." :
    skipped && step === 7 ? "AC is opposite the right angle. Use the angle, rather than appearance, to identify it." :
    incorrect && step === 6 ? "AB looks longer to me." :
    incorrect && step === 7 ? "That choice uses appearance. Look for the side across from the right angle." :
    incorrect && step === 8 ? "Next, identify the hypotenuse in a rotated triangle." : caption;

  function move(next: number) {
    if (step === 5 && next === 6) { setSkipped(true); setIncorrect(false); }
    setPlaying(false);
    setAnimatedStep(false);
    setStep(next);
  }

  function answer(wrong: boolean) {
    setIncorrect(wrong);
    setSkipped(false);
    setPlaying(false);
    setAnimatedStep(false);
    setStep(6);
  }

  function replay() {
    setIncorrect(false);
    setSkipped(false);
    setAnimatedStep(false);
    setStep(0);
    setPlaying(!window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  return (
    <section ref={preview} className="classroom" data-playing={playing && visible} aria-label="Interactive product preview">
      <div className="class-top"><span className="preview-label"><i /> Interactive product preview</span><span>Mathematics</span></div>
      <div className="board">
        <div className="board-title"><strong>A right-angled triangle</strong><span>{state}</span></div>
        <svg viewBox="0 0 400 246" role="img" aria-label="Right triangle ABC with a right angle at B. AB is three units, BC is four, and hypotenuse AC is five.">
          <path className="board-ghost" d="M110 40 L110 194 L315 194 Z" />
          {step >= 2 && <path key="legs" className={animatedStep && step === 2 ? "ink-stroke drawing" : "ink-stroke"} d="M110 40 V194 H315 M110 176 H128 V194" />}
          {step >= 3 && <path key="diagonal" className={step >= 4 ? "ink-highlight" : animatedStep ? "ink-stroke drawing" : "ink-stroke"} d="M110 40 L315 194" />}
          <g className="marks"><text x="89" y="36">A</text><text x="87" y="216">B</text><text x="327" y="212">C</text>
            {step >= 2 && <><text x="79" y="126">3</text><text x="206" y="218">4</text></>}
            {step >= 3 && <text x="224" y="107" className="five">5</text>}
          </g>
        </svg>
        <div className="formula">{step >= 3 ? "3² + 4² = 5²" : "Find the hypotenuse"}</div>
      </div>
      <div className="caption" aria-live={playing && step !== last ? "off" : "polite"}>
        <span className="speaker-mark" aria-hidden="true">{speaker === "Teacher" ? "L" : "Q"}</span>
        <div><strong>{speaker}</strong><p>{message}</p></div>
      </div>
      <div className="preview-response">
        {step === 5 ? <div className="choices" aria-label="Choose a side"><span>Your turn. Take your time.</span><button onClick={() => answer(false)}>AC</button><button onClick={() => answer(true)}>AB</button><button onClick={() => move(6)}>Skip question</button></div> : <p className="preview-hint">{step === last ? "Sample complete. Your next step is ready below." : "A scripted sample · Follow the explanation, then try a question."}</p>}
      </div>
      <div className="class-controls">
        <button type="button" disabled={step === 5} onClick={() => { if (step === last) replay(); else setPlaying(!playing); }}>{playing && step !== last && step !== 5 ? "Pause" : "Play"}</button>
        <button type="button" onClick={replay}>Replay</button>
        <progress aria-label="Lesson progress" max={lesson.length} value={step + 1} />
        <button type="button" aria-label="Previous step" disabled={step === 0} onClick={() => move(step - 1)}>‹</button>
        <button type="button" aria-label="Next step" disabled={step === last} onClick={() => move(step + 1)}>›</button>
      </div>
      {step === last && <div className="preview-complete"><strong>Keep your learning in one place.</strong><p>Create a workspace for saved classes and practice in the adult pilot.</p><a className="button primary" href="/signup/">Create your learning workspace <span aria-hidden="true">↗</span></a></div>}
    </section>
  );
}

export function Transcript() {
  return <details className="transcript"><summary>Read the sample lesson</summary><ol>{lesson.map(([who, line, state]) => <li key={state}><strong>{who}</strong> {line}</li>)}</ol></details>;
}
