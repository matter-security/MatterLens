# The library: what a vendor model uses

The vendor model `EXTENDS Properties, TLC` (`TLC` for `:>` and `@@` in
`Init`); `Properties` extends `ThreatModel`, which extends `MatterCore`.
This is the part of them a vendor model needs; the files themselves are next
to your model.

- `MatterCore`: Matter semantics (certificates, ACLs, PASE/CASE, the
  commissioning window and its codes, RemoveFabric). Matter steps only.
- `ThreatModel`: fixed by MatterLens: the parties, the owner's grant record
  `homeRole`, and what the guest can do beyond the vendor's APIs (four
  actions, which your `ThreatNext` lists). You instantiate it; you do not
  change it.
- `Properties`: the two security properties and the reachability witnesses.

Everything the vendor does, including routine steps (apps generating keys,
opening CASE, control through a hub, sharing and removal), you write in the
vendor model; `examples/Acme.tla` shows the usual ones.

## State

| Variable | Meaning |
| --- | --- |
| `entities` | `[Entities -> EntityRecord]`: per entity its private `keys`, held `certs`, `epochIPKs` it knows, intrinsic `baseMatterRoles` (`"MatterDevice"`, `"PASECommissioner"`); for devices also `installedFabrics`, `acl`, `trustedRoots`, `commissioningWindow` (`"Open"`/`"Closed"`), `windowCode` (`"Setup"`: the printed code, `"Fresh"`: one its opener chose), `setupCodeHolders` / `windowCodeHolders` (who knows each), `fabricIPKs`, `onOffStatus` |
| `certificates` | issued certificate id -> `[kind, subjectPublicKey, issuer, fabricId, nodeId, cats]` |
| `allocatedKeyPairs` | key pair ids in use |
| `paseSessions`, `caseSessions` | active sessions (records; presence = active) |
| `homeRole` | the owner's grant record per app: the role of `HomeRoles` the owner gave the guest, `"None"` (never shared) or `"Removed"` (the owner revoked it). It records what the owner did; what the vendor does on sharing and removal is your actions' business |

Declare your own variables for vendor state (e.g. a CAT version the cloud
signs), and define `vendorVars` (your variables) and `vars` (`<<coreVars,
homeRole, vendorVars>>`; with no variables of your own, `<<coreVars,
homeRole>>` and no `vendorVars`). Every action must say what it leaves unchanged:
MatterCore's actions do for `coreVars`, ThreatModel's for `coreVars` and
`homeRole`; your actions add the rest.

## Constants you assign in the cfg

From MatterCore: `Entities`, the pools `CertificatePool`, `KeyPairPool`,
`FabricIdPool`, `NodeIdPool`, `CATIdPool`, `CATVersionPool`, `EpochIPKPool`,
and the sentinels `SelfSigned`, `NoFabricId`, `NoNodeId`, `NoCertificate`.

From ThreatModel: `ownerApp`, `guestApp`, `HomeRoles` (must contain
`"Owner"` and `"None"`), `SharedRoles` (what the owner may grant the guest),
`OwnerDevices` (the protected devices), `AdversaryEntities` (`guestApp` plus
any device the guest brings). Your other entities (the cloud, hubs) are your
own constants.

From Properties: `AdminRoles` (the home roles that count as admin; every
other shared role is a normal guest) and `WindowRoles` (normal roles that may,
by design, put an owner device into a fabric of the guest's own). A role is
admin when the vendor lets it manage the home's devices (add and delete
them), whether or not it can also manage members. A normal role is in
`WindowRoles` when the app shows it a way to add a device to another
ecosystem (Matter multi-admin: it opens a commissioning window); `{}`
otherwise.

## Building records

- `CertificateRecord(kind, subjectKey, issuer, fabricId, nodeId, cats)`;
  `kind` is `"RCAC"`, `"ICAC"` or `"NOC"`; an RCAC's issuer is `SelfSigned`.
- `PublicKey(kp)`, `PrivateKey(kp)` for a key pair id.
- CATs: `[id |-> i, version |-> v]`; ACL subjects `NodeSubject(nodeId)`,
  `CATSubject(cat)`; privileges `View`, `Operate`, `Manage`, `Administer`.
- ACL entry: `[fabric |-> <<rootPublicKey, fabricId>>, privilege |-> p,
  authMode |-> "CASE", subjects |-> {...}]`.
- `CommissionedDevice(keyPair, noc, chain, rcac, fabric, acl, epochIPK)`: an
  owner device already commissioned into the home (the usual initial state).
  The owner has its printed setup code: add `EXCEPT !.setupCodeHolders =
  {ownerApp}`.
- `FactoryNewDevice({"MatterDevice"})` (window open with the setup code, nothing installed) and
  `NonDeviceEntity(baseRoles)` (e.g. `{"PASECommissioner"}` for a phone) as
  the base of each entity's initial record; change fields with `EXCEPT`.

## Actions (use these for Matter steps)

| Action | What it does |
| --- | --- |
| `GenerateKeyPair(entity, kp)` | a non-device entity mints a key pair |
| `IssueCertificate(issuer, holder, issuerCert, newCert, kind, subjectKey, fabricId, nodeId, cats)` | `issuer` (controls `issuerCert`'s key) signs a certificate for `holder`'s key; the holder gets it with its chain |
| `IssueCertificateWithIPKs(..., ipks)` | the same, also handing over epoch IPKs the issuer knows |
| `CommissionOverPASE(commissioner, device, signer, issuerCert, deviceNOC, deviceKeyPair, fabricId, deviceNodeId, caseAdminSubject, epochIPK)` | PASE + CSR + device NOC signed by `signer` + AddTrustedRoot + AddNOC: the device installs the fabric, its NOC, an Administer entry for `caseAdminSubject` and the IPK; PASE stays open. The commissioner must know the open window's code (`KnowsWindowCode`) |
| `CommissioningCompleteOverCASE(completer, device, caseSession, paseSession)` | closes the window and ends PASE; needs Administer over CASE |
| `EstablishCASE(initiator, device, initiatorNOC, responderNOC)` | needs usable NOCs, trusted roots and the fabric IPK |
| `CloseCASE(caseSession)` | |
| `Toggle(entity, device, caseSession)` | On/Off over CASE; needs Operate |
| `WriteACL(entity, device, session, entry)` / `RemoveACLEntry(...)` | over CASE with Administer, or over an open commissioning PASE (implicit admin) |
| `OpenCommissioningWindow(entity, device, caseSession)` | Administer over CASE; opens the window with a fresh code that only `entity` knows |
| `OpenCommissioningWindowFor(entity, device, caseSession, codeHolder)` | the same, for a code `codeHolder` chose and only it knows (e.g. the app computes the verifier, the hub sends the command) |
| `PassWindowCode(from, to, device)` | out of band: `from` hands the open window's code to `to` (a QR code shown, the code relayed by the cloud); use it where the profile shows a code being passed |
| `RevokeCommissioning(entity, device, caseSession)` | Administer over CASE; closes the window, aborting a commissioning in progress |
| `RemoveFabric(entity, device, caseSession, fabric)` | Administer; does not close an open window; removing the last fabric opens the window with the setup code |

ThreatModel, for sharing and the guest:

| Name | What it is |
| --- | --- |
| `GrantGuest(role)` / `RecordRevocation` | the record side of sharing (from `"None"` or `"Removed"`) and revoking (to `"Removed"`): they only set `homeRole'`. Your share and removal actions conjoin them with what the vendor does, e.g. `RemoveMember == RecordRevocation /\ UNCHANGED <<coreVars, vendorVars>>` when removal only changes the cloud record, or with a hub deleting the guest's fabric when it does that |
| `ThreatNext` | what the guest can do beyond the vendor's APIs: the four actions below, each given your `vendorVars` (left unchanged). Define it as the template has it and keep `\/ ThreatNext` in `Next`; each action is then named in traces. The actions: |
| `AdversaryWriteACL(entity, device, vendorVars)` | the guest's side adds an Administer entry for a node id it can use, over any PASE or CASE session it holds on an owner device (Matter allows it over an open commissioning PASE, or over CASE with Administer) |
| `AdversaryOpenWindow(entity, device, vendorVars)` | while shared, the guest's side opens a commissioning window with its own passcode over a CASE session with Administer it holds on an owner device (on any fabric, e.g. that of an ecosystem it added the device to) |
| `GuestReadsSetupCode(device, vendorVars)` | while shared, the guest reads an owner device's printed setup code (brief physical access) |
| `GuestResetsDevice(device, vendorVars)` | while shared, the guest factory-resets an owner device: it forgets every fabric and is commissionable again with its setup code, which the guest then knows |

## Operators for guards

| Operator | Meaning |
| --- | --- |
| `Delegated(app)` | the app currently holds a home role (not `"None"` or `"Removed"`) |
| `KnowsOwner(app)` | the home has been shared with the app at some point, so it knows the owner's account and home identifiers |
| `AdversaryApps`, `AdversaryDevices`, `Devices`, `MobileApps` | the guest's side and the devices |
| `KnowsWindowCode(e, device)` | the device's window is open and `e` knows its code |
| `Fresh(set)`, `FreeCerts`, `FreeKeys`, `FreeNodeIds` | fixed choice of an unused id |
| `UnboundKeysOf(e)`, `UnboundKeyPair(e)` | keys with no certificate yet (CSR keys) |
| `SigningCAsUnder(e, root)`, `CAAuthorityOver(e, root)` | CA certificates under `root` whose key `e` controls |
| `ControllerCap(e)`, `CanUseNOC(e, noc)` | holds a usable NOC |
| `CanOperate(e, device)`, `CanExercise(e, device, priv)`, `CanExerciseOn(e, device, fabric, priv)` | could act on the device now (on that fabric) |
| `Settled(device)` | no commissioning in progress |
| `IsKind(cert, kind)`, `RootOf(cert)`, `FabricOfNOC(noc)`, `NodeIdOfNOC(noc)` | certificate navigation |

## Properties (checked later; witnesses you check now)

Security properties, both about Matter-level capability on the owner's
devices:

- `NormalGuestCannotAdminister` (escalation): while the guest holds a role
  outside `AdminRoles`, nothing on the guest's side can Administer an
  owner device (under a role in `WindowRoles`: on the owner's fabrics);
- `RevokedCannotOperate` (persistence): once the guest is removed, nothing
  the guest controls can operate an owner device on the owner's fabrics, or
  knows the passcode of a commissioning window open on it.

Both count only devices that have finished commissioning (`Settled`) and are
still in the owner's home (`InOwnersHome`: one of their fabrics is managed by
the owner's side, `OwnerFabrics`). The device's other fabrics are the
guest's own: the app lists them and the owner can remove them, so the guest
holding one is by design under `WindowRoles` and not a finding after removal.
A window is not listed, so one left open with a passcode the guest knows is.

Reachability witnesses (expected VIOLATED): `NeverCommissioned`,
`NeverToggled` (by any control path, local or through the cloud),
`GuestNeverDelegated`. Add your own for vendor flows, named `Never...`,
each stating a flow's outcome rather than its mechanism.

Structural invariants (must hold): `CoreStructuralInvariant`, `HomeTypeOK`,
and a type invariant for your own variables.
