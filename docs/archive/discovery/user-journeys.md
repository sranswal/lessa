# Lessa 2.0 user journeys

Discovery proposal · 28 November 2026 IST · source baseline `62f92ee`

## Existing starting points

The Flutter workspace already offers sign-in, a seeded learner tour, subject-first entry, optional chapter and concept entry, saved classes, and role-gated teacher views. The classroom, whiteboard, diagnostic, practice, revision, and restoration flows provide the foundations. Account creation, learner-owned onboarding and preference editing, and an anonymous public experience are new work. The current session code uses browser local storage and the backend accepts seeded identities. The identity transition is covered separately. [Workspace](../../../flutter_client/lib/workspace.dart) · [Classroom](../../../flutter_client/lib/main.dart) · [Assessments](../../../flutter_client/lib/adaptive_workspace.dart) · [Identity plan](auth-and-data-migration-plan.md)

## 1. Discover and try

A visitor arrives from search, a direct link, or a referral. The hero identifies Lessa as an AI teacher that talks through ideas and draws as it teaches. The visitor can try the classroom preview, create an account, or sign in. The public page has useful content before scripts load. Sample content, included subjects, data handling, and contact or policy links are reachable without an account.

The preview opens at a synthetic Pythagoras question. It progressively draws a right triangle, labels the sides, highlights the hypotenuse, shows the equation, and asks for a follow-up. The visitor can choose a sample answer or let a clearly labeled example answer play. A locally authored branch changes the recommendation for correct and incorrect answers. Pause, replay, manual steps, captions, and a text walkthrough preserve access when motion or audio is unavailable. The visitor leaves with an accurate understanding of voice, drawings, and evidence-based practice.

## 2. Register and establish preferences

A learner selects Create account. Registration checks the launch-market and age policy before creating a persistent learner profile. Eligible users can register with email and verify it, or use Google. An unverified or incomplete sign-in returns to the appropriate step. A denied or interrupted Google handoff returns to a screen with retry and email options. An expired verification or recovery link provides a resend path without revealing whether an address exists.

A learner in an unsupported market or age group can use the public preview. Where a guardian flow is approved and available, it explains who must act, what information is involved, and the status of the request. Access to account creation, microphone, and persistence remains gated until the applicable policy permits it. Launch-region thresholds and proof requirements belong to the security and privacy plan.

Onboarding asks for a display name, academic level, curriculum where available, subjects, teaching language, preferred classroom mode, and a learning goal. Eligibility or consent information has a separate purpose and access policy. The learner can skip optional preferences and use a clear default. Save progress across reloads, allow Back, and offer edits in Settings. A failed save preserves the entered fields for retry. A partially enrolled learner resumes at their last incomplete step.

## 3. Teach, assess, and guide a new learner

Home starts with the selected subjects and a single next step, such as starting a class or optionally taking the supported Mathematics diagnostic. Progress says that evidence will appear after activity. An empty My classes page offers Start a class. Revision shows that no reviews are due and explains what creates one. Avoid fabricated percentages, streaks, grades, or progress.

From a subject, the learner can start an open classroom immediately, choose a chapter or concept, or reopen a saved thread. Catalog availability defines which subjects have a structured curriculum or graded questions. When a preference, browser capability, quota, or approved teacher-video pairing is unavailable, the learner can choose an available mode and keep the selected subject and thread.

Inside the classroom, the learner starts voice with an explicit interaction. They see listening, responding, interrupted, disconnected, and save states. A visible microphone control and captions stay available during teaching. If permission is denied, explain recovery and offer Chat on the same thread. A follow-up can change the diagram without losing context. Before committing an assessment answer, allow editing or skipping. Show whether the result is scored, needs clarification, or is formative. A wrong or uncertain answer offers a concrete explanation and next activity without blocking open learning.

## 4. Return and resume

After ending a class, the learner sees whether the final turn and board were saved. If a connection drops, retain the last confirmed board and transcript, communicate that later content may be incomplete, and offer reconnect. On a subsequent login, Home shows the most recent eligible class, evidence-backed next activity, due revision, and attention areas. The learner can resume the named thread with its last persisted content or start a fresh one. A new voice connection receives bounded saved context. The UI reports that success as a restored class rather than implying that the previous connection is still active.

My classes supports active and archived lists, relevant subject or topic filters, and understandable empty states. Practice and Progress link back to the concepts or activities that created their recommendations. Study plan composes due reviews, a next proposed activity, and learner-selected goals. It can be postponed without losing the underlying evidence.

## 5. Manage an account and get help

Settings lets the learner edit preferences, review privacy information, recover access, sign out, or request deletion. A deletion request explains what will be removed, any approved retention delay, and how the user receives confirmation. Require recent authentication before account deletion. If credentials expire mid-lesson, end capture when the server terminates the connection and show whether prior progress was saved. Preserve only a safe internal return destination when asking the learner to authenticate again.

Teacher and institutional journeys are later work. Existing Studio access may remain available to authorized operators in isolated environments. Student data becomes visible to an educator only after a server-verified relationship and a defined policy.

Use the journey gates in [Acceptance criteria](acceptance-criteria.md) and the release order in [Product roadmap](product-roadmap.md).
