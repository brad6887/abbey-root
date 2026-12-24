# Network identity onboarding

Use this procedure to reserve an existing IPv4 lease and register a managed
host in Abbey DNS. It leaves the host on DHCP. Changing its resolver or
enrolling it in a baseline is a separate operation.

See [network service ownership](../architecture/EDGE01_COMMISSIONING.md#dns-service-deployment)
and [infrastructure enrollment](../../ansible/README.md#infrastructure-enrollment).
The commands use [Glass Onion](../reference/GLASS_ONION.md#management) as an
example. Substitute the inventory hostname, address and interface for other hosts.

## 1. Verify the lease and hardware

From the repository root compare `ansible/inventory/hosts.yml` with the
host's `primary_ip` and `expected_network_interfaces` in host variables.
From an authorized console or existing verified SSH connection run the following
on the target.

```sh
iface=wlp2s0
ip -4 address show dev "$iface"
ip -4 route show default
cat "/sys/class/net/$iface/address"
ethtool -P "$iface"
nmcli -f IP4,DHCP4 device show "$iface"
```

Match the active and permanent MACs, lease address and DHCP server to the
intended device. If the MAC differs, inspect the active profile for cloning
or randomization before reserving anything. For an adapter change follow
[network interface migration](network-interface-migration.md).

## 2. Confirm or reserve the current address

1. Open the AT&T gateway's Home Network status and check the subnet and pool.
   Match the online device by MAC and IPv4. A DHCP lease alone does not prove
   the allocation is fixed.
2. Authenticate to **Home Network → IP Allocation**. Inspect both the MAC and
   the address for conflicting assignments. Record the previous allocation
   state privately. Stop if ownership is unclear.
3. Retain a matching fixed allocation. With authorization, reserve the current
   lease for the verified MAC if needed. Reopen the allocation table and verify
   the saved binding. Leave the client on automatic IPv4. Check the next
   natural renewal without forcing a disconnect.

## 3. Register the forward and reverse records

In Technitium on edge01 inspect both zones and record any prior values and
TTLs. Stop on a conflicting owner or unexpected alias. Keep correct records.
With authorization, add only missing records.

| Zone | Type | Owner | Answer |
| --- | --- | --- | --- |
| `home.arpa` | A | Inventory hostname | Reserved IPv4 |
| `1.168.192.in-addr.arpa` | PTR | Final octet on this /24 | Fully qualified hostname with trailing dot |

Use the existing host TTL of 3600 seconds. If the A record operation creates
the PTR, verify it before adding anything else. Derive the reverse zone from
the actual subnet when working on a different network.

## 4. Validate independently

Run on both Ubuntu Dev and Rocky. Check that the authoritative answers have
`NOERROR`, the `aa` flag and the intended values. The normal resolver must
return the same address for the full and short names and the FQDN in reverse.

```sh
node=glass-onion
addr=192.168.1.242
dns=192.168.1.221
fqdn="$node.home.arpa"
dig @"$dns" "$fqdn." A +norecurse +noall +comments +answer
dig @"$dns" -x "$addr" +norecurse +noall +comments +answer
getent ahostsv4 "$fqdn"
getent hosts "$addr"
getent ahostsv4 "$node"
```

If authoritative answers are correct but a client fails, inspect its resolver
and search domain and allow cached negative answers to expire. A gateway
lookup can differ from an authoritative Abbey answer.

From Rocky, keep the variables above and use a previously verified SSH host
key and the inventory administrator. Run from the repository root.

```sh
ssh -o StrictHostKeyChecking=yes -o BatchMode=yes "bcooke@$addr" hostname
cd ansible
export ANSIBLE_HOST_KEY_CHECKING=True
ansible "$node" -m ping
ansible-playbook playbooks/lab-check.yml --limit "$node"
```

Check the hostname, ping response, MAC match and warnings as well as the
recap. Verify enrollment with `ansible-inventory --graph`. An inventory entry
does not grant peer SSH access. Do not distribute keys to fix a DNS test.
Record the operator's reservation confirmation and the validation results
in the host reference and session update.

## Rollback and Wi-Fi recovery

- If validation fails, isolate the failing layer before undoing changes.
  Restore only the records changed in this operation, including their previous
  TTLs. Remove newly created records only after checking for a linked PTR.
  Requery both zones.
- Restore the previous gateway allocation if the binding was incorrect.
  Preserve the active lease where possible and confirm the actual device
  address from the gateway and console before retrying SSH.
- Registration requires no Wi-Fi reactivation. Before any later client change,
  connect a display and keyboard, verify local administrative login and save
  the previous profile settings securely. The DNS role can reactivate the
  only management connection.
- Check `nmcli device checkpoint --help` locally. Prove timed rollback and
  persistent profile recovery under supervision before relying on them remotely.
  If access drops, let the checkpoint expire, retry by IP and inspect the
  lease. At the console check `nmcli device status`, `ip route` and
  `resolvectl status`. Restore the known-good profile if necessary and verify
  a fresh SSH login from Rocky before removing the console.
