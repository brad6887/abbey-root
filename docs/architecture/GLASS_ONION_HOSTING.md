# Glass Onion local hosting

The [deployment runbook](../runbooks/glass-onion.md) defines the release
contract and operator sequence. The portal has its own inventory grant.
Enrollment neither installs hosting nor delegates administration to the
portal. The Ubuntu role refuses a pre-existing nginx installation on first
use. The shared Red Hat static site role would configure unrelated network
and firewall services.

## Local request paths

- The browser loads the selected release through a dedicated nginx unit
  on IPv4 loopback port 8080. The web user has read-only access to assets.
  No external DNS lookup is needed at startup.
- Open-Meteo remains a browser request. The independent Weather Alerts
  path goes through nginx to a single Python process on IPv4 loopback
  port 18080. Neither listener is a LAN endpoint or an authentication
  boundary against other local users.
- The host needs nginx, systemd, Python's standard library and system CA
  certificates. There is no Node runtime, application database, Git access
  or additional framework on the target. Kiosk provisioning is independent.

## Runtime ownership and convergence

Ansible prepares `/run/glass-onion` as `www-data:www-data` with mode
`0750` for the first nginx configuration test. The dedicated systemd
unit sets the same mode when it recreates this volatile directory on
start, including after a reboot. The unprivileged master and its worker
can use the PID and temporary files without write access to release assets.

Provisioning validates the candidate as the web user before promoting it
or installing service inputs. Explicit restart decisions run before port
checks. The role reloads systemd for changed unit files and loads a newly
created vendor mask before package installation.

| Changed input | Restart |
| --- | --- |
| relay.py, alert_state.py, release.py or relay unit | Dedicated NWS relay |
| Active nginx configuration or hosting unit | Dedicated nginx |
| Inputs from both rows | Both |
| Only activate.py, directory mode or no changes | Neither |

Both services are still ensured enabled and started. A stopped service
can therefore start during recovery even with identical files.

## Shared alert acquisition review

Shared acquisition is installed. The timestamp correction below awaits deployment. The relay owns
the acquisition lock, upstream deadline and point validation. At acquisition
it validates one complete CAP collection and processes replacements and
cancellations. The existing dashboard receives original GeoJSON over nginx
and still applies its own presentation and retention checks. The display
requests a **local decision** with X-Portal-Consumer set to display on the
existing direct loopback route. nginx strips this hint from browser traffic.
The hint selects an output format only. It grants no privileges. Neither
consumer can supply an upstream address, arbitrary point or alert content.

There are two different data lifetimes.

- **HTTP representation.** Keep a reusable success in memory only under
  explicit freshness. Never reuse no-store, private or no-cache responses.
  Do not guess a missing lifetime. Never serve stale on error. A positive
  upstream age consumes freshness even before the first local reader.
  Only the original requester can receive a non-reusable HTTP response.
- **Application event.** During the same ingestion derive one maximum
  active expiration per event name. No bulletin body, identifier, geometry,
  instruction, description or location is delivered on the decision channel.
  This computation happens even when the HTTP response cannot be cached.
  A decision reports its original receipt time, conservative age origin,
  collection time, validity limit and new-wake cutoff. It cannot reconstruct
  the bulletin or stand in for a fresh upstream request. A failed acquisition
  invalidates the relay decision. Only the consumer can retain a previously
  verified, delivered warning through its original deadline.

The original first-arrival gate can repeatedly exclude one client. With
60-second browser acquisitions and display arrivals 18–21 seconds later,
a ten-second lifetime reproduces all ten observed retry intervals. So does
no-store. A fresh 30-second lifetime covers all ten arrivals. This fixture
cannot identify the actual production directive or rule out upstream 429.
See [the deployment record](../session-updates/2026-12-25-glass-onion-display-deployment.md).

The earlier alternating reservation experiment delayed browser successes
by 245 seconds. It was rejected. The candidate has no turn queue or
extra upstream loop. A display request uses the decision between acquisitions.
If a page request is expected around gate opening it can reuse the bounded
decision through that request's predicted time plus four seconds. Without
a valid decision it reports unavailable during that grace period. The
expectation is consumed on acquisition. Without Firefox, display demand
can acquire directly. A cold start with display first may cost the page
one miss when reuse is forbidden. A departing page can cost the display
a cycle. A conditional request also spends an upstream opportunity and
requires a reusable representation and validator. Neither is assumed.

[NWS describes the API data as open](https://www.weather.gov/documentation/services-web-api).
Retain [official attribution and wording](https://www.weather.gov/disclaimer).
A wake action is local policy, never an official severity or instruction.
The [NWS request guidance](https://www.weather.gov/documentation/services-web-alerts)
and [HTTP cache semantics](https://www.rfc-editor.org/rfc/rfc9111.html#section-4)
still apply. Section 6 distinguishes application use from HTTP replay.
The derived event may drive local actions, never a substitute content API.
Future Clyde or Sonos consumers should use reviewed event notifications
and deduplicate them. Reading official instructions would need a separate
review of delivery rights and availability. No audio is implemented.

## Alert relay contract

Native static proxy rules alone do not provide the required combination
of validated release-specific coordinates, an across-client retry deadline,
error handling and cache age accounting through release changes. Abbey
manages a small relay and restarts it on failure independently of hosting.

nginx accepts GET at /api/nws/active and forwards the original query
without browser headers or body. Other API paths do not fall back to HTML.
The relay compares the entire path and query with the canonical point
from the active location.json on each request. No forecast grid or
separately maintained point is used. A ZIP-area point is approximate.
Request logging is disabled. Keep raw URLs out of diagnostics.

An isolated Python child uses HTTPSConnection with default certificate
and hostname verification, SNI, a Glass Onion User-Agent and GeoJSON
Accept header. It contacts only api.weather.gov/alerts/active. The six
second socket timeout and eight second child limit bound lookup and reads
inside the browser's ten second budget. Redirects are rejected. Only
bounded JSON collections with an update timestamp pass the envelope
check. The relay also rejects malformed or unknown
classifications and incomplete or regressing collections.
Validate CAP status, scope and message type before filtering. As in the
dashboard, only Actual Public Alert, Update and Cancel messages participate
in warning decisions. Skip Test, Exercise, System, Draft, Private, Restricted,
Ack and Error before processing references. An excluded message cannot
replace or cancel a real warning. The browser receives the original validated
collection and applies its own matching filter.

Each consumer still validates its input and retains prior
warnings on failure. A missing or blocked relay means unverified,
never a confirmed all-clear.

### Three clocks for active alerts

The [NWS OpenAPI definition](https://api.weather.gov/openapi.json)
reviewed on December 25, 2026 (3.15.0, ActiveAlertCollection.updated)
defines a collection change time. A quiet collection can keep the same
value across many successful responses. Require a timezone-aware value,
reject future values and regressions for the same point, and accept equality.
The relay tracks this ordering in memory. The display and dashboard also
check their prior snapshots. After restart the relay alone has no earlier
watermark. A fresh transport cannot prove the upstream publisher is healthy.

[HTTP Date](https://www.rfc-editor.org/rfc/rfc9110.html#section-6.6.1)
records message origination. [HTTP Age and freshness](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2)
concern the representation. Use the earlier of Date and request start
minus Age to allow for upstream caching and transit. Missing Date uses
request start, missing Age defaults to zero. Malformed or future-skewed
headers, elapsed positive freshness and origin age reaching 120 seconds
fail closed. Immediate zero-lifetime processing still forbids replay.
The relay records receipt as acquired. The controller records verified
as the conservative HTTP origin. Neither advances on a shared read.
The evaluation timestamp records when that controller checked the result.

CAP sent marks message origination. Effective governs when the information
applies. Onset describes the expected start of the event, so advance
warnings can apply before onset. Ends is the expected event end if known.
Expires bounds the message itself. Honor the earlier applicable deadline
and process update and cancellation references. See the [NWS explanation](https://github.com/weather-gov/api/discussions/385).
The [NWS API release notes](https://github.com/weather-gov/api/discussions/846)
also explain why alerts dropped Last-Modified. Do not infer a heartbeat
from either collection changes or bulletin issuance.

One lock serializes upstream refreshes. A persisted deadline under
/var/lib/glass-onion-nws survives restarts without saving coordinates or
bodies. The minimum interval is 60 seconds. Retry-After, shared max-age,
max-age and Expires may extend it. Age includes upstream age, Date and
local residence. Private, no-store and no-cache successes are not reused.
If reuse is forbidden or the point changes before the next eligible fetch,
raw-response clients get 429 with retry timing. Service errors retain failure status or
become 502/503. A previous success never substitutes for a failed refresh.
Keep the system clock synchronized. Inspect service status, clock and
the deadline if throttling persists after restart.

## Capacity and remaining checks

Budget roughly 1 MiB for three releases at the reviewed build size plus
package space, transfer and staging. Allow tens of MiB for local services
and a larger allowance for browser rendering. The relay caps response
bodies at 2 MB, tasks at 32 and service memory at 128 MiB. The [first deployment record](../session-updates/2026-12-25-glass-onion-first-production.md)
includes measured usage and listener checks. Both services survived the supervised reboot.

## Graphical kiosk

The [kiosk workflow](../runbooks/glass-onion-kiosk.md) passed physical acceptance. Inventory group `kiosk_targets` and a
single named limit authorize this separate play. The release workflow never
enables a desktop. No kiosk credentials, controller keys or hardware
permissions are required.

### Session and identity

The target uses Ubuntu Desktop 26.04.1, GNOME Shell 50.1, GDM 50.3,
systemd 259 and the Ubuntu Wayland session. GDM's installed autologin PAM
stack permits the dedicated non-root identity subject to normal account
checks. Locked-password autologin succeeded.
Do not relax PAM or unlock the account to solve a failure.

A locked password alone cannot exclude SSH keys. Provision adds an
[OpenSSH DenyUsers](https://man.openbsd.org/sshd_config#DenyUsers)
drop-in for only glass-kiosk, validates effective policy and gracefully
reloads SSH before account creation. Existing administrator keys, rules
and privileges remain untouched. Only the private group is permitted.
No sudo policy is added. The role checks the effective denial with the
host's traditional sudo and treats an ambiguous answer as failure.
With LC_ALL=C, sudo.ws 1.9.17p2 returned 0 for an explicit denial on
Glass Onion. Accept 0 or 1 only with the complete denial for glass-kiosk
and the local hostname on one stream and an empty other stream. Reject
additional diagnostics, permission listings and execution failures.

The target-local helper keeps a root-only original of custom.conf.
It validates the daemon section, rejects conflicting policies or drift
and replaces only the [GDM automatic login](https://help.gnome.org/system-admin-guide/login-automatic.html)
settings atomically. The [GDM 50.3 manager](https://github.com/GNOME/gdm/blob/50.3/daemon/gdm-manager.c)
tracks whether automatic login has already run. The exit shortcut depends
on this once-per-manager behavior. Disable for persistent maintenance.

### Display and browser

Provision validates the actual single-display Mutter XML on the target,
including the transform, mode and monitor identity. The file passes
directly to the kiosk UID through standard input. It never travels to the
controller. Provision also checks the seat greeter independently using
the same validated bytes and the seat configuration directory’s current
owner and group. See [maintenance](../runbooks/glass-onion-kiosk.md#greeter-and-browser-maintenance).
A private session bus and dconf writes as the kiosk UID isolate idle,
screensaver, power, welcome and media-key settings. First-login and
upgrade markers match the installed GNOME initial setup unit conditions.
User-only desktop overrides suppress avoidable startup prompts.

Firefox Snap 154 was observed in a transient Snap scope. Its launcher
executes Firefox. The user service therefore keeps a Python parent that
waits for the child PID rather than relying on the service cgroup alone.
The parent checks only the loopback dashboard, holds an exclusive lock,
passes a persistent profile under snap/firefox/common and forwards an
intentional stop. systemd supervises all unexpected exits with a default
15-second delay increasing over four steps to 120 seconds. An explicit
stop suppresses restart. The graphical target owns the service lifetime.

[Firefox kiosk mode](https://support.mozilla.org/en-US/kb/firefox-enterprise-kiosk-mode)
controls presentation. It does not secure a physical console against a
person with a keyboard. The GNOME global shortcut stops supervision
before requesting logout. No current GNOME binding matched the chord.
[Firefox's Web Console](https://support.mozilla.org/en-US/kb/keyboard-shortcuts-perform-firefox-tasks-quickly)
uses Ctrl+Shift+K without Alt. Brad verified exit and authenticated re-entry.

### Display policy

Keep the [active display schedule](../planning/BACKLOG.md#infrastructure)
separate from browser supervision. The operator previously verified DDC/CI
brightness reads and writes and a 15-second Mutter PowerSaveMode cycle
(3 off, 0 awake) without loss of orientation or a signal warning. Those
tests predate this work. The installed
[display controller](GLASS_ONION_DISPLAY.md) runs independently of Firefox.
It consumes the same local point relay and release location. No application
change, new listener or upstream client is required. Display automation
passed scheduled night and morning acceptance on December 26, 2026.

## Commute service

[Operations and recovery](../runbooks/glass-onion-commute.md) are independent
of frontend release, kiosk and display enrollment. Glass Onion owns the six
allowlisted Python modules, provider, budget, parser, schedule and wire format.
Abbey Root owns the runtime entry point, deployment, private installation,
systemd units and short-lived commissioning. A digest pins both application
revision and wrapper bytes. Reverify on Rocky and target. Select a retained
root-owned release under /opt/glass-commute/releases by atomic symlink only
while stopped. No application dependencies are installed by the role.

The locked glass-commute identity reads root-owned group-readable 0640
profiles in protected 0750 generations. The service alone writes its 0700
state directory /var/lib/glass-commute. Persistent counters are outside the
release tree. Database integrity checks cannot detect deliberate rollback
to an older valid copy. Reconcile with provider usage after recovery.

The default unit has no credentials or acquisition workers. A strict read-only
filesystem, private devices and temporary storage, hidden homes, no capabilities,
loopback IP policy and a single bind allowance limit the snapshot process.
Four starts per five minutes, 15-second restart delay, 128 MiB memory ceiling.
The separately authorized routine drop-in permits outbound connections for DNS
and HTTPS and loads systemd credentials. The fixed host and verified TLS are
enforced by application code, not an outbound network allowlist. Treat the
armed process as trusted with the key and writable counters. The transient
commissioner has no listener. Only approved sanitized summary values cross
the local boundary. Local processes are trusted on loopback, which does not
authenticate clients. The exact nginx read route has no dynamic destination,
browser authorization, request body, cache or route parameters. Provider
failure cannot block static hosting or the independent NWS handler.

## Future voice service

Glass Onion owns synthesis code, model selection and presentation. After
rights review, physical acceptance and separate deployment authorization,
Abbey Root would own host selection, service identity, pinned installation,
protected configuration, audio device permissions, resource limits, health
checks, upgrades and rollback. Keep voice failure independent of kiosk,
weather and display management. No production speech service is installed.

## HERE use and retention review

The following records the earlier deployment review. For the accepted
household scope and current expiry policy see the [subsequent guidance](../runbooks/glass-onion-commute.md#household-routing-after-provider-correspondence).
The owner’s decision does not establish broader provider permissions.

### Guidance received

Brad relayed HERE's response to his specific household dashboard inquiry.
This is provider guidance under the applicable agreement. It grants no
blanket exemption, changes no contract and does not authorize activation.
HERE described personal and commercial applications within the applicable
individual free API allowances, mixing with weather, calendar and other
content, a dedicated application ID, visible attribution wherever results
appear and temporary caching subject to HTTP headers and storage rules.
HERE identified restrictions or exclusions for asset tracking, fleet
optimization, driver hazard alerts, telematics, AI/ML training on outputs
and vehicle control. Keep all of these out of scope.

Glass Onion is limited to private pre-trip estimates between predetermined
locations, comparisons with familiar routes and departure guidance. It
does not track people or vehicles, monitor driving, manage a fleet, direct
vehicle controls or issue driver safety alerts. Independent weather warnings
remain separate. The [Base Plan restrictions](https://www.here.com/get-started/pricing/base-plan-restrictions)
define assets broadly enough to include a person and discuss route
calculation and optimization. Verify that fixed household comparisons fall
within the applicable plan before use. Verify the dedicated ID privately
and reassess any separate client or future application. Local caps are
safety limits, not evidence of an entitlement or zero charges.

### Application requirements

- **Visible source.** Apply the [HERE Platform Terms](https://legal.here.com/us-en/terms/here-platform-terms)
  sections 6.4 and 13 and applicable brand guidance. Distinguish the source
  of route times, comparisons, recommendations and derived reminders from
  weather or calendar content. Include a readable HERE credit beside results
  in the strip, feature, personal region, expanded and focused views, and
  any operator output. Keep marks and copyright notices intact. Confirm
  required wording, year, ownership statement, links and any logo treatment
  for text-only use. No precise format was established by the reply.
  Check [supplier terms and notices](https://legal.here.com/us-en/terms/general-content-supplier-terms-and-notices)
  for the actual products and territory. Provide applicable end-user terms,
  notices and conspicuous links, including inline credits where required.
  A legal page alone cannot satisfy the visible credit requirement.
- **Private inputs.** Keep independently supplied locations and preferences
  only with appropriate permission and minimum retention. Document source,
  rights and deletion for each point. Treat HERE geocodes, snapped access
  points and derived waypoints as provider results even after transcription.
  Require separate durable-use rights or replace with independently sourced
  inputs. Track expiry across old configuration generations, exports and
  backups. The paired installer now checks the application's
  private schema and declarations before atomic selection. Operators must
  still establish actual rights and retire obsolete generations.
- **Transient results.** The Platform Terms' general outside-platform limit
  of 30 days, subject to exceptions, is not permission to keep results for
  that long. The Location Services provision on prefetch, storage and caching
  additionally requires explicit header permission. Apply the strictest
  applicable rule to derived summaries too. Follow [HTTP caching semantics](https://www.rfc-editor.org/rfc/rfc9111.html).
  Honor no-store, require validation before reuse for no-cache, and never
  share private responses through a shared cache. Account for Date, Age,
  transit time, max-age, applicable s-maxage and Expires. Without clear
  permission or with conflicting metadata, disallow reuse. Use the earliest
  deadline across comparisons and local policies. Never restart freshness
  on a browser read. Withdraw and purge expired results on all layers,
  including during outages, focus, suppression and background operation.
- **Phase 6 compatibility.** Glass Onion 25b6dd0 owns aliases, validation,
  consent, HTTP lifetime calculation, display withdrawal and attribution.
  Abbey pins the five application modules by aggregate digest and requires
  a versioned wrapper plus separately approved whole-bundle digest.
  The outer grant binds exact files, release, units and invocation. The inner
  grant binds canonical content and purpose. Neither layer creates consent.
  Dormant reads expose approved aliases without transport. Routine polling
  uses the application factory. Commissioning enforces the shortest local
  and provider deadline across all legs with wall and monotonic checks.
  Emit credited output only within the deadline. No route archive, proxy
  cache or ledger storage of results. A terminal cannot retract printed text.
- **Acquisition.** The gated wrapper can start independent polling threads
  with live transport. No additional daemon is needed. The code does not
  establish permission to prefetch, particularly before a display window,
  without a viewer or for a future trip. Resolve the planned request pattern
  before enabling it. A user-requested forecast for immediate review differs
  from filling a cache for later use. Neither a refresh interval nor an API
  allowance grants prefetch rights. Keep browser GETs read-only and require
  explicit authority for commissioning and separate approval for routine use.

## Address-first configuration

Phase 6B implements this design offline in the application. The companion
wrapper uses the six-module contract with product accounting. The legacy probe refuses address work. Use the protected staged commissioner. Preserve
the one-shot cap and one ledger. Review [operator boundaries](../runbooks/glass-onion-commute.md#commissioning-review-hold)
before any live grant. The following design records the transition from
the Phase 6 baseline. Ordinary street addresses
are the primary private input. No commuter should have to gather GPS points.
Phase 1 reported exact matches at all four locations. That evidence establishes
feasibility only. Do not import the old coordinates. The Phase 6 service has
no address resolver and currently requires explicit access pairs.

- Keep original user text in protected versioned configuration independent
  of disposable geocoder output. Offer independently supplied coordinates
  as an advanced option, with optional separate road entrance and shaping.
  Preserve the location ID across edits. Require confirmation for ambiguous
  matches, changed locality, entrance or substituted destinations.
- The application should resolve through a replaceable server-side geocoder,
  prefer verified road access and record provenance, permitted purpose,
  original acquisition and strict expiry separately. Confirm geocoding rights,
  supplier notices and header policy independently of routing. No persistence
  without explicit permission, including copies in old generations or backups.
- Deduplicate identical active demand. Reuse only within permission, invalidate
  on edit and resolve again on authorized demand after expiry. Avoid resolving
  at every traffic refresh. If reuse is forbidden and just-in-time resolution
  is unaffordable or unauthorized, withhold guidance and explain the limitation.
- Reserve each geocode, search, retry and failure atomically before dispatch.
  Maintain distinct product metering within shared protective ceilings and
  cooldowns. Never use dashboard reads as an acquisition trigger.
- Future Settings editing needs authenticated, separately authorized private
  writes, validation and revocation of prior grants. Keep addresses and
  coordinates out of public snapshots, browser persistence, logs and Git.
  Abbey should package and validate the reviewed successor contract only
  after fictional tests for edits, expiry, access review and budget exhaustion.

## Appliance-only commissioning

The appliance owns the single accounting history. Rocky coordinates the
strict playbook and supervised administrative console. Ubuntu Dev uses
fictional transports and disposable databases. Live HTTP transport requires
the locked service identity, fixed systemd credential mount and appliance
ledger. The default API remains inert. No new socket or permanent worker.

A single collected transient unit accepts a bounded private envelope and
separate purpose-specific consents. A root-only marker guards initialization,
SQLite records the dated reconciliation and unique session claims, and the
application reserves each exchange. Reboot or rollback never grants credit.
An interrupted or replayed grant cannot reconstruct in-memory positions.
The session claims contain only random identifiers and times. Keep offline
backups protected and reconcile externally after any recovery.

Use the [private commissioning procedure](../runbooks/glass-onion-commute.md#staged-private-validation).
A real operator must still verify terms, operator terminal behavior, header
coverage, supported entrance selection and physical dashboard attribution.

### Validated private replacement

The operator serializes installs and captures both runtime validations as
the service identity. Canonical fingerprints ignore JSON layout and object
key ordering but preserve array order. An equal candidate is discarded
without changing current, grants, ledger or service. A different candidate
requires inactive service and no gate before atomic promotion. Invalid
current data fails closed. Keep both generations for protected recovery.
The pinned application accepts surface junctions as address variants.
Only retained rollback may select the old Phase 7 module set.

## Private calendar reader

[Calendar installation and recovery](../runbooks/glass-onion-calendar.md)
is prepared for the appliance, pending approval. A small Python process
can poll a single calendar locally without a database, a new TCP listener
or another host. Verify the provisional 160 MiB cap during commissioning.
The locked identity reads systemd credentials copied into a private runtime
home. A socket-activated systemd proxy bridges the private snapshot socket
to a www-data-only socket. nginx exposes only a same-origin marked GET
on the existing loopback dashboard. Browser headers are defense in depth,
not authentication against local OS users. Keep this a dedicated trusted
kiosk and never forward the endpoint externally. Calendar has no startup
dependency from weather, commute, display or the dashboard.
