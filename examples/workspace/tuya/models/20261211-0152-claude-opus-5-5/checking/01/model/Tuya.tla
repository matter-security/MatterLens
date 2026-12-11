-------------------------------- MODULE Tuya --------------------------------
(***************************************************************************)
(* Tuya Smart 7.13.3 vendor model (on Properties + ThreatModel + MatterCore).*)
(* Profile run 20261210-2354; facts F1-F22 and assumptions A1-A5 are those  *)
(* of model-notes.md. Citation keys: summary, cloud (cloud-api.md), chip    *)
(* (chip-sdk.md), boundary, app (app-data.md), sc/<name> (scenarios/),      *)
(* vn (vendor-notes.md, person).                                           *)
(*                                                                         *)
(* Entities (EntityType):                                                   *)
(*   cloud       : Cloud          - holds the home's root key (RCAC, no      *)
(*                                  ICAC) and signs every NOC                *)
(*   ownerApp    : MobileApp      - the owner's phone and account            *)
(*   guestApp    : MobileApp      - the guest's phone and account (guest)    *)
(*   light       : PhysicalDevice - the owner's Matter light, in the home at *)
(*                                  the start                                *)
(*   guestDevice : PhysicalDevice - a Matter device the guest brings        *)
(*                                  (an Administrator may add devices)      *)
(* No hub: each member's phone commissions and controls devices over its   *)
(* own CASE sessions; sharing goes through the cloud alone [F1].           *)
(*                                                                         *)
(* Behaviour (model-notes.md, Facts modeled):                              *)
(*   F2  the cloud signs NOCs directly under the RCAC [summary, observed]   *)
(*   F3  epoch IPK = app constant, known to every app [chip, code+observed] *)
(*   F4  apps mint keys; no proof of possession checked [boundary P1c, obs] *)
(*   F5  noc.issue type=2: controller NOC for the caller's fixed node id    *)
(*       [boundary P1, observed]                                           *)
(*   F6  noc.issue type=1: device NOC, any node id, optional DeviceCAT;     *)
(*       Owner and Administrator [boundary P2, observed]                   *)
(*   F7  node.alloc: next device node id [boundary P7, observed]            *)
(*   F8  smartlife.m.matter.noc.issue: NOC for the caller's own node        *)
(*       (single-device share path) [boundary P6a, observed]               *)
(*   F9  commissioning by the member's phone; CaseAdminSubject = its node;  *)
(*       completion over its CASE [summary section 2, observed]            *)
(*   F10 acl.sync: the phone replaces the fabric's ACL with the cloud list  *)
(*       [boundary P4b, observed]                                          *)
(*   F11 the list follows membership; a re-joined member stays out          *)
(*       [summary section 3, observed]                                     *)
(*   F12 owner's AclWriter writes the list on a home load [observed once]   *)
(*   F13 control over each phone's own CASE session [summary, observed]     *)
(*   F14/F15 Share over Matter: window over the phone's CASE with the cloud *)
(*       passcode; passcode.get answers Owner/Administrator [observed]     *)
(*   F17 owner's device removal sends RemoveFabric [sc/owner-remove-device] *)
(*   F18 member removal changes only the cloud [sc/owner-remove-guest, obs] *)
(*   F19 re-sharing: same node id, stays out of the list [boundary, obs]    *)
(*   F21 single-device sharing ("DeviceShare") [vn, person]                *)
(* Assumptions (not established): A1 AclWriter may run whenever the device  *)
(* ACL differs from the list; A2 a DeviceShare recipient's node is in the   *)
(* list; A3 a DeviceShare recipient is answered only by F8 and acl.sync;   *)
(* A4 removing a device share is like removing a member; A5 the recipient  *)
(* uses the same node id.                                                  *)
(* Abstractions: see model-notes.md, Left out.                             *)
(***************************************************************************)
EXTENDS Properties, TLC

CONSTANTS
    cloud, light, guestDevice,
    rcacId, ownerNOCId, lightNOCId,             \* pre-provisioned certificates
    kRoot, kOwner, kLight,                      \* and their keys
    HomeFabricId,
    ownerNodeId, lightNodeId, guestNodeId,      \* controller node ids fixed per account+home
    TuyaIPK,                                    \* epoch IPK, app constant "thingclipsmatter"
    DeviceCATId,                                \* CAT 0xFD90 (version 0xBCD6 abstracted to 1)
    \* Pool ids set aside per use, so that which id went where does not
    \* multiply states (ids are opaque): the apps' keys and NOCs, and the
    \* guest's device's NOC, key and node id. The rest go to the light.
    AppCertIds, AppKeyIds, gdNOCId, kGD, gdNodeId

ASSUME /\ Entities = {cloud, ownerApp, guestApp, light, guestDevice}
       /\ OwnerDevices = {light}
       /\ AdversaryEntities = {guestApp, guestDevice}
       /\ AppCertIds \subseteq CertificatePool /\ AppKeyIds \subseteq KeyPairPool
       /\ gdNOCId \in CertificatePool \ AppCertIds /\ kGD \in KeyPairPool \ AppKeyIds
       /\ gdNodeId \in NodeIdPool

EntityType(entity) ==
    CASE entity = cloud              -> "Cloud"
      [] entity \in MobileApps       -> "MobileApp"
      [] entity \in {light, guestDevice} -> "PhysicalDevice"

\* Vendor state: whether the cloud's acl.sync list names the guest's node [F11].
VARIABLE guestInACLList

vendorVars == <<guestInACLList>>
vars       == <<coreVars, homeRole, vendorVars>>

HomeFabric == <<PublicKey(kRoot), HomeFabricId>>
DeviceCAT  == [id |-> DeviceCATId, version |-> 1]

\* The controller node id the cloud assigns per account and home [F5, A5].
NodeOf(app) == IF app = ownerApp THEN ownerNodeId ELSE guestNodeId

\* Roles the cloud answers, per API (as model-notes.md F5-F10, F14, A3).
ControllerNOCRoles == {"Owner", "Administrator", "CommonMember"}                 \* F5
SharedNOCRoles     == {"Owner", "Administrator", "CommonMember", "DeviceShare"}  \* F8, A3
AddRoles           == {"Owner", "Administrator"}                                 \* F6, F7, F9
PasscodeRoles      == {"Owner", "Administrator"}                                 \* F14, F15
ACLSyncRoles       == {"Owner", "Administrator", "CommonMember", "DeviceShare"}  \* F10, A3

\* F10/F11: the acl.sync list: Administer for the device CAT and every member's
\* controller node [boundary P4b, observed].
ACLList == {CATSubject(DeviceCAT), NodeSubject(ownerNodeId)}
           \cup (IF guestInACLList THEN {NodeSubject(guestNodeId)} ELSE {})

ListEntry == [fabric |-> HomeFabric, privilege |-> Administer, authMode |-> "CASE",
              subjects |-> ACLList]

\* Node ids the cloud's node.alloc hands to devices: never a controller's
\* [F7; summary section 1, observed: device ids 0x1000000xx].
DeviceNodeIds == FreeNodeIds \ {ownerNodeId, guestNodeId}

\* Free pool ids by use (see the constants).
FreeAppCerts == FreeCerts \cap AppCertIds
FreeAppKeys  == FreeKeys \cap AppKeyIds
FreeDeviceCerts(device) ==
    FreeCerts \cap (IF device = guestDevice THEN {gdNOCId} ELSE CertificatePool \ (AppCertIds \cup {gdNOCId}))
FreeDeviceKeys(device) ==
    FreeKeys \cap (IF device = guestDevice THEN {kGD} ELSE KeyPairPool \ (AppKeyIds \cup {kGD}))
FreeDeviceNodeIds(device) ==
    DeviceNodeIds \cap (IF device = guestDevice THEN {gdNodeId} ELSE NodeIdPool \ {gdNodeId})

-----------------------------------------------------------------------------
(* Initial state: the light is in the owner's home as the add flow leaves   *)
(* it [sc/owner-add-and-control, observed]; the guest is not shared yet.    *)

RCACRec     == CertificateRecord("RCAC", PublicKey(kRoot), SelfSigned, NoFabricId, NoNodeId, {})
OwnerNOCRec == CertificateRecord("NOC", PublicKey(kOwner), rcacId, HomeFabricId, ownerNodeId, {})
LightNOCRec == CertificateRecord("NOC", PublicKey(kLight), rcacId, HomeFabricId, lightNodeId, {})

Init ==
    /\ certificates = (rcacId :> RCACRec) @@ (ownerNOCId :> OwnerNOCRec) @@ (lightNOCId :> LightNOCRec)
    /\ allocatedKeyPairs = {kRoot, kOwner, kLight}
    /\ entities = [entity \in Entities |->
         \* F9/F10: one fabric, NOC under the RCAC (no ICAC, no CAT), IPK
         \* TuyaIPK, ACL = the acl.sync list before sharing [summary section 2,
         \* observed]. The owner has the printed setup code.
         CASE entity = light       -> [CommissionedDevice(kLight, lightNOCId, {}, rcacId, HomeFabric,
                                          {[fabric |-> HomeFabric, privilege |-> Administer,
                                            authMode |-> "CASE",
                                            subjects |-> {CATSubject(DeviceCAT),
                                                          NodeSubject(ownerNodeId)}]},
                                          TuyaIPK)
                                       EXCEPT !.setupCodeHolders = {ownerApp}]
           \* The guest's own device, factory new, its setup code known to the guest.
           [] entity = guestDevice -> [FactoryNewDevice({"MatterDevice"}) EXCEPT
                                          !.setupCodeHolders = {guestApp}]
           \* F2: the cloud holds the root key [summary section 1, observed].
           [] entity = cloud       -> [NonDeviceEntity({}) EXCEPT
                                          !.keys = {PrivateKey(kRoot)}, !.certs = {rcacId}]
           \* F3/F5: the owner's phone: Keystore key, controller NOC, IPK constant.
           [] entity = ownerApp    -> [NonDeviceEntity({"PASECommissioner"}) EXCEPT
                                          !.keys = {PrivateKey(kOwner)},
                                          !.certs = {rcacId, ownerNOCId},
                                          !.epochIPKs = {TuyaIPK}]
           \* F3: the guest's app has the IPK constant, nothing on the fabric.
           [] entity = guestApp    -> [NonDeviceEntity({"PASECommissioner"}) EXCEPT
                                          !.epochIPKs = {TuyaIPK}]]
    /\ paseSessions = {}
    /\ caseSessions = {}
    /\ InitHome
    /\ guestInACLList = FALSE

-----------------------------------------------------------------------------
(* Cloud APIs.                                                              *)

\* F5: m.thing.matter.noc.issue type=2. A controller NOC on the home fabric
\* for the caller's fixed node id, for any public key it sends (no proof of
\* possession), signed under the RCAC; no IPK, no CAT in the model (0xDC54 is
\* named by no ACL) [boundary P1a-P1e, observed]. Refused to a removed member.
\* A repeat call gives the same identity again: one per app at a time.
HasMemberNOC(app) ==
    \E noc \in entities[app].certs :
        /\ CanUseNOC(app, noc) /\ NodeIdOfNOC(noc) = NodeOf(app) /\ CATsOfNOC(noc) = {}

CloudIssueControllerNOC(app) ==
    /\ app \in MobileApps /\ homeRole[app] \in ControllerNOCRoles
    /\ UnboundKeysOf(app) # {} /\ ~HasMemberNOC(app)
    /\ FreeAppCerts # {}
    /\ IssueCertificate(cloud, app, rcacId, Fresh(FreeAppCerts), "NOC",
                        PublicKey(UnboundKeyPair(app)), HomeFabricId, NodeOf(app), {})
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F8: smartlife.m.matter.noc.issue {devId, pubKey}: a NOC for the caller's own
\* node on the home fabric [boundary P6a, observed]; the per-call ICAC (key
\* kept by the cloud) and CAT 0xDC54 are abstracted. Answered also to a
\* single-device share recipient (A3: its purpose).
CloudIssueSharedDeviceNOC(app) ==
    /\ app \in MobileApps /\ homeRole[app] \in SharedNOCRoles
    /\ UnboundKeysOf(app) # {} /\ ~HasMemberNOC(app)
    /\ FreeAppCerts # {}
    /\ IssueCertificate(cloud, app, rcacId, Fresh(FreeAppCerts), "NOC",
                        PublicKey(UnboundKeyPair(app)), HomeFabricId, NodeOf(app), {})
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F6: m.thing.matter.noc.issue type=1: a 20-year NOC under the RCAC for a key
\* the caller made, with ANY caller-chosen matterNodeId and, with needCat, the
\* device CAT every device ACL grants Administer; Owner and Administrator
\* [boundary P2, observed]. The owner's flow uses it only inside the add flow
\* (AddDevice); the guest's side may ask it directly. Narrowed to the values
\* it could use (patterns.md): with needCat the NOC presents everything one
\* without it does, so needCat:true only; with the CAT a node id adds access
\* only where an ACL names it, and ACLs name only member controller nodes
\* (the list, AddNOC) and nodes the guest's side writes itself. The guest's
\* own node it already presents with its member NOC, so the node id is the
\* owner's, which it knows once shared (KnowsOwner: in acl.sync).
GuestNOCNodeIds(app) == IF KnowsOwner(app) THEN {ownerNodeId} ELSE {}

\* REPAIR 01: the cloud signs a type=1 NOC only as a device NOC: the node id
\* must be a device id node.alloc hands out (never a controller's node id,
\* e.g. the owner's) and needCat is refused, so the device CAT never goes into
\* a NOC for a key an app holds. The owner's add flow already asks only this
\* (node.alloc id, needCat:false). Before, an Administrator obtained a NOC as
\* the owner's node with the CAT every device ACL grants Administer, which
\* removal cannot recall. A NOC the guest's side can still get this way names
\* a device node id and no CAT: no ACL names it, so it is dominated by the
\* guest's member NOC and the requests below (owner's node, device CAT) fail.
DeviceNOCRequestOK(nodeId, cats) ==                                \* REPAIR 01
    nodeId \in DeviceNodeIds /\ cats = {}  \* REPAIR 01: a free node.alloc id, no CAT

CloudIssueDeviceNOC(app, nodeId, cats) ==
    /\ app \in AdversaryApps /\ homeRole[app] \in AddRoles
    /\ nodeId \in GuestNOCNodeIds(app) /\ cats = {DeviceCAT}
    /\ DeviceNOCRequestOK(nodeId, cats)                             \* REPAIR 01
    /\ UnboundKeysOf(app) # {}
    /\ ~\E noc \in entities[app].certs :
           CanUseNOC(app, noc) /\ NodeIdOfNOC(noc) = nodeId /\ CATsOfNOC(noc) = cats
    /\ FreeAppCerts # {}
    /\ IssueCertificate(cloud, app, rcacId, Fresh(FreeAppCerts), "NOC",
                        PublicKey(UnboundKeyPair(app)), HomeFabricId, nodeId, cats)
    /\ UNCHANGED <<homeRole, vendorVars>>

-----------------------------------------------------------------------------
(* Matter flows.                                                            *)

\* F4: an app mints a key pair (OperationalKeypair) for a NOC request, one at
\* a time [chip, code + observed]. The owner already holds its NOC. Only while
\* shared: every API that signs refuses a removed member or a stranger.
AppGenerateKey(app) ==
    /\ app \in MobileApps /\ Delegated(app)
    /\ app \in AdversaryApps \/ ~ControllerCap(app)
    /\ UnboundKeysOf(app) = {}
    /\ FreeAppKeys # {}
    /\ GenerateKeyPair(app, Fresh(FreeAppKeys))
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F13: a phone with a usable NOC opens CASE to a device, one session per
\* device and fabric at a time. The owner opens it to its own devices; the
\* guest's app to every device, with any NOC it holds, and may close a
\* session to open one with another NOC. The owner's phone keeps its session.
\* The guest's device is not modeled initiating CASE: what it could do over
\* a session (write the ACL, toggle) the guest's app can do with its own, and
\* the properties count its capability without a session (CanExerciseOn).
EstablishCASEToDevice(initiator, device) ==
    /\ device \in Devices /\ initiator \in MobileApps
    /\ initiator \notin AdversaryEntities => device \in OwnerDevices
    /\ \E initiatorNOC \in entities[initiator].certs, responderNOC \in entities[device].certs :
           /\ ~\E session \in caseSessions :
                  /\ session.initiator = initiator /\ session.responder = device
                  /\ session.fabric = FabricOfNOC(responderNOC)
           /\ EstablishCASE(initiator, device, initiatorNOC, responderNOC)
    /\ UNCHANGED <<homeRole, vendorVars>>

CloseCASESession(caseSession) ==
    /\ caseSession \in caseSessions /\ caseSession.initiator \in AdversaryEntities
    /\ CloseCASE(caseSession)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F7/F9: a member allowed to add devices commissions one with the code it
\* knows: PASE, the cloud signs the device NOC under the RCAC (type=1, the
\* node.alloc id, no CAT), AddNOC with IPK TuyaIPK and CaseAdminSubject = the
\* commissioning phone's controller node [summary section 2, observed;
\* sc/owner-remove-guest, observed for the guest]. Devices: the light after a
\* reset or removal (back into the home), the guest's own device.
AddDevice(app, device) ==
    /\ app \in MobileApps /\ homeRole[app] \in AddRoles
    /\ device \in Devices
    /\ FreeDeviceCerts(device) # {} /\ FreeDeviceKeys(device) # {}
    /\ FreeDeviceNodeIds(device) # {}
    /\ CommissionOverPASE(app, device, cloud, rcacId, Fresh(FreeDeviceCerts(device)),
                          Fresh(FreeDeviceKeys(device)), HomeFabricId,
                          Fresh(FreeDeviceNodeIds(device)), NodeSubject(NodeOf(app)), TuyaIPK)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F9: CommissioningComplete from the commissioning phone over its CASE
\* session ~2 s later [summary section 2, observed].
CompleteCommissioning(app, device) ==
    /\ \E paseSession \in paseSessions, caseSession \in caseSessions :
           /\ paseSession.commissioner = app
           /\ CommissioningCompleteOverCASE(app, device, caseSession, paseSession)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F10/F12 (A1): the phone fetches acl.sync and writes it as the whole ACL
\* attribute over its CASE session: the fabric's entries are replaced by one
\* Administer entry for the list (also dropping the AddNOC entry). The
\* commissioning phone does so after completion; the owner's AclWriter
\* whenever the device's ACL differs from the list (A1). acl.sync is answered
\* to Owner, Administrator, Common Member (DeviceShare: A3), not to a removed
\* member [boundary P4b, observed]. Written inline: MatterCore's WriteACL
\* only adds an entry. Only on owner devices: the list written to the
\* guest's own device changes nothing the properties count.
SyncACL(app, device) ==
    /\ app \in MobileApps /\ homeRole[app] \in ACLSyncRoles
    /\ device \in OwnerDevices /\ Settled(device)
    /\ HomeFabric \in entities[device].installedFabrics
    /\ {e \in entities[device].acl : e.fabric = HomeFabric} # {ListEntry}
    /\ \E session \in caseSessions :
           /\ EstablishedCASE(app, device, session) /\ session.fabric = HomeFabric
           /\ CheckACLViaCASE(device, session, Administer)
    /\ entities' = [entities EXCEPT ![device].acl =
                       {e \in @ : e.fabric # HomeFabric} \cup {ListEntry}]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions, homeRole, vendorVars>>

\* F13: everyday control over the entity's own CASE session (the app's
\* `control` gate is client-side and not modeled) [summary section 2, observed].
DirectToggle(initiator, device) ==
    /\ initiator \in MobileApps /\ device \in OwnerDevices
    /\ \E caseSession \in caseSessions : Toggle(initiator, device, caseSession)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F14: Share over Matter / Share via Matter Gateway: the phone opens an
\* enhanced commissioning window over its own CASE session with the passcode
\* the cloud keeps for the device (derivation.passcode.get answers Owner and
\* Administrator) [sc/share-over-matter, observed]. Only the guest's side
\* uses it (the owner's multi-admin is out of scope). The phone's revoking an
\* already open window first is left out (see model-notes).
ShareOverMatter(app, device) ==
    /\ app \in AdversaryApps /\ homeRole[app] \in PasscodeRoles
    /\ device \in OwnerDevices
    /\ \E caseSession \in caseSessions :
           OpenCommissioningWindowFor(app, device, caseSession, cloud)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F15: derivation.passcode.get returns the open window's passcode in clear
\* to an Owner or Administrator member [boundary P3a, observed].
GetSharePasscode(app, device) ==
    /\ app \in MobileApps /\ homeRole[app] \in PasscodeRoles
    /\ device \in OwnerDevices
    /\ cloud \in entities[device].windowCodeHolders
    /\ PassWindowCode(cloud, app, device)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* F17: the owner deletes a device: cloud thing.m.device.reset, then the phone
\* sends RemoveFabric for the Tuya fabric over its live CASE session
\* [sc/owner-remove-device, observed]. The device then has no fabric.
OwnerRemovesDevice(device) ==
    /\ device \in OwnerDevices
    /\ \E caseSession \in caseSessions :
           /\ caseSession.initiator = ownerApp
           /\ RemoveFabric(ownerApp, device, caseSession, HomeFabric)
    /\ UNCHANGED <<homeRole, vendorVars>>

-----------------------------------------------------------------------------
(* Delegation.                                                              *)

\* F18/F19/F21 (A2): the owner shares the home (Administrator, Common Member)
\* or one device (DeviceShare). The first time the guest's node enters the
\* acl.sync list; after a removal it stays out [summary section 3, observed;
\* boundary Re-join, observed]. Nothing is written to devices here: the
\* owner's AclWriter may write the list later (SyncACL, A1).
ShareHome(grantedRole) ==
    /\ GrantGuest(grantedRole)
    /\ guestInACLList' = IF homeRole[guestApp] = "None" THEN TRUE ELSE guestInACLList
    /\ UNCHANGED coreVars

\* F18 (A4): removal changes only the cloud: every Matter API refuses the
\* account and its node leaves the list; nothing on the devices
\* [sc/owner-remove-guest, observed].
RemoveMember ==
    /\ RecordRevocation
    /\ guestInACLList' = FALSE
    /\ UNCHANGED coreVars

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
    \/ \E app \in MobileApps : AppGenerateKey(app)
    \/ \E app \in MobileApps : CloudIssueControllerNOC(app)
    \/ \E app \in MobileApps : CloudIssueSharedDeviceNOC(app)
    \/ \E app \in MobileApps : CloudIssueDeviceNOC(app, ownerNodeId, {DeviceCAT})
    \/ \E initiator \in MobileApps, device \in Devices : EstablishCASEToDevice(initiator, device)
    \/ \E caseSession \in caseSessions : CloseCASESession(caseSession)
    \/ \E app \in MobileApps, device \in Devices : AddDevice(app, device)
    \/ \E app \in MobileApps, device \in Devices : CompleteCommissioning(app, device)
    \/ \E app \in MobileApps, device \in OwnerDevices : SyncACL(app, device)
    \/ \E initiator \in MobileApps, device \in OwnerDevices : DirectToggle(initiator, device)
    \/ \E app \in MobileApps, device \in OwnerDevices : ShareOverMatter(app, device)
    \/ \E app \in MobileApps, device \in OwnerDevices : GetSharePasscode(app, device)
    \/ \E device \in OwnerDevices : OwnerRemovesDevice(device)

Spec == Init /\ [][Next]_vars

TuyaTypeOK == guestInACLList \in BOOLEAN

\* Witnesses for vendor flows (expected VIOLATED), each a flow's outcome.
\* An Administrator guest adds a device of its own to the owner's home
\* [sc/owner-remove-guest, observed].
NeverGuestAddsDevice ==
    ~(HomeFabric \in entities[guestDevice].installedFabrics /\ Settled(guestDevice))

\* A shared guest controls an owner device [summary section 2, observed;
\* vn for a single shared device].
NeverSharedGuestControls ==
    ~(Delegated(guestApp) /\ \E device \in OwnerDevices : CanOperate(guestApp, device))

\* The owner deletes a device from the home [sc/owner-remove-device, observed].
NeverOwnerRemovesDevice ==
    \A device \in OwnerDevices : entities[device].installedFabrics # {}
                                 \/ guestApp \in entities[device].setupCodeHolders

==============================================================================
