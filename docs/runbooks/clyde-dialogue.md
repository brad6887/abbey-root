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
   fields from key.pub into the protected grant list. The staged drop-in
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
   using its staged dialogue.conf. Verify the fixed Hop destination and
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
