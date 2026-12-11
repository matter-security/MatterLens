------------------------------ MODULE MatterCore ------------------------------
(***************************************************************************)
(* Vendor-agnostic Matter semantics for MatterLens.                       *)
(*                                                                         *)
(* Everything is modelled between ENTITIES (real implementation existents:  *)
(* cloud, phone app, hub, physical device). A MatterRoleKind is NOT an      *)
(* object; it is a capability an entity has, read via MatterRolesOf(entity). *)
(* (This is a Matter semantic role, distinct from the role a vendor's       *)
(* cloud grants an account, ThreatModel's homeRole.)                        *)
(*   - base Matter roles (MatterDevice, PASECommissioner) are intrinsic;     *)
(*   - CredentialIssuer / {Commissioning,Operational}Controller are DERIVED *)
(*     from the credentials the entity holds, so they can never desync.     *)
(* Authorization for a request is CheckACL (= ACL match, or PASE implicit   *)
(* admin), never a Matter-role check. Matter roles only appear as structural *)
(* guards (e.g. who may run PASE).                                          *)
(*                                                                         *)
(* This module is a LIBRARY: it defines constants, types, operators and the *)
(* individual Matter actions, but no Init and no Next. MatterCoreTest and    *)
(* vendor modules supply those.                                             *)
(*                                                                         *)
(* Deliberately omitted: fail-safe timer / breadcrumb (rollback is modelled *)
(* only when a commissioning is aborted, in RevokeCommissioning), crypto    *)
(* (the IPK derivation is abstracted, not computed),                        *)
(* encodings, discovery, attestation, network provisioning, groups, ACL     *)
(* Targets (all entries are whole-node), window timeout.                    *)
(*                                                                         *)
(* Setup codes are modelled as knowledge: PASE needs the passcode of the    *)
(* open window, which is either the device's printed setup code or a fresh  *)
(* one chosen by whoever opened the window (ECM). Who knows which code is   *)
(* recorded on the device (setupCodeHolders, windowCodeHolders).            *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

-----------------------------------------------------------------------------
(* Bounded object pools (TLC universes) and the entity universe.           *)

CONSTANTS
    Entities,                      \* the real implementation entities
    CertificatePool,               \* certificate object ids
    KeyPairPool,                   \* key pair ids; public/private halves derived
    FabricIdPool,                  \* non-zero Fabric IDs
    NodeIdPool,                    \* operational Node IDs
    CATIdPool,                     \* CAT identifiers
    CATVersionPool,                \* CAT versions (Nat)
    EpochIPKPool                   \* epoch IPK values (IPK = group key set 0)

\* Sessions are modelled as sets of records (no id pool): a session IS the
\* relationship between two entities, and presence in the set means "active".

CONSTANTS                          \* sentinels; assign model values in a .cfg
    SelfSigned, NoFabricId, NoNodeId, NoCertificate

ASSUME /\ CATVersionPool \subseteq Nat
       /\ SelfSigned \notin CertificatePool /\ NoCertificate \notin CertificatePool
       /\ NoFabricId \notin FabricIdPool /\ NoNodeId \notin NodeIdPool

-----------------------------------------------------------------------------
(* Matter semantic roles (capabilities), not objects.                      *)

MatterRoleKinds == {"CredentialIssuer", "PASECommissioner", "CommissioningController",
              "OperationalController", "MatterDevice"}

\* Intrinsic (config) roles stored per entity; the rest are credential-derived.
BaseMatterRoleKinds == {"MatterDevice", "PASECommissioner"}

-----------------------------------------------------------------------------
(* Keys. A key pair id yields a public and a private half; certificates     *)
(* carry public keys, entities control private keys.                       *)

PublicKey(keyPair)      == [keyPair |-> keyPair, half |-> "public"]
PrivateKey(keyPair)     == [keyPair |-> keyPair, half |-> "private"]
PublicKeyPool           == {PublicKey(keyPair)  : keyPair \in KeyPairPool}
PrivateKeyPool          == {PrivateKey(keyPair) : keyPair \in KeyPairPool}
PrivateKeyOf(publicKey) == PrivateKey(publicKey.keyPair)

(* CATs: 16-bit identifier + 16-bit version (6.6.2.1.2), abstracted.       *)
CATPool == [id : CATIdPool, version : CATVersionPool]

\* A NOC carries at most three CATs with distinct identifiers.
ValidCATSet(cats) ==
    /\ cats \subseteq CATPool
    /\ Cardinality(cats) <= 3
    /\ \A catA, catB \in cats : catA.id = catB.id => catA = catB

(* Fabric identity is <root public key, Fabric ID> (section 6).            *)
FabricPool == PublicKeyPool \X FabricIdPool

(* Certificates are immutable first-class objects (section 5.1).           *)
CertificateKinds == {"RCAC", "ICAC", "NOC"}

CertificateType ==
    [kind             : CertificateKinds,
     subjectPublicKey : PublicKeyPool,
     issuer           : CertificatePool \cup {SelfSigned},
     fabricId         : FabricIdPool \cup {NoFabricId},
     nodeId           : NodeIdPool \cup {NoNodeId},
     cats             : SUBSET CATPool]

CertificateRecord(kind, subjectKey, issuer, fabricId, nodeId, cats) ==
    [kind |-> kind, subjectPublicKey |-> subjectKey, issuer |-> issuer,
     fabricId |-> fabricId, nodeId |-> nodeId, cats |-> cats]

-----------------------------------------------------------------------------
(* ACL vocabulary (9.10.5, 6.6.6.2).                                       *)

View == 1   Operate == 3   Manage == 4   Administer == 5
Privileges == {View, Operate, Manage, Administer}   \* numeric order = subsumption
AuthModes  == {"PASE", "CASE", "Group"}

NodeSubject(nodeId) == [type |-> "Node", nodeId |-> nodeId]
CATSubject(cat)     == [type |-> "CAT",  cat |-> cat]
SubjectType == {NodeSubject(nodeId) : nodeId \in NodeIdPool}
                   \cup {CATSubject(cat) : cat \in CATPool}

\* ACL entries live inside a device's state, so they carry no device field.
ACLEntryType == [fabric : FabricPool, privilege : Privileges,
                 authMode : AuthModes, subjects : SUBSET SubjectType]

\* Entry self-seeded by AddNOC (11.18.6.8).
AdminEntry(fabric, subject) ==
    [fabric |-> fabric, privilege |-> Administer, authMode |-> "CASE", subjects |-> {subject}]

\* subject_matches (6.6.6.2): equal, or same CAT id with presented version >= ACL version.
SubjectMatches(aclSubject, idSubject) ==
    \/ aclSubject = idSubject
    \/ /\ aclSubject.type = "CAT" /\ idSubject.type = "CAT"
       /\ aclSubject.cat.id = idSubject.cat.id
       /\ idSubject.cat.version >= aclSubject.cat.version

-----------------------------------------------------------------------------
(* Entity record and session types.                                        *)

OnOffStates     == {"On", "Off"}
WindowStates    == {"Open", "Closed"}
WindowCodes     == {"Setup", "Fresh"}   \* printed setup code / one chosen by the opener

\* One uniform record per entity. The device fields are meaningful only when
\* "MatterDevice" \in baseMatterRoles; non-device entities leave them at defaults.
EntityRecord ==
    [baseMatterRoles           : SUBSET BaseMatterRoleKinds,
     keys                : SUBSET PrivateKeyPool,     \* private keys controlled
     certs               : SUBSET CertificatePool,    \* certificates held
     onOffStatus         : OnOffStates,
     installedFabrics    : SUBSET FabricPool,
     acl                 : SUBSET ACLEntryType,
     trustedRoots        : SUBSET CertificatePool,
     commissioningWindow : WindowStates,
     windowCode          : WindowCodes,               \* the passcode the open window takes
     setupCodeHolders    : SUBSET Entities,           \* who knows the printed setup code
     windowCodeHolders   : SUBSET Entities,           \* who knows a "Fresh" window's code
     epochIPKs           : SUBSET EpochIPKPool,       \* epoch IPKs known (any entity)
     fabricIPKs          : SUBSET (FabricPool \X EpochIPKPool)]  \* device: IPK per fabric

\* A session is a bare relationship record; being in the set = active.
PASESessionType ==
    [commissioner     : Entities,
     device           : Entities,
     associatedFabric : FabricPool]

CASESessionType ==
    [initiator    : Entities,
     responder    : Entities,
     initiatorNOC : CertificatePool,
     responderNOC : CertificatePool,
     fabric       : FabricPool]

\* Factory helpers for Init (vendor / test build their own initial state).
\* A factory-new device is commissionable with its printed setup code; set
\* `setupCodeHolders` to whoever has the device or its packaging.
FactoryNewDevice(baseMatterRoles) ==
    [baseMatterRoles |-> baseMatterRoles, keys |-> {}, certs |-> {}, onOffStatus |-> "Off",
     installedFabrics |-> {}, acl |-> {}, trustedRoots |-> {},
     commissioningWindow |-> "Open", windowCode |-> "Setup", setupCodeHolders |-> {},
     windowCodeHolders |-> {}, epochIPKs |-> {}, fabricIPKs |-> {}]

NonDeviceEntity(baseMatterRoles) ==
    [baseMatterRoles |-> baseMatterRoles, keys |-> {}, certs |-> {}, onOffStatus |-> "Off",
     installedFabrics |-> {}, acl |-> {}, trustedRoots |-> {},
     commissioningWindow |-> "Closed", windowCode |-> "Setup", setupCodeHolders |-> {},
     windowCodeHolders |-> {}, epochIPKs |-> {}, fabricIPKs |-> {}]

\* A device already commissioned onto one fabric (for Init: a device the
\* owner added before the run). `deviceNOC` is its NOC id (issued in Init's
\* `certificates`), `chain` the ICAC ids between it and the root (or {}),
\* `rootCert` the RCAC id, `fabric` <<root public key, fabric id>>, `acl` its
\* ACL entries, `epochIPK` the fabric's epoch IPK. Window closed; set
\* `setupCodeHolders` (e.g. the owner's app) with EXCEPT.
CommissionedDevice(deviceKeyPair, deviceNOC, chain, rootCert, fabric, acl, epochIPK) ==
    [FactoryNewDevice({"MatterDevice"}) EXCEPT
        !.keys = {PrivateKey(deviceKeyPair)}, !.certs = {deviceNOC} \cup chain,
        !.installedFabrics = {fabric}, !.acl = acl, !.trustedRoots = {rootCert},
        !.commissioningWindow = "Closed", !.fabricIPKs = {<<fabric, epochIPK>>}]

-----------------------------------------------------------------------------
VARIABLES
    entities,            \* [Entities -> EntityRecord]
    certificates,        \* partial fn: issued certificate id -> CertificateType
    allocatedKeyPairs,   \* key pair ids generated so far
    paseSessions,        \* set of active PASESessionType records
    caseSessions         \* set of active CASESessionType records

coreVars == <<entities, certificates, allocatedKeyPairs, paseSessions, caseSessions>>

-----------------------------------------------------------------------------
(* Derived state.                                                          *)

Extend(func, key, value) ==
    [k \in DOMAIN func \cup {key} |-> IF k = key THEN value ELSE func[k]]

Issued          == DOMAIN certificates
IsKind(cert, kind) == cert \in Issued /\ certificates[cert].kind = kind
AllocatedPublicKeys == {PublicKey(keyPair) : keyPair \in allocatedKeyPairs}

\* Fixed choice of an unused id, so TLC does not branch on which id is used.
\* Actions that keep producing new state consume fresh ids, so the pools are
\* the bound of the search (no action counters, which would be history).
Fresh(set)  == CHOOSE x \in set : TRUE
FreeCerts   == CertificatePool \ Issued
FreeKeys    == KeyPairPool \ allocatedKeyPairs
FreeNodeIds == NodeIdPool \ ({certificates[cert].nodeId : cert \in Issued} \ {NoNodeId})

\* Chain navigation; valid only on certificates whose issuer links are issued.
IssuerRoot(cert)  == IF certificates[cert].kind = "RCAC" THEN cert ELSE certificates[cert].issuer
IssuerChain(cert) == IF certificates[cert].kind = "RCAC" THEN {cert}
                     ELSE {cert, certificates[cert].issuer}
RootOf(cert)      == IF certificates[cert].kind = "RCAC" THEN cert
                     ELSE IssuerRoot(certificates[cert].issuer)
ChainOf(cert)     == IF certificates[cert].kind = "RCAC" THEN {cert}
                     ELSE {cert} \cup IssuerChain(certificates[cert].issuer)
NonRootChain(cert) == ChainOf(cert) \ {RootOf(cert)}
RootPublicKey(cert) == certificates[RootOf(cert)].subjectPublicKey

FabricIdCompatible(fabricIdA, fabricIdB) ==
    fabricIdA = NoFabricId \/ fabricIdB = NoFabricId \/ fabricIdA = fabricIdB

\* Structural validity of a NOC and its chain (RCAC -> [ICAC ->] NOC).
ValidNOC(noc) ==
    /\ IsKind(noc, "NOC")
    /\ LET issuer == certificates[noc].issuer
       IN  \/ IsKind(issuer, "RCAC")
           \/ (IsKind(issuer, "ICAC") /\ IsKind(certificates[issuer].issuer, "RCAC"))
    /\ certificates[noc].nodeId \in NodeIdPool
    /\ certificates[noc].fabricId \in FabricIdPool
    /\ ValidCATSet(certificates[noc].cats)
    /\ \A link \in ChainOf(noc) :
           FabricIdCompatible(certificates[link].fabricId, certificates[noc].fabricId)

(* Operational identity is derived from the NOC (section 6).               *)
NodeIdOfNOC(noc) == certificates[noc].nodeId
CATsOfNOC(noc)   == certificates[noc].cats
FabricOfNOC(noc) == <<RootPublicKey(noc), certificates[noc].fabricId>>

AuthenticatedSubjects(noc) ==
    {NodeSubject(NodeIdOfNOC(noc))} \cup {CATSubject(cat) : cat \in CATsOfNOC(noc)}

-----------------------------------------------------------------------------
(* Entity accessors: possession, key control, trust, roles.                *)

IsDevice(entity)           == "MatterDevice" \in entities[entity].baseMatterRoles

HeldCertificates(entity)   == entities[entity].certs
SigningKeyOf(cert)         == PrivateKeyOf(certificates[cert].subjectPublicKey)
ControlsPrivateKeyOf(entity, cert) ==
    PrivateKeyOf(certificates[cert].subjectPublicKey) \in entities[entity].keys

\* An entity trusts a root key if it holds that RCAC or installed it as a
\* trusted root (device side). Both are consulted uniformly.
TrustsRootKey(entity, rootKey) ==
    \/ \E rootCert \in entities[entity].trustedRoots :
           certificates[rootCert].subjectPublicKey = rootKey
    \/ \E rootCert \in entities[entity].certs :
           IsKind(rootCert, "RCAC") /\ certificates[rootCert].subjectPublicKey = rootKey

\* An entity can use a NOC: holds it, chain is valid, controls its key.
CanUseNOC(entity, noc) ==
    /\ noc \in entities[entity].certs
    /\ ValidNOC(noc)
    /\ ControlsPrivateKeyOf(entity, noc)

\* IPK (4.14.2.4, 4.15.2.3). CASE derives its destination id from the
\* operational IPK = HKDF(epoch IPK, compressed fabric id); the compressed
\* fabric id comes from the root public key and fabric id, which any
\* certificate of the fabric reveals. So the only secret is the epoch IPK.
\* A device stores, per installed fabric, the epoch IPK it got in AddNOC
\* (fabricIPKs); any entity may know epoch IPKs (epochIPKs) -- from a vendor
\* API response, a leak, or a value hard-coded in an app.
KnowsEpochIPK(entity, fabric, epoch) ==
    \/ epoch \in entities[entity].epochIPKs
    \/ <<fabric, epoch>> \in entities[entity].fabricIPKs

\* `entity` can compute the operational IPK that `device` uses on `fabric`.
KnowsFabricIPK(entity, device, fabric) ==
    \E pair \in entities[device].fabricIPKs :
        pair[1] = fabric /\ KnowsEpochIPK(entity, fabric, pair[2])

\* Credential-derived roles (reading A = capability from held credentials).
CredIssuerCap(entity) ==
    \E cert \in entities[entity].certs :
        (IsKind(cert, "RCAC") \/ IsKind(cert, "ICAC")) /\ ControlsPrivateKeyOf(entity, cert)

ControllerCap(entity) == \E noc \in entities[entity].certs : CanUseNOC(entity, noc)

CredentialMatterRolesOf(entity) ==
       (IF CredIssuerCap(entity) THEN {"CredentialIssuer"} ELSE {})
    \cup (IF ControllerCap(entity) THEN {"CommissioningController", "OperationalController"} ELSE {})

\* The entity's full Matter role set: intrinsic + credential-derived.
MatterRolesOf(entity) == entities[entity].baseMatterRoles \cup CredentialMatterRolesOf(entity)

\* Private keys the entity controls that no certificate it holds binds yet,
\* i.e. fresh keys waiting for a CSR to be signed.
UnboundKeysOf(entity) ==
    {key \in entities[entity].keys :
        ~\E cert \in entities[entity].certs : SigningKeyOf(cert) = key}

\* One such key pair (deterministic choice; assumes UnboundKeysOf # {}).
UnboundKeyPair(entity) ==
    CHOOSE keyPair \in KeyPairPool : PrivateKey(keyPair) \in UnboundKeysOf(entity)

\* CA certificates (RCAC / ICAC) under `rootCert` that the entity can sign with.
SigningCAsUnder(entity, rootCert) ==
    {cert \in entities[entity].certs :
        /\ IsKind(cert, "RCAC") \/ IsKind(cert, "ICAC")
        /\ RootOf(cert) = rootCert
        /\ ControlsPrivateKeyOf(entity, cert)}

\* The entity can issue certificates that chain to `rootCert`.
CAAuthorityOver(entity, rootCert) == SigningCAsUnder(entity, rootCert) # {}

-----------------------------------------------------------------------------
(* Sessions and authorization (CheckACL, faithful to                       *)
(* connectedhomeip-1.6.0.0/src/access/AccessControl.cpp L393-).            *)

\* Session parameters are the records themselves (PASE and CASE records have
\* disjoint shapes, so set membership distinguishes them unambiguously).
PASEActiveTo(paseSession, device) ==
    paseSession \in paseSessions /\ paseSession.device = device

EstablishedCASE(entity, device, caseSession) ==
    /\ caseSession \in caseSessions
    /\ caseSession.initiator = entity
    /\ caseSession.responder = device

DeviceACL(device) == entities[device].acl

\* One ACL entry grants `requiredPriv` to a CASE peer presenting `noc` on `fabric`.
EntryGrants(aclEntry, fabric, noc, requiredPriv) ==
    /\ aclEntry.fabric = fabric
    /\ aclEntry.authMode = "CASE"
    /\ aclEntry.privilege >= requiredPriv
    /\ \/ aclEntry.subjects = {}      \* empty = wildcard for CASE (9.10.5.7)
       \/ \E aclSubject \in aclEntry.subjects, idSubject \in AuthenticatedSubjects(noc) :
              SubjectMatches(aclSubject, idSubject)

\* CASE branch of CheckACL: a matching ACL entry on the responder's fabric.
ACLGrantsCASE(device, caseSession, requiredPriv) ==
    \E aclEntry \in DeviceACL(device) :
        EntryGrants(aclEntry, caseSession.fabric, caseSession.initiatorNOC, requiredPriv)

\* L434-440: a PASE request (device = responder) is implicit admin, so it
\* passes for ANY privilege, before the ACL is consulted.
CheckACLViaPASE(device, session) == PASEActiveTo(session, device)

CheckACLViaCASE(device, session, requiredPriv) ==
    /\ session \in caseSessions
    /\ session.responder = device
    /\ ACLGrantsCASE(device, session, requiredPriv)

Authorized(device, session, requiredPriv) ==
    \/ CheckACLViaPASE(device, session)
    \/ CheckACLViaCASE(device, session, requiredPriv)

\* `session` is an active session whose other end is `entity`, with `device`.
SessionBetween(entity, device, session) ==
    \/ (session \in paseSessions
          /\ session.commissioner = entity /\ session.device = device)
    \/ EstablishedCASE(entity, device, session)

SessionFabric(session, device) ==
    IF session \in caseSessions THEN session.fabric
                                ELSE session.associatedFabric

-----------------------------------------------------------------------------
(* Credential issuance (standalone: RCAC / ICAC / controller NOC).          *)
(* Authority = control of the issuer's signing private key; holding the     *)
(* issuer certificate is not enough. Device NOCs are issued inside          *)
(* CommissionOverPASE instead.                                              *)

CanIssue(issuer, holder, issuerCert, newCert, kind, subjectKey, fabricId, nodeId, cats) ==
    /\ issuer \in Entities /\ holder \in Entities
    /\ newCert \in CertificatePool \ Issued
    /\ subjectKey \in AllocatedPublicKeys
    /\ PrivateKeyOf(subjectKey) \in entities[holder].keys     \* proof of possession
    /\ \/ /\ kind = "RCAC"                      \* self-signed trust anchor
          /\ issuerCert = SelfSigned
          /\ holder = issuer
          /\ nodeId = NoNodeId /\ cats = {}
          /\ fabricId \in FabricIdPool \cup {NoFabricId}
       \/ /\ kind = "ICAC"                      \* issued directly by an RCAC
          /\ IsKind(issuerCert, "RCAC")
          /\ SigningKeyOf(issuerCert) \in entities[issuer].keys
          /\ nodeId = NoNodeId /\ cats = {}
          /\ fabricId \in FabricIdPool \cup {NoFabricId}
          /\ FabricIdCompatible(certificates[issuerCert].fabricId, fabricId)
       \/ /\ kind = "NOC"                       \* issued by an RCAC or an ICAC
          /\ (IsKind(issuerCert, "RCAC") \/ IsKind(issuerCert, "ICAC"))
          /\ SigningKeyOf(issuerCert) \in entities[issuer].keys
          /\ nodeId \in NodeIdPool /\ fabricId \in FabricIdPool
          /\ ValidCATSet(cats)
          /\ \A link \in IssuerChain(issuerCert) :
                 FabricIdCompatible(certificates[link].fabricId, fabricId)

\* The holder receives the new certificate together with its issuer chain
\* (an issuance response carries the chain; the root lets the holder trust it).
IssuanceBundle(issuerCert, newCert, kind) ==
    {newCert} \cup (IF kind = "RCAC" THEN {} ELSE ChainOf(issuerCert))

-----------------------------------------------------------------------------
(* 1. Credential and identity primitives.                                  *)

\* Non-device entities mint key pairs. A device's operational key arises
\* only from commissioning (CSR), inside CommissionOverPASE.
GenerateKeyPair(entity, keyPair) ==
    /\ ~IsDevice(entity)
    /\ keyPair \in KeyPairPool \ allocatedKeyPairs
    /\ allocatedKeyPairs' = allocatedKeyPairs \cup {keyPair}
    /\ entities' = [entities EXCEPT ![entity].keys = @ \cup {PrivateKey(keyPair)}]
    /\ UNCHANGED <<certificates, paseSessions, caseSessions>>

\* `ipks`: epoch IPKs the issuer hands over with the certificate (a vendor
\* response may bundle the fabric IPK with the NOC chain).
IssueCertificateWithIPKs(issuer, holder, issuerCert, newCert, kind, subjectKey,
                         fabricId, nodeId, cats, ipks) ==
    /\ ~IsDevice(holder)              \* device NOCs come from CommissionOverPASE
    /\ CanIssue(issuer, holder, issuerCert, newCert, kind, subjectKey, fabricId, nodeId, cats)
    /\ ipks \subseteq entities[issuer].epochIPKs
    /\ certificates' = Extend(certificates, newCert,
                              CertificateRecord(kind, subjectKey, issuerCert, fabricId, nodeId, cats))
    /\ entities' = [entities EXCEPT
                       ![holder].certs     = @ \cup IssuanceBundle(issuerCert, newCert, kind),
                       ![holder].epochIPKs = @ \cup ipks]
    /\ UNCHANGED <<allocatedKeyPairs, paseSessions, caseSessions>>

IssueCertificate(issuer, holder, issuerCert, newCert, kind, subjectKey, fabricId, nodeId, cats) ==
    IssueCertificateWithIPKs(issuer, holder, issuerCert, newCert, kind, subjectKey,
                             fabricId, nodeId, cats, {})

-----------------------------------------------------------------------------
(* 2. Commissioning: PASE with the window's code, then completion over     *)
(* CASE.                                                                    *)

\* `entity` knows the passcode the device's open window takes, so it can run
\* PASE with it.
KnowsWindowCode(entity, device) ==
    /\ entities[device].commissioningWindow = "Open"
    /\ entity \in IF entities[device].windowCode = "Setup"
                  THEN entities[device].setupCodeHolders
                  ELSE entities[device].windowCodeHolders

\* CommissionOverPASE (atomic: PASE + CSR + device-NOC signing + AddTrustedRoot
\* + AddNOC). The device generates its op key and the signer CA signs its NOC
\* (no CAT); the device installs the fabric, NOC chain, the self-seeded admin
\* ACL with CaseAdminSubject, and the fabric IPK (AddNOC's IPKValue). The IPK
\* comes from the commissioner or the signer (a cloud CA returns it with the
\* device NOC); the commissioner sends it, so it knows it afterwards.
\* Result: PASE active, window still open, fabric in.
CommissionOverPASE(commissioner, device, signer, issuerCert, deviceNOC, deviceKeyPair,
                   fabricId, deviceNodeId, caseAdminSubject, epochIPK) ==
    /\ IsDevice(device) /\ commissioner # device
    /\ "PASECommissioner" \in MatterRolesOf(commissioner)
    /\ KnowsWindowCode(commissioner, device)                \* window open, passcode known
    /\ ~\E otherPase \in paseSessions : otherPase.device = device   \* one at a time
    /\ deviceKeyPair \in KeyPairPool \ allocatedKeyPairs
    /\ deviceNOC \in CertificatePool \ Issued
    /\ signer \in Entities
    /\ (IsKind(issuerCert, "RCAC") \/ IsKind(issuerCert, "ICAC"))
    /\ SigningKeyOf(issuerCert) \in entities[signer].keys     \* signer controls signing key
    /\ fabricId \in FabricIdPool /\ deviceNodeId \in NodeIdPool
    /\ caseAdminSubject \in SubjectType
    /\ epochIPK \in entities[commissioner].epochIPKs \cup entities[signer].epochIPKs
    /\ \A link \in IssuerChain(issuerCert) :
           FabricIdCompatible(certificates[link].fabricId, fabricId)
    \* AddNOC fails with FabricConflict if the device already has this fabric
    \* (11.18.6.8): re-joining the same fabric needs RemoveFabric / reset first.
    /\ <<certificates[IssuerRoot(issuerCert)].subjectPublicKey, fabricId>>
           \notin entities[device].installedFabrics
    /\ LET rootKey     == certificates[IssuerRoot(issuerCert)].subjectPublicKey
           fabric      == <<rootKey, fabricId>>
           rootCert    == IssuerRoot(issuerCert)
           deviceChain == {deviceNOC} \cup (IssuerChain(issuerCert) \ {rootCert})
           nocRecord   == CertificateRecord("NOC", PublicKey(deviceKeyPair), issuerCert,
                                            fabricId, deviceNodeId, {})
       IN /\ certificates' = Extend(certificates, deviceNOC, nocRecord)
          /\ entities' = [entities EXCEPT
                 ![device].keys             = @ \cup {PrivateKey(deviceKeyPair)},
                 ![device].certs            = @ \cup deviceChain,
                 ![device].trustedRoots     = @ \cup {rootCert},
                 ![device].installedFabrics = @ \cup {fabric},
                 ![device].acl              = @ \cup {AdminEntry(fabric, caseAdminSubject)},
                 ![device].fabricIPKs       = @ \cup {<<fabric, epochIPK>>},
                 ![commissioner].epochIPKs  = @ \cup {epochIPK}]
          /\ paseSessions' = paseSessions \cup
                 {[commissioner |-> commissioner, device |-> device, associatedFabric |-> fabric]}
    /\ allocatedKeyPairs' = allocatedKeyPairs \cup {deviceKeyPair}
    /\ UNCHANGED caseSessions

\* CommissioningCompleteOverCASE: CASE-only, needs Administer on the new fabric
\* (11.10.7.6). The completer may differ from the commissioner (partitioning).
\* Closes the window and ends the PASE session (revoking its implicit admin).
CommissioningCompleteOverCASE(completer, device, caseSession, paseSession) ==
    /\ IsDevice(device)
    /\ PASEActiveTo(paseSession, device)
    /\ EstablishedCASE(completer, device, caseSession)
    /\ caseSession.fabric = paseSession.associatedFabric
    /\ CheckACLViaCASE(device, caseSession, Administer)
    /\ entities' = [entities EXCEPT ![device].commissioningWindow = "Closed",
                                    ![device].windowCode = "Setup",
                                    ![device].windowCodeHolders = {}]
    /\ paseSessions' = paseSessions \ {paseSession}          \* ending PASE = removing it
    /\ UNCHANGED <<certificates, allocatedKeyPairs, caseSessions>>

-----------------------------------------------------------------------------
(* 3. Operational access over sessions. Authorization is CheckACL only.     *)

NewCASE(initiator, device, initiatorNOC, responderNOC) ==
    [initiator |-> initiator, responder |-> device, initiatorNOC |-> initiatorNOC,
     responderNOC |-> responderNOC, fabric |-> FabricOfNOC(responderNOC)]

CASEPossible(initiator, device, initiatorNOC, responderNOC) ==
    /\ IsDevice(device) /\ initiator # device
    /\ CanUseNOC(initiator, initiatorNOC)
    /\ CanUseNOC(device, responderNOC)
    /\ FabricOfNOC(initiatorNOC) = FabricOfNOC(responderNOC)
    /\ FabricOfNOC(responderNOC) \in entities[device].installedFabrics
    /\ TrustsRootKey(device, RootPublicKey(initiatorNOC))
    /\ TrustsRootKey(initiator, RootPublicKey(responderNOC))
    /\ KnowsFabricIPK(initiator, device, FabricOfNOC(responderNOC))  \* destination id

EstablishCASE(initiator, device, initiatorNOC, responderNOC) ==
    /\ CASEPossible(initiator, device, initiatorNOC, responderNOC)
    /\ caseSessions' = caseSessions \cup {NewCASE(initiator, device, initiatorNOC, responderNOC)}
    /\ UNCHANGED <<entities, certificates, allocatedKeyPairs, paseSessions>>

\* Capability (state predicate): `entity` could exercise `requiredPriv` on
\* `device` on `fabric` right now -- over a CASE session it already holds
\* there, or by opening one with a NOC it can use. Mirrors exactly the guards
\* of EstablishCASE and of CheckACLViaCASE, so it holds iff a control step is
\* reachable.
CanExerciseOn(entity, device, fabric, requiredPriv) ==
    \/ \E session \in caseSessions :
           /\ session.initiator = entity /\ session.responder = device
           /\ session.fabric = fabric
           /\ ACLGrantsCASE(device, session, requiredPriv)
    \/ \E initiatorNOC \in entities[entity].certs, responderNOC \in entities[device].certs :
           /\ FabricOfNOC(responderNOC) = fabric
           /\ CASEPossible(entity, device, initiatorNOC, responderNOC)
           /\ ACLGrantsCASE(device, NewCASE(entity, device, initiatorNOC, responderNOC), requiredPriv)

\* On any of the device's fabrics (a session or an ACL entry exists only on
\* an installed fabric).
CanExercise(entity, device, requiredPriv) ==
    \E fabric \in entities[device].installedFabrics :
        CanExerciseOn(entity, device, fabric, requiredPriv)

CanOperate(entity, device) == CanExercise(entity, device, Operate)

CloseCASE(caseSession) ==
    /\ caseSession \in caseSessions
    /\ caseSessions' = caseSessions \ {caseSession}
    /\ UNCHANGED <<entities, certificates, allocatedKeyPairs, paseSessions>>

\* Observable application effect (On/Off Toggle requires Operate, over CASE).
Toggle(entity, device, caseSession) ==
    /\ IsDevice(device)
    /\ EstablishedCASE(entity, device, caseSession)
    /\ CheckACLViaCASE(device, caseSession, Operate)
    /\ entities' = [entities EXCEPT ![device].onOffStatus = IF @ = "On" THEN "Off" ELSE "On"]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions>>

\* ACL write. Over a PASE session it passes via implicit admin (also an open
\* commissioning PASE); over CASE it needs an Administer entry.
WriteACL(entity, device, session, aclEntry) ==
    /\ IsDevice(device)
    /\ SessionBetween(entity, device, session)
    /\ Authorized(device, session, Administer)
    /\ aclEntry \in ACLEntryType
    /\ aclEntry.authMode = "CASE"
    /\ aclEntry.fabric = SessionFabric(session, device)
    /\ aclEntry.fabric \in entities[device].installedFabrics   \* ACL scoped to installed fabrics
    /\ entities' = [entities EXCEPT ![device].acl = @ \cup {aclEntry}]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions>>

RemoveACLEntry(entity, device, session, aclEntry) ==
    /\ IsDevice(device)
    /\ SessionBetween(entity, device, session)
    /\ Authorized(device, session, Administer)
    /\ aclEntry \in DeviceACL(device)
    /\ aclEntry.fabric = SessionFabric(session, device)
    /\ entities' = [entities EXCEPT ![device].acl = @ \ {aclEntry}]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions>>

-----------------------------------------------------------------------------
(* 4. Removing fabrics.                                                     *)

\* A device's state without `fabrics`: their NOC chains, operational keys, ACL
\* entries and IPKs, and trusted roots no remaining NOC uses (RemoveFabric,
\* and the fail-safe rollback of an unfinished commissioning).
WithoutFabrics(deviceState, fabrics) ==
    LET removedNOCs == {noc \in deviceState.certs : IsKind(noc, "NOC") /\ FabricOfNOC(noc) \in fabrics}
        keptNOCs    == {noc \in deviceState.certs : IsKind(noc, "NOC") /\ FabricOfNOC(noc) \notin fabrics}
    IN [deviceState EXCEPT
           !.installedFabrics = @ \ fabrics,
           !.certs            = UNION {NonRootChain(noc) : noc \in keptNOCs},
           !.trustedRoots     = {rootCert \in @ : \E noc \in keptNOCs : RootOf(noc) = rootCert},
           !.acl              = {aclEntry \in @ : aclEntry.fabric \notin fabrics},
           !.fabricIPKs       = {pair \in @ : pair[1] \notin fabrics},
           !.keys             = @ \ {PrivateKeyOf(certificates[noc].subjectPublicKey) : noc \in removedNOCs}]

\* CASE sessions on `fabrics` that `device` takes part in, on either side (a
\* device may also initiate CASE as a node of the fabric).
SessionsOnFabrics(device, fabrics) ==
    {session \in caseSessions :
        (session.responder = device \/ session.initiator = device) /\ session.fabric \in fabrics}

\* RemoveFabric (11.18.6.12): Administer; deletes the fabric's NOC chain, op
\* key, IPK, ACL entries, sessions, and unreferenced trusted roots. It does not
\* close an open commissioning window, even one the removed fabric opened (the
\* spec only recommends RevokeCommissioning around removal). Other entities'
\* credentials are untouched. Removing the last fabric deletes all Matter data
\* (11.18.6.12, outcome 1), and a device without fabrics is commissionable
\* again (the SDK opens a window when it has none), so its window opens, with
\* the printed setup code.
RemoveFabric(entity, device, caseSession, fabric) ==
    /\ IsDevice(device)
    /\ EstablishedCASE(entity, device, caseSession)
    /\ CheckACLViaCASE(device, caseSession, Administer)
    /\ fabric \in entities[device].installedFabrics
    /\ entities' = [entities EXCEPT ![device] =
                      LET rest == WithoutFabrics(@, {fabric})
                      IN IF rest.installedFabrics = {}
                         THEN [rest EXCEPT !.commissioningWindow = "Open", !.windowCode = "Setup",
                                           !.windowCodeHolders = {}]
                         ELSE rest]
    /\ caseSessions' = caseSessions \ SessionsOnFabrics(device, {fabric})
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions>>

-----------------------------------------------------------------------------
(* 5. Commissioning window administration (11.19). Enhanced Commissioning  *)
(* Method only; the Basic method (optional) is not modelled.               *)

\* OpenCommissioningWindow (11.19.8.1): Administer, one window at a time. The
\* command carries only the PAKE verifier of the passcode, so whoever chose
\* the passcode (`codeHolder`) alone knows the code until it passes it on.
\* That is usually the sender itself; it may be another party that computed
\* the verifier and had the sender deliver it (an app asking a hub to open
\* the window).
OpenCommissioningWindowFor(entity, device, caseSession, codeHolder) ==
    /\ IsDevice(device) /\ codeHolder \in Entities
    /\ EstablishedCASE(entity, device, caseSession)
    /\ CheckACLViaCASE(device, caseSession, Administer)
    /\ entities[device].commissioningWindow = "Closed"
    /\ entities' = [entities EXCEPT ![device].commissioningWindow = "Open",
                                    ![device].windowCode = "Fresh",
                                    ![device].windowCodeHolders = {codeHolder}]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions>>

OpenCommissioningWindow(entity, device, caseSession) ==
    OpenCommissioningWindowFor(entity, device, caseSession, entity)

\* Out of band, not Matter: `from` hands the open window's passcode to `to`
\* (shows a QR code, sends it through the cloud). A vendor flow that does so
\* uses this; who passes a code to whom comes from the profile.
PassWindowCode(from, to, device) ==
    /\ IsDevice(device) /\ KnowsWindowCode(from, device) /\ ~KnowsWindowCode(to, device)
    /\ entities' = [entities EXCEPT ![device] =
                       IF @.windowCode = "Setup" THEN [@ EXCEPT !.setupCodeHolders = @ \cup {to}]
                       ELSE [@ EXCEPT !.windowCodeHolders = @ \cup {to}]]
    /\ UNCHANGED <<certificates, allocatedKeyPairs, paseSessions, caseSessions>>

\* Closes the window and aborts any in-progress PASE on the device. The
\* aborted commissioning never got CommissioningComplete, so the fail-safe
\* rolls back what its AddNOC added (11.10.7.2): the fabric goes with it.
RevokeCommissioning(entity, device, caseSession) ==
    /\ IsDevice(device)
    /\ EstablishedCASE(entity, device, caseSession)
    /\ CheckACLViaCASE(device, caseSession, Administer)
    /\ entities[device].commissioningWindow = "Open"
    /\ LET aborted == {pase.associatedFabric : pase \in {p \in paseSessions : p.device = device}}
       IN /\ entities' = [entities EXCEPT ![device] =
                              [WithoutFabrics(@, aborted) EXCEPT !.commissioningWindow = "Closed",
                                                                 !.windowCode = "Setup",
                                                                 !.windowCodeHolders = {}]]
          /\ caseSessions' = caseSessions \ SessionsOnFabrics(device, aborted)
    /\ paseSessions' = {pase \in paseSessions : pase.device # device}
    /\ UNCHANGED <<certificates, allocatedKeyPairs>>

-----------------------------------------------------------------------------
(* Structural properties for vendor models to reuse. No security policy     *)
(* here; and no RolesTrackCredentials needed since roles are derived.       *)

CoreTypeOK ==
    /\ entities \in [Entities -> EntityRecord]
    /\ Issued \subseteq CertificatePool
    /\ \A cert \in Issued : certificates[cert] \in CertificateType
    /\ allocatedKeyPairs \subseteq KeyPairPool
    /\ paseSessions \subseteq PASESessionType
    /\ caseSessions \subseteq CASESessionType

CertificateReferencesValid ==
    \A cert \in Issued :
        certificates[cert].issuer = SelfSigned \/ certificates[cert].issuer \in Issued

CertificateChainsWellFormed ==
    \A cert \in Issued :
        /\ certificates[cert].kind = "RCAC" =>
               /\ certificates[cert].issuer = SelfSigned
               /\ certificates[cert].nodeId = NoNodeId /\ certificates[cert].cats = {}
        /\ certificates[cert].kind = "ICAC" =>
               /\ IsKind(certificates[cert].issuer, "RCAC")
               /\ certificates[cert].nodeId = NoNodeId /\ certificates[cert].cats = {}
        /\ certificates[cert].kind = "NOC" => ValidNOC(cert)

KeyOwnershipConsistent ==
    /\ \A entity \in Entities :
           \A privateKey \in entities[entity].keys : privateKey.keyPair \in allocatedKeyPairs
    /\ \A cert \in Issued : certificates[cert].subjectPublicKey.keyPair \in allocatedKeyPairs

SessionReferencesValid ==
    \A caseSession \in caseSessions :
        /\ caseSession.initiatorNOC \in Issued
        /\ caseSession.responderNOC \in Issued

\* Device state: every installed fabric is backed by a usable device NOC whose
\* root the device trusts, and has one IPK; NOCs, ACL entries and IPKs
\* reference installed fabrics.
\* Non-device entities hold no device-side state.
InstalledFabricsConsistent ==
    \A device \in Entities :
        IF IsDevice(device)
        THEN LET deviceState == entities[device] IN
             /\ \A fabric \in deviceState.installedFabrics :
                    \E noc \in deviceState.certs :
                        /\ IsKind(noc, "NOC") /\ FabricOfNOC(noc) = fabric
                        /\ ControlsPrivateKeyOf(device, noc) /\ RootOf(noc) \in deviceState.trustedRoots
             /\ \A noc \in deviceState.certs :
                    IsKind(noc, "NOC") => FabricOfNOC(noc) \in deviceState.installedFabrics
             /\ \A aclEntry \in deviceState.acl : aclEntry.fabric \in deviceState.installedFabrics
             \* exactly one IPK per installed fabric; devices learn IPKs only so
             /\ \A fabric \in deviceState.installedFabrics :
                    Cardinality({pair \in deviceState.fabricIPKs : pair[1] = fabric}) = 1
             /\ \A pair \in deviceState.fabricIPKs : pair[1] \in deviceState.installedFabrics
             /\ deviceState.epochIPKs = {}
        ELSE /\ entities[device].installedFabrics = {}
             /\ entities[device].acl = {}
             /\ entities[device].trustedRoots = {}
             /\ entities[device].fabricIPKs = {}

\* Every (active, by presence) CASE session rests on credentials both sides use.
ActiveCASESessionsValid ==
    \A session \in caseSessions :
        /\ CanUseNOC(session.initiator, session.initiatorNOC)
        /\ CanUseNOC(session.responder, session.responderNOC)
        /\ session.fabric = FabricOfNOC(session.initiatorNOC)
        /\ session.fabric = FabricOfNOC(session.responderNOC)

\* Only an open window has a code to know; a closed one is kept canonical.
WindowCodesConsistent ==
    \A entity \in Entities :
        /\ entities[entity].commissioningWindow = "Closed" =>
               entities[entity].windowCode = "Setup" /\ entities[entity].windowCodeHolders = {}
        /\ ~IsDevice(entity) => entities[entity].setupCodeHolders = {}

\* A device holds at most one NOC per fabric (AddNOC's FabricConflict rule).
\* Controller entities are exempt: one entity may bundle several identities.
OneDeviceNOCPerFabric ==
    \A device \in Entities : IsDevice(device) =>
        \A noc1, noc2 \in entities[device].certs :
            (IsKind(noc1, "NOC") /\ IsKind(noc2, "NOC") /\ FabricOfNOC(noc1) = FabricOfNOC(noc2))
                => noc1 = noc2

CoreStructuralInvariant ==
    /\ CoreTypeOK
    /\ OneDeviceNOCPerFabric
    /\ CertificateReferencesValid
    /\ CertificateChainsWellFormed
    /\ KeyOwnershipConsistent
    /\ SessionReferencesValid
    /\ InstalledFabricsConsistent
    /\ ActiveCASESessionsValid
    /\ WindowCodesConsistent

==============================================================================
