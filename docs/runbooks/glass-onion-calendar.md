# Glass Onion calendar reader

[Production installation](../session-updates/2026-12-27-calendar-deployment.md#production-activation)
was separately authorized before the December 28 traffic observation.
The reader and proxy are enabled. Use status for inspection. Do not repeat
initial delivery to check health. The first installation uses the approved
dedicated reader key on both hosts. Coordinate revocation with development
and prefer a separate production key at rotation.
Use [portal recovery and deployment](glass-onion.md) for the matching
dashboard and nginx changes. Do not alter commute, kiosk or display units.

## Release preparation

Glass Onion owns the reader, timing, normalization, masking and dashboard.
Abbey Root owns installation, secrets, proxy, health and recovery. On
Ubuntu Dev export only the two files from the reviewed application commit.
Run from the Glass Onion checkout.

~~~bash
set -eu
rev=2c7ff16907880ade32817acc069c69f8036262d0
out="$HOME/portal-artifacts/calendar-$rev"
mkdir -p "$out"
for f in service.py requirements.txt; do
    git show "$rev:household_calendar/$f" > "$out/$f"
done
sha256sum "$out"/*
~~~

On Rocky set the same rev and out. Create the directory and retrieve only
those two files through the existing strict SSH path to Ubuntu Dev. Compare
SHA-256 with the [release allowlist](../../ansible/roles/portal_calendar/vars/main.yml).
Never retrieve a development config directory. Confirm both repositories
are synchronized with GitHub and the controller checkout is current and save prior release and generation
names privately. Confirm Python venv support, outbound package access,
compatible wheels, systemd socket proxy and resource headroom. The reader
pins google-auth. Transitive wheels resolve at install time. Preserve the
previous environment for rollback.

## Controlled installation on Rocky

Run from the Abbey Root ansible directory with normal inventory Vault access.
Use only the approved host keys. Run status and check mode before each
change, review predictions and repeat successful operations for idempotency.

~~~bash
export ANSIBLE_HOST_KEY_CHECKING=True
calendar() {
    local operation="$1"
    shift
    ansible-playbook playbooks/calendar.yml --limit glass-onion -e "calendar_action=$operation" "$@"
}
calendar status
calendar provision --check
calendar provision
calendar deploy -e "calendar_revision=$rev" --check
calendar deploy -e "calendar_revision=$rev"
~~~

Provision only on a verified appliance with no conflicting user, paths or
units. It installs disabled supervision. Stop an existing reader before
maintenance. Deploy never replaces existing version files. Check mode
checks controller bytes but skips dependency creation and selection.
Live installation validates target hashes and the isolated interpreter
before linking current. Reject drift and investigate without overwriting.

## Credentials and startup

Require a dedicated reader share on the single secondary calendar, Calendar
API enabled and only the read-only events scope. Under separate authorization
have an administrator deliver a dedicated production key and the matching
ID via authenticated strict SSH stdin into a **new** root-only directory
under /etc/glass-calendar named gen-YYYYMMDD-NN. Use root umask 077,
directory mode 0700 and separate root-owned regular single-link files
reader.json and calendar-id mode 0600. Use exclusive creation and no shell
tracing, logs, Ansible secret variables or command-line values. Verify
ownership and mode without printing contents. No automatic key transfer.

~~~bash
calendar configure -e "calendar_generation=$generation" --check
calendar configure -e "calendar_generation=$generation"
calendar start --check
calendar start
calendar status
~~~

Set generation to the new directory basename. Check mode predicts selection.
Real configure validates temporary copies offline in /run under the locked
reader identity before switching. Start repeats validation and permits
live reads. Never start during preparation. Use the existing portal
provision procedure for the proxy with a native nginx -t candidate check
before promotion. Review changes for unexpected restarts. Verify the
compatible dashboard release before enabling Calendar in kiosk Settings.

## Health and recovery

Status reads only local service state and the passive proxy. Check for
ready and a recent age after startup. Status can fail until a first read
or if nginx is missing. Verify method, query, host and cross-site rejection,
no-store, privacy masking and refresh without duplicate Google reads.
Review the physical dashboard privately. Never save event bodies. Confirm
weather, traffic, display and kiosk health independently.

The reader polls every 900 seconds. Transient errors back off within the
application. Treat stale as degraded and expired as unavailable. Inspect
aggregate status, service state, clock, DNS and sharing before restarting.
Startup failures retry after five minutes with a four-start half-hour limit.
Resolve the cause before resetting a failed unit. For immediate withdrawal
run `calendar stop` and verify the socket and both services are inactive.
Disable Calendar in Settings. No portal dependency requires reader uptime.

For rotation stop, stage a fresh generation, configure, start and verify
before revoking the previous key. Re-select the prior valid generation
on failure. For code rollback stop and use
`calendar rollback -e "calendar_revision=$previous"` first with --check
then without, followed by start and status. Retain prior approved hashes,
directories and venv. On first installation with no earlier release leave
the reader stopped and roll back the portal separately if necessary.
