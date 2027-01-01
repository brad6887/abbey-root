# Clyde calendar synthetic rehearsal

Silent Running. Only the fixed tomorrow question is admitted. This procedure
has no live mode. Never use the installed dashboard, a personal browser
profile, calendar cache, provider, audio pipeline or model.

## Placement and trust

The inventory and managed roles define the following production path.

- On glass-onion, nginx forwards voice requests to clyde-broker (group
  www-data). The broker uses a dedicated client credential and pinned
  ubuntu-dev01 host key. The production grant admits only clyde-voice-v1
  from the kiosk. On ubuntu-dev01 the clyde-relay login passes framed
  requests to clyde-voice through its 0660 socket in a 0710 directory.
  The separate dialogue hop to ai-worker01 has no calendar role.
- The [reader](glass-onion-calendar.md) belongs to glass-calendar on
  glass-onion. Its 0700 runtime holds the private snapshot socket.
  The systemd socket proxy exposes /run/glass-calendar.sock to www-data
  at 0600. The rehearsal grants no membership or access to either path.
  Do not inspect reader credentials, query the endpoint or use health
  checks that read cached data.

The [local runner](../../tests/clyde_calendar.py) exports the application
and every Glass Onion Python module from the same Git commit. Its REV
constant is the pin. The checkout supplies installed frontend dependencies.
The browser supplies a marked fictional snapshot via Playwright interception
of /fixtures/calendar.json and keeps filters, titles and answers local.
The browser has its own dynamic user and private profile. The isolated
proxy can run the [kiosk nginx routes](clyde-calendar-routing.md) or
forward HTTP directly to the broker for a transport-only check. The
Unix broker verifies the proxy UID, origin, challenge and request shape.
The SSH envelope contains the fixed question, synthetic source, client ID,
token, nonce and deadline metadata. No settings or events are needed.
The forced command checks clyde-calendar-v1 and authenticates the worker
socket. The worker also checks the relay UID.

The worker creates an Ed25519 signer in memory. Only its raw 32-byte
public key leaves the worker, through an owner-only file. The broker
receives it via LoadCredential and the synthetic build takes its hex
encoding. Both verify the permit independently. The original five-second
budget applies to each request. A fresh question uses a new challenge and
client ID on the same services. Never extend a deadline or reuse a grant.

## Run on Ubuntu Dev

Use the existing contributor Ansible environment, system Python with
cryptography, OpenSSH, Node 24 and the adjacent application's installed
dependencies and Playwright browsers. Require an unprivileged operator
with noninteractive sudo for isolated transient units, synchronized time
and sufficient space in the user's tmpfs runtime. From Abbey Root run

~~~sh
python3 -B tests/clyde-sandbox.py --calendar
~~~

The driver copies dependencies, renders two split previews and a separate
loopback configuration, and starts **only** the loopback units. The default
check requires no nginx. It denies a wrong pin and wrong client, exercises
two signed questions, confirms a fresh broker can reuse the worker, then
checks timeout and outage. The nginx variant also exercises Firefox and
checks activation and withdrawal.
The CLI prints only status and test labels. Avoid verbose SSH or Ansible,
browser recordings and payload dumps. Review only the named test units
for marker leakage. Normal systemd and sudo lifecycle metadata can persist.

## Split rehearsal with separate approval

The [first supervised run](../session-updates/2027-01-01-clyde-calendar-services.md)
passed. Each future run requires fresh authorization and credentials.
There is no remote execution switch. The two localhost rendering passes
are preparation for a supervised split run. Do not copy the local
workspace, generated private keys or development UID assignments to
another host. Require verified management SSH on both hosts, a clear
temporary port, functioning systemd IP filtering, Python and browser
dependencies and a confirmed source address. Stop if any prerequisite
would require an additional installation, firewall or trust change.

1. Confirm NTPSynchronized on both machines and bound their wall-clock
   difference using repeated bracketed timestamps over authenticated SSH.
   Require a worst-case difference below 100 ms before and after the test.
   Start the signer before admission. Never adjust clocks.
2. Use a fresh random clyde-<10 hex> prefix. Reserve only the local
   role identities with the runner's transient UID holders. Generate the
   broker client key on glass-onion and relay host key on ubuntu-dev01
   using the runner's Ed25519 options in private tmpfs directories.
   Exchange and independently compare only public fields over verified
   management channels. Use the pinned Rocky management path when direct
   kiosk trust is unavailable. Check its saved Ed25519 pin against the
   kiosk host public key over strict SSH. Keep agent forwarding disabled.
   Stage the exported modules, calendar_service.py and namespace passwd
   file. Only the worker needs model_turn.py. The kiosk's per-login tmpfs
   can disappear between SSH connections. Use a 0700 operator-owned
   /run/<prefix>-stage on the kiosk and verify the SHA-256 hashes of copied files.
   Stage the disposable Playwright runtime and probe there without
   installing packages or using the logged-in browser.
3. Render tests/clyde-fixture.yml locally with calendar_test true, the
   runner's maps, each host's actual local IDs and private workspace,
   calendar_side worker with the broker public key as calendar_peer_key,
   then calendar_side kiosk with the relay public key. The split files
   restrict the relay to the inventory worker address on TCP 21421 and
   the grant to the kiosk address. Check the pin includes the port.
   Include the local and remote UID holder definitions during controller
   verification. Map the rendered kiosk workspace paths to its private
   staging directory before verifying the kiosk units there. Verify unit
   files, grant, IP restrictions, source hashes and permissions before
   starting services. Check the attached ingress and egress filters on
   both network-facing units before admission. Never run a production play for this test.
4. On ubuntu-dev01 start only the private worker and restricted relay.
   Transfer the verified signing public bytes to the kiosk as private/verify.
   Build only calendar-rehearsal with that public pin. On glass-onion start
   only the broker, proxy and disposable browser using the runner's
   sandbox properties. Only the broker and relay need LAN access.
   Check 0750 directories, 0660 peer sockets, 0400 broker key, isolated
   browser network and inaccessible production paths.
5. Require correct repeated fictional answers, existing filters, denial
   of replay and wrong keys, safe outages and no live requests. Check
   outbound data, storage and service logs for marker leakage, then verify
   teardown. Live text still needs a separate decision.

## Teardown

Stop the exact browser, proxy, broker, relay and worker units for this
run on their respective hosts, then release their UID holders. The
runner uses collect-on-exit, a 35-second browser limit, 180-second
services and holders capped at 240 seconds. Confirm units, credential
mounts, sockets, temporary grants, private directories and listeners
are gone. Check the original production service start times. After an
interrupted controller, inspect only the recorded run prefix, remove its
empty /run/<prefix>-code mount point after unmount and clean its specific
temporary workspace. Remove the kiosk staging contents as the operator
and use privileged rmdir on its exact empty directory under /run.
Expiry of a unit does not erase a stranded controller
workspace. Do not use wildcard removal or restart production services.
