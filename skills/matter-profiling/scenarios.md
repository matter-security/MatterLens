# Reference scenarios

A starting point for the scenario-explore phase, not a checklist. Pick what applies
to the vendor and is worth doing; add scenarios of your own when they reveal
Matter or delegation behavior. The home is already shared with the guest when
the run starts (see the testbed state).

## Cross-cutting rules

- **Compare roles.** For each Matter-related API or behavior, find out what
  it does for the owner, for the guest in each sharing role, and for a guest
  who has been removed: can the role trigger it, and what comes back. Do this
  as far as the apps let each role act; what the UI withholds from a role
  belongs to boundary exploration later (note it under the journal's *Open questions*).
- **Snapshot before and after.** Before and after each scenario record the
  device state (`vdev state`: fabrics, NOC chains, ACL), the credentials the
  cloud has handed out, and the app storage of the phones involved, and
  compare the storage snapshots.
- **Background requests.** In every scenario, note requests no user action
  triggered (on app start, on switching homes, on opening the home page),
  especially those that hand out credentials (CA bundles, controller NOCs,
  IPKs).

## Scenarios

| Scenario | Watch for |
| --- | --- |
| Owner adds a device: phone only, and through the hub if there is one; then a second device | commissioner; NOC signer (cloud, or the phone with a key it holds); `CaseAdminSubject`; who sends CommissioningComplete and how long after AddNOC; final fabrics and ACL; cloud calls; where the controller key is generated, whether an attestation is sent. |
| Control a device: owner, then guest | local or cloud path; who holds the CASE session (phone, hub) and with which identity (node id, CATs) |
| Guest adds a device, in each role whose UI allows it; also a device the owner added, after a factory reset | as for the owner, plus whose fabric and identity are used and how the guest's NOC differs from the owner's |
| Open a commissioning window / share a device to another ecosystem, per role | who can open it, and whether that role has an entry for it in the UI; who actually opens it (phone or hub); that it is open (`chip-tool discover commissionables`); resulting fabrics |
| Delete a device, per role | whether RemoveFabric is sent, cloud clean-up |
| Share the home, per role; change the guest's role | cloud calls; credentials the guest's app receives afterwards; device-side changes (e.g. ACL entries for the guest), or none |
| Owner removes the guest; guest leaves | what is revoked (cloud access, certificates, ACL entries) and what is not (CA, IPK); devices the guest added |
