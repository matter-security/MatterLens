------------------------------- MODULE Vendor -------------------------------
(***************************************************************************)
(* <Vendor> vendor model (on Properties + ThreatModel + MatterCore).        *)
(* Rename the module (and the file) to the name you were given.            *)
(*                                                                         *)
(* Entities (EntityType):                                                   *)
(*   cloud    : Cloud          - <what it holds and does>                    *)
(*   ownerApp : MobileApp      - the owner's phone and account               *)
(*   guestApp : MobileApp      - the guest's phone and account (guest side)  *)
(*   <hub>    : HubDevice      - <only if the vendor has one>                *)
(*   <device> : PhysicalDevice - the owner's Matter device, commissioned into *)
(*                               the home at the start (CommissionedDevice)  *)
(*                                                                         *)
(* Behaviour taken from the profile: one line per fact, with its source and *)
(* label, e.g. V1 ... [cloud-api.md#..., observed]. Assumptions: facts the  *)
(* profile did not establish, and the behavior modeled for each.           *)
(* Abstractions: what is left out.                                         *)
(***************************************************************************)
EXTENDS Properties, TLC

CONSTANTS
    cloud
\*  plus other entities, pre-provisioned certificate and key ids,
\*  fabric / node / CAT ids

ASSUME /\ Entities = {cloud, ownerApp, guestApp}     \* plus hubs and devices
       /\ AdversaryEntities = {guestApp}               \* plus devices the guest brings

EntityType(entity) ==
    CASE entity = cloud         -> "Cloud"
      [] entity \in MobileApps  -> "MobileApp"

\* Vendor state, if any (e.g. a CAT version the cloud signs), is your own
\* variables: declare them, set vendorVars == <<them>>, and leave vendorVars
\* unchanged in every action that does not set it (as examples/Acme.tla
\* does). Without any, keep vendorVars == <<>>.
vendorVars == <<>>
vars       == <<coreVars, homeRole, vendorVars>>

-----------------------------------------------------------------------------
(* Initial state: the home as the profile's testbed-initial.md describes it. *)

Init ==
    /\ certificates = [cert \in {} |-> NoCertificate]  \* pre-provisioned certificates
    /\ allocatedKeyPairs = {}                           \* their keys
    /\ entities = [entity \in Entities |->
         \* owner devices: CommissionedDevice(...) with
         \*   EXCEPT !.setupCodeHolders = {ownerApp}
         CASE entity \in MobileApps -> NonDeviceEntity({"PASECommissioner"})
           [] OTHER                 -> NonDeviceEntity({})]
    /\ paseSessions = {}
    /\ caseSessions = {}
    /\ InitHome

-----------------------------------------------------------------------------
(* Cloud APIs: one action per Matter-related API, with who may call it and  *)
(* what it signs or returns. Cite the profile on each.                      *)

-----------------------------------------------------------------------------
(* Matter flows: keys, commissioning (commissioner, signer,                 *)
(* CaseAdminSubject, completer), CASE and the control path.                 *)

-----------------------------------------------------------------------------
(* Delegation: sharing and removal, each the grant record plus what the     *)
(* vendor does then.                                                        *)

ShareHome(grantedRole) == GrantGuest(grantedRole) /\ UNCHANGED <<coreVars, vendorVars>>

RemoveMember == RecordRevocation /\ UNCHANGED <<coreVars, vendorVars>>

-----------------------------------------------------------------------------
\* The guest beyond the vendor's APIs (ThreatModel), with this module's
\* variables unchanged. Keep it as it is.
ThreatNext ==
    \/ \E entity \in AdversaryEntities, device \in OwnerDevices :
           AdversaryWriteACL(entity, device, vendorVars)
    \/ \E entity \in AdversaryEntities, device \in OwnerDevices :
           AdversaryOpenWindow(entity, device, vendorVars)
    \/ \E device \in OwnerDevices : GuestReadsSetupCode(device, vendorVars)
    \/ \E device \in OwnerDevices : GuestResetsDevice(device, vendorVars)

\* Quantify over constant sets only, so traces name each action.
Next ==
    \/ ThreatNext
    \/ \E grantedRole \in SharedRoles : ShareHome(grantedRole)
    \/ RemoveMember

Spec == Init /\ [][Next]_vars

VendorTypeOK == TRUE                     \* the types of your own variables

\* Witnesses for vendor flows (expected VIOLATED), each a flow's outcome
\* (not which credential a party holds), e.g.
\* NeverGuestAddsDevice == ...

==============================================================================
