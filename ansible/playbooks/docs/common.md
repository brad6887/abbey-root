# common.yml

Applies common configuration to baseline_targets.

For members of `git_sync_targets` this includes the global Git identity, fast-forward-only pull policy, automatic
remote pruning, and SSH transport for GitHub. Existing Abbey Root and Bread
Pitt checkouts can be audited and normalized with `abbey git`. GitHub's
published ED25519 host key is installed without an interactive first
connection.
