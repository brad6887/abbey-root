# Glass Onion display management

**Glass Onion only. Hardware policy installed and verified after reboot. Sandbox correction accepted. Scheduling active following overnight acceptance.** See [hardware access](#hardware-access) before [deployment review](../runbooks/glass-onion-display.md).
Only display_targets opts in. No dependence on Firefox, a controller,
a new listener or an Internet solar service. System sleep remains disabled.

## Daily policy

[Role defaults](../../ansible/roles/portal_display/defaults/main.yml) own the
schedule. Override the complete display_policy map in inventory. Values
are physical brightness steps. The clock uses America/Chicago.

| Anchor | VCP 10 |
| --- | ---: |
| 05:00 | 20 |
| Sunrise | 40 |
| Sunrise + 60 min | 65 |
| Sunset − 60 min | 65 |
| Sunset − 30 min | 60 |
| Sunset | 45 |
| Sunset + 60 min | 25 |
| 21:00 | 15 |
| 22:00 until 05:00 | Mutter off |

Interpolate linearly to whole hardware steps. Hold daytime brightness
until twice the pre-sunset offset before sunset. Hold the final evening
level until sleep. Fixed points win. Accept solar points in strictly
increasing order between wake and evening. Late summer therefore ramps
directly to 15 when sunset plus one hour crosses 21:00.

Use the portal validator on the active release location.json each cycle.
The [NOAA fractional-year method](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)
uses noon, leap-year length, equation of time, declination, a 90.833 degree
zenith and the date's noon UTC offset. The default overnight interval
covers both DST changes. Compare five local 2026 dates against Astral 3.2
at zero elevation with a five-minute tolerance. Astral is only a source
of expected test values. Invalid coordinates or impossible solar events
select the configurable 07:00 and 18:00 fallback.

## Execution boundaries

A system timer requests a standard-library Python oneshot after three
seconds and approximately every minute. Root owns the policy, volatile
state and serialization lock. Recompute after clock changes. Overrides use
boot time and clear on reboot. Priority is verified warning, temporary
request, then schedule. Disable the timer for recovery. Future calendar,
vacation, presence and ambient light inputs belong before override
resolution. Future touch or Clyde requests need a bounded authorization
interface. Never expose the privileged CLI to browser content.

The coordinator checks seat0's active local Wayland user session and
dynamically resolved kiosk UID again before each bus operation. busctl
drops to that UID and private group on its own runtime bus. Mutter
PowerSaveMode 3 sleeps the display. Mode 0 wakes it with a four-second
link delay before DDC. The retained physical level may briefly appear.
No user session fallback. Missing D-Bus or inactive kiosk retries next tick.

### Session isolation

The original ProtectHome=yes hid /run/user, including the kiosk bus.
Provision resolves the numeric UID on the target and renders ProtectHome=tmpfs
with a single optional read-only bind of /run/user/<uid>/bus. The enable
preflight rejects a missing or stale unit binding. Reprovision while disarmed
if the account is recreated with a different UID. Each oneshot builds a new
namespace, so a missing or replaced socket is reconsidered on the next tick.
No user runtime tree or home directory is shared. NoNewPrivileges and the
other hardening settings remain. A read-only mount still allows socket
messages. The identity check and credential drop constrain those messages.

## Hardware access

### Before the supervised reboot on December 25, 2026

Read-only inspection found eight character devices owned by root:i2c,
mode 0660. Neither bcooke nor glass-kiosk belongs to i2c. The active local
session belonged to glass-kiosk. Device indices below describe this boot
only. They are not selection parameters.

| Nodes under /dev | Named seat grant | glass-kiosk effective | bcooke effective during kiosk session |
| --- | --- | --- | --- |
| i2c-0, i2c-1, i2c-2 | None | Neither read nor write | Neither read nor write |
| i2c-3, i2c-4, i2c-5, i2c-6, i2c-7 | glass-kiosk rw | Read and write | Neither read nor write |

The LG DDC link resolved to i2c-6. The other four granted nodes also
provide raw bus access. This is broader than monitor brightness. getfacl
and Python os.access under each identity established these results without
opening devices. The shell builtin also confirmed kiosk write access on
the monitor bus. The installed external test program resolves to the Cargo
coreutils implementation. The former role's negated external test probes
reported denial on every node, including all five grants. The discrepancy
was observed on this system. Its root cause has not been attributed to
other versions or implementations.

### Enablement guard

In check mode and real enablement, Rocky supplies the reviewed
[probe](../../ansible/roles/portal_display/files/check_i2c.py) directly over
stdin to isolated Python via runuser. It verifies the kiosk's real, effective
and saved UID and GID and compares its full group set with the account
database. It inventories every I2C character node and requires one distinct
device number per name matching sysfs. Inventory, inode and change times
must remain stable through the check.

Linux access(2) checks read and write separately against the actual identity,
including named ACLs. The probe retains errno and accepts only EACCES as
denial after successful metadata checks. It never opens a device. Status 1
reports a grant and 2 indicates inconclusive validation. Ansible requires
zero, the exact denial summary and empty stderr. Unexpected exit, missing
interpreter, inconsistent topology or an ambiguous result blocks arming.
The isolated command run on the physical target returned 1 for all five
read/write grants before reboot. After reboot all eight nodes lacked named
grants and both desktop identities failed every read and write probe.
The enable guard passed. Stage 3 was disarmed after the sandbox failure.

This checks a point in time, not already open handles or future ACL changes.
Repeat it after boot, adapter recreation and seat changes. A failed repeat
enable does not stop a previously running timer. Disarm it explicitly.

### Installed device policy

The installed [ddcutil rules](https://www.ddcutil.com/i2c_permissions/)
in 60-ddcutil-i2c.rules tag graphics I2C devices for active-seat access.
The installed [udev rule](https://www.freedesktop.org/software/systemd/man/latest/udev.html)
72-abbey-display.rules removes uaccess on i2c-dev nodes named i2c-N with
a graphics ancestor class matching 0x03*, before 73-seat-late.rules
processes grants. This currently targets the five nodes in the second row,
including any future matching adapters. It leaves the first row and DRM card
access alone. It removes no explicit group memberships or independent ACLs.

Expected after clean device initialization: neither desktop user gets raw
graphics I2C access solely by taking the seat. With vendor defaults an
active bcooke desktop could receive that access. With the proposed rule,
unprivileged desktop ddcutil and other direct DDC clients may lose it.
Administrator sudo-based ddcutil should remain available because root
access, sudoers and group policy are unchanged. This has not been tested
under the proposed rule. Other active local users are equally affected.
Root and any i2c members retain their existing permissions.

The system coordinator runs as root. The proposed locked, non-login
abbey-ddc system account has no created home, supplementary groups or
persistent i2c membership. Only the spawned ddcutil process runs with
i2c as primary group, cleared supplementary groups and a temporary home.
That group can access **all eight** current nodes during execution. The
fixed command path and monitor checks limit intended operations, not the
kernel-level reach of a compromised helper. Firefox never receives this
group. The separate Mutter child uses the kiosk identity.

Provisioning does not trigger device changes. Old grants can persist.
A reboot or adapter recreation should apply the new rule. HDMI reconnection
alone may reuse a node. Recheck after each event and seat switch. See
[verification and rollback](../runbooks/glass-onion-display.md#permission-verification).

### Helper isolation decision

Use the proposed seat restriction only on Glass Onion. Keep the existing
short-lived group model for review. It restricts what the coordinator
requests but cannot constrain a compromised process to the selected bus.
The kiosk has no helper socket, sudo delegation or argument channel.
Root supplies the installed policy, isolated Python import paths and fixed
absolute executable. ddcutil receives a clean environment and temporary
home. The command is an argument array, not a shell. Selection comes from
kernel DRM data, not desktop XML, browser inputs or a user-provided path.
The active release location affects time and warning eligibility only.
Existing binaries, validator, active location and their resolved parents
were checked for kiosk write access. Recheck the proposed files once
installed. Physical EDID spoofing and unplug between checks and device
open remain possible.

A static allowlist can point at the wrong adapter after renumbering.
A narrower option on this systemd 259, cgroup v2 host is a new transient
worker per operation with [DevicePolicy=closed and DeviceAllow](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
for the freshly validated character node, plus normal Unix permissions.
Revalidate the mapping inside that boundary. Require proof of kernel
filtering and a negative test on a second bus. Fail closed on missing
filter support, re-enumeration or identity drift and rediscover next cycle.
Never fall back silently to unrestricted group access. Reboot would
discard transient state. This requires new unit orchestration, timeout
and cleanup logic, testing ddcutil discovery inside the filter and proving
that other hardware is inaccessible. Defer that design for explicit review.
Restricting only the monitor's seat tag would leave other kiosk grants.

## Hardware operations

Check for exactly one connected HDMI-A-1 display with valid base EDID
checksum, GSM, LG FHD and product code 23767. Resolve the DRM ddc link
on every evaluation and recheck before each access. No serial logging.
Only a bounded ddcutil subprocess gets the I2C group under a locked
non-login identity with temporary home. Use fixed getvcp and setvcp
commands, validated bus digits and brightness exclusively. Read before
writing, skip equal values, verify after writing and never write asleep.
Individual hardware subprocesses have six-second timeouts. Failure backoff
is 60, 120, 240 then 300 seconds. Power precedes DDC. The system unit has
a 55-second limit. Only changes of control or provider status and operator
actions normally produce messages.

## Warning wake

Consume the existing [loopback point relay](GLASS_ONION_HOSTING.md#alert-relay-contract).
Check the connected server socket against the systemd main PID before
sending coordinates. Reuse canonical encoding, upstream gate, age and retry
policy. No external fallback, redirects, UI drills or browser storage.

Require the relay marker, HTTP 200, Age at most 120 seconds and a complete
collection with a non-regressing change time no later than acquisition.
An unchanged collection can survive many refreshes. See the
[three clocks](GLASS_ONION_HOSTING.md#three-clocks-for-active-alerts).
Require
actual public CAP messages. Match exact Tornado Warning, Tornado Emergency,
Severe Thunderstorm Warning, Flash Flood Warning, Flash Flood Emergency
or configured additional warning names. A tornado emergency inside a
Tornado Warning already qualifies. Leave UI classification to the app.
Honor replacement and cancellation references. Require effective time,
use the earlier of end and expiry and hold the latest qualifying deadline.

A valid empty snapshot releases the override. Failures are unverified.
Hold an already delivered warning through its last verified deadline,
even if cancellation is missed. Do not start a warning from an unavailable
feed. A changed valid point invalidates the previous area. Conservative
freshness checks may exclude slow feeds. Polling and hardware add latency.
**Glass Onion supplements official emergency notifications. Never rely on
it as the only warning mechanism.**


### Shared relay timing and diagnosis

See [shared acquisition](GLASS_ONION_HOSTING.md#shared-alert-acquisition-review).
A successful display read reports local state, with the original acquisition,
Age origin and update time. No tick resets those clocks. Limit decisions
to the earlier of the 120-second HTTP origin bound
and one poll plus five seconds from receipt (longer only when the original
response remains explicitly reusable). A new wake requires delivery before
the reusable deadline or, for immediate non-reusable events, within eight
seconds of receipt, shortened by any earlier positive expiry. The active
CAP expiration always wins. Reject late new wakes and stale or malformed
state. An already delivered warning can keep an awake display awake during
a failure. The next complete cancellation or expiry releases the hold.

The timer wants abbey-display.path. It stops with the timer via PartOf.
Both the path and service require the existing enablement gate. A changed
event set, refreshed active browser alert or recovery causes the relay to
close an empty notice file in its existing private state directory. The
watcher requests the same serialized controller evaluation. The marker is
only a hint. It supplies no command, identity, brightness or weather data.
Always verify the relay again. The path has no independent upstream loop,
new listener, sudo rule or hardware access. The timer still handles normal
scheduling and acquisition if Firefox is absent. A path run can shift the
next timer evaluation. Concurrent changes can coalesce. Verify actual
dispatch latency and watcher health before relying on this mechanism.

The sandbox permits loopback IPv4 and leaves the relay process descriptors
and TCP socket table visible for peer validation. The controller compares
UTC instants against wall time after receipt. Clock skew, future timestamps
or a regressing collection timestamp can invalidate a response even with a valid Age.
The last verified warning deadline and normal schedule logic remain separate
from the latest provider error. No secondary upstream acquisition path.


### Post-activation acceptance

After the sandbox correction, hardware succeeded in ten consecutive
scheduled runs. None verified a weather snapshot. After deploying
[shared acquisition](GLASS_ONION_HOSTING.md#shared-alert-acquisition-review),
22 supervised evaluations verified both weather and hardware. Automatic
sleep and wake passed physical review. Critical wake remains untested. Track
verified observation time separately from the current evaluation time.
A healthy process, critical=false or dashboard HTTP 200 cannot establish
that the display warning consumer received a usable collection.
