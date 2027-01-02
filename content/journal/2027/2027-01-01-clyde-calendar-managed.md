---
title: "Clyde calendar integration ready for deployment"
description: "Preparing the household dashboard to answer a question about tomorrow."
date: 2027-01-01
session_update: "docs/session-updates/2027-01-01-clyde-calendar-managed.md"
draft: true
tags:
  - Abbey Root
---

# Clyde calendar integration ready for deployment

## Summary

The calendar already knows what the household can see. Clyde can now
answer a question about tomorrow from the same reading, beside the agenda.

## Accomplishments

We tested repeated questions in the ordinary dashboard and prepared the
existing services to handle them. The dashboard keeps the event text local.

## Lessons Learned

We wanted to be able to turn off calendar questions while leaving the rest
of Clyde available. One of the most useful tests compared the original
access file with the one left after withdrawal. They matched byte for byte.

## Next Steps

Install the reviewed release under supervision and check it on the
household display. The work so far is offline and text-only.
