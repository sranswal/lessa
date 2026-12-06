# Lessa source candidate — 2026-12-02

Proposed tag: `v0.1.0-codex-candidate.1`. Draft only: publication requires owner
review of the final contents and asset clearance. Original code and documentation
are licensed under [Apache-2.0](../../LICENSE). The owner confirmed
eligibility and authorized deployment on 6 December; no organizer ruling is claimed.
Rebuild from the final committed source after documentation polish; the existing
2 December archives are historical candidates, not this branch's release.

Lessa provides a provider-free visual Mathematics classroom, persisted learner
evidence, scoped practice, whiteboard recovery and evidence-informed lesson recaps.
Codex-assisted engineering and verification are indexed in the evidence pack.

Download `lessa-source.zip` and `lessa-source.zip.sha256`. Verify the archive hash
and the commit in `release.json`, extract, then follow `docs/getting-started.md` and
`docs/guides/demo.md`. Node 24, Python 3.12 and Flutter 3.47.5 are required. Initial setup
downloads dependencies. This is runnable source, not a prebuilt installer.

No credentials, configured databases, local submission assets or dependencies are
included. The local demo uses synthetic data and no teaching-provider calls.
The source archive is deterministic; future dependency resolution and compiled
frontend bytes are not claimed to be identical across environments.

For a shorter local setup, `lessa-pilot.zip` and its checksum contain the tested
compiled frontends and backend runtime. Verify and extract it, create a Python
3.12 virtual environment, install `backend/requirements.txt`, then run
`python -m front_door` from `backend`. Open `http://127.0.0.1:18765/` and follow the
synthetic judge walkthrough. This default launcher is loopback-only and disables
providers. The full source ZIP is needed to rebuild or run identity-fixture tests.
Do not run the separately gated production `pilot` launcher for this local demo.

Lessa predates this submission and includes an imported baseline and earlier
hackathon history. Preserve and include `docs/submission/readiness.md` and the
owner-confirmed eligibility record. Do not erase the prior-work disclosure or
claim hosted CI/public launch until those actions have actually completed.
