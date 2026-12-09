<div align="center">
  <img src="flutter_client/assets/lessa-logo.png" alt="Lessa — where learning comes alive" width="340" />
  <h1>A classroom that remembers the learning.</h1>
  <p>Ask. See it explained. Practice. Pick up where you left off.</p>
  <p>
    <img alt="Flutter 3.47.5" src="https://img.shields.io/badge/Flutter-3.47.5-02569B?logo=flutter&amp;logoColor=white" />
    <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&amp;logoColor=white" />
    <img alt="Next.js static frontend" src="https://img.shields.io/badge/Next.js-static_frontend-111111?logo=nextdotjs&amp;logoColor=white" />
    <img alt="Built with Codex" src="https://img.shields.io/badge/Built_with-Codex-5B32C5" />
    <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/License-Apache--2.0-blue" /></a>
  </p>
  <p><a href="https://try-lessa.onrender.com/">Live app</a> · <a href="docs/getting-started.md">Run locally</a> · <a href="docs/guides/demo.md">Judge walkthrough</a> · <a href="docs/architecture/README.md">Architecture</a> · <a href="docs/codex/README.md">Codex evidence pack</a></p>
</div>

---

Lessa connects a Flutter classroom to a FastAPI backend that saves conversations,
whiteboards and scored practice. The next lesson can begin with evidence from
the learner's actual work.

Try the [hosted sample lesson](https://try-lessa.onrender.com/demo/) without an account.
The **silent, provider-free local demo** also needs no API key, real account,
microphone or paid service.

## ✨ See the classroom

![Scripted Pythagorean lesson with whiteboard, explanation and learning controls](docs/evidence/classroom-reliability/completed-explanation.png)

*Actual application screenshot from a synthetic acceptance test. The demo is
silent; this image does not establish live audio or avatar performance.*

| 📐 Explain visually | 🧠 Adapt from evidence | ↩️ Resume confidently |
| --- | --- | --- |
| Validated diagrams, equations and highlights on an editable whiteboard. | Mathematics diagnostics, scored practice, misconception tracking and recommendations. | Saved board and transcript restoration, a recap, and Continue / Quick Recap / Practice. |

<details>
<summary>More screenshots: linear functions and a restored lesson</summary>

| Linear functions | Restored classroom |
| --- | --- |
| ![Linear plot and explanation](docs/evidence/classroom-reliability/linear-completed-explanation.png) | ![Restored Pythagorean whiteboard](docs/evidence/classroom-reliability/restored-classroom.png) |

</details>

## 🚀 Run it

**From source:** Git, Node 24, Python 3.12 and Flutter 3.47.5 are required.
[Getting started](docs/getting-started.md) has complete Windows and Linux/macOS commands.

**From the prebuilt release:** verify the checksum, extract `lessa-pilot.zip`, then:

```sh
python -m venv backend/.venv
# Windows: use backend/.venv/Scripts/python.exe instead
backend/.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
.venv/bin/python -m front_door
```

Open **http://127.0.0.1:18765/**. Synthetic demo login:
`ananya.sharma@lessa.demo` / `local-synthetic-only`. This is a public loopback
fixture password, not a production credential. The launcher disables teaching
providers and creates a temporary database; restarting it resets that fixture.

A public deployment and downloadable GitHub release are not yet available.
The [judge walkthrough](docs/guides/demo.md) covers diagnostics, teaching and recaps.

## 🔄 How a lesson works

```mermaid
flowchart LR
    A[Choose a topic] --> B[Explain on the board]
    B --> C[Answer a check]
    C --> D[Save scored evidence]
    D --> E[Recommend a next step]
    E --> F[Return with a saved recap]
    F --> B
```

Recaps quote persisted history and label related scored evidence. They do not
make a model call or add invented conversation turns. Missing teacher replies
are not reconstructed as completed work.

## 🧭 Modes

| Mode | What works | What it needs |
| --- | --- | --- |
| Public preview | Interactive, silent explanation on the website | Browser only |
| Local classroom | Scripted teaching, diagnostics, practice, saved lessons and recaps | Local backend; synthetic data |
| Managed-account fixture | Onboarding and isolated learner journeys | Source checkout and test identity fixture |
| Live voice / optional video | Existing Gemini Live and LiveAvatar adapters | Approved provider configuration and separate acceptance |

Managed production uses Supabase Auth and PostgreSQL. Local setup does not
provision it. See [deployment](docs/operations/deployment.md); never expose the
local fixture to the public internet.

## 🏗️ Architecture

```mermaid
flowchart TD
    Site[Next.js public website] --> API[FastAPI: identity and lesson boundary]
    Class[Flutter classroom] <-->|REST + WebSocket| API
    API --> Board[Validate board operations]
    API --> Learn[Score evidence and recommend]
    API --> Store[(SQLite locally / PostgreSQL when managed)]
    API -. authorized live mode .-> Providers[Gemini Live / optional LiveAvatar]
```

[Components, data flow and trust boundaries →](docs/architecture/README.md)

## 🧪 Verification

**Hosted CI passed on 7 December 2026:** [full workflow and release artifacts](https://github.com/sranswal/lessa/actions/runs/47860016712)
for implementation `beb3638`, including identity and recovery browser acceptance.

Latest full local regression: **2 December 2026**, implementation `a6b8253`.
These are recorded local results, not a hosted CI badge.

| Backend | Browser | Flutter components | Media bridge |
| --- | --- | --- | --- |
| 125 passed · 4 gated skips | 16 passed | 22 passed | 4 passed |

Clean-clone builds, analysis and archive integrity also passed.
[Commands and limitations](docs/contributing.md) ·
[Detailed evidence](docs/submission/readiness.md) ·
[GitHub Actions](.github/workflows/front-door.yml)

## 🗂️ Repository map

```text
backend/          FastAPI, learner evidence, identity, tests
flutter_client/   Classroom, whiteboard, media adapters, tests
web/              Public website and browser acceptance tests
scripts/          Release, credential-scan and component-test tools
.github/          Automated build, test and release-package checks
deploy/           Optional Nginx configuration for a hosted pilot
docs/             Setup, architecture, guides and submission evidence
  codex/          Codex submission evidence pack
  evidence/       Classroom acceptance and synthetic screenshots
  archive/        Dated sprint/discovery records, not current setup
```

[Documentation index →](docs/README.md)

## 🤝 Built with Codex

The [Codex evidence pack](docs/codex/README.md) connects **Understand → Plan →
Build → Test → Review → Document → Ship → Automate** to commits, tests and
artifacts. It distinguishes observed capabilities from historical reports,
records exact models only where known, and identifies pending hosted work.

The owner confirmed challenge eligibility on 6 December 2026. Prior work remains
disclosed in [submission readiness](docs/submission/readiness.md). Original code
and documentation use [Apache-2.0](LICENSE); third-party materials retain their
own terms. See [third-party notices](THIRD_PARTY_NOTICES.md).
