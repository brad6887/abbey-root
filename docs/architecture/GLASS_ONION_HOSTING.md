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
  or additional framework on the target. The kiosk remains separate work.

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
check. The application remains responsible for CAP semantics, retained
warnings and freshness. A missing or blocked relay means unverified,
never a confirmed all-clear.

One lock serializes upstream refreshes. A persisted deadline under
/var/lib/glass-onion-nws survives restarts without saving coordinates or
bodies. The minimum interval is 60 seconds. Retry-After, shared max-age,
max-age and Expires may extend it. Age includes upstream age, Date and
local residence. Private, no-store and no-cache successes are not reused.
If reuse is forbidden or the point changes before the next eligible fetch,
clients get 429 with retry timing. Service errors retain failure status or
become 502/503. A previous success never substitutes for a failed refresh.
Keep the system clock synchronized. Inspect service status, clock and
the deadline if throttling persists after restart.

## Capacity and remaining checks

Budget roughly 1 MiB for three releases at the reviewed build size plus
package space, transfer and staging. Allow tens of MiB for local services
and a larger allowance for browser rendering. The relay caps response
bodies at 2 MB, tasks at 32 and service memory at 128 MiB. The [first deployment record](../session-updates/2026-12-25-glass-onion-first-production.md)
includes measured usage and listener checks. Validate restart behavior at
the next approved reboot. Kiosk recovery remains separate work.
