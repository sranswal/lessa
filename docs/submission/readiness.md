# Public submission readiness

## Live submission URL — 9 December 2026

Submit [Lessa](https://try-lessa.onrender.com/) as the live project URL, with
[public source](https://github.com/sranswal/lessa) and the
[Codex evidence pack](../codex/README.md). A separate GitHub Release is optional
under the supplied live-URL-or-runnable-release requirement.

Browser verification on 9 December confirmed the homepage, the account-free
[/demo/ sample lesson](https://try-lessa.onrender.com/demo/), a working Next step
interaction, and a login form after its account-availability check. This is a
scripted preview, not live voice or authenticated classroom acceptance. Before
submitting, the owner should check sign-in and a saved classroom session with
an existing account. No signed-in flow or email callback was exercised here.

The passing CI evidence below applies to `beb3638`; it does not certify later
local deployment/database changes. Those existing uncommitted changes are
excluded from this submission-documentation update. Eligibility remains
owner-confirmed, and the prior-work disclosure remains intact. Final form
submission and any required asset-rights attestation remain owner steps.

## Hosted regression passed — 7 December 2026

[GitHub Actions run 47860016712](https://github.com/sranswal/lessa/actions/runs/47860016712)
completed successfully on `main` at
`beb36381858fa2054f560225c1d6cccecb07e464`. All workflow checks passed:
credential/documentation checks, backend tests, PostgreSQL migration/identity/TLS,
Flutter analysis/component tests/build, web build/type checking, public browser,
identity browser, and recovery/recap/keyboard acceptance. Release packaging and
artifact upload also succeeded. The workflow artifact contains source and pilot
ZIPs with checksums; this is a CI artifact, not a published GitHub Release.

Only `main` remains locally and remotely. Earlier branch commits were preserved
through fast-forward integration. The failed runs and local findings below are
historical; this successful hosted run supersedes their pending recheck status.
This evidence-only follow-up skips another full CI run; it does not change the
implementation or the tested artifact commit.

## Recovery input synchronization — 7 December 2026

[The main-branch recheck](https://github.com/sranswal/lessa/actions/runs/47703744873)
at `e92ab1e` passed backend/PostgreSQL, Flutter, web build, public browser and
identity browser checks. Recovery passed six tests; the interrupted crash case
timed out waiting for a board event after its second input. The owner supplied
the detailed log. This matches one of the previously recorded local failures.

The recovery input helper now uses actual Tab navigation through Flutter's
focus tree before typing, instead of force-clicking the mirrored semantics
textarea. It still asserts the exact typed value before pressing Enter; all
crash-boundary, snapshot, transcript and stale-event assertions are retained.
The previously repeatable local before_commit failure passed with this change.
The complete local recovery suite then passed all seven tests in 2.6 minutes,
including the interrupted case and the other previously failing Windows cases.
TypeScript checks passed. Hosted revalidation is pending for this change.

## Main-only workflow and identity CI investigation — 7 December 2026

The owner requested one branch. Existing fixes were fast-forwarded onto `main`,
and only local branch names already merged into it were removed. All commits
and untracked workspace notes were preserved. AGENTS.md now requires `main`.

[The second hosted run](https://github.com/sranswal/lessa/actions/runs/47673515524)
failed in identity browser acceptance before recovery ran. The owner supplied
the detailed log: the saved student question was missing its initial `E`.
The test typed immediately after a forced Flutter semantics click. It now waits
for textbox focus and verifies the exact multiline draft before sending; the
persisted-message assertion and duplicate-send checks remain intact.
A local reproduction passed three identity tests but reached the 90-second
whole-test limit during the two-account lifecycle. That journey now has a
180-second overall budget with existing per-step assertions unchanged; its
focused rerun passed. Browser traces/screenshots now cover identity and public
tests as well as recovery. The local timeout and hosted input failure are
separate findings; the longer test budget does not fix lost input.

Validation: all four identity tests passed with the corrected lifecycle budget;
after the hosted log arrived, the focused lifecycle rerun also passed with the
new focus and exact-draft assertions (43.5 seconds). TypeScript, whitespace and
221 documentation-link checks passed. Hosted revalidation remains pending.

## License and first hosted CI — 6 December 2026

The owner selected Apache-2.0 for original code and documentation; the root
LICENSE contains the official text and release packaging includes it. This
supersedes the undecided project-license statements in older records below.
Third-party asset rights remain separate.

The repository now has the remote `https://github.com/sranswal/lessa.git`.
[The first hosted run](https://github.com/sranswal/lessa/actions/runs/47670963104)
at `3e1c4f4` passed backend, PostgreSQL/TLS, Flutter checks/build, web build,
public browser and identity browser steps. Recovery/recap browser acceptance
failed; packaging was skipped. This is not a passing full hosted regression.

The supplied job log identified an immediate socket-count assertion after End
Class (`expected 0, received 1`). The test now waits for return navigation and
requires every captured socket to reach CLOSED within ten seconds. The focused
navigation test passed three consecutive local runs. Recovery failures now
retain Playwright traces/screenshots and upload diagnostics in GitHub Actions.
TypeScript checks and all three release-packaging tests passed; 221 local
documentation links resolved. The license is included in runtime ZIPs.

The initial full local recovery run also found three Windows crash-fixture
timeouts (before_commit, before_completion, interrupted), while those cases
passed in the supplied hosted run. A focused trace shows an empty-question
error on the second input despite the DOM input assertion passing. Trial input
synchronization changes did not resolve it and were removed. This separate
local limitation remains open; no passing full local recovery rerun or hosted
recheck is claimed. Private diagnostic artifacts remain outside Git.

## Repository presentation refresh — 6 December 2026

Branch `docs/repository-polish` separates current guides, architecture, operations,
submission evidence and historical records. README now uses existing product
images, descriptive badges and Mermaid flows. The curated Codex pack is the
submission entry point; original discovery evidence remains archived.

Documentation checks passed for 215 local links across 47 Markdown files,
including referenced heading anchors. Both focused release tests passed after
retrying with access to disposable temporary repositories (the first attempt
was blocked by filesystem permissions). Existing README image dimensions and
the main classroom screenshot were inspected. GitHub-rendered Mermaid and
remote badge loading have not been verified. CI now checks local documentation
links. No application runtime changed and the dated full regression below was
not repeated for this documentation-only refresh.

## Owner confirmation and deployment authorization — 6 December 2026

The owner explicitly confirmed that they and Lessa are eligible and requested
"commit and deploy it." Eligibility is now recorded as **owner-confirmed**, and
deployment is authorized. This supersedes the earlier request to pause for an
eligibility ruling; no independent organizer ruling is asserted. The existing
prior-work disclosure and commit history remain intact.

The tracked source was already committed through `4e3d3fd`; existing untracked
inventory and assets remain excluded. Inspection found no Git remote or local
linked deployment project, and the connected Vercel account's initial Lessa
project search returned no matches. A hosting target and its runtime configuration
must be identified before deployment can proceed. No public URL or successful
deployment is claimed by this record. Project licensing is not inferred from
deployment approval, and no paid provisioning or database migration is included.

The dated 2 December assessment below is retained as historical evidence; its
eligibility-approval gate is superseded by the owner's confirmation above.

2 December 2026 IST. Branch `chore/public-readiness`, baseline `622fbd5`.
Status: **BLOCKED for publication/submission**, with local preparation verified.
Nothing has been pushed, published, deployed, purchased or migrated.

## Eligibility disclosure for review

The user supplied the **Build with Codex: One-Month Challenge** requirements:
an individual, new project started within one month of the workshop; public source,
history, AGENTS.md and tests; a Codex lifecycle/capability/model evidence pack;
and a live URL or runnable release. Confidential employer code, customer data and
credentials are prohibited. The supplied workshop date is **15 November 2026**.
The calendar-month anniversary is **15 December 2026**; the organizer must confirm
the exact cutoff/timezone and applicable interpretation. No official rules URL
or organizer exception has been supplied. Rules for other Codex events do not
establish eligibility for this challenge.

Proposed truthful disclosure, requiring owner approval before submission:

> Lessa is an existing project. Its local Git history imports an already-built
> source baseline at `897dfeb` on 27 November 2026; that date does not prove when
> the project was first created. Earlier project records describe another
> hackathon submission and historical hosting. The prior baseline included the
> Flutter/FastAPI teacher, adaptive Mathematics, voice and board integrations.
> Subsequent dated commits add the public front door, managed identity and learner
> isolation, personalized workspace, pilot/release tooling, classroom recovery,
> accessibility and saved-evidence recaps. We preserve the complete history and
> do not claim that an imported baseline or a new branch makes Lessa a new project.
> Please confirm whether this existing project is eligible under this challenge's
> new-project rule. We will not submit it as eligible without your ruling.

The earlier Product Space/Wispr script in `docs/archive/event-walkthrough.md` is historical. Do not reuse its
event deadline or evidence requirements for this challenge. If the organizer
disallows existing projects, Lessa cannot be relabeled to satisfy the rule.

## Reachable-history and publication review

Reused the Sprint 05/06 audits and ran the existing known-format scanner over the
index and all **25 reachable baseline commits**, with no matches. Additional
unique-text-blob/path inventory covered email/URL references, confidentiality
labels, local paths and sensitive file types without printing credential values.
No tracked database, dump, video, release archive or real dotenv file was found;
`.env.example` is the tracked configuration template. Fixture credentials and
synthetic learner identities are intentional test data. This is a bounded
engineering review, not proof that every possible secret format is absent.

Historical README versions expose a local workstation path. Git author/committer
identity and timestamps will also become public. Existing docs identify former
hosting and infrastructure decisions. The owner must approve this disclosure;
history was not rewritten. No confidential employer/customer material was
identified in the reviewed text and synthetic evidence records, but authorship,
asset rights and any non-repository attachments require owner confirmation.
The existing untracked `WORKSPACE_REMAINING.txt` and `assets/` remain untouched
and excluded. A contact-sheet visual review of all 16 tracked classroom PNGs and
the logo showed synthetic classroom content and no private browser chrome. This
does not establish asset rights or replace owner approval. Git history contains
one distinct author/committer email value; it was not reproduced in this report.

No project LICENSE exists. [Third-party notices](../../THIRD_PARTY_NOTICES.md) retain
font attribution and identify unresolved logo/icon/likeness rights. Do not infer
an open-source license or silently choose one. Live provider/audience, native
screen-reader/zoom, hosted identity/TLS and production gates remain as recorded
in the existing deployment and classroom evidence. A source-only local demo
does not establish production readiness.

## GitHub and release preparation

No remote is configured, GitHub CLI is not installed/on PATH, no GitHub token was
present in the inspected environment, and Git Credential Manager listed no
GitHub account records. No GitHub owner/repository was supplied. Authenticated
GitHub access, availability, permissions and hosted Actions remain unverified.
No remote URL or identity was invented, and no repository was created remotely.

The existing workflow now supports manual dispatch, runs the pure Flutter tests
without the native audio hook, explicitly separates public/identity fixtures,
and adds all recovery/recap browser cases with a cross-platform Python override.
It keeps read-only repository permissions and existing pinned action SHAs.
Hosted Linux, PostgreSQL-service TLS and artifact-upload execution remain pending.

## Local validation — 2 December 2026

Implementation commit `a6b825308de4f5099f67ceda7b32952152deb8eb` was cloned into
OS temporary storage, without local secrets, databases, builds or submission
assets. Subsequent changes only update setup wording, this record and draft
release notes. Runtime: Windows, Python 3.12.14, Node 24.21.0, Flutter 3.47.5 /
Dart 3.13.4, Chrome 158.0.8127.37. No hosted service or data migration was used.

| Check | Observed result |
| --- | --- |
| Targeted release integrity | 2 passed: deterministic bytes, manifest, source/secret exclusions and dirty/unsafe input denial |
| Fresh Python install and pip check | Passed; requirements resolved afresh, including httpx 0.29.0 and uvicorn 0.55.0 |
| Full backend regression, one run | 125 passed, 4 gated skips; 113.10 seconds |
| Recovery/recap browser suite | 7 passed together; 2.5 minutes |
| Identity/classroom browser suite | 4 passed; 1.4 minutes |
| Public/demo browser suite | 5 passed; 59.0 seconds |
| Pure Flutter component harness | All 22 existing widget/unit tests passed |
| Media bridge | 4 passed |
| Clean-clone frontend setup | `npm ci --offline` and `flutter pub get --enforce-lockfile --offline` passed using the local dependency caches |
| Builds and analysis | Next.js export, TypeScript, Flutter analysis and same-origin Web build passed |
| Dependency/workflow checks | npm audit: zero vulnerabilities; YAML parsing, pinned actions, read-only permissions and new recovery coverage checked |
| Source ZIP | Two archives from the tested commit were byte-identical; all 221 source file digests and commit verified |
| Extracted prebuilt ZIP | Manifest verified; ASGI health, public page, Flutter/deep-link responses and unauthenticated rejection passed |

The final archives are regenerated after the documentation commit; their exact
commit and digests are in `release.json` and the `.sha256` sidecars under local
`backend/data/public-readiness-20261202/`. They are ignored local artifacts, not
committed ZIPs or published GitHub assets. The manifest is the authority for the
final archive SHA; do not substitute the earlier reproducibility-test digest.

Known warnings: the pre-existing Cupertino font warning and Starlette's warning
that its httpx TestClient integration is deprecated. No failing regression was
hidden by a retry. The four gated tests require separately configured database
acceptance. Hosted Ubuntu/Actions, new native audio/screen-reader/zoom checks,
real email/OAuth and paid-provider acceptance were not run. The source scanner
passed over 26 reachable commits after the implementation commit; final staged
documentation is checked separately. No broad history rewrite or new model
attribution was performed.

## Reproduce the release

From the final clean committed tree, prepare the source release locally:

```sh
python scripts/package_pilot.py --source-only backend/data/public-readiness/lessa-source.zip
python scripts/package_pilot.py backend/data/public-readiness/lessa-pilot.zip
```

This ZIP includes all committed source, tests, lockfiles, setup/evidence and font
notices, plus `release.json` containing the full commit and per-file SHA-256 values.
It reads Git blobs rather than mutable build directories, rejects unsafe committed
paths and symlinks, ignores untracked files, fixes ZIP timestamps/attributes and
uses stored entries to avoid compression-version differences. The companion
`lessa-source.zip.sha256` verifies the archive. It needs the documented SDKs and
dependency downloads before running; Python ranges mean future dependency
resolution is not claimed to be byte-reproducible. The second command requires
the tested static builds. That prebuilt pilot ZIP lets judges run the loopback
demo with Python alone, using the [release instructions](release-notes.md).
Its hashes are reproducible for identical source/build inputs, not asserted
identical across independent frontend toolchains. The source ZIP is authoritative
for rebuilding and tests.

On PowerShell use `Get-FileHash <zip> -Algorithm SHA256`; on Linux run
`sha256sum -c lessa-source.zip.sha256` in the archive directory. Compare the
manifest commit to the approved release commit before extracting, then follow
[clean-clone setup](../getting-started.md#start-locally). Do not use an old Sprint 05/06
archive or checksum for this source.

## Historical publication sequence — not executed

The ruling and repeated deployment-approval steps below were superseded by the
owner confirmation above. Remaining actions: select GitHub owner/repository,
resolve license and asset rights, publish the reviewed `docs/repository-polish`
branch, run hosted CI, rebuild from the final SHA and attach verified release
archives/checksums. Documentation polish does not itself deploy the product.

The reviewable [release notes](release-notes.md) propose title **Lessa source
candidate — 2026-12-02** and tag `v0.1.0-codex-candidate.1`. Neither tag nor remote
release has been created. Update the draft with the actual hosted run link and
organizer ruling before approving it for publication.

1. Obtain the organizer's written ruling on the disclosure and exact deadline.
   Confirm individual authorship and rights to all contributions. If ineligible,
   stop this challenge submission; do not rewrite history or claim a new project.
2. Approve the exact public contents/history, a project license, logo/icon/evidence
   rights, and Git identity/local-path disclosure. Commit the approved license and
   any permitted corrections without silently altering historical evidence.
3. Provide GitHub owner/repository and authenticate using the user's preferred
   GitHub client. Check name availability and write/Actions permissions. Obtain
   explicit approval to create the repository and push the reviewed history.
4. After approval only, create the empty public repository, configure `origin` to
   its verified URL, and push **only** `chore/public-readiness` (not `--all` or
   `--mirror`). Set the intended default branch in GitHub. Do not include untracked
   local assets. A PR and `@codex review` are optional, not evidence until executed.
5. Run **Front Door checks** on the approved SHA via the push or manual dispatch;
   inspect every job and retain its actual run URL. Resolve hosted-only failures
   and record the successful recheck before claiming hosted CI passed.
6. Rebuild both ZIPs from the final approved clean commit and tested frontend
   outputs, verify their manifests/checksums, and smoke-test the extracted setup.
   Approve the release title/tag and body. Create the tag at that exact SHA and
   attach both ZIPs and checksums to a
   published GitHub release only after explicit publication approval.
7. Fill the form with **Lessa — evidence-informed visual classroom**, the verified
   public repository URL, the commit-pinned URL to
   `docs/codex/README.md`, and the actual published release URL.
   Include the approved prior-work disclosure. Check all links signed out. No live
   deployment is required when the organizer accepts the runnable source release.
