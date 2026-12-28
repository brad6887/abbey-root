# Clyde dialogue provisioning candidate

Development only. Require approved committed application and Abbey revisions,
synchronized clean Rocky checkout and explicit host-change authorization.
Do not run this through the administrator key synchronization play.
No firewall, listener, daemon, dashboard or model changes are required.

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
