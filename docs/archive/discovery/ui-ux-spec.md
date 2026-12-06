# Lessa 2.0 UI and UX specification

Discovery proposal · 28 November 2026 IST

## Product surfaces

Use a semantic HTML public site and retain Flutter for authenticated learning. The provisional deployment serves the public site at the origin root and Flutter under `/app/`. Auth routes should support deep links and a predictable return to the Flutter app. The rest of the interface can reuse Lessa's logo, color and typography foundations while validating both surfaces against the same accessibility targets. [Flutter classroom](../../../flutter_client/lib/main.dart) · [Architecture decisions](architecture-decisions.md)

| Surface | Content and primary action |
| --- | --- |
| Public header | Lessa brand, How it works, subjects, privacy, Sign in, and Create account. On narrow layouts use a keyboard-operable menu. |
| Hero | Concrete voice-and-whiteboard positioning, a concise value proposition, Create account, and Try the classroom. Keep the preview visible early without delaying the primary copy. |
| Feature sections | Describe voice, the whiteboard, supported teaching languages, adaptive decisions, assessments, and resuming classes. Distinguish catalog-backed learning from open subject conversation. Publish language availability only after a tested capability matrix exists. |
| How it works | Ask a question, watch the teacher draw, check understanding, and return to a saved class. Ground each step in an observed capability. |
| Trust and footer | AI limitations, microphone handling, data and consent links, accessibility and contact, privacy notice, and terms. Keep legal links functional at launch. |
| Auth and onboarding | Labeled fields, clear verification or consent states, resumable steps, and context-specific errors. Use native browser input semantics and autocomplete where possible. |
| Authenticated layout | A desktop navigation rail and a narrow-screen tab/menu combination exposing Home, Subjects, My classes, Practice, Progress, Study plan, and Profile and settings. Retain keyboard focus at logical navigation destinations. |

Public discovery pages have a single descriptive H1, headings in order, descriptive titles and descriptions, canonical URLs, sitemap entries, and share metadata. Search indexing should find meaningful public HTML, including a static lesson walkthrough. Private pages use server authorization and are excluded from indexing. Exclude fabricated testimonials and growth figures.

## Interactive classroom preview

| Step | On screen and in transcript |
| --- | --- |
| 1 | A prewritten learner asks how to identify the hypotenuse. A teacher caption sets the goal. |
| 2 | A right triangle appears edge by edge. The board marks angle B as 90° and labels A, B, and C. |
| 3 | The teacher highlights AC, explains why it is opposite the right angle, and shows `AB² + BC² = AC²` in accessible math text. |
| 4 | A rotated example asks the visitor to choose the hypotenuse. Answer buttons have persistent focus, clear selected states, and separate actions for checking and continuing. |
| 5 | A correct response offers a more advanced example. An incorrect response offers a targeted explanation followed by another try. Both are locally scripted recommendations with no account data. |

Preview state is a short deterministic timeline with stable board element IDs, caption text and drawing cues. Align events with the authored narration when audio is on. The public renderer may use lightweight HTML/SVG with an equivalent text representation. Reuse a documented, curated subset of the validated board event vocabulary to keep semantics close to the app. Include pause, play, replay, step controls, and a visible sound control. Autoplay starts muted only with standard motion preferences and pauses when the preview is out of view or the document is hidden. Reduced-motion users receive a still initial frame and manual steps. Never start audio on page load. Resume only from a valid user action if browser autoplay blocks it. Choose self-hosted, rights-cleared audio with a transcript, and keep captions useful when sound is off. [W3C pause controls](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html) · [Chrome autoplay policy](https://developer.chrome.com/blog/autoplay) · [Reduced motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)

## Student screens and states

- **Home.** Show Continue learning when a class exists. Surface one recommended next action with a reason, due reviews, concepts needing attention, and evidence-backed subject progress. First-time users see selected subjects and a class or optional diagnostic action. A loading failure leaves navigation usable and offers targeted retry.
- **Subjects and My classes.** Show familiar subject teacher and availability by mode. Lead with Start learning or Continue learning. Show optional curriculum beneath the open classroom action. Include class timestamp, subject, current topic where known, and archive or restore actions.
- **Classroom.** Preserve the board, captions, and conversation as primary teaching surfaces. Use a persistent session toolbar for mode, microphone state, mute, and End class. Stack panels or offer a labeled view toggle at narrow widths. Fit the board without hiding its transcript alternative. Preserve layout stability while captions and drawings update. Announce state transitions without reading every transient board event.
- **Practice and Progress.** Show the current objective and question before optional explanation. Separate pending, scored, formative, and skipped outcomes. Show where evidence came from and explain low confidence. A review schedule has dates in the learner's displayed timezone.
- **Study plan and Profile.** Present due and recommended items as actions the learner can manage. Profile shows editable learning preferences, security and account actions, privacy links, and deletion progress when relevant.

## Design and accessibility checks

Target WCAG 2.2 AA for released journeys. Use visible and unobscured focus, useful landmarks and semantics, contrast of at least 4.5:1 for normal text and 3:1 for large text and essential control boundaries, and targets at least 24 by 24 CSS pixels or meeting the spacing exception. Prefer 44 by 44 for primary touch controls. Pair error colors with text, do not rely on gestures alone, and keep shortcuts optional. Test keyboard-only, screen reader, reduced motion, 200 percent zoom, and a 320 CSS pixel wide view. Board viewport panning can stay local to inherently spatial content. Essential learning steps and alternatives must remain usable. [WCAG overview](https://www.w3.org/WAI/standards-guidelines/wcag/)

Proposed public performance targets are p75 LCP ≤ 2.5 s, INP ≤ 200 ms, and CLS ≤ 0.1 when sufficient field data exists. Before launch, record representative mobile lab runs and the initial transfer size. Lazy-load preview playback and audio. Keep useful public copy and entry points available when JavaScript fails.
