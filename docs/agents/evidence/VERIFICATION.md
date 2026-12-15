Reproducible Skills Verification

Objective

Verify the contents and executable permissions of nineteen external skills against their recorded upstream Git revisions.

Requirements

* Git
* Python 3
* Internet access for cloning upstream repositories

Prepare Upstream Repositories

git clone https://github.com/vercel-labs/agent-browser.git /tmp/kezek-upstream-agent-browser
git clone https://github.com/obra/superpowers.git /tmp/kezek-upstream-superpowers
git clone https://github.com/mattpocock/skills.git /tmp/kezek-upstream-skills
git clone https://github.com/anthropics/skills.git /tmp/kezek-upstream-anthropic

If these repositories already exist locally, reuse them provided that they contain the revisions recorded in skills-lock.json.

Run Verification

From the KezekAI repository root:

python3 docs/agents/evidence/verify-skills.py

Actual Verification Results

Date: 2026-12-15

Branch: feature/1-agent-skills

PASS: agent-browser (1 files)
PASS: brainstorming (8 files)
PASS: code-review (2 files)
PASS: codebase-design (4 files)
PASS: domain-modeling (4 files)
PASS: frontend-design (2 files)
PASS: grill-me (2 files)
PASS: grill-with-docs (2 files)
PASS: implement (2 files)
PASS: research (2 files)
PASS: systematic-debugging (6 files)
PASS: tdd (4 files)
PASS: verification-before-completion (1 files)
PASS: webapp-testing (6 files)
PASS: writing-plans (1 files)
Verified external skills: 15
Verified files: 47
ALL CHECKS PASSED

Verification Scope

The script verifies:

* Upstream Git blob hashes.
* Local file contents.
* Directory completeness.
* Executable permissions.
* Presence of license files.
* Total verified skill and file counts.

Limitations

The verification requires local upstream Git repositories containing the recorded revisions.

The matching revisions establish content provenance, not the original installation date or revision.

License file presence does not establish full redistribution compliance.

Runtime execution and historical skill usage are documented separately in SKILLS_INVENTORY.md and the associated evidence reports.

## Additional Verification - 2026-12-16

Branch: feature/1-agent-skills

Command: python3 -B docs/agents/evidence/verify-skills.py

```text
PASS: agent-browser (1 files)
PASS: brainstorming (8 files)
PASS: code-review (2 files)
PASS: codebase-design (4 files)
PASS: domain-modeling (4 files)
PASS: frontend-design (2 files)
PASS: grill-me (2 files)
PASS: grill-with-docs (2 files)
PASS: implement (2 files)
PASS: research (2 files)
PASS: skill-creator (18 files)
PASS: subagent-driven-development (16 files)
PASS: systematic-debugging (6 files)
PASS: tdd (4 files)
PASS: to-spec (2 files)
PASS: triage (4 files)
PASS: verification-before-completion (1 files)
PASS: webapp-testing (6 files)
PASS: writing-plans (1 files)

Verified external skills: 19
Verified files: 87
ALL CHECKS PASSED
```
