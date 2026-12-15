# Agent Skills Inventory

This inventory describes the skill snapshot copied into `.agents/skills/` from the owner's approved local install. A directory being present does not by itself verify its upstream origin, revision, license, or successful execution. Unknown source details remain explicit in `skills-lock.json` and Issue #1.

## Owner-approved upstream snapshots

The following 20 folders are present:

`agent-browser`, `brainstorming`, `code-review`, `codebase-design`, `domain-modeling`, `frontend-design`, `grill-me`, `grill-with-docs`, `implement`, `research`, `skill-creator`, `subagent-driven-development`, `systematic-debugging`, `tdd`, `to-spec`, `triage`, `verification-before-completion`, `web-design-guidelines`, `webapp-testing`, and `writing-plans`.

- Exact upstream URL, commit/version, and license are not recorded for most of these copied snapshots. Do not invent provenance. `web-design-guidelines` records its source and commit in its own skill metadata and `skills-lock.json`.
- `frontend-design`, `skill-creator`, and `webapp-testing` contain a local `LICENSE.txt`; this alone does not resolve the source repository/revision.
- The project-specific skills `booking-rules`, `role-access`, and `status-flow` were authored for this repository and are tracked separately under `custom` entries in `skills-lock.json`.

## gstack

The full upstream source snapshot is vendored at `.agents/skills/gstack/` from `garrytan/gstack`, version `1.110.3.0`, revision `dcd1627d952db2312b8102c971fa62ad8815a705`, MIT. This is source, not a successfully generated Codex installation. Official setup was attempted and blocked by a Git Bash initialization error; the four requested gstack slash commands were not run. See `docs/product/gstack-run.md`.

## Next verification work

1. Find original metadata for each local snapshot without changing files or assuming a likely same-name repository.
2. Verify source license/revision and retain notices before treating an upstream copy as ready for redistribution.
3. Record concrete skill use and checks in linked issues/PRs; keep QA evidence separate from instructions in a skill.
4. Keep Issue #1 open until its acceptance criteria are verified.
