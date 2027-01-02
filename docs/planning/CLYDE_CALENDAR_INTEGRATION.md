# Persistent Clyde calendar integration

Historical proposal from 2027-01-01. The consolidated option was implemented.
Use the [managed runbook](../runbooks/clyde-calendar-managed.md) for actual
actions and rollback. The provisional action names below are superseded.
No deployment, live access, audio, inference or calendar writes are authorized.

## Decision for review

Add **Ask Clyde about tomorrow** to the ordinary Calendar view. Keep the
existing dashboard reading and the signed question protocol. Try the
calendar handlers inside the two existing managed processes, each on its
own Unix socket. Use the system SSH server with a separate restricted key.
Ship only if calendar faults leave ordinary Clyde and the dashboard usable.

This replaces the earlier suggestion of two permanent calendar services.
The trial needed independent lifetimes to leave installed services untouched.
Normal operation needs separate permissions and failure handling. Start by
testing whether those can be provided within the existing service lifecycles.

## Evidence and limits

Local and GitHub main agreed at Abbey Root `136004f` and Glass Onion
`387aab6` during review. Paths in the application column below are relative
to the sibling Glass Onion repository. No host state was queried.

| Evidence | Established result | Limit |
| --- | --- | --- |
| [Cross-host services](../session-updates/2027-01-01-clyde-calendar-services.md) | Restricted SSH, peer checks, signed synthetic turn, failures and cleanup on two hosts | The original worker at `acc4cd2` deliberately refused a second turn. That behavior was superseded. |
| [Routing](../session-updates/2027-01-01-clyde-calendar-routing.md) and Glass Onion `docs/session-updates/2027-01-01-clyde-calendar-repeat.md` | Fresh challenges, replay rejection, repeat questions, recovery, nginx dispatch and restoration | Temporary routes, isolated browsers and simulated failures |
| [Source selection](../session-updates/2027-01-01-clyde-calendar-sources.md) | Pinned application and matched broker, worker and build modes. Wrong sources, keys and fixture types rejected offline. | Committed capability, no permanent enablement |
| [Live report](../session-updates/2027-01-01-clyde-calendar-live.md) and [draft journal](../../content/journal/2027/2027-01-01-clyde-calendar-live.md) | Two fresh authenticated questions, four successful POSTs, one shared snapshot, correct filtered text, dismissal and automatic clearing. Actual kiosk nginx and remote worker. | Local uncommitted evidence corroborated by the latest project handoff. No installed-window or physical display acceptance. |

The live report records restoration of the original hashes, both calendar
POSTs returning 403, unchanged service start times and removal of temporary
access. Its disposable headless Firefox used saved calendar options and
vacation state on the kiosk. Installed Firefox stayed open. Treat withdrawal
as the last recorded result, not a present-day service check. Earlier
next steps in the application kiosk and repeat notes, the Abbey session
records and the [trial procedure](../runbooks/clyde-calendar-routing.md)
describe work at their respective dates. Do not repeat commissioning.

## Ordinary dashboard behavior

1. In Calendar → Tomorrow, put one keyboard-accessible question button
   beside the agenda. Show the short answer inline with Dismiss. Leave the
   home rotation, Shift+C binding, notices and warning priority alone.
   A failed optional component must leave the agenda usable.
2. Use the existing enabled, eligible and fresh Calendar entry. Preserve
   America/Chicago dates, category selection, vacation mode, Busy masking
   and the saved Hide private setting. The shared household calendar is
   authorized for display and eventual speech. Personal calendars are
   excluded. No new visibility setting or per-person permission.
3. Use the same selected person and category as the displayed agenda.
   Share the selection predicate with the formatter. Preserve the existing
   distinction between a genuinely empty day, no matching events and an
   unavailable reading. Keep the first three eligible items and remaining
   count. Never infer an empty day from stale data or a denied request.
4. Each press gets a new challenge, client ID and signed turn. Keep rate
   limits, expiry, cancellation and replay checks. A failure ends that
   request. A new press can recover. Never retry automatically. No new
   provider fetch, refresh button, background poller or event storage.
5. Keep Dismiss and the tested 15-second clearing behavior for the first
   release. Cancel and clear on navigation, warning takeover, hidden tab,
   changed filters, date rollover or replacement reading. Keep blur
   cancellation initially. Check keyboard focus in installed Firefox before
   relaxing redundant focus tests. These are interaction and freshness rules.

The existing reader and socket proxy stay unchanged. The reader normally
polls every 15 minutes and each tab checks the local snapshot once a minute.
Preserve backoff and stale handling. Only the kiosk formats event text.
Keep it out of request bodies, logs, transcripts and model context.
Record only operational outcomes, timings and coarse errors.

## What changes and why

| Component | Proposed treatment and trade-off |
| --- | --- |
| Dashboard and preference checks | Retire the rehearsal page from household use. Replace the second localStorage parser in `confirmed()` with one explicit saved-and-valid result from the existing preference loader. Retain rejection of missing, malformed, default-recovered or unsaved calendar settings. Check again before display. |
| Broker | Host `CalendarBroker` alongside the existing broker on `/run/clyde-broker/calendar.sock`. Keep independent challenge, rate and busy state, proxy UID checks and the 512-byte limit. No changes to the normal voice socket. |
| Relay | Reuse system SSH, inventory addresses, host pin, locked relay identity and protocol-only login. Add a separate kiosk key forced to `clyde-calendar-v1` from the kiosk only. Keep the voice key forced to `clyde-voice-v1`. Match the original command exactly. No new daemon, port, general shell or forwarding. |
| Worker | Serve `CalendarWorker` on `/run/clyde-voice/calendar.sock` with the existing relay group and mutual peer checks. Dispatch directly to the fixed grant branch. Never send calendar packets through audio parsing, retrieval, dialogue or inference. Keep replay state in the long-running worker. |
| Isolation | Separate socket permissions, bounded work and exception handling protect request paths. Shared processes still share credentials within each host, event loops and restart downtime. Calendar initialization must be optional, including imports, keys and socket binding. A missing optional credential must not fail systemd startup. If fault or latency tests show interference, split only the affected handler before release. |
| Signatures | Keep Ed25519. SSH authenticates the hop. nginx checks origin and shape. Neither proves the worker's decision to the browser. Verify the worker signature in both broker and browser over purpose, source, nonce, client and expiry. This authenticates a turn, not a household member. |
| Key lifecycle | Replace the temporary per-start signer with a protected worker signing identity using existing credential management. Pin its public half in the managed broker and reviewed ordinary build. Reuse that pin across restarts and releases. No private key in build inputs, Git or logs. Rotate deliberately with a matching release and broker pin while routing is closed. Never fetch trust from the answering broker. |
| Restart safety | Stable signing changes the rehearsal trust model. Discard pending requests on restart, preserve the worker start-time check and clock rollback rejection. Before accepting new turns after worker restart, let the five-second permit window drain. Test old packets, clock skew and in-flight replies. Previously issued signatures can remain valid until expiry. Close the UI and cancel pending work during withdrawal. |
| nginx | Reuse exact challenge and turn POSTs and calendar purpose dispatch. Keep the voice-only include as the rollback baseline. Remove the rehearsal asset location, instance marker and temporary socket path from the managed variant. Retain no-store, no payload logging, no buffering, no retries and disconnect propagation. |
| Fixtures | Keep [synthetic tests](../runbooks/clyde-calendar-synthetic.md) for development. Retire the disposable browser, per-run users, short-lived services, temporary web root, separate manifest and SSH listener from normal operation. |

A local-only formatter would be simpler but would allow answers after
Clyde authorization was withdrawn. A fresh signer per service start would
require new pins, or an additional trust protocol. A new process per SSH
request would lose the worker's in-memory replay window. None is the
recommended first implementation.

## File ownership and implementation order

All changes below are proposals. Keep the feature disabled by default.

### 1. Glass Onion application and tests

- `app/src/App.tsx` and `app/src/calendar/Calendar.tsx` pass the current
  entry, day, saved state and warning priority into the ordinary view.
  The current rehearsal requires a closed menu, which would suppress the
  control inside the Calendar overlay. Scope it to that view instead.
- Extract the signed request and inline control from
  `app/src/calendar/CalendarRehearsal.tsx` into proposed
  `app/src/calendar/CalendarQuestion.tsx`. Leave the rehearsal wrapper
  for tests. In `app/src/preferences.ts` expose validity without changing
  the storage schema. Share selection through `app/src/calendar/events.ts`
  and `readout.ts`. Preserve acquisition and existing text formatting.
- `app/vite.config.ts` checks the public pin for an explicitly enabled
  ordinary release. Bind production to live only. Exclude fixture paths.
  Calendar interaction must not mount or trigger voice controls.
- `voice/isolated_service.py` adds optional listeners and shutdown handling.
  Reuse `voice/calendar_transport.py`, `voice/transport.py` and the
  deterministic branch in `voice/model_turn.py`. Keep separate Hop keys,
  deadlines and request limits. No change to the reader or provider.
- Extend `app/tests/calendar-transport.spec.ts`, `calendar-read.spec.ts`,
  `app/src/calendar/CalendarRehearsal.test.ts` and
  `voice/test_calendar_transport.py`. Update `docs/architecture/CLYDE_VOICE.md`
  and `INTEGRATIONS.md` with the agreed release and restart contract.

### 2. Abbey Root management and packaging

- After the application contract is tested and pinned, extend
  `ansible/roles/clyde_access/tasks/main.yml`, `broker.yml`, `relay.yml`,
  `files/login` and `templates/clyde-broker.service.j2`. Update fixed export
  allowlists and credential checks. Manage both restricted grant lines as
  one reviewed file. Current relay installation overwrites it and revoke
  removes it entirely. Calendar withdrawal must preserve the voice grant.
- Under `ansible/roles/clyde_voice/` update `tasks/export.yml`,
  `tasks/main.yml`, `tasks/validate.yml` and `files/clyde-voice.service`
  for optional calendar code and worker-only signing material. Keep the
  existing active-worker install guard. Plan a controlled maintenance
  transition if shared service code must be replaced.
- Extend `ansible/roles/clyde_access/templates/clyde.enabled.j2` and
  `tasks/route.yml`. Reuse the transaction pattern in `tasks/calendar.yml`
  and `tasks/calendar_reload.yml`. Add a managed branch with a purpose-only
  verification probe. The current HEAD marker requires the temporary page.
  Guard ordinary open and close against overwriting a managed variant.
- Extend `scripts/portal/build` for a reviewed calendar-enabled release,
  preserving the ordinary managed Clyde selection. Provide a silent test
  path first. The current browser test command can invoke the application's
  audio wrapper. Do not run that wrapper under Silent Running. Retain the
  existing release file allowlist, revision and independent digest checks.
- Extend `tests/clyde-access.sh`, `tests/clyde-calendar-routing.sh` and
  `tests/test-portal.py` for managed grants, release and rollback. Keep
  `tests/calendar_service.py` and `clyde_fixture` as test infrastructure.

### 3. Future deployment and rollback

These are future operator steps. Commands in this section have **not**
been run. Use [portal deployment and recovery](../runbooks/glass-onion.md)
for artifact paths, prerequisites and retained release selection.

**Baseline.** On a clean approved Rocky checkout verify exact commits,
SSH pins, clock synchronization, installed release and retained previous
ID, include and base nginx hashes, both service versions, active credential
generations, restricted grants, socket owners and service states. Keep
protected restoration inputs outside the checkout. Verify the old release
remains available. Stop on drift. Record no event or credential contents.

Existing Rocky commands from `ansible/` follow. Keep strict SSH checking
explicit because the repository default disables it.

~~~bash
export ANSIBLE_HOST_KEY_CHECKING=True
export ANSIBLE_SSH_ARGS='-o StrictHostKeyChecking=yes -o UpdateHostKeys=no -o ForwardAgent=no'
portal=(ansible-playbook playbooks/portal.yml --limit glass-onion)
"${portal[@]}" -e portal_action=status
ansible-playbook playbooks/clyde-access.yml --limit glass-onion --list-hosts
ansible-playbook playbooks/clyde-voice.yml --limit ubuntu-dev01 --list-hosts
~~~

**Stage with calendar routing closed.** Review and authorize both host
changes first. Existing playbooks are `playbooks/clyde-voice.yml` for
`ubuntu-dev01` and `playbooks/clyde-access.yml` for the worker relay and
kiosk broker. Pass the full `clyde_approved_revision` and protected
extra-vars. Their present actions cannot provision this managed feature.
The following actions are **proposed only**. They do not exist today. `voice_action=calendar-stage`,
`access_action=calendar-relay`, `calendar-broker`, `calendar-enable`,
`calendar-disable` and `calendar-remove`. Implement check mode, exact host
limits and repeat-safe restoration first. Stage worker, relay, broker in
that order. Verify the expected running generations, key agreement, peer
permissions, inactive route and voice baseline before proceeding.

**Release.** Require release and live read approval before changing the
ordinary dashboard. A kiosk reload can happen at any time. On Ubuntu Dev the existing builder interface is
`bash scripts/portal/build "$rev" "$HOME/portal-artifacts" --managed-clyde`.
It does not yet build this feature safely under Silent Running. After the
proposed build changes, use a new approved app revision and one reviewed
artifact per release ID. Never overwrite a prior archive to rotate a pin.
On Rocky from the repository root use the existing
`bash scripts/portal/retrieve "$rid" "$rev" "$sha"` with the approved
release ID, full application revision and independent archive digest.
Then from `ansible/` in the same shell use the existing portal actions.

~~~bash
candidate=(-e portal_action=deploy -e "portal_release=$rid" -e "portal_revision=$rev" -e "portal_sha256=$sha")
"${portal[@]}" "${candidate[@]}" --check
"${portal[@]}" "${candidate[@]}"
"${portal[@]}" -e portal_action=status
~~~

**Enable last.** After separate activation and live read approval, preview
the proposed action with `--check`, then apply on glass-onion only. Validate
the exact include with `runuser -u www-data -- /usr/sbin/nginx -t -e stderr -c /opt/glass-onion/nginx.conf`
before reloading only the portal on change. Confirm the active calendar
dispatch with a controlled challenge, verify ordinary routes and reload
the installed Firefox page. Loading the dashboard can read live data
before a question. A successful HTTP status alone proves neither admission
nor the loaded release. Run the acceptance steps below.

**Failure and withdrawal.** A single failed question should clear pending
state and permit a fresh request. On persistent failures, wrong answers,
warning interference, broken ordinary operation or drift, stop acceptance.

1. Dismiss pending text. Apply proposed `calendar-disable` on glass-onion
   using the same approved controller, first in check mode. Restore the
   exact voice-only include, test syntax, reload on change and verify both
   calendar POSTs return 403 using valid same-origin headers. Verify voice
   routing independently without audio. Allow in-flight requests to expire.
   Do not use ordinary `close`, `revoke` or the rehearsal-only
   `calendar-close`. None implements this managed rollback.
2. Require automatic restoration and revalidation of the old include on
   failed activation, following the existing rescue pattern. If restoration
   fails, block only the calendar grant, check syntax and reconcile the
   baseline before another reload. Preserve the voice grant and credentials.
3. For UI regressions restore the exact retained dashboard release. Existing
   portal activation checks restore the previous link on detected serving
   failures. They cannot detect an incorrect household answer. For manual
   restoration set `previous` to the recorded good ID and run these existing commands on Rocky.

~~~bash
"${portal[@]}" -e portal_action=rollback -e "portal_release=$previous" --check
"${portal[@]}" -e portal_action=rollback -e "portal_release=$previous"
"${portal[@]}" -e portal_action=status
~~~

4. Reload the installed tab. Verify the selected release, original route
   hashes, normal agenda, saved settings, polling and warning priority.
   If shared code or startup regressed, restore the recorded service
   versions and credential selections in the authorized maintenance window.
   Proposed removal must remove only calendar assets and grants after
   withdrawal. Verify no calendar socket or admitted request remains.
   Leave the reader, its proxy, provider credentials and preferences intact.

## Acceptance limited to changed behavior

| Surface | Required evidence |
| --- | --- |
| Offline application | Ordinary builds with the feature off and on, no fixture fallback, no extra fetch per question, valid and malformed saved settings, temporary agenda filters, Central midnight, dismissal, navigation, refresh and warning preemption. Use fictional inputs. |
| Offline managed services | Cold start, reboot ordering, absent or invalid optional key, rotation, prior-turn replay across restart, worker interruption, busy ordinary service and recovery. Verify a broken calendar handler leaves ordinary endpoints usable. Test grants independently and repeat enable, disable, failed reload and release rollback. Use silent stand-ins. |
| Installed Firefox after approval | Confirm normal startup, release ID and usable portrait layout. Ask twice, compare with the current Tomorrow agenda including any remaining count. Check navigation away and back, reload, category selection and current vacation behavior. Keep saved settings intact. Use offline coverage for combinations absent in the household data. |
| Degraded operation | An unavailable reader must never produce an empty-day assertion. A worker outage must leave the normal calendar usable. Verify fresh success after recovery. Use controlled faults offline and observe natural outages on the appliance unless interruption is separately approved. |
| Withdrawal and restoration | Withdraw the managed route, confirm denial and working ordinary display, then restore and verify a fresh answer under approval. Confirm warnings take priority and never manufacture a household event or a real warning. |

Authorize implementation separately in each repository. Later decisions
cover host changes, managed service transitions, release deployment,
installed Firefox live read-only acceptance and any disruptive recovery test.
None authorizes speech, inference, personal calendars or writes.
