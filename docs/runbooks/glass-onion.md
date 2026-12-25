# Glass Onion deployment and recovery

Each deployment needs explicit approval. Keep local console recovery
available. The [initial installation](../session-updates/2026-12-25-glass-onion-first-production.md)
is complete. For application updates, use status and the candidate steps
below. Reserve provisioning for new installations or approved hosting changes.
Do not change Wi-Fi, DNS, sudo, kiosk settings
or general fleet enrollment as part of this procedure.

For the separately authorized graphical session see the [kiosk runbook](glass-onion-kiosk.md).

## Ownership and release contract

Glass Onion owns React, the lockfile, launcher, tests, version and runtime
location schema. Abbey Root owns the [portal role](../../ansible/roles/portal/),
[play](../../ansible/playbooks/portal.yml), transfer, service units, relay and
health gates. See the [host reference](../reference/GLASS_ONION.md) and the
application's docs/architecture/NWS_ALERTS.md. Review changes to the asset
allowlist, location schema or API contract before admitting another release.
Only retain revisions compatible with the same relay contract.

The first candidate uses the application's actual prerelease version.
Record the full approved revision and expected archive digest independently
in the release review. A checksum sent beside an archive alone cannot
authenticate it. Keep verified artifacts off Git and retain recovery copies
for the last three deployments.

## Prepare on Ubuntu Dev

Use the approved Abbey revision and a clean application checkout. Require
Node via nvm, project browser binaries and libraries, Python 3.12+, npm
registry access and free loopback port 4173. The development preview on
5173 may stay running at the same revision. Check available memory first.
Run only one build at a time. Do not run other browser suites concurrently.

~~~bash
cd /home/bcooke/git/abbey-root
free -h
rev=094ab6603578bd4f2efb1fb4227065696d0be457
rid=0.1.0-dev-$rev
mkdir -p -m 700 ~/portal-artifacts
bash scripts/portal/build "$rev" ~/portal-artifacts
(cd ~/portal-artifacts && sha256sum -c "$rid.sha256")
~~~

The builder exports HEAD into a private temporary directory. It runs npm ci,
type checking, lint, unit tests, Chromium and Firefox with one worker, and
the production build. It borrows the application browser installation.
Packaged files are index.html, fingerprinted JS and CSS, location.json and
a canonical release.json with version, revision, release ID and SHA-256 per
runtime file. ZIP entries use fixed timestamps. Existing archives are never
replaced. For a repeat build use a new private output directory outside git
and compare before transferring. Stop on digest drift.

## Retrieve on Rocky

Require a clean reviewed controller checkout, normal inventory Vault access,
strict known keys for both hosts and the existing Rocky to Ubuntu Dev SSH
path. Verify identities out of band on any host-key error. There is no
target Git checkout, GitHub credential or Ubuntu Dev to portal trust.

~~~bash
cd /home/bcooke/git/abbey-root
rev=094ab6603578bd4f2efb1fb4227065696d0be457
rid=0.1.0-dev-$rev
sha=8ad6174f460c4e2e67425dd91824cb134715f90d8e44e6bcf392ba24e1c4b09a
bash scripts/portal/retrieve "$rid" "$rev" "$sha"
python3 -B ansible/roles/portal/files/release.py verify \
  ~/portal-artifacts/"$rid.zip" "$rid" "$rev" "$sha"
~~~

The digest above identifies the first production release. Reconfirm it against the
approved release before use. Retrieval verifies before linking the private
controller copy. The deployment verifies again on Rocky and the target.

## First installation and activation on Rocky

Use Bash in the same shell. Stop at each failure. Confirm target, proposed
revision, prior validated ID and rollback choices before authorizing mutation.
Check mode inspects preconditions and the controller artifact where relevant.
First-install provision preview stops at preflight until the managed
activation tool exists. Existing installations also preview file drift,
runtime permissions and each service action. Check mode skips package
operations, daemon reload, candidate execution, listener waits, upload and
activation. Verify package availability separately. A preview cannot prove
that nginx will accept the candidate or that the processes will start.

~~~bash
cd /home/bcooke/git/abbey-root/ansible
export ANSIBLE_HOST_KEY_CHECKING=True
portal=(ansible-playbook playbooks/portal.yml --limit glass-onion)
candidate=(-e portal_action=deploy -e "portal_release=$rid" \
  -e "portal_revision=$rev" -e "portal_sha256=$sha")
ansible-playbook playbooks/portal.yml --list-hosts
"${portal[@]}" -e portal_action=status
"${portal[@]}" -e portal_action=provision --check
~~~

Confirm the target has a suitable nginx package candidate and CA bundle,
Python 3, systemd, runuser, ss and www-data. Confirm no competing web server,
vendor overrides or port ownership. Ensure traditional sudo and normal Vault
escalation work. Core 2.16.16 completed this workflow with managed Python 3.14.4.
The combination remains outside the supported range.
After explicit approval, run each line separately.

~~~bash
"${portal[@]}" -e portal_action=provision
ansible glass-onion -b -m command -a 'systemctl is-enabled nginx.service'
ansible glass-onion -b -m command -a 'systemctl is-active glass-onion glass-onion-nws'
ansible glass-onion -m command -a 'ss -Hlnt'
"${portal[@]}" "${candidate[@]}" --check
"${portal[@]}" "${candidate[@]}"
"${portal[@]}" -e portal_action=status
~~~

Expect the vendor unit to report masked with a nonzero exit. Stop if it
is enabled or running. Expect exactly two new listeners on 127.0.0.1 ports
8080 and 18080 and none on 80 or 443. Verify again after an authorized reboot.
Provisioning masks the vendor service before apt, denies package service
starts with policy code 101 and never loads default sites. Leave the mask
in place. The dedicated www-data unit tests its own configuration before
startup or reload. It uses one worker, immutable asset caching and no-store
HTML and JSON. The initial unactivated site has no dashboard to serve.
A release switch needs no service reload.

## Acceptance and outages

The local activation gate checks nginx syntax, listeners, MIME types and
exact bytes for the page, metadata, runtime config and referenced assets.
A deliberately invalid point must reach the healthy relay and return 400.
No external request is needed. Repeating the release checks serving health
without switching. Refresh the browser after a switch since existing tabs
retain loaded code.

For physical acceptance open http://127.0.0.1:8080/ in Firefox on the
portal itself. Close only the temporary preview tunnels, reload and confirm
the dashboard, live clock, local forecast and Weather Alerts check time.
Browser preferences are separate from the development origin. If a second
client hits the shared request gate, allow the next automatic check before
diagnosing an outage. An unverified check never confirms zero alerts.

For Mac review use an already authorized SSH path. Substitute the Rocky
alias and target from inventory if these change. The target key must already
be trusted. Keep the development tunnel on 5173 separate.

~~~bash
ssh -N -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes \
  -J rocky-ansible01 -L 127.0.0.1:18081:127.0.0.1:8080 bcooke@192.168.1.242
~~~

Open http://127.0.0.1:18081/ in Chromium and Firefox. Confirm the release
ID at /release.json, dashboard rendering, location and Weather Alerts
status. Check a normal in-app refresh without rapid polling. External
requests made directly by the browser use the reviewing computer's network.
Test offline restart, connectivity recovery
and kiosk behavior separately. A failed external forecast or alert feed
alone is not grounds for rollback. Glass Onion supplements official warnings
and must never be the sole notification mechanism.

## Rollback and interruption

Use the exact retained identifier from status. In the same Rocky shell run

~~~bash
read -r -p 'Retained release ID: ' previous
"${portal[@]}" -e portal_action=rollback -e "portal_release=$previous" --check
"${portal[@]}" -e portal_action=rollback -e "portal_release=$previous"
"${portal[@]}" -e portal_action=status
~~~

Under /srv/glass-onion the root-owned releases directory is read-only to
nginx. A lock serializes activation. An atomic current symlink selects the
assets and location together. The relay rereads the active point per request.
History commits after successful checks. Only the current and two previous
validated releases are retained. Failed checks restore the preceding link
or remove current on first failure. A damaged retained release fails
verification. Quarantine damaged or abandoned files only after operator
review. Never delete current, history or a retained rollback directory.

After an interrupted switch inspect current, .history and service logs.
If current disagrees with the last validated ID, first confirm history
is intact. Use the following to restore that ID. With no history this
removes the unconfirmed first activation.

~~~bash
"${portal[@]}" -e portal_action=recover --check
"${portal[@]}" -e portal_action=recover
"${portal[@]}" -e portal_action=status
~~~

A stopped transfer may leave a private upload, .stage- directory or an
unreferenced candidate. Compare manifests and check for running operations
before manual cleanup. Identical complete candidates can be reused. If
service health itself is broken, repair the approved hosting revision and
repeat status. Application rollback does not downgrade nginx or systemd units.

## Isolated verification

Run python3 -B tests/test-portal.py for deterministic release and relay
tests and python3 -B tests/test-alert-sharing.py for multi-reader timing.
On Ubuntu Dev select the application's pinned Node through nvm.
Pass a disposable nginx binary, its mime.types, the ZIP and approved SHA
to python3 -B tests/portal-http.py. This uses ephemeral loopback ports,
a mocked upstream and one browser at a time. On Rocky after retrieval use
ANSIBLE_HOST_KEY_CHECKING=True python3 tests/portal-controller.py with
the release ID, revision and digest as positional arguments. It redirects
tasks to a local temporary fixture, disables provisioning and replaces only
the host health gate. Run python3 tests/test-enrollment.py separately.


Run `python3 -B tests/portal-provision.py` on Rocky in an isolated copy.
It substitutes package, validation and service operations while exercising
real file tasks. On Ubuntu Dev run `bash tests/portal-runtime.sh BIN MIME`
with absolute paths to an extracted nginx executable and mime.types.
It requires sudo for a disposable systemd unit and checks PID, worker,
loopback response and directory recreation without installing packages.

## Shared alert acquisition acceptance

Future procedure only. Require reviewed passing fixtures and explicit
authorization. Keep the display timer disabled with the gate absent.
Record the known-good Abbey revision, runtime hashes, current release and
portal health. Preserve the production deadline file. Do not clear it to
force a refresh. On Rocky use the strict, single-host portal commands
above for status, provision preview and approved provisioning only.
For the upgrade from 84a393e expect both dedicated restarts. The relay
and parser change, and the nginx unit gains RuntimeDirectoryMode=0750.
Obtain approval for both. Stop on extra drift. See the
[restart matrix](../architecture/GLASS_ONION_HOSTING.md#runtime-ownership-and-convergence)
for later runs. Check `stat -c '%U:%G:%a' /run/glass-onion` returns
`www-data:www-data:750` and compare both MainPID values before and after
repeat provisioning. Require zero repeat changes and unchanged PIDs.
Confirm directory recreation again after the next authorized reboot.
This upgrade requires no frontend release. Confirm loopback listeners, HTTP
200, browser rendering and recovery after the saved gate opens.

Then use the [display operations guide](glass-onion-display.md) to preview
and provision the matching consumer while disarmed. Confirm alert_state.py
is installed before the display role. A mixed-version display must stay
disarmed. Check the timer dependency, gated path and empty notice location.
Do not touch the marker to force a production event. Check installed hashes
and repeat convergence. With separate activation approval capture ten
consecutive samples and an extended window spanning several refreshes.
Compare both consumers' acquisition source, age, retry and success times
with the service journal. Check in-browser alert freshness without
forcing refresh. No independent endpoint polling or live simulations.
Reject persistent unavailability, warning regression or unsafe reuse.
Do not test display sleep while alert status is uncertain.

Read sanitized transitions in the relay journal. acquired indicates a
new upstream success, shared a permitted browser hit, decision the reduced
local output. local-gate or expired means no usable response at this
instant. upstream-limit means a real upstream 429. cached-error reports a
previous failure, never a cached success. Compare invalid-response,
connection-failed and upstream-error separately. Log lines are sampled,
so use observer timestamps for per-cycle counts. Expected NWS latency is
one acquisition period plus network and dispatch time when healthy.
Longer gate deadlines, missed signals, outages or cold starts break that
target. Require separate supervised acceptance before unattended sleep.

### Diagnosing invalid alert responses

For the timestamp correction, keep scheduling disarmed and deploy the
approved parser and relay before the display reader. Expect only the
relay restart for these files. Confirm repeat convergence and keep the
saved acquisition deadline. Wait for natural browser cycles. Compare
the sanitized relay journal with bounded decision reads inside an existing
gate. Check several cycles across an unchanged collection older than
three minutes. Never force an acquisition to obtain a success.

The diagnostic reason accompanies invalid-response and cached-error
when available. The journal samples source, HTTP status and reason
changes per consumer and repeats unchanged results after 900 seconds.
Read acquisition metrics separately from current Age and retry seconds.

- collection-timestamp, collection-future and collection-regression
  indicate missing or malformed change time, clock lead or reversed order.
- collection-structure covers a broken envelope, feature shape or next page.
  cap-classification and invalid-cap identify invalid classification or
  message fields. malformed-response covers decoding, media and size.
- http-freshness indicates invalid HTTP timing or exhausted response life.
  local-io warrants checking the gate state directory. Check upstream-error,
  connection-failed, upstream-limit and local-gate separately.
- http_age_s and change_lag_s are measured at acquisition. ttl_s is the
  selected shared or ordinary max-age, or unset. policy lists recognized
  storage restrictions. reuse_s is the header-derived budget then, before
  internal caps. None of these alone authorizes replay or a wake.

Keep monitoring disabled on unexplained failures. Capture only the
category and timing summary. Never record payloads, URLs or raw headers.

On failure disarm through the display playbook. Confirm the path stopped
and both path and service are inactive. With rollback approval use
an isolated controller checkout of the recorded compatible Abbey revision
to reprovision both roles, verify hashes and repeat service health checks.
The older role will not remove newly introduced files. During approved
rollback preserve the reviewed alert_state.py and abbey-display.path outside
their install paths after checking ownership and hashes. Reload systemd
definitions and verify the old timer no longer wants the path. Never clear
the saved acquisition deadline. Leave scheduling disabled. Application symlink rollback does not restore
the hosting relay or display software. Do not alter user data or archives.
