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

### Future display policy

Keep the [planned display schedule](../planning/BACKLOG.md#infrastructure)
separate from browser supervision. The operator previously verified DDC/CI
brightness reads and writes and a 15-second Mutter PowerSaveMode cycle
(3 off, 0 awake) without loss of orientation or a signal warning. Those
tests predate this work. The proposed
[display controller](GLASS_ONION_DISPLAY.md) runs independently of Firefox.
It consumes the same local point relay and release location. No application
change, new listener or upstream client is required. Display automation
remains undeployed pending access validation and physical acceptance.
