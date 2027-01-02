# Clyde dialogue provisioning candidate

Require approved committed application and Abbey revisions,
synchronized clean Rocky checkout and explicit host-change authorization.
Do not run this through the administrator key synchronization play.
Preserve system SSH, firewall, shared Ollama and existing dashboard integrations.

## Before provisioning

Use Abbey inventory and strict verified controller SSH. Verify the actual
source seen by the worker server matches the development inventory address.
Confirm direct DNS and port 22, host fingerprint independently, effective
sshd and PAM policy, no alternate authentication, sudo grants, other
group members or conflicting paths. Check that the interpreter supports
Python 3.11+, curl supports the fixed options and the dedicated shell is
permitted. Require a disposable account lifecycle rehearsal before live
use. Review cgroup placement, file isolation and logging separately.
The login shell confines commands but does not create an OS filesystem jail.

Export only conversation.py, transport.py and dialogue.py from the approved
Glass Onion voice directory to the controller under
`/var/lib/abbey/clyde/<application-commit>/`. Verify each SHA-256 against
the approved revision. Keep manifests and public trust inputs protected
outside Git. Never pass key material inline. Use a protected extra-vars
file and avoid verbose or diff output. From the Abbey ansible directory
use the existing controller configuration. Start with check mode.

## Candidate sequence

1. Run `ansible-playbook playbooks/clyde-credential.yml --limit ubuntu-dev01 --check -e @<protected-client-vars>`.
   Supply clyde_approved_revision (full Abbey commit), clyde_generation
   (fresh 16 lowercase hex characters) and clyde_pin (verified bare
   Ed25519 host public key). After approval repeat without check mode.
   The key stays on the initiating host. Move only the verified public
   fields from key.pub into the protected grant list. Staging
   does not start or reload a service.
2. Run `ansible-playbook playbooks/clyde-dialogue.yml --limit ai-worker01 --check -e @<protected-server-vars>`.
   Supply the same Abbey revision, clyde_action install, clyde_release
   (application commit), clyde_manifest (filename to SHA-256), clyde_keys
   (one or two bare Ed25519 public keys). Initial check mode cannot inspect
   absent account paths. After approval install, repeat for zero drift and
   use audit for read-only comparison. Do not replace running modules in
   place during a release upgrade. Revoke and drain before changing code.
3. Verify locked password, no supplementary or administrative privileges,
   denied shell, forwarding and wrong source, exact forced command,
   credential ownership, host trust and approved limits. The existing
   shared daemon settings are outside the role. Stop if any gate fails.
4. Separately bind the reviewed generation to the approved voice unit
   using the activation procedure below. Verify the fixed Hop destination and
   service UID with a fresh bounded turn. No developer credential fallback.

## Rotation and withdrawal

Prepare a new generation. With clyde_action rotate, admit both public keys,
verify the new service credential, then retain only the replacement and
prove the retired key is denied. Never reuse a generation with a changed pin.
For compromise use revoke immediately, drain the dedicated sessions, withdraw
the client credential and verify denial. For retirement, after checking
no sessions remain use remove. The role leaves root-owned artifacts and
does not delete home contents or terminate processes. Inventory residual
paths and the private group before any separately approved cleanup or UID
reuse. Never remove shared keys or restart Ollama.

## Ubuntu Dev system worker

Use the system manager only. Leave the developer user service untouched.
From ansible/ use a clean approved controller with verified inventory host
keys and protected input files. Preview each operation before separately
approved execution without --check.

```sh
ANSIBLE_HOST_KEY_CHECKING=True ansible-playbook playbooks/clyde-voice.yml --limit ubuntu-dev01 --check -e @/protected/worker-vars.yml
```

Before installing, verify that the inventory LAN destination presents the
pinned ai-worker01 key and sees the exact Ubuntu Dev source in the grant.
The system worker alone binds its root-owned hosts file over /etc/hosts.
Check resolution inside its mount namespace before accepting service access.
Inventory drift blocks audit and activation. Withdraw and reinstall after
reviewing a route change. Never widen the grant to compensate for DNS.

Supply clyde_approved_revision and voice_action. Use these operations in order.

1. With install, supply voice_release (full application commit) and
   voice_manifest (reviewed SHA-256 map for conversation.py, isolated_service.py,
   model_turn.py, piper_audio.py and transport.py). Export these like the
   dialogue modules. Install only while withdrawn. Verify locked nologin
   identity, no sudo, supplementary groups or SSH access and disabled unit.
2. Separately verify the entire offline asset tree under /opt/clyde/voice/assets
   against approved hashes and root ownership, including talk and voice
   environments, base.en, alan.onnx and its JSON sidecar. The role checks
   selected paths only. Stage and grant as above.
3. Use activate with voice_manifest, clyde_generation and clyde_pin.
   The root-owned active selector under /etc/clyde/credentials chooses
   one generation for both systemd LoadCredential inputs. There is no
   CLYDE_DIALOGUE environment override. Changing generation stops the
   worker before switching. Startup failure triggers withdrawal.
4. Use audit with the same expected values for read-only status and policy
   checks. Independently verify socket access and a bounded authenticated
   exchange. During overlap activate the replacement and test it before
   retiring the old grant. On failure withdraw, then reactivate a still
   authorized known-good generation only after resolving the cause.
5. For retirement revoke server access, withdraw to stop and disable the
   unit and unlink the selector, then purge each retired clyde_generation
   separately. Verify denial and inactive status. Use remove only after
   checking ownership and completing purge. Review offline assets separately.

## Offline assets for worker step 2

On Ubuntu Dev, run
`python3 -B tests/clyde-assets.py /private/work-directory` from the approved
Abbey checkout as the preview asset owner. Use an empty owner-only temporary
directory on local storage outside Git. The packer reads the existing
offline environments and selected weights using the model fixture layout.
Use the matching sibling Glass Onion checkout and a private directory
on Linux x86_64 with Python 3.12. The packer checks installed RECORD hashes,
excludes pip and bytecode, and writes inventory.json alongside the tar.
Compare its file map (including versioned distribution paths), model
hashes and platform with independently trusted inputs. Retain the approved
manifest and digest outside Git. Never derive the play's expected digest
from the staged file or automatically feed packer output to the play.
Review the complete package inventory, dependency versions, model rights
and digests independently. The printed digest alone establishes no trust.

After approval, place only the mode 0600 bundle at
`/var/tmp/clyde-voice-<sha256>.tar` on the same host without replacing
existing files. Use the worker play with voice_action assets and
voice_assets_sha256 set to the independently approved digest. Require
withdrawn, disabled and inactive state. Check mode verifies in temporary
storage. Allow room for the bundle, snapshot and expanded tree. Apply only
after review, repeat for zero drift, then remove the temporary bundle.
No asset changes occur on a conflicting tree. Stop for separate review on
drift. Before retiring the group, secure retained assets against group ID
reuse. The worker removal operation preserves model data.

## Combined commissioning readiness

The approved source export and host trust are independent inputs. Use
`ANSIBLE_HOST_KEY_CHECKING=True` and process-specific strict SSH options
with preverified host keys, including for checks. Use only the exact host
limits above. Review the complete change and recovery plan before any play.

| Operation | Input and expected result | Evidence and gate |
|---|---|---|
| Controller and export | Clean approved Rocky revision, both inventory entries, verified application export and two SHA-256 maps as above | Syntax and isolated copies tested. Recheck inventory, committed hashes and administrative recovery before use. |
| Client identity and unit | Voice install with five modules creates the locked system user and disabled system unit | Container account cycles passed. Verify effective groups, sudo denial, unit scope and no overrides on a system manager. |
| Offline models | Assets operation with private archive and independent digest yields verified worker-readable tree | Isolated use passed. Compare the package with the existing private approval before installation. |
| Credential preparation | Credential play with new generation and verified pin stages a private pair and trust file without selecting them | Isolated staging passed. Check ownership and effective pin on the supervised path. |
| Dialogue identity and adapter | Dialogue install with three modules and staged public grant creates locked account, fixed login executable and source restriction | Container install and audit passed. Confirm actual PAM, restricted SSH, source, forced command and denied forwarding. |
| Activation and admission | Voice activate with approved generation, pin and manifest supplies systemd credentials and creates the 0660 request socket | Installed guest unit tested. Recheck managed UID, peer denial, no agent and denial on bad trust. |
| Complete exchange | Submit bounded controlled input as worker UID. Expect base.en recognition, restricted SSH, loopback dialogue, contextual follow-up and non-silent Alan at 1.1× | Guest turns passed with synthetic dialogue. Require real shared inference separately. |
| Recovery | Restart only the disposable system worker, exercise cancellation, overlap and withdrawal as above, then prove fresh recovery | Installed guest lifecycle tested. Repeat with both installed roles and verify no late response. |
| Audit and rollback | Compare voice and dialogue audit with expected manifests, pin and grants. Revoke, drain, withdraw, verify denial and inspect inactive state before retirement | Guest audit and retirement tested. Retained files require separate review before reusing IDs. Review partial account creation manually before retry because the identity guard rejects incomplete account/unit pairs. |

## Disposable supervised rehearsal

Use `tests/clyde-supervised.py` only in a fresh, private Ubuntu 24.04
systemd-nspawn guest with a running system manager and delegated CPU,
memory and pids controllers. The earlier contributor container without
PID 1 systemd cannot substitute. Use a throwaway root filesystem, root:root
0755 at its root, under a private parent. Never share host credentials,
host manager sockets, home directories, SSH agents or writable host mounts.
Use a unique clyde-h3- machine name, private network with only lo, no
registration or journal link, and a bounded transient parent service.
Require an independent cleanup path even if the guest test exits early.

1. Use the contributor test environment (Ansible Core 2.16, Python 3.12,
   sudo, systemd, libpam-systemd, curl, libgomp1 and OpenSSH client/server).
   Remove inherited host keys and machine ID in the image before boot.
   Generate guest-only SSH host keys and run ssh.service on port 22 only
   inside the isolated network. Resolve ai-worker01 and ubuntu-dev01 to
   127.0.0.1 in the guest. Check PID 1, D-Bus and logind health.
2. Inside the guest place the approved application voice export in
   /root/voice, both roles under /root/ansible/roles, the reviewed
   fixture under /root/tests and the reviewed mode 0600 archive under
   /var/tmp as above. Check REV and DIGEST against the reviewed inputs.
   No key, model or guest image belongs in Git.
3. Only after checking isolation create the guest-only marker
   /run/clyde-h3-disposable. From /root there, with the contributor
   Ansible environment on PATH, run `python3 -B tests/clyde-supervised.py`.
   The guarded driver calls role tasks directly with local inventory for
   each alias. The production controller wrappers are syntax-checked
   separately. Service state comes from the guest manager. Expected
   missing-key and missing-pin activation failures must leave it disarmed.
4. The socket client runs as the worker UID. The loopback HTTP fixture
   checks the fixed model, recognized question and prior pair. It is
   deterministic and has no GPU. No external inference is performed.
   Require validated audio and fresh recovery after interruption.
5. Confirm role withdrawal, purge and retirement. Always stop the unique
   parent unit, verify guest processes and mounts are gone and destroy
   only that disposable root and workspace, including retained model data,
   guest host keys and test grants. Never run the removal test on a
   permanent host.

## Managed appliance admission and rollback

For the combined installation use [managed calendar deployment](clyde-calendar-managed.md).
Its pinned manifests include the calendar transport. Withdraw the calendar
route and grant separately before a full voice shutdown.

Use the private 4,001-file bundle approved for household use on December 29.
Compare with the digest in Glass Onion’s CLYDE_VOICE.md, Alan production gate.
Use the frozen Qwen profile (thinking off, 160 tokens). Confirm the installed
model digest before admission. No shared model settings change.

1. On Ubuntu Dev use a clean detached worktree of the approved Glass Onion
   commit if local records exist. Set PORTAL_WORKTREE to its absolute path.
   Run `bash scripts/portal/build "$revision" "$private_output" --managed-clyde`.
   Default builds omit capture. Keep the previous release and its matching
   protected Traffic configuration available.
2. From the clean Rocky checkout use `playbooks/clyde-access.yml` with one
   exact --limit, clyde_approved_revision and access_action. Check before
   applying. For broker and relay set access_release to the reviewed backend
   commit and access_manifest to the three reviewed SHA-256 entries for
   conversation.py, isolated_service.py and transport.py in the fixed export.
3. Install worker, assets and dialogue as above, keeping the worker stopped.
   On glass-onion use broker with a fresh generation and independently
   verified Ubuntu Dev host pin. On ubuntu-dev01 use relay with broker_public
   from the staged public sidecar. Check the private host mappings, actual
   source grants, fixed commands and denial of unrelated operations.
4. Activate the worker, then start the appliance broker with start. Check
   socket ownership and cancellation with bounded synthetic input. Check
   restart recovery before admission. No development forwards are needed.
   Follow portal release controls. Use open on glass-onion for the exact
   challenge and turn routes. Verify nginx, no-store, same-origin enforcement
   and dashboard health. Reload the kiosk under supervision. Confirm the SP92
   permission and Shift+C, release, mute, interruption and audible idle start.
5. To withdraw use close on glass-onion, verify route denial, stop the broker
   with stop, revoke relay access on ubuntu-dev01, withdraw the worker and
   revoke dialogue access. Drain dedicated connections. Roll back the portal
   to the retained release with its matching protected configuration and reload
   the kiosk to remove capture. Closing the routes alone blocks transmission
   but does not remove the browser control. Preserve model assets and pins.
   For Llama fallback verify the installed llama3.2:latest digest and use the
   reviewed dialogue export from Glass Onion 2e9ed8edb3b0328e72e9724eb36aeda592209c62
   while withdrawn. Audit the new manifest and test a bounded turn before
   reopening. Never replace the shared listener or use a development tunnel.

## Project awareness candidate under Silent Running

Development only. Obtain separate approval before managed changes and again
before physical acceptance. Keep the normal broker, SSH grants, model assets,
dialogue release and dashboard intact. Use the Glass Onion voice guide for
source review and the shared-room selection rules.

### Prepare after Abbey session closeout

1. Use the project source status and inspect commands after the session is
   committed. Explicitly review the source proposal and the separate spoken
   selections. Do not automate approval from a journal or session title.
2. On the trusted development host verify all approved source revisions,
   selected records and absence of unintended private data. Run the following
   from Glass Onion in a private workspace outside any publication root.

```sh
umask 077
work=$(mktemp -d)
version=$(date +%s)
python3 -B voice/project_export.py --review
python3 -B voice/project_export.py "$work/report" --version "$version"
python3 -B voice/project_export.py "$work/check" --version "$version"
cmp "$work/report" "$work/check"
sha256sum "$work/report"
```

3. Review the complete candidate privately, including dates, selected count,
   exclusions and removals. The epoch must be genuine build time. Schema 2 has a seven-day
   review reminder independent of source dates and authorization. Keep the reviewed SHA-256 separately
   under operator control. A checksum copied alongside an untrusted file
   cannot authenticate its publisher. An incomplete checkout is a stop gate.
4. Rehearse in a new empty 0750 subdirectory of the private workspace. Run
   project_install.py with init as below using the development identity, then
   run project_managed_eval.py against that store. Remove only disposable
   files after recording results. Keep deployment inputs off the website.

### Proposed managed operation after approval

Use the existing worker withdrawal sequence and approved clean controller
checkout. Preserve the previous release, digest map and credential generation.
Use the existing voice install, audit and activate workflow with the explicit
boolean voice_projects set true in protected YAML and the seven-file
voice_manifest. Add only project_text.py and project_bundle.py to the original
five reviewed files. Never add Git, the writer, developer keys or the source
checkouts to the worker. Verify /opt/clyde/projects is an empty root-owned
0750 directory in group clyde-voice before first initialization.

Use the existing protected controller file transfer for the approved data and
a separate root-only operator directory containing reviewed project_install.py,
project_bundle.py, project_text.py, transport.py and conversation.py. Verify
each digest against trusted inputs before execution. Run only from this
directory as the authorized installer. Use the actual externally approved
digest for PIN and the protected candidate path for FILE. Do not use these
commands against production during staging.

```sh
store=/opt/clyde/projects
/usr/bin/python3 -B project_install.py init "$store" --file "$FILE" --sha256 "$PIN"
/usr/bin/python3 -B project_install.py inspect "$store"
```

Use init once only. Repeat the review procedure and use refresh instead of init
for each newer approved version. The writer locks the directory and fsyncs the
digest-named file before atomically replacing current. Both are root-owned
0640 with the directory group. Check for interrupted orphan files after a
failure and protect those outside the reader group. The worker rereads on
each turn. Review the digest, version, review and authorization dates, count and all source revisions.
Do not grant the service write access. No timer or new daemon is required.

### Review and renew unchanged schema 2 evidence

Consult the Glass Onion voice guide for the six checkouts and the pinned
Register archive. Inspect the integrity digest, original build version,
review date and authorization deadline separately. Review current source
approvals, changes and withdrawals before renewing. If a source needs
removal, refresh with the reduced set instead. Missing selected rows block
a build until the operator reconciles both selection policies.

Use the same trusted file, digest and store as above with the explicit
`renew` operation in place of `init`. This authorizes only the currently
pinned schema 2 digest for another seven days from review. It does not
refresh source dates, change the original review reminder or clear the
withdrawal ledger. Expired authorization blocks the store. Repair preserves
the existing deadline. Schema 1 still expires on its original schedule.
No automatic renewal or production operation is authorized here.

### Withdrawal and rollback

Remove unwanted selections, build a newer candidate and refresh. Verify the
old response is unavailable with a fresh conversation and the retired blob
is gone. For urgent containment withdraw the worker before updating. Old
identities remain denied by the protected ledger. For rollback rebuild a
reviewed safe subset at a newer version, preserving original dates, and use
rollback in place of init. It may only narrow the current set. Never restore
an old pointer. A new paraphrase requires human review.

For a lost or damaged payload use repair with the exact currently pinned,
unexpired bytes or refresh with a newer approved version. If current is lost,
corrupt or full, stop, preserve files and reconcile against operator records
before recovery. Never reinitialize to clear denials. For application rollback
withdraw the worker and install the previous five-file release with
voice_projects false. Verify both optional modules are absent. Preserve the
protected ledger and service credentials. Audit and activate the matched
release before reopening the normal Shift+C path.

### Supervised physical checks after separate approval

- Verify the regular dashboard, microphone selection, mute, release and interruption.
- Ask about current work, follow up on training requirements and change topics.
- Confirm a new session or timeout clears references and private requests are refused.
- Check ordinary conversation with missing evidence in staging, then verify
  the real managed dialogue hop, latency and playback on the approved release.
- Check Calendar, Traffic, weather alerts and kiosk navigation. Record the
  operator's observations before accepting the release.
