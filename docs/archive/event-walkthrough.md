# Historical event walkthrough

Archived 6 December 2026. A different event, not the current submission guide.

## Historical event walkthrough

Use the isolated rehearsal commands in [README.md](../../README.md). Start at sign-in to capture the automatic tour, or sign in before recording and reopen it from Profile with Take a Tour. Rehearse the Live voice class before recording. Use the microphone, speaker, and interruption checks below.

## Narration and recording order

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:20 | Ananya's dashboard, then Mathematics | “A generic AI tutor can explain a theorem. In the next session it may have no record of what the student misunderstood. Lessa saves the evidence that changes what it teaches.” |
| 0:20–0:50 | Diagnostic answer and results | “Ananya chooses AB and explains, ‘It looks the longest.’ Lessa identifies the appearance-based reasoning and recommends revisiting the hypotenuse.” Enter AB for triangle ABC with the right angle at B. Complete the other five answers. |
| 0:50–1:25 | Recommended lesson and whiteboard | “Lessa highlights the side opposite the right-angle corner. It asks a follow-up using another triangle. Ananya answers QR because it is opposite the right angle.” If rehearsed successfully, insert a short Live voice-and-board clip here. |
| 1:25–1:55 | Updated mastery and Adaptive Practice | “The response changes the estimate and resolves the earlier observation. The next action now offers similar practice. Lessa shows the concept, objective, and difficulty. When Gemini proposes a question, FastAPI checks the answer against the math.” Show the source label for the question actually served. |
| 1:55–2:22 | Reviews, graph, refresh, reopen | “Learning threads, whiteboard state, and spaced reviews survive a refresh. Reopening the thread uses saved evidence to guide a fresh tutor connection.” |
| 2:22–2:45 | Teacher insights | “The teacher view shows evidence for one learner. It exposes gaps and the count of unresolved misconceptions. The estimate is a prototype heuristic based on observed attempts.” |
| 2:45–3:00 | Architecture and close | “Flutter Web connects to FastAPI and Gemini Live. Validated board and assessment tools feed SQLite. The backend uses that evidence to choose what Lessa teaches next.” |

For the diagnostic, enter 7, 90, AB, 5, 2, and 2 in that order. Explain the third answer with “It looks the longest.” In the recommended lesson, say “Teach me the recommended next step.” to start the whiteboard turn. Capture the result card, the whiteboard with its updated recommendation, the review schedule, and teacher insights. Gather genuine Wispr Flow usage screenshots separately. Crop out credentials, developer tools, private tabs, and terminal windows.

## Rehearse physical voice on the recording machine

1. Start the isolated backend with DEMO_MODE set to false and the existing backend-only Gemini credentials. Open standalone Chrome at http://127.0.0.1:8769.
2. Under a Mathematics thread, click **Start voice lesson**, and allow the mic. Check the Chrome address-bar permission indicator and the OS input device.
3. Speak “How do I identify the hypotenuse? Draw a right triangle.” Confirm that the displayed student transcript matches, the tutor is audible through the intended output, and the board updates.
4. Interrupt mid-answer with “What if I rotate it?” Confirm old audio stops and the response changes. Use headphones if feedback masks the interruption.
5. Mute the microphone and type “Show me the right angle.” Confirm the response and board update. End the lesson and verify the microphone indicator goes off.
6. Reopen the same thread, verify the board and transcript, and start another Live run. Ask a follow-up based on the saved context. Record the voice clip only after these checks pass.

## Submission and export

The November 21 event page lists a three-minute prototype video with Wispr Flow usage screenshots and a deadline of 11:59 PM IST. It requires a LinkedIn build streak with Product Space tagged for prize and certificate eligibility. Product Space's Unstop listing asks for codebase access, a demo video or live working product, and a short explanation. Its timeline contains conflicting deadline text. Verify the live deadline and required fields in the organizer's November event channel. Neither public page establishes a mandatory deployed URL. [Official event page](https://theproductspace.in/events/agentic-hackathon) · [Product Space listing on Unstop](https://unstop.com/hackathons/agentic-ai-hackathon-product-space-1792269/amp)

- Rehearse with a fresh SQLite file. Keep the existing student database separate and close the rehearsal shell before switching back to the normal backend.
- If the form asks for source, export an allowlisted copy of app source, tests, manifests, lockfiles, web assets, and docs. Exclude all .env files, keys, logs, databases and WAL/SHM files, build directories, dependency caches, .venv, Chrome profiles, and private recording material.
- Check that the video reflects the actual source label and the observed score. Production-grade identity and scientifically validated mastery are outside this release.
- Before submission, confirm that the organizers permit Lessa's existing codebase as a starting point. The Unstop listing restricts prebuilt submissions and requires development during the event. Disclose the existing foundation, work completed during the event, and AI assistance. Confirm the recording, Wispr Flow evidence, applicable LinkedIn requirements, and actual form fields. Deploy only if required and separately authorized.
