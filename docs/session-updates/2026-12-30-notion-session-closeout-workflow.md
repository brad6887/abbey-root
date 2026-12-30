---
title: "Notion Session Closeout Workflow"
description: "Make verified Notion reconciliation part of Abbey session closeout."
date: 2026-12-30
status: pending
reviewed: false
session: notion-session-closeout-workflow
journal: "content/journal/2026/2026-12-30-notion-session-closeout-workflow.md"
tags:
  - Abbey Root
---

# Notion Session Closeout Workflow

## Objective

Make Notion reconciliation a standard part of session closeout while retaining
repository evidence, privacy boundaries, and explicit Git authorization.

## Definition of Done

- Extend Capture, Review, and final handoff without renaming stable headings.
- Preserve existing ChatGPT instructions in a complete private copy-ready file.
- Check live Notion schema and exercise closeout with existing Abbey tooling.
- Leave all changes unstaged for review; no commit, push, publication or deployment.

## Summary

Added connector-assisted Notion closeout instructions and linked them from the
session workflow guide. Prepared a private ChatGPT instruction file outside the
repository using the user's final shortened instructions unchanged, delegating detailed
engineering requirements to AGENTS.md. Installing that file in ChatGPT project settings remains manual.

## Accomplishments

- Added explicit closeout triggers, repository-first capture, session identity
  matching, concurrent-update review, task and milestone reconciliation, health
  semantics, side quest capture, verification and an unavailable-access handoff.
- Confirmed live Projects, Tasks and Docs property names and the Abbey session
  template. Last Result and Next Milestone are relations, not text summaries.
- Captured this session and its required journal using existing Abbey tooling.
- Kept private URLs and project identity mappings in the private handoff only.

## Impact

Future sessions can reconcile the portfolio without duplicating technical
implementation details. The guide points to AGENTS.md as the procedure authority.
No API integration, new command, background sync or database reorganization was added.

## Validation

- Ran abbey session and checked installed capture, journal, review and site help.
- Reviewed live schemas, the existing session template and recent project history.
- git diff --check and abbey review passed; changed session metadata is valid.
- Verified stable headings, unchanged Git/publication safeguards, valid YAML,
  reciprocal artifact links, draft journal status and exclusion of private URLs.
- Verified pre-existing user artifacts byte-for-byte and an empty staging index.
- Reviewed instruction consistency; the latest user-supplied private baseline is
  preserved verbatim and delegates detailed engineering requirements to AGENTS.md.
- Application tests/builds were not needed for this documentation-only change.
  Commit certification is deferred because no commit is authorized.

## Lessons Learned

A session date is not a unique identity. Use project and repository artifact
identity, and retain the original record when resuming or repeating closeout.
Uncommitted evidence must be labeled local rather than linked as published work.

## Next Steps

- Review the final diff and manually install the complete private ChatGPT instructions.
- Consider a commit only after explicit authorization; link committed evidence later.
- Keep the existing future CLI integration milestone deferred.
- After an authorized commit, add its evidence link to the existing Notion record.

## Notes

Repository capture preceded Notion reconciliation. Created and read back the
Docs session record with Done status and the correct project/date. Updated and
verified Last Result and Next Action; Last Worked already matched the work date.
Confirmed one matching session in both project and master history views. Created
and verified one unscheduled task to check ChatGPT instruction installation.
Preserved current focus, health, status, stage, milestone and portfolio priority.
No existing task was marked complete and no side quest was identified.
The final private handoff holds record links. ChatGPT settings installation remains
unverified because available tools do not expose those settings. No staging, commit, push, publication,
deployment, priority or calendar change is authorized in this session.
Planning review metadata remains pending; technical closeout is not strategic review.
