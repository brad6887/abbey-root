# Glass Onion commute service

## Approval boundary

The [household activation record](../session-updates/2026-12-27-commute-corridors.md#household-acceptance-and-routine-activation)
documents the installed service, completed commissioning and separate
routine authorization. Presentation is enabled. Review the one-time
Monday observation separately. Do not repeat first-install steps, issue
a probe or reinitialize accounting to verify an existing installation.

Follow [routine recovery](#routine-authority-and-recovery) for withdrawal.
A recovery, replacement or change of scope requires its own authorization.
Keep earlier phase holds as history and apply the [later household policy](#household-routing-after-provider-correspondence)
within the approved scope. Review [provider requirements](../architecture/GLASS_ONION_HOSTING.md#here-use-and-retention-review)
when scope or terms change.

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
- Use commute/profiles.example.json and commute/addresses.example.json for shared address input. Generate a fresh fictional pair with
  `python3 -B commute/operator_here.py address-template "$new_absolute_directory"`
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
- Review the [address workflow](../architecture/GLASS_ONION_HOSTING.md#address-first-configuration).
  No manual GPS collection is required. Reject legacy pairs, unverified
  provenance and provider-derived points. Preserve old private files
  separately and never translate them into declarations of independent origin.

Stop and disarm for initial installation and all material replacements. For an already selected configuration, an equivalent install can run without stopping. A difference while active is refused.

```sh
control() { sudo /usr/bin/python3 -IB /opt/glass-commute/operator.py "$@"; }
control install
```

The operator verifies the selected bundle and validates staged files as
the service identity before switching the private current symlink. Install prints installed or unchanged. For a separately authorized grant,
use control digests while stopped and disarmed on a private unrecorded TTY.
Keep the exact installed file digest and canonical application fingerprint
private. Equivalent staging leaves the original installed bytes in place. Retain the previous cfg generation.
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

Use `commute disable` on Rocky before initial installation or material private changes. It stops and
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

Routine acquisition requires **separate authorization**. Before arming,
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

## Coordinated morning upgrade (pending authorization)

For an existing commissioned appliance, follow this order outside all monitoring
windows. Do not use commissioning probes or initialize accounting.

1. Use the release and provisioning commands above with **both** example rev
   assignments replaced by the final approved Glass Onion commit. Record the
   approved Abbey Root wrapper revision too. Use clean builds only, never the
   zero-revision fixture. Verify the complete bundle SHA and pinned module set.
   Build and verify the [portal](glass-onion.md) from the matching revision.
   On Rocky require strict host keys and only glass-onion in the limit. Check
   commute and portal status, retained dashboard ID, runtime revision and SHA,
   and recoverable matching private pair. Compare against the last baseline
   (dashboard 2c7ff16, commute 480cf0c). Stop on drift or missing rollback inputs.
2. With maintenance approval run `commute disable --check`, `commute disable`
   and `commute status`. Confirm stopped, disarmed and no commissioning grant.
   On the private console run `control digests` and `control audit` and record
   aggregate and product balances and UTC periods privately. Never change
   ledger state for this upgrade. Follow provision then deploy above, checking
   previews and repeats. Only the commute API needs downtime.
3. After explicit profile and spending approval prepare a new root-private
   pair by the Private installation procedure. On the protected console
   independently construct the expected objects from the retained originals.
   Change only both profiles' adaptive.grace_minutes to 15 and the daily,
   daily_units, monthly and monthly_units fields in budget and
   products.time_aware to 100, 100, 2000 and 2000 respectively. Require UTC
   and warn_percent 75. Reject duplicate keys. Compare sorted canonical JSON
   of each candidate with its expected object including types and array order.
   Emit pass/fail only. Verify departures 07:30 and 07:45 Central, five minutes
   of coffee for Brad and no stop for Suzy. Preserve every route, point,
   exclusion, holiday, workday, vacation, product weight and other product cap.
   Use `control install`, repeat for unchanged, then `control digests` and
   `control audit`. Keep fingerprints private.
4. Run `commute start --check`, `commute start`, `commute status`. Verify
   disarmed passive reads and unchanged reservations. Use the portal candidate
   check and deploy commands only, with no proxy change. Reload the kiosk page,
   check the inert Traffic view, credits, weather and warning availability.
   Avoid restarting nginx, kiosk, display, Calendar or unrelated services.
5. Stop only the inert API with `commute stop --check` then `commute stop`.
   Recheck accounting. Require renewed consent for schedules, retention and
   limits before following Routine authority and recovery above with a fresh
   release/config-bound routine.json, ENABLE-ROUTINE and separate service
   enablement approval. Check status and passive reads. Next shared morning
   verify Region C, independent original times, historical labels without
   advice, credits and warning priority. Expect five-minute slots from
   departure through +10, none at or after 07:45 for Brad or 08:00 for Suzy.
   Compare same-period read-only balances with 68 normal attempts, accounting
   separately for retries and checking for zero search/geocoding increments.
6. On failure disable and verify withdrawal as in step 2. **Before selecting
   the old runtime**, restore both original private inputs with the new runtime
   using `control install` and check digests. Installation validates the current
   pair too, and the old runtime rejects raised budgets. If still on original
   inputs verify rather than replacing them. Set rev and sha to the retained
   pair, run `commute rollback --check` then `commute rollback` and audit.
   Restore the matching portal with its rollback procedure, reload and verify
   the disarmed API. Keep all reservations even if earlier limits block calls.
   Leave disabled on any mismatch. Re-arming always requires fresh approval.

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

## Disarmed deployment acceptance

Repeat runtime deployment before starting the snapshot service because selection requires an inactive unit. Repeat provisioning and start with the service running and compare PIDs. Verify the exact same-origin GET returns only the unconfigured status with no-store. Reject parameters and other methods. Confirm the state and private directories are empty on first installation and there is no authorization drop-in.

After a release switch, refresh the existing kiosk tab once with Ctrl+R. Verify saved preferences and weather before checking Traffic. The presentation toggle reads snapshots only. With it enabled, expect “Traffic is not configured” until private installation. Restore the original presentation preference. See the [Phase 7 evidence](../session-updates/2026-12-26-glass-onion-phase-7.md).

Before stopping the API for private installation, verify that each alternative-enabled profile has at least one meaningful non-stop shaping location beyond its required stops. A corridor label alone does not constrain the route. Use a reviewed surface intersection or independently supplied address. Do not duplicate endpoints or stops to satisfy the count. Repeat install must report unchanged and preserve the generation, accounting and gates.


## Intersection upgrade and accounting dates

Upgrade the operator and disarmed runtime together before household setup.
Build from the reviewed application commit using its full SHA in place of
historical examples. Verify the controller bundle and retain the Phase 7
bundle for recovery. A prior runtime cannot parse junctions. Restore its
compatible configuration or original unconfigured state before startup.
Never delete a ledger to recreate first boot.

Use shared address IDs for independently confirmed at-grade intersections.
Check both names, directional prefixes, city, state and optional ZIP. No
coordinates are needed. The operator must verify the entrances and routes
later. Reject ramps, grade-separated crossings and uncertain turn access.
Each distinct addressed ID costs one geocode per cold session. Each optional
business identity adds one search. Count exact grants separately. At most
six geocodes, two searches and three routing attempts fit one 180-second
session. Two full comparisons need two sessions. Start each with fresh
authority and count shared points again. Preserve cooldowns. Never split
a grant to bypass an exhausted allowance.

[HERE cost management](https://docs.here.com/usage/docs/cost-management-usage-service)
uses UTC. The supplied usage dates support UTC for local accounting.
Check statements for contractual differences and any delayed usage before
import. Do not translate household schedules or assign guessed request times.

## After historical reconciliation

The [Phase 8 record](../session-updates/2026-12-26-glass-onion-phase-8.md)
documents the completed production import. Never repeat initialization or
reconciliation for this installation. Verify the receipt and effective
periods using audit while stopped and disarmed. Investigate missing state
against protected recovery material. Never create a replacement ledger.

Keep the intersection-capable runtime paired with compatible private inputs.
The Phase 7 code archive remains available but cannot load this configuration
or use first-boot fallback with existing accounting. If recovery requires
incompatible code, keep commute disabled and preserve the ledger, marker,
receipts and private generations. Leave hosting and weather operating.

## Phase 9A resumption

The dedicated credential is already installed. Do not repeat delivery or
initialize accounting. See the [commissioning hold](../session-updates/2026-12-26-glass-onion-phase-8.md).
Before creating any grant, reconcile the account-specific response with
the [Base Plan exclusions](https://www.here.com/get-started/pricing/base-plan-restrictions)
and [platform terms](https://legal.here.com/us-en/terms/here-platform-terms).
Verify the exact text-only credit, applicable supplier notices and permitted
one-time handling privately. Do not attest based on a successful key check.
Recheck the eligible future date, caps and balances. Use the protected
interactive sequence above only after clearance. Never transcribe private
grant fields or record route output. No routine permission follows.

The [first supervised attempt](../session-updates/2026-12-26-glass-onion-phase-8.md)
records the owner's bounded decision and a local pre-claim failure. A
consumed file does not imply that a ledger session was claimed. Check both
before interpreting the outcome. Never replay the token. Require isolated
pre-claim validation and fresh authority before another supervised attempt.

### Diagnosing staged startup before a retry

The corrected staged runtime requires a matching application package and
controller release pin. Review and deploy both together under separate
authorization, with acquisition disarmed. Verify installed hashes and the
retained rollback release before any new grant. A dashboard refresh alone
cannot change credential delivery.

On Ubuntu Dev run `sudo -n python3 -IB tests/commute-stage.py` from Abbey
Root with the sibling application checkout. This exercises the real transient
unit using temporary roots, a substitute service account, fictional secrets
and a private network with simulated requests. Verify package integrity
separately with `python3 -B tests/test-commute.py`.

Use the most specific fixed category from the protected terminal. A parent
`transient-unit` failure may simply report the child exit. If no child
category appears, inspect systemd exit status and unit setup first.

| Checkpoint | Check without printing private values |
| --- | --- |
| operator-identity, disarm-check, release-integrity, configuration | Privileged entry point, stopped snapshot, absent routine gate, matching package and validated generation |
| grant-source, key-source, stage-confirmation | Root-only originals and explicit operator input |
| credential-directory, approval-delivery, key-delivery | Exact unit path, read-only mount, directory traversal, credential ACL and encoding |
| grant-schema, grant-binding, grant-lifetime, profile-selection | Schema, active generation and release, clock and authorized selection |
| resolution-counts, routing-counts, departure-date, resolution-consent, routing-consent | Exact bounds and independent purposes for the selected profile |
| ledger-marker, ledger-audit, ledger-access, ledger-history, ledger-balance, session-claim | Existing ledger identity, access, integrity, history, headroom and possible prior claim |
| resolution-confirmation, routing-confirmation | Interactive pipe and explicit consent at each prompt |
| location-resolution, route-comparison, commission-outcome | Bounded provider outcome and actual reservations before stopping |

Keep source files root-only. The mounted copies can be root-owned with a
named service UID ACL. Their group mode bits reflect the ACL mask. Never
grant group access or change ownership to work around rejection. Never log
grant contents, hashes, secrets or raw exceptions.

On failure stop the attempt. Follow the withdrawal and snapshot restoration
procedure above. Verify the unit and credential mount disappeared, the grant
and routine gate are absent, and the snapshot endpoint and dashboard are
healthy. Compare session count and category balances independently. Keep
all reservations and the original ledger. Investigate offline before any
separately approved new session. Scope is staged commissioning only.

### Zero permitted geocoding reuse

If the staged operator reports restricted after an HTTP success with zero
reuse, stop before routing. The [observed commissioning result](../session-updates/2026-12-26-glass-onion-phase-8.md)
failed before match validation. Do not request another profile, retry,
copy coordinates, change immediate mode or infer the policy of other
products. Preserve the reservation, verify withdrawal and audit while
disarmed, then start and check the snapshot service. Keep routine operation
off pending a compatible resolution design and separate authorization.

### Public routing retention probe (Phase 9B candidate only)

Requires reviewed deployment of both updated runtime and operator. The
installed Phase 9A commands select household profiles and cannot substitute
for this action. Never edit a profile to run a diagnostic. The reviewed
fixed pair uses public district and park reference points from the
[Stockyards](https://en.wikipedia.org/wiki/Fort_Worth_Stockyards) and
[Water Gardens](https://en.wikipedia.org/wiki/Fort_Worth_Water_Gardens).
Road snapping is unverified. This tests metadata only.

1. With fresh operator authority verify release, secure source, available
   UTC account and product headroom, no other authority, rollback package
   and absence of provider cooldown. Use Rocky status then disable, audit
   and verify the appliance release and configuration binding privately.
2. On the protected console prepare a new root-only 0600 once.json
   exclusively in the private directory. Use the exact configuration and
   release bindings, fresh 32 lowercase hex token, issued and expires in UTC
   epoch seconds at most 30 seconds apart, purpose landmark-v1, integer
   attempts 1 and ordered approved array containing public-landmarks,
   dedicated-app-and-key, entitlement, metering, http-expiry, headers-only,
   one-shot. Verify each independently. No profile or destination fields.
3. Run `control landmark`. Confirm LANDMARK then SEND-ONE independently.
   The first consumes the file through the operator workflow (even a
   cancelled operator loses the file). Session claim precedes SEND-ONE.
   The appliance reserves one time-aware request and its configured units
   before sending. No retry, redirect, comparisons, household inputs or
   response body processing. Configuration validation checks installed
   integrity and spending limits. Only fixed public points, UTC departure
   and routing parameters go to the provider with the mounted key.
4. Review status, Date, Age, Cache-Control, Expires, ETag presence and
   reuseSeconds. Omitted fields are unknown. A successful status does not
   prove a usable route. A positive duration is only an HTTP upper bound.
   No route is displayed. Keep provider terms and attribution gates intact.
5. On any outcome check withdrawal, audit, then restore and check disarmed
   snapshots using the interruption procedure above. Never retry a failure
   under the same authority. No routine or legacy authority is implied.

The probe and legacy path use the commission unit. Routine uses only the
snapshot unit's own credential directory. Both now use the same checked
directory and file descriptors as staged execution. No home-directory
symlink or developer fallback. Routine deployment still requires explicit
separate acceptance. The old runtime remains rollback-only.

### Phase 9D retention decision before routine operation

Historical hold, superseded for this household by the [later correspondence](#household-routing-after-provider-correspondence). At this stage the service stayed disarmed.
The Phase 9C single observation is sufficient to reject a local TTL
under [HERE Location Services Exhibit 2 section 1.3](https://legal.here.com/us-en/terms/here-platform-terms).
No diagnostic retry is needed. A header-only HTTP success without
explicit freshness is not a route acceptance test. No private inputs,
credentials, ledger entries or approval files need to change for review.

Before any reconsideration obtain account-specific written answers.

1. Does the plan cover fixed location estimates for separate household
   members, without device tracking, and a shared two-viewer display?
2. When routing returns no explicit freshness, may the appliance keep
   normalized minutes in volatile memory for later dashboard reads?
   Specify the maximum seconds, time origin, scope and applicable term
   addressing Exhibit 2. Does this include comparison and reminder output?
3. May a visible dashboard initiate adaptive requests without a gesture?
   What if the panel is hidden? Separately establish whether a deliberate
   one-time answer can remain visible, for how long, and to whom.
4. Verify the text-only credit and applicable supplier notices in each
   presentation. Confirm separate rights to retain and transmit independent
   inputs. Retain only sanitized decision evidence in project records.

Without affirmative coverage use no reusable result. Avoid speculative
polls and do not assign a default TTL. Keep read-only dashboard traffic
separate from spending. Any new on-demand flow requires application and
security review, isolated expiry and failure tests, operator approval and
separate deployment authority. Preserve the ledger and all disarm controls.

## Household routing after provider correspondence

This supersedes the earlier missing-header hold for this household evaluation.
The owner reports written guidance allowing a private household screen,
layering with separately credited content and up to 30 days when caching
headers are absent. This is owner-reported guidance under the existing
subscription. Asset management, optimization and telematics remain excluded.
No tracking, cross-application sharing or storage of route results.

Require a valid response Date. The routing-only fallback for missing cache
instructions is at most 300 seconds in memory, reduced by response age.
Honor shorter explicit limits and withdraw on rejection, failure, expiry
or process loss. Operator output can expire earlier. Never renew on reads.
Keep visible HERE credit and supplier notices with estimates and independent
weather attribution and emergency priority. Leave the 15/10/5/2 minute
cadence unchanged. In longer gaps withdraw guidance and show expiration
and the next eligible check where known. No gap-filling requests.

For coordinate-only staging, use independent-points in place of
address-resolution in both consents. Require independent protected positions,
zero geocodes and searches and one profile per grant. Each private route
needs corridors.preferred and corridors.alternative, each a list of up to
eight ordered lists of whole road names. Use only approved variants.
Keep the prior generation and matching release for rollback. Validate
snaps at endpoints and stops within 100 m and ordered span names, still
requiring the existing toll and managed lane screens. This does not prove
physical entrance suitability or every turn. Stop on a rejected preferred
route. Omit unsafe or unmatched comparisons. Verify the ledger before
and after each session and remove authority before restoring idle service.
Commissioning never grants routine authority. New installations default to disarmed.

### Fixed response variation for household routing

Per [RFC 9111 section 4.1](https://www.rfc-editor.org/rfc/rfc9111#section-4.1),
Vary governs matching. For routing the HTTPS connection
observes headers at serialization, including automatic fields. Match Accept
and Accept-Encoding against the fixed JSON and identity choices. Match
Accept-Language, Origin, Access-Control-Request-Method,
Access-Control-Request-Headers and User-Agent only by verified absence.
The observer records comparisons without retaining field values. Repeated
Vary lines and comma lists are combined in order. Each entry in vary has
a corresponding decision in matches. Unknown names become other.

Reject wildcard-variation, unsupported-variation, unverified-variation,
mismatch-variation and malformed-variation. Reject a nonidentity response
separately as content-encoding. Never infer cache permission from matching
alone. A household
result is confined to its own request and dashboard. No general cache.

Apply the owner-reported missing-header permission only within the existing
300-second local limit. Subtract corrected age including transport time.
Earlier explicit limits win. No stale reuse or revalidation bypass.
[Section 5.4](https://www.rfc-editor.org/rfc/rfc9111#section-5.4) deprecates
Pragma and leaves response semantics unspecified. Our conservative hold
reports legacy-directive separately from explicit-restriction.

On zero reuse stop both comparisons, audit charges and withdraw grants.
Review retention and recognized names only. Check variation failures
against the fixed transport, clock-discrepancy against system time, and
expired-freshness against age and transit. For missing-date, invalid-date,
invalid-expires, duplicate-or-malformed, unsupported-directive,
no-explicit-lifetime or internal-validation, reproduce offline before a
fresh authorization. Never log raw headers, request URLs or route bodies.

### Routing response contract

Request typicalDuration explicitly with both summary types, actions,
instructions and polyline. The [HERE summary guide](https://docs.here.com/routing/docs/routing-v8-route-summary)
distinguishes typical travel from the time-independent base. Require the
former for every car section. Never estimate missing data. Per the
[waypoints guide](https://docs.here.com/routing/docs/routing-v8-waypoints-overview)
pass-through shaping leaves section count unchanged. A stop creates a section
boundary. Check travel against offset-aware endpoint times and the instructed
wait against both the next departure and inclusive summary. Add dwell once
to travel totals. Verify snapped place locations at endpoints and stops.

Request [span](https://docs.here.com/routing/docs/routing-v8-span) lengths,
car attributes, names, route numbers and notice indexes. A name can be absent
on individual spans. Match approved ordered whole labels across spans.
Missing car evidence fails closed even where the provider may omit an
attribute. Section count, snap distance, timing tolerance and coverage
thresholds are household acceptance criteria. Reject unsafe preferred
routes and exclude unsafe alternatives. Treat [notices](https://docs.here.com/routing/docs/routing-v8-notice)
conservatively. No independent physical verification is implied.

Stop on a missing or invalid field, inconsistent timing, span-coverage,
malformed attributes, access-point-mismatch, corridor-mismatch,
toll-restriction or lane-or-notice-restriction. Use the fixed category
only. Audit usage, restore idle snapshots and reproduce with synthetic
inputs before any new grant. Never capture provider bodies or private URLs.

### Ordered corridor evidence

Use the private preferred and alternative lists for approved spellings
and highway designations. Each ordered list stands alone. Do not splice
together partial matches from different paths. Street suffixes and
interstate designators have exact abbreviation rules. Preserve directional
tokens and their position. Loop versus interstate, highway versus local
road and state designator variants require explicit configured paths.

A shared shaping point fixes an approach, not the remaining journey.
Check positive-length span names and routeNumbers. Only two distinct
numbered routes reported together in routeNumbers can share one span
for matching. Endpoint and stop snaps, toll exclusions and notice checks
remain independent. One-based matched, missing and outOfOrder indexes
describe the best complete candidate or nearest rejected candidate.
pathIndex references the private list. aliases shows name versus number
and literal versus normalized evidence. relatedOnly is a clue, never a
match. comparisonPathsSeen cannot qualify a preferred path. Reject
unapproved roads and review deviations before adding a shaping point.
Do not force a freeway crossing or invent a location.

The normal stage command emits indexes only. On a private, unrecorded
terminal with alternate screen support, a separately supervised second
profile operator may use the same stage command with --review. On a
preferred corridor mismatch only, it can show up to three unmatched
public highway designations in sorted order for at most eight seconds
within the grant and response lifetime. Never use redirection, terminal
recording or diagnostic transcripts for this mode. It adds no requests.
Preserve the stop on rejection and withdraw authority as usual.
