# Managed Clyde calendar deployment and recovery

This is the ordinary Glass Onion dashboard. The [temporary rehearsal](clyde-calendar-routing.md)
has its own routes and credentials. Leave them withdrawn. Use the
[reviewed application pin and module digests](../../ansible/vars/clyde-calendar.json)
for the broker, relay, worker and dashboard together.

## Authority and baseline

Obtain authorization to push both repositories, use clean checkouts on
Ubuntu Dev and Rocky, provision calendar credentials and grants, interrupt
and restart the two shared services, deploy the portal, switch nginx routing,
and test the shared calendar read-only in installed Firefox. Include rollback
and restoration. A browser reload can read data before anyone presses Ask.
Silent Running applies throughout. Leave Shift+C, audio, inference, personal
calendars and event writes alone.

Use the [existing voice installation](clyde-dialogue.md) and
[portal release controls](glass-onion.md). Confirm the kiosk SSH key and
the two existing service host pins independently. Check synchronized clocks,
systemd support for named credentials from /etc/credstore, the system Python
cryptography package and the current read-only reader. Record the known-good
release ID, retained archive, nginx file hashes, broker and worker units,
module revisions, manifests, active generations, grants, service states and
socket ownership. Retain rollback exports and approved variable files outside
Git. Stop for mismatches. Do not record event bodies or private keys.

Use an operator-owned export parent on Rocky. From the clean Abbey Root
checkout with the pinned Glass Onion commit available in a local clone, run
the following commands in Bash. The export uses Git objects and checks all
eight hashes. Repeating it rejects conflicting files.

~~~bash
scripts/portal/calendar-export "$glass_onion_clone" /var/lib/abbey/clyde
cd ansible
export ANSIBLE_HOST_KEY_CHECKING=True
export ANSIBLE_SSH_ARGS='-o StrictHostKeyChecking=yes -o UpdateHostKeys=no -o ForwardAgent=no'
approved=$(git rev-parse HEAD)
rev=$(python3 -c 'import json; print(json.load(open("vars/clyde-calendar.json"))["voice_release"])')
access=(ansible-playbook playbooks/clyde-access.yml -e "clyde_approved_revision=$approved")
kiosk=("${access[@]}" --limit glass-onion)
relay=("${access[@]}" --limit ubuntu-dev01)
worker=(ansible-playbook playbooks/clyde-voice.yml --limit ubuntu-dev01 -e "clyde_approved_revision=$approved")
portal=(ansible-playbook playbooks/portal.yml --limit glass-onion)
pin=(-e @vars/clyde-calendar.json)
"${portal[@]}" -e portal_action=status
~~~

Preview each change with the same arguments and `--check` before applying.
Use the exact target limits shown. Keep current protected inputs in separate
files. Set `broker_vars` and `worker_vars` to paths containing the respective
`clyde_generation` and `clyde_pin`. The broker trusts Ubuntu Dev and the worker
trusts the dialogue host. Keep the prior complete release variable files
as `old_access` and `old_worker`. Use the existing voice identity and grant.
Do not rotate ordinary keys or change the project evidence or model assets.

## Prepare public trust and the release

On Rocky, first run the worker credential action. Copy its verified public
hex output into `calendar_pin`. Run the kiosk action with that value.

~~~bash
"${relay[@]}" -e access_action=calendar-keys
"${kiosk[@]}" -e access_action=calendar-keys -e "calendar_pin=$calendar_pin"
~~~

Check mode checks dependencies without generating keys. The real actions
create missing root-only credentials once. They return only the signing
public pin and the calendar SSH public key respectively. Verify those
values at the endpoints. Store them in a protected YAML file named by
`grants` as `calendar_pin` and `calendar_public`. Include the existing
`broker_public` as well. Both SSH values use the key type and base64 field
without comments. Do not include release selection in these files.

The worker keeps `/etc/credstore/clyde-calendar-sign`. The kiosk keeps
`clyde-calendar-key` and `clyde-calendar-verify` under its own /etc/credstore.
Reject conflicting identities, inherited credentials of the same names or a
changed pin. Preserve the signer during routine updates. Deliberate rotation
requires closed routes and a matching broker pin and new dashboard release.
Keep the old credentials available for rollback.

On Ubuntu Dev use the same full revision and public hex pin in a clean
checkout with the project dependencies and browsers available. The calendar
builder retains ordinary managed Clyde support and bypasses the audio wrapper.
Use a new archive path and keep the release identity immutable.

~~~bash
unset CALENDAR_OFFLINE_TEST
mkdir -p -m 700 "$HOME/portal-artifacts"
bash scripts/portal/build "$rev" "$HOME/portal-artifacts" --managed-calendar "$calendar_pin"
~~~

Use the emitted release ID and independently approved archive SHA-256 as
`rid` and `sha`. From Rocky's ansible directory verify the archive, then
derive the exact installed manifest digest from that verified copy.

~~~bash
bash ../scripts/portal/retrieve "$rid" "$rev" "$sha"
manifest=$(python3 -c 'import hashlib,sys,zipfile; print(hashlib.sha256(zipfile.ZipFile(sys.argv[1]).read("release.json")).hexdigest())' "$HOME/portal-artifacts/$rid.zip")
candidate=(-e portal_action=deploy -e "portal_release=$rid" -e "portal_revision=$rev" -e "portal_sha256=$sha")
~~~

## Maintenance and activation

Confirm voice-only admission before replacing code. Keep the existing grant
and the portal running. The broker and worker pause during this maintenance
window. Run each command separately and stop on failure. The worker requires
withdrawal before installation. The broker must be stopped before replacement.

~~~bash
"${kiosk[@]}" -e access_action=stop
"${worker[@]}" -e voice_action=withdraw
"${worker[@]}" "${pin[@]}" -e "@$worker_vars" -e "@$grants" -e voice_action=install
"${relay[@]}" "${pin[@]}" -e "@$grants" -e access_action=relay
"${kiosk[@]}" "${pin[@]}" -e "@$broker_vars" -e "@$grants" -e access_action=broker
"${worker[@]}" "${pin[@]}" -e "@$worker_vars" -e voice_action=activate
"${worker[@]}" "${pin[@]}" -e "@$worker_vars" -e voice_action=audit
"${kiosk[@]}" -e access_action=start
"${relay[@]}" -e access_action=calendar-status
"${kiosk[@]}" -e access_action=calendar-status
~~~

Check that both request sockets on each host are 0660 with their existing
peer group. The worker drains old five-second permits before opening its
calendar socket. If optional startup fails, keep the voice-only route and
check the generic service error, credentials and modules. A corrected
optional configuration needs a service restart. Never disable a working
voice service just to withdraw calendar routing.

Deploy the ordinary release and enable calendar routing last.

~~~bash
"${portal[@]}" "${candidate[@]}"
"${portal[@]}" -e portal_action=status
enable=(-e access_action=calendar-enable -e "calendar_manifest_sha256=$manifest")
"${kiosk[@]}" "${enable[@]}"
~~~

The switch checks the deployed manifest, socket identities and exact
include. It tests nginx as www-data and reloads only on change. Deliberately
invalid requests to challenge and turn should reach the selected broker
and return 400 before issuing a challenge. With calendar closed, those
calendar probes must return 403 and voice probes must still return 400.
A failed switch restores the voice-only include and verifies it again.
If verification fails, inspect the active configuration and service state
before continuing. Revoke only the calendar grant if routing is uncertain.

## Installed Firefox acceptance

1. Reload the installed tab. Verify the release ID, normal startup, portrait
   layout, notices, calendar polling and saved settings. Check ordinary
   routing with the silent probes above. Do not start a conversation.
2. Open Calendar → Tomorrow. Ask twice, dismissing the first answer.
   Compare person, category, Central dates, times, Busy masking, vacation
   behavior and remaining count with the displayed agenda. Confirm the
   second answer clears after 15 seconds. A question must not refresh data.
3. Change temporary filters, navigate away, return and refresh. Check
   cancellation and recovery. Restore the original view. Warnings take
   priority. Use existing offline results for unavailable scenarios.
   Never manufacture an event, outage or warning for this check.
4. Exercise calendar-disable below, confirm normal dashboard and denied
   calendar requests, then repeat the enable command and ask again.
   Leave it enabled only on successful acceptance with approval.
   Record outcomes without event text. A wrong answer, repeated failures,
   warning interference or ordinary service regression warrants rollback.

## Withdrawal and rollback

Dismiss any on-screen turn and allow in-flight permits to expire. From
Rocky use the following independent controls.

~~~bash
"${kiosk[@]}" -e access_action=calendar-disable
"${relay[@]}" -e "@$grants" -e access_action=calendar-revoke
~~~

The first command restores voice-only routing even if the calendar socket
has disappeared. It is sufficient for the acceptance toggle. The second
removes only the verified calendar SSH line for a longer withdrawal or
failed route recovery. To restore a revoked grant reapply the managed
relay action before enabling. Avoid ordinary close, full revoke and
rehearsal calendar-close. None is a managed calendar withdrawal.

For a UI rollback select the recorded good ID from the retained history.
The portal automatically recovers detected serving failures. Incorrect
answers need operator withdrawal.

~~~bash
"${portal[@]}" -e portal_action=rollback -e "portal_release=$previous"
"${portal[@]}" -e portal_action=status
~~~

Reload Firefox after switching the release. Verify the expected files,
route hashes, denied calendar probes, ordinary access, agenda, settings,
polling and warnings. Leave the reader, credentials and household data
intact. If shared service code regressed, also restore the previous packages
during the approved maintenance window after withdrawing calendar access.
Use the prior voice-only manifests without the managed pin file.

~~~bash
"${kiosk[@]}" -e access_action=stop
"${worker[@]}" -e voice_action=withdraw
"${worker[@]}" -e "@$old_worker" -e voice_action=install
"${relay[@]}" -e "@$old_access" -e access_action=relay
"${kiosk[@]}" -e "@$old_access" -e access_action=broker
"${worker[@]}" -e "@$old_worker" -e voice_action=activate
"${worker[@]}" -e "@$old_worker" -e voice_action=audit
"${kiosk[@]}" -e access_action=start
"${kiosk[@]}" -e access_action=calendar-disable
~~~

Confirm the voice grant, sockets, enabled state and previous versions.
Calendar sockets should be absent after package rollback. Store inactive
keys protected for recovery. No key deletion is part of withdrawal.
