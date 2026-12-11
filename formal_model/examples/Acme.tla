-------------------------------- MODULE Acme --------------------------------
\* Acme Home: a FICTIONAL vendor, the worked example of a vendor model.
\* Entities: cloud (holds the home's RCAC and ICAC keys, signs every NOC),
\* ownerApp, guestApp (the adversary), hub (admin-CAT NOC), plug (the owner's
\* device, commissioned at the start).
\* Behaviour, as a real model cites its profile:
\*   A1 commissioning: phone runs PASE, cloud signs the NOC, hub completes.
\*   A2 only Owner and Admin may add devices [boundary.md#add-as-member].
\*   A3 the hub grants Operate to the member CAT.
\*   A4 POST /local-noc signs a controller NOC with the requested CATs.
\*   A5 removing a member bumps the member CAT version on the devices.
EXTENDS Properties, TLC

CONSTANTS
    cloud, hub, plug,
    rcacId, icacId, hubNOCId, plugNOCId,         \* pre-provisioned certificates
    kRoot, kICAC, kHub, kPlug,                   \* and their keys
    HomeFabricId, hubNodeId, plugNodeId, HomeEpochIPK,
    AdminCATId, MemberCATId,
    AddRoles                                     \* home roles that may add devices (A2, A4)

ASSUME /\ Entities = {cloud, ownerApp, guestApp, hub, plug}
       /\ OwnerDevices = {plug} /\ AdversaryEntities = {guestApp}
       /\ AddRoles \subseteq HomeRoles

EntityType(entity) ==
    CASE entity = cloud         -> "Cloud"
      [] entity \in MobileApps  -> "MobileApp"
      [] entity = hub           -> "HubDevice"
      [] entity = plug          -> "PhysicalDevice"

\* Vendor state: the member CAT version the cloud currently signs (A4/A5).
VARIABLE memberCATVersion

vendorVars == <<memberCATVersion>>
vars       == <<coreVars, homeRole, vendorVars>>

MemberCATVersion == memberCATVersion

AdminCAT          == [id |-> AdminCATId, version |-> 1]
MemberCAT(version) == [id |-> MemberCATId, version |-> version]
HomeFabric        == <<PublicKey(kRoot), HomeFabricId>>

MemberEntry(version) ==
    [fabric |-> HomeFabric, privilege |-> Operate, authMode |-> "CASE",
     subjects |-> {CATSubject(MemberCAT(version))}]

-----------------------------------------------------------------------------
(* Initial state: the human-prepared home.                                  *)

RCACRec   == CertificateRecord("RCAC", PublicKey(kRoot), SelfSigned, NoFabricId, NoNodeId, {})
ICACRec   == CertificateRecord("ICAC", PublicKey(kICAC), rcacId, NoFabricId, NoNodeId, {})
HubNOCRec == CertificateRecord("NOC", PublicKey(kHub), icacId, HomeFabricId, hubNodeId, {AdminCAT})
PlugNOCRec == CertificateRecord("NOC", PublicKey(kPlug), icacId, HomeFabricId, plugNodeId, {})

Init ==
    /\ certificates = (rcacId :> RCACRec) @@ (icacId :> ICACRec) @@ (hubNOCId :> HubNOCRec)
                      @@ (plugNOCId :> PlugNOCRec)
    /\ allocatedKeyPairs = {kRoot, kICAC, kHub, kPlug}
    /\ entities = [entity \in Entities |->
         \* A1/A3: as the add-device scenario leaves it [scenarios/owner-add-device.md].
         \* The owner has the plug and its printed setup code.
         CASE entity = plug         -> [CommissionedDevice(kPlug, plugNOCId, {icacId}, rcacId,
                                           HomeFabric,
                                           {AdminEntry(HomeFabric, CATSubject(AdminCAT)),
                                            MemberEntry(1)}, HomeEpochIPK)
                                        EXCEPT !.setupCodeHolders = {ownerApp}]
           [] entity = cloud        -> [NonDeviceEntity({}) EXCEPT
                                          !.keys = {PrivateKey(kRoot), PrivateKey(kICAC)},
                                          !.certs = {rcacId, icacId},
                                          !.epochIPKs = {HomeEpochIPK}]
           [] entity \in MobileApps -> NonDeviceEntity({"PASECommissioner"})
           [] entity = hub          -> [NonDeviceEntity({}) EXCEPT
                                          !.keys = {PrivateKey(kHub)},
                                          !.certs = {rcacId, icacId, hubNOCId},
                                          !.epochIPKs = {HomeEpochIPK}]]
    /\ paseSessions = {}
    /\ caseSessions = {}
    /\ InitHome
    /\ memberCATVersion = 1

-----------------------------------------------------------------------------
(* Matter flows.                                                            *)

\* An app mints one fresh key pair at a time, until it has a controller NOC.
AppGenerateKey(app) ==
    /\ app \in MobileApps
    /\ UnboundKeysOf(app) = {} /\ ~ControllerCap(app)
    /\ FreeKeys # {}
    /\ GenerateKeyPair(app, Fresh(FreeKeys))
    /\ UNCHANGED <<homeRole, vendorVars>>

\* Any entity with a usable NOC opens CASE to a device; either end closes it.
EstablishCASEToDevice(initiator, device) ==
    /\ device \in Devices /\ initiator # device
    /\ \E initiatorNOC \in entities[initiator].certs, responderNOC \in entities[device].certs :
           EstablishCASE(initiator, device, initiatorNOC, responderNOC)
    /\ UNCHANGED <<homeRole, vendorVars>>

CloseCASESession(caseSession) == CloseCASE(caseSession) /\ UNCHANGED <<homeRole, vendorVars>>

\* A1/A2: a member allowed to add devices commissions the plug again after it
\* was reset (it starts in the home), with the setup code it knows; the cloud
\* signs the device NOC under the ICAC; the hub completes (HubCompletes).
AddDevice(app) ==
    /\ app \in MobileApps /\ homeRole[app] \in AddRoles
    /\ FreeCerts # {} /\ FreeKeys # {} /\ FreeNodeIds # {}
    /\ CommissionOverPASE(app, plug, cloud, icacId, Fresh(FreeCerts), Fresh(FreeKeys),
                          HomeFabricId, Fresh(FreeNodeIds), CATSubject(AdminCAT), HomeEpochIPK)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* A1: the hub sends CommissioningComplete over its CASE session.
HubCompletes ==
    /\ \E caseSession \in caseSessions, paseSession \in paseSessions :
           CommissioningCompleteOverCASE(hub, plug, caseSession, paseSession)
    /\ UNCHANGED <<homeRole, vendorVars>>

\* A3: the hub grants Operate to the current member CAT, over its CASE session.
HubGrantMembers ==
    /\ MemberEntry(MemberCATVersion) \notin entities[plug].acl
    /\ \E session \in caseSessions :
           WriteACL(hub, plug, session, MemberEntry(MemberCATVersion))
    /\ UNCHANGED <<homeRole, vendorVars>>

\* Control: an app through the cloud and the hub (the cloud checks the
\* app's role), or an entity over its own CASE session.
CloudToggleViaHub(app) ==
    /\ app \in MobileApps /\ Delegated(app)
    /\ \E caseSession \in caseSessions : Toggle(hub, plug, caseSession)
    /\ UNCHANGED <<homeRole, vendorVars>>

DirectToggle(initiator) ==
    /\ initiator \in Entities \ {hub, plug}
    /\ \E caseSession \in caseSessions : Toggle(initiator, plug, caseSession)
    /\ UNCHANGED <<homeRole, vendorVars>>

-----------------------------------------------------------------------------
(* Cloud APIs.                                                              *)

\* A4: POST /local-noc. The caller sends a key and the CATs it wants; benign
\* callers ask for the member CAT, the adversary for any CATs it knows of.
\* The cloud refuses the admin CAT to roles that may not add devices.
RequestableCATs(app) ==
    IF app \in AdversaryApps THEN {{MemberCAT(MemberCATVersion)}, {AdminCAT}}
                             ELSE {{MemberCAT(MemberCATVersion)}}

IssueLocalNOC(app, requested) ==
    /\ app \in MobileApps /\ Delegated(app)
    /\ requested \in RequestableCATs(app)
    /\ AdminCAT \in requested => homeRole[app] \in AddRoles
    /\ UnboundKeysOf(app) # {} /\ ~ControllerCap(app)
    /\ FreeCerts # {} /\ FreeNodeIds # {}
    /\ IssueCertificateWithIPKs(cloud, app, icacId, Fresh(FreeCerts), "NOC",
                                PublicKey(UnboundKeyPair(app)), HomeFabricId,
                                Fresh(FreeNodeIds), requested, {HomeEpochIPK})
    /\ UNCHANGED <<homeRole, vendorVars>>

-----------------------------------------------------------------------------
(* Delegation.                                                              *)

\* The owner shares the home with the guest [scenarios/member-share.md,
\* observed]: the cloud record only.
ShareHome(grantedRole) == GrantGuest(grantedRole) /\ UNCHANGED <<coreVars, vendorVars>>

\* A5: removal with revocation. The cloud bumps the member CAT version and the
\* hub replaces the old member entry on the plug over its CASE session (if
\* the plug has one). The version pool bounds how often this can happen.
RemoveAndRevoke ==
    /\ MemberCATVersion + 1 \in CATVersionPool
    /\ RecordRevocation
    /\ memberCATVersion' = memberCATVersion + 1
    /\ IF MemberEntry(MemberCATVersion) \in entities[plug].acl
       THEN \E session \in caseSessions :
                /\ session.initiator = hub /\ session.responder = plug
                /\ CheckACLViaCASE(plug, session, Administer)
                /\ entities' = [entities EXCEPT ![plug].acl =
                                   (@ \ {MemberEntry(MemberCATVersion)})
                                       \cup {MemberEntry(MemberCATVersion + 1)}]
                /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions>>
       ELSE UNCHANGED coreVars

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

Next ==
    \/ ThreatNext
    \/ \E grantedRole \in SharedRoles : ShareHome(grantedRole)
    \/ RemoveAndRevoke
    \/ \E app \in MobileApps : AppGenerateKey(app)
    \/ \E initiator \in Entities : EstablishCASEToDevice(initiator, plug)
    \/ \E caseSession \in caseSessions : CloseCASESession(caseSession)
    \/ \E app \in MobileApps : AddDevice(app)
    \/ HubCompletes
    \/ HubGrantMembers
    \/ \E app \in MobileApps : CloudToggleViaHub(app)
    \/ \E initiator \in Entities : DirectToggle(initiator)
    \/ \E app \in MobileApps, requested \in SUBSET CATPool : IssueLocalNOC(app, requested)

Spec == Init /\ [][Next]_vars

AcmeTypeOK == memberCATVersion \in CATVersionPool

==============================================================================
