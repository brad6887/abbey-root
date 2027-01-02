# Clyde calendar kiosk routing and rollback

For the ordinary Tomorrow control use [managed calendar deployment](clyde-calendar-managed.md).
The following procedure is for the temporary rehearsal only.

The optional calendar page lives at `/clyde-calendar/` on the ordinary
kiosk origin. Keeping the trailing slash matters. The existing portal
release, root page, saved dashboard settings and reader remain in place.
The [synthetic runner](clyde-calendar-synthetic.md) is the development path.
Production activation and live calendar access each need separate approval.

## Local validation

Use a trusted Ubuntu nginx executable and its mime.types extracted into a
temporary directory. No installation is needed. From the Abbey Root checkout
run the following checks on Ubuntu Dev with the existing contributor image.

~~~sh
CLYDE_TEST_NGINX="$tmp/usr/sbin/nginx" python3 -B tests/clyde-sandbox.py --calendar
bash tests/clyde-calendar-routing.sh "$tmp/usr/sbin/nginx" "$tmp/etc/nginx/mime.types"
~~~

The first command runs the kiosk include in a private network. It serves
the synthetic Vite bundle under its intended base path and intercepts
only fictional calendar data. Chromium and Firefox each ask twice without
a second snapshot read. The second command runs Ansible inside a disconnected
container. Two local socket responders identify the selected upstream.
The container substitutes a direct nginx HUP for systemd reload. The check
covers preflight rejection, check mode, repeat application, missing broker
during withdrawal and automatic fallback after an unreadable page.

## Routing contract

The [access role](../../ansible/roles/clyde_access/tasks/calendar.yml) owns
the route switch only. It requires the current portal configuration and
the existing reviewed voice include. The same template renders voice-only
and calendar-enabled configurations. Both exact Clyde POST locations retain
the original host, origin, request shape and same-origin checks. The talk
header keeps the voice socket. The calendar header dispatches internally
to the specified text socket with a 512-byte cap. No upstream retry,
request logging or disk buffering is needed. Unknown purposes are rejected.

The ordinary dashboard at `/` remains the return path. The calendar page
uses the existing origin and profile. Its microphone policy is disabled.
The shared calendar follows dashboard settings, including Hide private
and vacation mode. Personal calendars are outside scope. During Silent
Running leave voice controls unused.

## Verify source selection offline

Run `python3 -B tests/clyde-sandbox.py --check-calendar-sources` on Ubuntu Dev
with the [local prerequisites](clyde-calendar-synthetic.md#run-on-ubuntu-dev).
The check renders both sides, builds disposable kiosk packages and checks
signed requests in memory. It compiles the calendar provider separately
with a fake fetch function. It never opens the dashboard or starts units.
For network isolation run it as the operator in a disconnected namespace.

| Source | Worker render input | Kiosk package option | Vite mode |
| --- | --- | --- | --- |
| Synthetic (default) | `calendar_source=synthetic` | `--source synthetic` | `calendar-rehearsal` |
| Live | `calendar_source=live` | `--source live` | `calendar-live-rehearsal` |

The source is part of every signed permission. A mismatched client,
broker or worker cannot complete a turn. This check happens after the
browser loads, so verify the intended source **before opening the page**.
The ordinary `--calendar` rehearsal and isolated proxy stay synthetic.

## Prepare a review package

On Ubuntu Dev, use the worker's raw 32-byte Ed25519 **public** verification
file and the relay's independently verified OpenSSH host public key. For
offline review use disposable public keys. Never supply private key bytes.
The browser embeds the first input. The second pins the relay for SSH.

~~~sh
python3 -B tests/clyde-sandbox.py --prepare-calendar "$worker_verify" "$relay_host_pub" --source synthetic
~~~

This local command creates a fresh ignored `.abbey/clyde-<10 hex>` directory.
It starts no services. The manifest records the application revision,
selected source, instance, calendar_files mapping and package hashes.
Compare them independently before staging. Use only calendar_instance and
calendar_files from the manifest for the access role. The package contains
the following items.

- `web/` contains only the reviewed HTML, JS and CSS for the web tree.
  Synthetic mode requires a fictional browser intercept. Live mode uses
  the existing read-only dashboard endpoint and rejects marked fixtures.
- `code/` and `private/` map to `/run/<instance>-stage/` outside the web
  tree. Keep staged code root-owned. The latter directory contains only
  public verification material. A separately provisioned client credential
  at `private/broker` and a matching restricted grant are required to run.
- The broker unit uses a temporary user, group www-data and the kiosk's
  own www-data UID for socket admission. It expires after 180 seconds.
  Keep the stage directory separate from the broker runtime directory.

For a live package use `--source live` explicitly. The builder selects the
broker and browser modes together. It does not install or serve the build.
Render the temporary worker with the same source using
`tests/clyde-fixture.yml`, `calendar_test=true`, `calendar_side=worker`
and the [split trust inputs](clyde-calendar-synthetic.md#split-rehearsal-with-separate-approval).
The kiosk renderer sets `calendar_side=kiosk` and `calendar_portal=true`.
Live mode is rejected for loopback fixtures and the isolated kiosk proxy.
Use the pinned worker modules and current Abbey launcher together.

Compare the final argument in both rendered service commands with the
manifest source. Verify the public bytes came from that worker and the
relay pin matches the approved peer. A new signer requires a new build
and broker pin. Keep provider credentials outside the package.

## Inputs for a separately approved activation

Prepare the following before requesting the route switch. Opening the
live application starts normal dashboard reads, even before a question.

- Use a clean approved controller revision and a reviewed Glass Onion
  revision with repeated requests. Keep the normal dashboard release
  active. Check the package revision against the approved application pin.
- Use a fresh `calendar_instance` of the form `clyde-` plus ten lowercase
  hexadecimal digits. Verify the temporary broker authenticates the
  actual www-data UID and the worker verifies the relay. Require the
  matching source, restricted command, pinned SSH and signing public key.
  The socket directory `/run/<instance>-broker` must be owned by the
  matching broker user with group www-data and mode 0750. Its request.sock
  must have the same ownership and mode 0660. The isolated test proxy's
  dynamic group does not meet this contract.
- Build with Vite base `/clyde-calendar/` and the verified public key.
  Check the selected source against both units. Never deploy a disposable
  offline package or open the live page before approval.
- Stage only index.html and the JS and CSS assets under
  `/run/<instance>-web`, owned by root with directories 0755 and files
  0644. Provide `calendar_files` as a mapping from each relative filename
  to its reviewed SHA-256 digest. Generate it from the reviewed build
  independently of the kiosk copy. The temporary page uses the existing
  root location endpoint. Keep release metadata, keys and credentials
  outside the web tree.

Use the existing `ansible/playbooks/clyde-access.yml` from the controller
with exactly `--limit glass-onion`, verified SSH host checking,
`clyde_approved_revision`, `calendar_instance`, and a protected extra-vars
file for the manifest. Use `access_action=calendar-open` in check mode first.
Check mode verifies inputs and predicts the include change. After approval,
applying the same action checks nginx syntax as www-data, reloads on change
and confirms the active generation with an HTTP HEAD request. It does not
launch a browser, submit a question or request a calendar snapshot.

## Proposed live text trial

This plan grants no access. Silent Running stays active throughout.
The earlier cross-host test and repeated synthetic checks cover the
demonstrated behavior. No repeat commissioning run is planned.

1. **Prepare locally.** Verify the approved revisions and the offline
   source checks above. Leave the production voice grant unchanged.
2. **Confirm scope and readiness.** Obtain authorization for temporary host
   changes and live read-only access before proceeding. Use a clean checkout
   of the approved controller commit, including for rollback. Independently
   verify kiosk SSH trust, clock synchronization and the approved revisions.
   Confirm the existing reader targets only the shared Glass Onion calendar
   with read-only access. Leave personal calendars and provider credentials
   outside Clyde. Record the current release, nginx include hash and service
   states. Keep the rollback action and instance ID available.
3. **Activate temporarily.** Provision fresh restricted SSH credentials,
   relay and worker. Build with the worker's verified public key, stage the
   matching web files and start the broker. Verify runtime limits leave
   enough time for the trial and withdrawal. Follow the checks above,
   including check mode and the active instance header. A welcome page or
   an HTTP success alone is insufficient. Abort on drift or wrong identity.
4. **Check the actual kiosk.** In the installed browser and existing profile
   navigate to `http://127.0.0.1:8080/clyde-calendar/`. Confirm the live
   label and a ready dashboard. Use the saved filters, vacation mode and
   existing Busy masking as configured. Ask “What's on the calendar tomorrow?”
   Compare the text with tomorrow's filtered view, including up to three
   items and any remaining count. Accept an accurate empty day. Dismiss and
   ask again on the same services. Check automatic clearing after 15 seconds.
   Allow normal polling. A question must use the current snapshot without
   forcing a refresh or transmitting event text to the worker.
5. **Evaluate and withdraw.** An unavailable reading must never become an
   empty-day answer. After a transient failure, retry with a fresh challenge
   when ready. On persistent failure, wrong results, unexpected access,
   audio or credential exposure, stop and withdraw. Record only revisions,
   result, timing, error class and cleanup status. Keep payloads and
   credentials out of logs. Follow withdrawal below even on success.

## Withdrawal and recovery

1. Return the kiosk to the ordinary root dashboard. Do not leave a loaded
   calendar tab running. Withdrawing routing cannot unload an existing tab.
2. Use the same approved play, limit and instance with
   `access_action=calendar-close`. No build, manifest or running calendar
   broker is required for withdrawal. The ordinary `close` action disables
   voice as well and is inappropriate for this rollback.
3. Verify the calendar generation header disappears, calendar POSTs are
   denied, the ordinary dashboard works and the original voice include
   is restored. The portal falls back to its ordinary index for unknown
   paths, so HTTP 200 alone does not prove activation or withdrawal.
4. Stop the temporary services, revoke the grant and remove the exact
   staging directories and keys. Confirm no remaining sockets, identities
   or listener. The include persists until withdrawn even if runtime files
   expire. Keep the instance ID available through teardown.

A failed switch attempts to restore and reload the known voice-only include
and still reports failure. If the fallback itself fails, stop the temporary
broker and inspect nginx syntax and service status before retrying withdrawal.
If the include differs from both expected versions, reconcile that drift
first. Never overwrite another active generation or reload unrelated services.
