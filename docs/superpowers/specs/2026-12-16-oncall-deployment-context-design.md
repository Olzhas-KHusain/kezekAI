# Offline Deployment Context Design

Related issue: #115
Related work: #30, #72, PR #74

## Goal

Provide a deterministic offline prototype that summarizes
synthetic deployment revision metadata.

## Approaches

1. GitHub API: latest commit does not prove deployed revision.
2. Deployment metadata: requires coordinated CI/CD changes.
3. Offline fixtures: selected for local verification.

## Interface

A standalone Python function accepts synthetic revision
metadata and returns a structured report.

Input fields:
- previous_commit
- current_commit
- changed_files

Output fields:
- status
- previous_commit
- current_commit
- changed_files_count
- source
- live_verified

## Acceptance Criteria

- Valid synthetic metadata produces a structured report.
- Missing or invalid metadata produces unavailable status.
- Identical revisions with no changed files produce zero changes.
- Every report identifies its source as local_fixture.
- Every report sets live_verified to false.
- Existing responder regression tests remain passing.

## Validation Clarification

Following independent review, synthetic file names must be
built-in strings without NUL characters.
Empty and whitespace-only names are rejected.
Duplicate names and string subclasses are rejected.
These checks do not establish real filesystem or Git state.

## Constraints

- Python 3.12 standard library only.
- No network requests or shell execution.
- No credentials or customer data.
- No automatic remediation.
- No changes to the existing responder runtime.
- No changes to Kubernetes, CI/CD, DEV or production.

## Limitations

The prototype does not collect live deployment history,
retrieve actual Git diffs, establish incident root causes,
or verify live AI and Telegram delivery.


## Strict Input Types

The metadata container must be a built-in dict.

The changed_files container must be a built-in list.

Both commit identifiers and all filenames must be

built-in str values.

Subclasses of these types are rejected.

The prototype supports ordinary synthetic data fixtures,

not arbitrary Python objects.
