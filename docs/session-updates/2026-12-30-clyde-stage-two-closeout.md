---
title: "Close Clyde Stage 2 project awareness"
description: "Record the accepted spoken project answers and the limits of silent confirmation testing."
date: 2026-12-30
status: pending
reviewed: false
session: clyde-stage-two-closeout
journal: "content/journal/2026/2026-12-30-clyde-stage-two-closeout.md"
tags:
  - Abbey Root
---

# Close Clyde Stage 2 project awareness

## Objective

Reconcile the deployed worker and temporary dashboard diagnostic with the application source. Preserve the distinction between supervised use and automated checks.

## Definition of Done

- Match the seven worker modules and the diagnostic changes to their reviewed releases, validate the integrated source and synchronize both repositories without changing production.

## Summary

Stage 2 project answers were accepted for the physical cases below. The separate conversational confirmation path has only passed silent testing. This record supersedes the open physical checklist in the [initial evidence update](2026-12-30-clyde-stage-two-update.md).

## Accomplishments

- The separate comedy project and the deployed assistant had shared an identity in retrieval. Each now has its own evidence. Narrow spoken-name matching also keeps baking history separate from actor questions.
- Dashboard 31ee5a8ef7bc6c5ee4673d959ccb2da14b38a74e added an opt-in one-turn display. It revealed why a spoken domain could miss the website records. The initial spelling fix in worker 0b3d9f3 covered only one variant.
- Worker 0a344a42123276f5a9c2a18b6055425d40a63016 recognizes clear publication requests directly. Earlier code discarded pending clarifications before a reply could resolve them. An ordinary follow-up now requires the previous exchange and the same authorized export within 30 seconds. Diagnostic turns intentionally omit history.
- The Glass Onion implementation records are in its private docs/session-updates directory under clyde-stage-two-routing, clyde-stage-two-evidence, clyde-transcript-release, clyde-website-routing-release and clyde-website-context-release, all dated December 30.

## Impact

The installed schema 2 export remains at version 1798643053 with 45 active statements across eight projects and zero withdrawals. Its SHA-256 is `cfb4179c283855a219d4acf53cc038215e57a6c8b32b2216acf46f69459e5cfc`. Authorization expires January 6, 2027 at 09:14:14 CST. Personal retrieval remains disabled.

## Validation

| Capability | Evidence |
| --- | --- |
| Clyde AI identity and dated development history | Physical pass for both |
| Household assistant identity | Physical pass |
| Bread Pitt bake history | Latest physical pass after intermittent failure. Reliability across repeated attempts remains unproven. |
| BradCooke.com August publication | Physical pass including the domain variant missing the final e |
| Temporary diagnostic | Deployed and physically used |
| Ambiguous site confirmation | Silent production pass only. No completed physical confirmation. |
| Eight-project coverage | Silent production pass |

The integrated worker matched all seven release files. Silent checks passed 54 project tests, 22 conversation and dialogue checks, 12 historical questions, 16 historical scenarios, 21 current checks and 12 managed text cases. The diagnostic port preserved the reviewed changes from 152b08b and 31ee5a8 without merging the older dashboard tree.

TypeScript, lint, 214 application tests and the managed build passed. Chromium and Firefox passed 230 cases including all 12 diagnostic checks. The 18 opt-in integration and device cases remained disabled. The compiled diagnostic CSS matched the deployed archive. Both Abbey repositories passed validation, backlog checks and session metadata checks. Both journals remained drafts and were absent from the 173-page site build.

## Lessons Learned

Matching a project label alone missed incorrect answers. Verify the requested subject, approved answer and source together. A diagnostic that isolates a single turn cannot test a conversation spanning two turns.

## Next Steps

- Complete the physical confirmation check using ordinary push-to-talk on both turns.
- Remove Shift+H once troubleshooting ends.
- Review private name resolution separately with authenticated access before any integration.
- Use the existing January 6 calendar checkpoint to review approvals and withdrawals before renewal. No calendar change or renewal occurred here.

## Notes

For routing recovery, the previous compatible worker 0b3d9f3 can read the same store. Keep the ledger intact. Dashboard 77ffd7e remains the immediate fallback from the diagnostic release. Follow the [worker rollback procedure](../runbooks/clyde-dialogue.md#withdrawal-and-rollback) and [dashboard procedure](../runbooks/glass-onion.md#rollback-and-interruption). Source synchronization does not replace either deployed release.
