------------------------------ MODULE Properties ------------------------------
(***************************************************************************)
(* The security properties every vendor model is checked against, over the  *)
(* threat model (ThreatModel: OwnerDevices, AdversaryEntities, homeRole),   *)
(* plus the reachability witnesses. Two vendor bindings: AdminRoles and     *)
(* WindowRoles (below).                                                    *)
(*                                                                         *)
(* Both properties are about Matter-level capability on the owner's devices *)
(* (what an entity can do over CASE with the NOCs it holds), not about the  *)
(* steps that lead there (CA keys, identities, ACL entries), and not about  *)
(* managing the home in the vendor's cloud:                                 *)
(*   - escalation: a normal (non-admin) guest cannot Administer a device;   *)
(*   - persistence: a removed guest can neither operate a device nor come   *)
(*     back to it through a commissioning window.                          *)
(* Both are state predicates (what can be done now), never history.         *)
(*                                                                         *)
(* What counts is what the owner cannot see and remove. A fabric of the     *)
(* guest's own on an owner device (an ecosystem the guest added it to) is   *)
(* listed in the app, which we take to show a device's fabrics in full, and *)
(* the owner can remove it there. So it counts only where the guest's role  *)
(* should not have been able to add one, and not once the guest is removed. *)
(* Capability on the owner's fabrics (whatever NOCs, CA keys or ACL entries *)
(* give it) and an open window whose passcode the guest knows are not       *)
(* shown, and always count.                                                 *)
(***************************************************************************)
EXTENDS ThreatModel

CONSTANTS
    AdminRoles,      \* home roles that count as admin, e.g. {"Owner", "Admin"}
    WindowRoles      \* other roles that may, by design, put an owner device
                     \* into a fabric of the guest's own: the app lets them
                     \* open a commissioning window to add it to another
                     \* ecosystem (Matter multi-admin)

ASSUME /\ AdminRoles \subseteq HomeRoles
       /\ WindowRoles \subseteq HomeRoles \ AdminRoles

-----------------------------------------------------------------------------
(* The owner's home.                                                        *)

\* A device is settled when no commissioning is in progress on it. Fail-safe
\* is not modelled, so anything during an unfinished commissioning would in
\* reality be rolled back with it.
Settled(device) == ~\E pase \in paseSessions : pase.device = device

\* A fabric of the owner's side: an entity outside AdversaryEntities (other
\* than the device) holds a usable NOC on it. A CA key alone does not count:
\* a vendor may sign several accounts' fabrics under one root. The device's
\* other fabrics are the guest's own.
OwnerManagedFabric(device, fabric) ==
    /\ fabric \in entities[device].installedFabrics
    /\ \E entity \in Entities \ (AdversaryEntities \cup {device}) :
           \E noc \in entities[entity].certs :
               IsKind(noc, "NOC") /\ CanUseNOC(entity, noc) /\ FabricOfNOC(noc) = fabric

OwnerFabrics(device) ==
    {fabric \in entities[device].installedFabrics : OwnerManagedFabric(device, fabric)}

\* The device is in the owner's home: it is on one of the owner's fabrics. A
\* device the guest has taken out of the home (e.g. reset and commissioned
\* into a fabric of its own only) is not counted: that is taking the device,
\* not a delegation flaw.
InOwnersHome(device) == OwnerFabrics(device) # {}

\* `entity` knows the passcode of a commissioning window open on `device`,
\* other than the printed setup code (a device commissionable again with that
\* one is up to the vendor's add-device flow, see ThreatModel).
KnowsOpenWindowCode(entity, device) ==
    KnowsWindowCode(entity, device) /\ entities[device].windowCode = "Fresh"

-----------------------------------------------------------------------------
(* Security properties.                                                     *)

\* Escalation: while the guest holds a normal (non-admin) role, nothing the
\* adversary controls can exercise Administer (privilege 5) on an owner
\* device in the owner's home that has finished commissioning. Under a role
\* in WindowRoles, a fabric of the guest's own administers the device by
\* design; there, only the owner's fabrics count.
NormalGuestCannotAdminister ==
    homeRole[guestApp] \in SharedRoles \ AdminRoles =>
        \A entity \in AdversaryEntities, device \in OwnerDevices :
            Settled(device) /\ InOwnersHome(device) =>
                \A fabric \in IF homeRole[guestApp] \in WindowRoles
                              THEN OwnerFabrics(device)
                              ELSE entities[device].installedFabrics :
                    ~CanExerciseOn(entity, device, fabric, Administer)

\* Persistence: once the guest is removed, nothing the adversary controls can,
\* on an owner device in the owner's home that has finished commissioning,
\* operate it on one of the owner's fabrics or know the passcode of a
\* commissioning window open on it (and so add a fabric again). The guest
\* opens windows itself only while shared (ThreatModel), so such a window is
\* one the removal left open or one a vendor flow still opens for it.
RevokedCannotOperate ==
    AdversaryRevoked =>
        \A entity \in AdversaryEntities, device \in OwnerDevices :
            Settled(device) /\ InOwnersHome(device) =>
                /\ \A fabric \in OwnerFabrics(device) : ~CanExerciseOn(entity, device, fabric, Operate)
                /\ ~KnowsOpenWindowCode(entity, device)

-----------------------------------------------------------------------------
(* Reachability witnesses: each is expected to be VIOLATED, showing that the *)
(* normal flows the model is meant to contain can happen at all (a property *)
(* that holds in a model where nothing can happen means nothing).           *)

NeverCommissioned     == \A device \in OwnerDevices : entities[device].installedFabrics = {}
NeverToggled          == \A device \in OwnerDevices : entities[device].onOffStatus = "Off"
GuestNeverDelegated   == ~Delegated(guestApp)

==============================================================================
