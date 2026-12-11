----------------------------- MODULE ThreatModel -----------------------------
(***************************************************************************)
(* The threat model every vendor model is checked under: fixed here, only  *)
(* instantiated by a vendor model (which roles exist, which devices, what   *)
(* the guest brings). Not Matter semantics (MatterCore) and not a vendor's  *)
(* behaviour (the vendor model).                                           *)
(*                                                                         *)
(* Scenario: the owner shares its home or a device with one guest through  *)
(* the vendor's cloud, and later revokes the share. Matter multi-admin is  *)
(* not a way of sharing here but something the shared guest may use: put   *)
(* an owner device into an ecosystem of its own (Properties, WindowRoles). *)
(*                                                                         *)
(* Provides:                                                               *)
(*   - the parties: ownerApp, guestApp, OwnerDevices (the protected         *)
(*     devices) and AdversaryEntities (what the guest controls: its app and *)
(*     any device it brings); every other entity is the normal system;     *)
(*   - the owner's grant record, homeRole: the role the owner gave the      *)
(*     guest, or "Removed" once the owner revoked it. It records what the   *)
(*     owner did, not what the vendor's system did about it. A vendor's    *)
(*     share / revoke action is GrantGuest / RecordRevocation conjoined    *)
(*     with whatever that vendor does (nothing more, or deleting a fabric, *)
(*     rewriting ACLs, ...); the persistence property checks whether that   *)
(*     is enough;                                                          *)
(*   - what the guest can do beyond the vendor's APIs: write the ACL and,  *)
(*     while shared, open a commissioning window over a session it holds,  *)
(*     and brief physical access while shared (read the printed setup      *)
(*     code, factory-reset a device). Each takes the vendor's variables,   *)
(*     which it leaves unchanged; the vendor's ThreatNext lists all four,  *)
(*     so that traces name each step.                                      *)
(*                                                                         *)
(* Convention for vendor models: adversary entities use the FULL capability *)
(* of each API (any parameter the API accepts and they could know), while  *)
(* the owner, hubs and the cloud only follow the normal flow. A guard may  *)
(* use AdversaryEntities only to decide WHO may misbehave; a system-side   *)
(* check (cloud, device) never asks it -- the real system does not know who *)
(* the adversary is. Guards may name guestApp: the cloud knows which        *)
(* account is the shared one.                                              *)
(***************************************************************************)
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

\* Matter layer: the adversary uses a session it holds on an owner device to
\* add itself to the device's ACL. Matter allows this over an open
\* commissioning PASE (implicit admin) or over CASE with Administer. Bounded:
\* Administer only, one subject per entry, and only node ids of NOCs an
\* adversary entity can use on that fabric (lower privileges or other
\* subjects give it nothing more).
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

\* Matter layer: while shared, the adversary uses a CASE session with
\* Administer it holds on an owner device (e.g. on the fabric of an ecosystem
\* it added the device to) to open a commissioning window with a passcode of
\* its own. Windows expire in reality (not modelled); the guest keeps one
\* open by re-opening it in time, also after leaving its own fabric, since
\* RemoveFabric does not close a window. Not after removal: a fabric of its
\* own left on the device could do it then, but the owner sees that fabric
\* (Properties).
AdversaryOpenWindow(entity, device, vendorVars) ==
    /\ Delegated(guestApp) /\ entity \in AdversaryEntities /\ device \in OwnerDevices
    /\ \E session \in caseSessions :
           session.initiator = entity /\ OpenCommissioningWindow(entity, device, session)
    /\ UNCHANGED homeRole /\ UNCHANGED vendorVars

\* Physical access: while shared, the guest may read the setup code printed
\* on an owner device or its packaging. It keeps knowing it afterwards.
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

\* Every vendor model defines ThreatNext as below (with its own vendorVars,
\* <<>> if it has none) and includes it in Next. It is not defined here:
\* TLC names a trace step after the action only when the action itself
\* leaves every variable it does not set unchanged.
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
