# Glass Onion commute service

## Approval boundary

These procedures are for a later authorized installation. No current production
deployment, key transfer, household installation or live routing is approved.
HERE responded to the household inquiry. Review the [guidance and unresolved
requirements](../architecture/GLASS_ONION_HOSTING.md#here-use-and-retention-review)
before commissioning. The response alone satisfies no approval field.
The paired release implements credit and expiry. Provider clearance remains open. Keep unattended routing off
until separately approved. The installed dashboard baseline predates Traffic.
A compatible dashboard release and its own acceptance are separate requirements.

## Before any real probe

1. Record the applicable plan and terms privately. Verify a dedicated
   application identity, eligible household use and free allowance headroom.
   Do not put account identifiers in Git or logs. Resolve any ambiguity over
   person-related routing, comparisons and scheduled requests with HERE.
2. Verify the origin and retention permission of each private point, including
   destination approaches and shaping points. Use independently supplied
   inputs with rights to keep them. Never promote provider geocodes into
   permanent profiles on the strength of the inquiry alone.
3. Review the exact text-only credit and applicable supplier notices. The probe
   uses the application credit and supplier link.
   Require a compliant operator presentation or a specifically permitted
   validation procedure before a live probe. No recording of route output.
4. Confirm permitted handling of both legs of a comparison and deletion of
   results after use. Test the revised path offline. Review a new digest
   whenever code changes. Only then consider private installation, account
   reconciliation and a separately authorized single probe.

## Commissioning review hold

The Phase 6B pair b43f300 and f117802 predates the protected commissioner.
Do not deploy the test bundle. After both companion changes pass review and
are separately committed, substitute the new approved full application
revision in both build and retrieval steps. Require clean repositories and
the newly approved SHA-256. The application pin covers six modules, with
the appliance entry point and commissioner included in the bundle digest.
Retained older contracts are disarmed recovery options only.

## Release and provisioning

Review the [ownership model](../architecture/GLASS_ONION_HOSTING.md#commute-service).
Require clean approved application and automation revisions. Test the service
and dashboard separately. Build outside both repositories on Ubuntu Dev.

```sh
umask 077
rev=25b6dd09015c87474c8a81766e27001cf96ffd16
test "$(git -C ../glass-onion rev-parse HEAD)" = "$rev" || exit 1
mkdir -p ~/portal-artifacts
out=$(mktemp -d "$HOME/portal-artifacts/.build.XXXXXXXX")
sha=$(python3 -IB ansible/roles/portal_commute/files/release.py build ../glass-onion "$out/bundle") || exit 1
ln "$out/bundle" "$HOME/portal-artifacts/$sha.commute" || cmp "$out/bundle" "$HOME/portal-artifacts/$sha.commute" || exit 1
rm "$out/bundle"
rmdir "$out"
echo "$rev $sha"
```

Approve the full revision and SHA-256 independently. The digest includes
the Abbey runtime wrapper. Changing it requires a new reviewed bundle even
with the same application revision. On Rocky, in the approved Abbey Root
checkout, use normal inventory authentication and pinned SSH keys.

```sh
set -e
umask 077
export ANSIBLE_HOST_KEY_CHECKING=True
rev=25b6dd09015c87474c8a81766e27001cf96ffd16
read -r -p 'Approved SHA-256: ' sha
[[ $sha =~ ^[0-9a-f]{64}$ ]]
mkdir -p ~/portal-artifacts
tmp=$(mktemp ~/portal-artifacts/.commute.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
scp -o StrictHostKeyChecking=yes -o UpdateHostKeys=no "ubuntu-dev01:portal-artifacts/$sha.commute" "$tmp"
python3 -IB ansible/roles/portal_commute/files/release.py verify "$tmp" "$rev" "$sha"
ln "$tmp" ~/portal-artifacts/"$sha.commute" || cmp "$tmp" ~/portal-artifacts/"$sha.commute"
rm "$tmp"
trap - EXIT
cd ansible
commute() {
  ansible-playbook playbooks/commute.yml --limit glass-onion -e "commute_action=$1" \
    -e "commute_revision=$rev" -e "commute_sha256=$sha" "${@:2}"
}
commute status --list-hosts
commute status
commute provision --check
```

Verify only one target and no account, directory or port collisions. Review
each preview before proceeding. First-install check skips user-dependent
files until directories exist. A new transfer in check mode verifies the
controller bytes only. For upgrades record the prior digest and revision,
run disable first, and preserve compatible private configuration versions.

```sh
commute provision
commute provision --check
commute provision
commute deploy --check
commute deploy
commute deploy
```

Require no changes on repeats. Deployment requires inactive service and no
routine gate. No automatic startup. If first preparation is interrupted
before the ownership marker, investigate collisions and reconcile only
verified role-created files before retrying. Never delete state as cleanup.

## Private installation

On the target use an authenticated administrative console, never browser
settings, shell arguments containing secrets, playbook variables or logs.
Use a trusted private transfer under separate authorization. Place files
as root with mode 0600 under /etc/glass-commute/private (0700). Keep the
originals, any backups and old generations protected. No key for idle use.

- profiles.json and routing.json follow the application commute examples.
  Keep provider selector mock. Only the privileged gate selects the real
  transport. Each ID owns a schedule, approved access point, ordered stops,
  preferred shaping points and destination options. Choose one arrival for
  each comparison. Never put real examples in either checkout.
- Profile 1 (Brad) uses Monday and Tuesday, 07:30 Central departure,
  08:00 preferred and 08:30 latest. Keep the familiar corridor after the
  five-minute coffee stop. Both workplace approaches are acceptable.
  Profile 2 (Suzy) uses weekdays, 07:45 departure, 08:30 required,
  confirmed familiar approach and no stop. Keep the five-minute savings
  minimum, toll and TEXpress exclusion for both. Use the existing adaptive
  schedule and vacation, holiday and remote-day suppressions.
- Use the paired application templates in commute/profiles.example.json
  and commute/routing.example.json. Generate a fresh fictional pair with
  `python3 -B commute/operator_here.py template "$new_absolute_directory"`
  from that repository outside the release build. Use check in place of
  template to validate the pair offline. Keep the parent private and the
  new directory outside Git. Do not initialize accounting there.
- Optional commuter is a unique 1–14 character ASCII name with at most
  one internal apostrophe or hyphen. Missing names use neutral rider IDs.
  Only approved destination and corridor labels reach the browser.
  Points are keyed by private ID and require name, latitude, longitude,
  access pair, source and retention. Use fictional/example only for
  isolated review. A real grant requires independent/authorized-private
  for every point. Shaping in via is optional unless comparing alternatives.
  Preserve ordered stops. Do not infer access from a building centroid.
- Household installation waits for acceptance of the [address workflow](../architecture/GLASS_ONION_HOSTING.md#address-first-configuration).
  No manual GPS collection is required. Reject legacy pairs, unverified
  provenance and provider-derived points. Preserve old private files
  separately and never translate them into declarations of independent origin.

Run the following administrative commands only while stopped and disarmed.

```sh
control() { sudo /usr/bin/python3 -IB /opt/glass-commute/operator.py "$@"; }
control install
```

The operator verifies the selected bundle and validates staged files as
the service identity before switching the private current symlink. Record
both printed digests privately, first the exact file digest and then the
canonical application fingerprint. Retain the previous cfg generation.
To revert, reinstall both backed-up inputs together and validate again.
Never copy accounting state into a release or config directory.

On a first installation with no configuration, leave the private directory and accounting state empty. Start the disarmed API without running control install. Verify HTTP 200 and only `{"status":"unconfigured"}` with no-store. No polling or synthetic profile is created. A dangling configuration link, residual generation or accounting files prevent this fallback.

From Rocky run `commute start --check`, `commute start` and `commute status`.
This starts only the disarmed API with no acquisition threads. While idle
the application returns pending or suppressed rows without advice. Provision
the [portal](glass-onion.md) separately with portal_action=provision, strict
checking, explicit limit and check mode first. The changed nginx candidate
must pass validation before replacement. Expect only dedicated hosting to
restart for this proxy change. Stop if NWS or unrelated inputs drift.

## Accounting and commissioning

Use `commute disable` on Rocky before any private changes. It stops and
disables the API, withdraws both approval files and removes the routine
drop-in. The stop action alone preserves authorization. Check for a running
commission unit separately. Never overlap operator and Ansible operations.

### Appliance accounting

All live attempts use /var/lib/glass-commute/account.sqlite on the appliance.
Never commission from development or create a parallel controller ledger.
From Rocky verify the target with the strict playbook above. Use a separate
authenticated interactive SSH console from Rocky with StrictHostKeyChecking=yes,
UpdateHostKeys=no and the verified inventory destination. Run the installed
control function there. Never route interactive output through Ansible logs.

1. Verify historical usage, provider reset zone and original dates before
   import. The dated Phase 1 record is 2026-12-26. Confirm the provider
   accounting day matches. Stop on a date split or additional unreconciled
   activity. No timestamps of individual calls were established.
2. With no ledger or root marker, run `control initialize` and confirm
   RECONCILED once. It creates the exclusive marker first, initializes and
   imports. On an existing unused, marked ledger run `control reconcile`
   and confirm IMPORT-PHASE1 instead. The import transaction rejects prior
   counters, cooldowns, category balances or a previous receipt.
3. Run `control audit`. Compare historical facts with the private account.
   Geocode 7 attempts and 7 reported units, search 3 and 3, time-aware 27
   and 16. Charge all 37 attempts and 37 conservative units locally,
   retaining the 26 reported units separately. Apply only matching day
   and month balances, never charge the day of a later import. Older
   periods retain dated evidence. Verify 38 daily and 963 monthly remaining
   on the original day at default ceilings with no later calls.
4. Preserve ledger, root marker and session receipts together. A missing
   database with a marker, nonempty legacy database or mismatched totals
   needs manual reconciliation with a verified offline backup. Do not
   delete markers, zero counters, restore stale balances or manually edit
   SQLite. An interrupted empty initialization can use the marked-empty
   path only after verifying integrity. Reserve every attempt even on failure.

### Staged private validation

Use a dedicated authorized application key only after independent clearance.
Transfer locally through the approved private channel into the root-only
private directory under the name here-api-key, mode 0600. Rotate atomically
while disarmed, revoke the old key and withdraw obsolete grants. Verify
private input validation and matching digests before the following steps.

Prepare stage.json (root 0600) privately. The schema below is descriptive,
not a grant generator. No approval is inferred from the provider response.

| Field | Required value |
| --- | --- |
| configuration, release | Exact private file digest and independently approved bundle digest |
| issued, expires | Integer UTC epoch seconds covering now, no more than 180 seconds apart |
| token | Fresh operator-generated 32 lowercase hex digits, never reused |
| profiles | Unique selected numeric IDs from 1 and 2 |
| geocodes, searches | Exact distinct addressed points and business checks needed, maximum six and two respectively |
| resolution | Separately approved application consent with purpose resolve |
| routing | null for resolution only, otherwise date, attempts and approval fields |

Each application consent has provider HERE, configuration equal to the
canonical application fingerprint and purpose resolve or probe. The
ordered approved list is household, dedicated-app-and-key, entitlement,
metering, visible-credit-and-supplier-link, http-expiry, address-resolution,
product-limits, one-shot. Check every attestation independently. Keep
immediate false. Routing approval uses probe. Date is an eligible future
YYYY-MM-DD within seven days. Attempts maps selected string profile IDs
to explicit integer maxima, at least one plus any comparison. The sum
cannot exceed three including retries. Two complete comparisons require
separate sessions. Do not grant both when only one is needed.

- Run `control stage`, confirm STAGE then RESOLVE. The root entry consumes
  the file before preflight. A unique claim is recorded before dispatch.
  Verify every reported index, confidence, entrance choice and applicable
  credit. Stop on discrepancies. No coordinate, response body, address or
  credential belongs in a report. A shared point is looked up once.
- Only if approved, confirm ROUTE-1 or ROUTE-2 when prompted. The same
  transient process uses cached-only locations. It cannot silently refresh
  an expired match. Verify drive, typical total, dwell, alternative savings,
  toll and managed-lane screens. Those screens reflect returned evidence,
  not an independent physical lane guarantee. Inspect original HTTP status,
  Date, Age, Cache-Control, Expires and reuse seconds when supplied. Compare
  actual account deltas, category totals and remaining request and unit
  headroom. No raw tracing. Clear the private console before leaving.
- A null routing grant ends after resolution. No fixes survive for a later
  session. A combined session must have both grants before it starts.
  Stop on restricted cache permission or inadequate remaining lifetime.
  Never interpret a failure as a successful match.
- On interruption or uncertainty stop the transient unit using
  `sudo systemctl stop glass-commute-commission.service` if still present.
  The hard service bound is 180 seconds. Check the unit has disappeared,
  verify the approval is absent, run disable from Rocky and audit remaining
  usage. An already dispatched call can complete. Never replay an old token.
  Review Retry-After and cooldowns before requesting a fresh grant.
  The legacy coordinate-only probe also requires a fresh token and expiry
  within 30 seconds. Prefer the staged workflow for all address work.

## Routine authority and recovery

Routine acquisition is a **separate future authorization**. Before arming,
require a compatible dashboard release, visible credits on every surface,
verified private inputs, retention tests across expiry, restart and failure,
and explicit permission for the acquisition pattern. If advance fetching
is not permitted, leave the poller off and redesign around permitted demand
without letting browser reads spend transactions. Only after
commissioning and acceptance prepare routine.json with the exact private
configuration digest, release digest, units, outer purpose ["serve"] and
application consent under application with inner purpose "routine" and
final attestation "scheduled-use" in place of "one-shot". Verify each
decision independently. Never transform an existing probe grant into a
routine grant. The wrapper checks both layers at startup before polling. With the API disabled, use `control arm`
and explicitly confirm ENABLE-ROUTINE. This installs the reviewed credential
drop-in and reloads systemd. Inspect it, then separately authorize
`sudo systemctl enable --now glass-commute.service`. Routine acquisition
survives reboot until disarmed. No browser or CLI wrapper grants permission.

From Rocky use `commute disable --check` then `commute disable` to withdraw
authority. Verify inactive service, no credential mount, no gate and no probe.
To recover code, set rev and sha to the retained prior approved pair,
run `commute rollback --check` and `commute rollback`, restore compatible
configuration as needed, audit and restart only the disarmed API. A failed
first deployment stays stopped. Missing or damaged code requires a verified
replacement. Never overwrite an existing release or roll back accounting.

Only roll back to an independently approved retained digest. Legacy
contracts may recover inert reads only. Use a current compatible bundle
for audit, reconciliation and any authorized operation. If no compatible pair exists
leave the API disabled, retain the ledger and recover the reviewed release.
Keep private generations only while authorized. Revoke old approvals on
every configuration, release or credential change.

## Production readiness sequence

1. With separate authorization provision disarmed, verify no workers,
   credentials or gate, then check zero-change repeat and reboot persistence.
2. Verify the paired frontend and service releases independently. Deploy
   the dashboard with Traffic idle and confirm weather and kiosk continuity.
3. Review independent address provenance and entrance guidance. Install validated profiles,
   test aliases, suppressed states and replacement rollback with no key.
4. Reconcile actual provider usage, unit weights and reset period. Audit
   the existing ledger or exclusively initialize once at a clean boundary.
5. Verify rights, notices and dedicated identity before private key delivery.
   Stop and disarm before staging one profile/date grant.
6. Separately authorize resolution and a bounded routing stage. Inspect the credited result only
   until expiresAt. Use an unrecorded console and clear its scrollback.
   Restricted or expired comparisons supply a status without route advice.
   Verify grant withdrawal, usage and cooldown even after failure.
7. Inspect the filtered HTTP metadata for each successful exchange and
   record only approved aggregate findings. Confirm terms, supplier notices
   and exact visible credit. Stop if headers or classification are unclear.
8. Only after provider clarification and fresh explicit approval arm routine
   acquisition. Verify actual expiry, throttling and accounting. Disable on
   discrepancy. Check credits and legibility across rotation and focus on
   the physical dashboard and obtain household acceptance.

## Acceptance checklist

- Check locked non-login user, empty supplementary groups, directory modes,
  private inputs, sandbox, budget integrity and preserved counters after reboot.
- Check status, active release, journal, resource use and only loopback 18081.
  Verify exact GET /api/commutes with no-store, reject queries and writes.
- Verify API outage leaves dashboard and NWS functional and unchanged.
  Compare approved listener and process lists. Check read-only requests
  cause no ledger changes. Rehearse recovery and key rotation.
- Verify real route shaping, lane exclusions, dwell, attribution and reported
  usage before unattended authorization. Verify traffic display separately.

## Isolated regression

On Ubuntu Dev run python3 -B tests/test-commute.py and bash tests/commute-sandbox.sh.
Use tests/commute-http.py with temporary nginx and mime.types paths. In a
disposable Rocky checkout place the fictional-data-free code bundle at
sample.commute and run python3 -B tests/commute-controller.py. Never use
production inventory for fixture execution.
