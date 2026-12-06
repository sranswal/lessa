# Onboarding and returning learners

A verified account starts in an incomplete workspace. Direct Flutter entry redirects an incomplete account to onboarding and redirects an anonymous browser to login. Learning APIs and sockets also enforce completion. The flow saves steps to the API so reloading continues from the most recently saved step.

1. Display name and eligibility for the limited adult pilot. Only a boolean confirmation, policy version and timestamp are retained.
2. Academic level and optional structured Class 10 Mathematics selection.
3. Subject selection. Mathematics can use the structured curriculum. Physics, Chemistry and Programming are open-topic.
4. Teaching language with English, Hindi and Hinglish preferences. The scripted lesson currently runs in English.
5. Classroom mode and optional learning goal. Chat, voice and video preferences can be saved. The pilot enables scripted chat only.

After completion, Flutter loads the real learner profile, catalog and owner-scoped activity on one cookie session. It shows an empty conversation state and an optional Mathematics diagnostic for appropriate learners. Returning users retain their classes, board and learner evidence. Profile links to account settings for editing these preferences, logout, and deletion. Managed learners do not see the seeded demo onboarding tour.

Age acknowledgement limits this pilot. It does not establish student-age verification, guardian consent, or permission to use covered AI services for a school-age audience. [Policy and provider gate](../archive/discovery/security-and-privacy-plan.md)
