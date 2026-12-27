---
title: "Preparing Glass Onion for the household calendar"
description: "How a separate reader lets the dashboard show the household calendar without holding Google credentials."
date: 2026-12-27
session_update: "docs/session-updates/2026-12-27-calendar-install.md"
draft: true
tags:
  - Abbey Root
---

# Preparing Glass Onion for the household calendar

## Summary

With the Google Calendar integration accepted in development, we prepared
its installation on the existing Glass Onion appliance. One household
calendar remains authoritative. The design needs no new server or database.

## Accomplishments

We defined a separate service with read-only access to that calendar.
It checks Google every 15 minutes, independently of the browser. The
dashboard reads a local snapshot through the existing nginx proxy, so
opening a view never requires Google credentials or another Google request.

We prepared protected credential delivery, automatic restart and rollback
to a previous release. We validated the Ansible changes in isolation and
left production untouched.

## Lessons Learned

Separating application testing from installation let us rehearse credential
delivery and recovery before putting a key on the appliance. Offline checks
can catch mistakes in the playbook. Only a test on the appliance can show
how the service recovers and what the household sees during an interruption.

## Next Steps

Review the December 28 traffic observation, then check appliance
resources and validate the nginx configuration. Deployment requires
separate authorization. After installation, verify that a repeat run
changes nothing, test recovery and review the calendar on the physical display.
