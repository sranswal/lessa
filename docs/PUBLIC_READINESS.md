# Public submission readiness

2 December 2026 IST. Branch `chore/public-readiness`, baseline `622fbd5`.
Status: **BLOCKED for publication/submission**, with local preparation in progress.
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

The earlier Product Space/Wispr script in `DEMO.md` is historical. Do not reuse its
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

No project LICENSE exists. [Third-party notices](../THIRD_PARTY_NOTICES.md) retain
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

From the final clean committed tree, prepare the source release locally:

```sh
python scripts/package_pilot.py --source-only backend/data/public-readiness/lessa-source.zip
```

This ZIP includes all committed source, tests, lockfiles, setup/evidence and font
notices, plus `release.json` containing the full commit and per-file SHA-256 values.
It reads Git blobs rather than mutable build directories, rejects unsafe committed
paths and symlinks, ignores untracked files, fixes ZIP timestamps/attributes and
uses stored entries to avoid compression-version differences. The companion
`lessa-source.zip.sha256` verifies the archive. It needs the documented SDKs and
dependency downloads before running; Python ranges mean future dependency
resolution is not claimed to be byte-reproducible. A prebuilt pilot ZIP is a
separate artifact and is not necessary for the provider-free judge walkthrough.

On PowerShell use `Get-FileHash <zip> -Algorithm SHA256`; on Linux run
`sha256sum -c lessa-source.zip.sha256` in the archive directory. Compare the
manifest commit to the approved release commit before extracting, then follow
[clean-clone setup](FRONT_DOOR.md#start-locally). Do not use an old Sprint 05/06
archive or checksum for this source.

## Exact publication sequence — not executed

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
6. Rebuild the source ZIP from the final approved clean commit, verify its manifest
   and checksum, and smoke-test the extracted setup. Approve the release title/tag
   and body. Create the tag at that exact SHA and attach the ZIP and checksum to a
   published GitHub release only after explicit publication approval.
7. Fill the form with **Lessa — evidence-informed visual classroom**, the verified
   public repository URL, the commit-pinned URL to
   `docs/product-2.0/CODEX_EVIDENCE_PLAN.md`, and the actual published release URL.
   Include the approved prior-work disclosure. Check all links signed out. No live
   deployment is required when the organizer accepts the runnable source release.
