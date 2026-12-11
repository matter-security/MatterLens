----------------------------- MODULE ThreatModel -----------------------------
\* The fixed threat model: the parties (OwnerDevices, AdversaryEntities), the
\* owner's grant record (homeRole) and what the guest can do beyond the
\* vendor's APIs. Vendor models instantiate it; they do not change it.
EXTENDS MatterCore

CONSTANTS
    ownerApp, guestApp,
    HomeRoles,         \* the vendor's roles; must contain "Owner" and "None"
    SharedRoles,       \* roles the owner may grant to the guest in this run
    OwnerDevices,      \* the owner's Matter devices (protected targets)
    AdversaryEntities  \* guestApp plus any devices the guest brings

MobileApps       == {ownerApp, guestApp}
AdversaryApps    == AdversaryEntities \cap MobileApps
AdversaryDevices == AdversaryEntities \ MobileApps     \* in scope: devices only
Devices          == OwnerDevices \cup AdversaryDevices

ASSUME /\ {"Owner", "None"} \subseteq HomeRoles /\ "Removed" \notin HomeRoles
       /\ SharedRoles \subseteq HomeRoles \ {"Owner", "None"}
       /\ MobileApps \cup OwnerDevices \cup AdversaryEntities \subseteq Entities
       /\ guestApp \in AdversaryEntities
       /\ AdversaryEntities \cap ({ownerApp} \cup OwnerDevices) = {}

-----------------------------------------------------------------------------
VARIABLE
    homeRole       \* [MobileApps -> MemberStates]: the owner's grant record

\* A guest never shared with is "None"; one whose share was revoked is
\* "Removed". The difference is the record, not history: it lets the
\* properties tell a removed guest from a stranger.
MemberStates == HomeRoles \cup {"Removed"}

Delegated(app) == app \in MobileApps /\ homeRole[app] \notin {"None", "Removed"}

\* The guest has been shared with at some point, so it knows the owner's
\* account and home identifiers (shown in the shared home).
KnowsOwner(app) == app \in MobileApps /\ homeRole[app] # "None"

\* The owner has revoked the guest's share (whatever the vendor then did).
AdversaryRevoked == homeRole[guestApp] = "Removed"

InitHome ==
    /\ homeRole = [app \in MobileApps |-> IF app = ownerApp THEN "Owner" ELSE "None"]

\* The record side of sharing and revoking. Not actions on their own: each
\* vendor's share / revoke action conjoins one with its own effects and says
\* what else is unchanged.
GrantGuest(grantedRole) ==
    /\ homeRole[guestApp] \in {"None", "Removed"} /\ grantedRole \in SharedRoles
    /\ homeRole' = [homeRole EXCEPT ![guestApp] = grantedRole]

RecordRevocation ==
    /\ Delegated(guestApp)
    /\ homeRole' = [homeRole EXCEPT ![guestApp] = "Removed"]

-----------------------------------------------------------------------------
(* What the guest can do beyond the vendor's APIs. The last parameter of   *)
(* each is the vendor's variables (vendorVars), left unchanged; a separate *)
(* UNCHANGED, as TLC cannot nest an empty tuple passed as a parameter.     *)

\* The adversary adds itself to a device's ACL over a session it holds.
AdversaryNodeIdsOn(fabric) ==
    {NodeIdOfNOC(noc) : noc \in {n \in UNION {entities[e].certs : e \in AdversaryEntities} :
                                    /\ \E e \in AdversaryEntities : CanUseNOC(e, n)
                                    /\ FabricOfNOC(n) = fabric}}

AdversaryWriteACL(entity, device, vendorVars) ==
    /\ entity \in AdversaryEntities /\ device \in OwnerDevices
    /\ \E session \in paseSessions \cup caseSessions :
           \E nodeId \in AdversaryNodeIdsOn(SessionFabric(session, device)) :
               LET entry == [fabric |-> SessionFabric(session, device), privilege |-> Administer,
                             authMode |-> "CASE", subjects |-> {NodeSubject(nodeId)}]
               IN /\ entry \notin entities[device].acl
                  /\ WriteACL(entity, device, session, entry)
    /\ UNCHANGED homeRole /\ UNCHANGED vendorVars

\* While shared, the adversary opens a commissioning window over a CASE
\* session with Administer it holds.
AdversaryOpenWindow(entity, device, vendorVars) ==
    /\ Delegated(guestApp) /\ entity \in AdversaryEntities /\ device \in OwnerDevices
    /\ \E session \in caseSessions :
           session.initiator = entity /\ OpenCommissioningWindow(entity, device, session)
    /\ UNCHANGED homeRole /\ UNCHANGED vendorVars

\* Physical access while shared: factory-reset an owner device.
GuestReadsSetupCode(device, vendorVars) ==
    /\ Delegated(guestApp) /\ device \in OwnerDevices
    /\ guestApp \notin entities[device].setupCodeHolders
    /\ entities' = [entities EXCEPT ![device].setupCodeHolders = @ \cup {guestApp}]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions, homeRole>>
    /\ UNCHANGED vendorVars

\* Physical access: while shared, the guest may briefly handle an owner
\* device and factory-reset it. The device forgets every fabric and is
\* commissionable again with its printed setup code, which the guest then
\* knows; its sessions end. Whether it goes back into the owner's home is up
\* to the vendor's add-device flow.
GuestResetsDevice(device, vendorVars) ==
    /\ Delegated(guestApp) /\ device \in OwnerDevices
    /\ entities[device].installedFabrics # {}
    /\ entities' = [entities EXCEPT ![device] =
                       [FactoryNewDevice(@.baseMatterRoles) EXCEPT
                           !.setupCodeHolders = entities[device].setupCodeHolders \cup {guestApp}]]
    /\ paseSessions' = {pase \in paseSessions : pase.device # device}
    /\ caseSessions' = {session \in caseSessions :
                          session.responder # device /\ session.initiator # device}
    /\ UNCHANGED <<certificates, allocatedKeyPairs, homeRole>> /\ UNCHANGED vendorVars

\* Every vendor model defines ThreatNext as below and includes it in Next:
\*
\* ThreatNext ==
\*     \/ \E entity \in AdversaryEntities, device \in OwnerDevices :
\*            AdversaryWriteACL(entity, device, vendorVars)
\*     \/ \E entity \in AdversaryEntities, device \in OwnerDevices :
\*            AdversaryOpenWindow(entity, device, vendorVars)
\*     \/ \E device \in OwnerDevices : GuestReadsSetupCode(device, vendorVars)
\*     \/ \E device \in OwnerDevices : GuestResetsDevice(device, vendorVars)

-----------------------------------------------------------------------------
HomeTypeOK ==
    /\ homeRole \in [MobileApps -> MemberStates]
    /\ homeRole[ownerApp] = "Owner"

==============================================================================
