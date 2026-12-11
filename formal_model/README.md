# formal_model

The TLA+ library that vendor models are written against in Model Construction
and Checking (`matterlens model` / `matterlens check`).

```
MatterCore.tla       Matter semantics: certificate chains, ACL and CheckACL,
                     PASE / CASE, IPK, commissioning window and who knows
                     its code, RemoveFabric; CoreStructuralInvariant.
                     A library: no Init, no Next.
ThreatModel.tla      the threat model, fixed: the parties (OwnerDevices,
                     AdversaryEntities), the owner's grant record homeRole
                     (GrantGuest / RecordRevocation), and what the guest can
                     do beyond the vendor's APIs (four actions; each vendor
                     lists them in its ThreatNext, so traces name them)
Properties.tla       the two security properties over the threat model:
                     escalation (a normal guest cannot Administer a device)
                     and persistence (a removed guest can neither operate one
                     nor come back through a window left open); and
                     reachability witnesses
MatterCoreTest.*     a standalone harness for MatterCore (chip-tool and one
                     device; use -simulate)
examples/Acme.*      a fictional vendor model: the pattern vendor models follow
```

A vendor model `EXTENDS Properties`, binds `AdminRoles` (the home roles that
count as admin) and `WindowRoles` (normal roles that may put a device into an
ecosystem of the guest's own) in its cfg, and writes everything the vendor does: its
entities (a hub only if it has one), initial state, cloud APIs, Matter flows,
sharing and removal (the grant record plus the vendor's own effects), and a
`Next` that includes `ThreatNext` (the guest's four actions, as in the template). The library holds only what must be the
same for every vendor: Matter, the threat model and the properties. How an
agent writes one is in [`skills/matter-modeling`](../skills/README.md).

## Threat model

Fixed here (`ThreatModel.tla`) and instantiated by each vendor model. The
owner temporarily shares a home or a device with a guest through the vendor's
cloud, and later revokes it; Matter multi-admin is not a way of sharing here,
but something the shared guest may use to add a device to an ecosystem of its
own. The guest is the adversary: it fully controls its app and rooted phone
(calls APIs directly, with any parameter the API accepts), may bring its own
Matter devices, and knows what is public or advertised on the LAN, and the
owner's identifiers once the home has been shared with it, and the code of any
commissioning window it opened or was given. While shared, it may briefly and
non-invasively handle the owner's devices (press buttons such as factory
reset, read a printed setup code). Revocation is the owner's act (the grant
record); what the vendor's system does about it is each vendor model's, and is
what persistence checks. It cannot read or alter other parties' traffic or use
the owner's account. Goals: control of the owner's devices after revocation
(persistence), or beyond the granted role (escalation); only devices still in
the owner's home count, since a device the guest takes for itself is not a
delegation flaw.

What counts is what the owner cannot see in the app. A fabric of the
guest's own counts only where its role should not have been able to add one.
Credentials, ACL entries and open commissioning windows always count.

## Checking

`matterlens check` runs the full matrix on a model run
([`docs/modeling.md`](../docs/modeling.md)); `tlc-check`
([`toolbox/tlaplus`](../toolbox/tlaplus/README.md)) checks one module by hand,
finding these library files when they are not next to it:

```console
toolbox/tlaplus/bin/tlc-check formal_model/examples/Acme.tla --inv RevokedCannotOperate \
    --set 'SharedRoles={"Admin"}'
```
