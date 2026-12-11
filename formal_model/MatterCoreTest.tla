---------------------------- MODULE MatterCoreTest ----------------------------
\* Standalone harness for MatterCore: one chip-tool-like controller and one
\* device, every core action in CoreNext. Use -simulate.
EXTENDS MatterCore

CONSTANTS chipTool, device

ASSUME Entities = {chipTool, device}

-----------------------------------------------------------------------------
\* chipTool: a commissioner (PASECommissioner intrinsic); CredentialIssuer and
\* controller roles are derived once it mints an RCAC / NOC. device: a bare
\* MatterDevice. Both factory-fresh; chipTool picks its own IPK (any epoch)
\* and has the device's printed setup code.
CoreInit ==
    /\ entities = [entity \in Entities |->
                     IF entity = device
                     THEN [FactoryNewDevice({"MatterDevice"}) EXCEPT !.setupCodeHolders = {chipTool}]
                     ELSE [NonDeviceEntity({"PASECommissioner"}) EXCEPT !.epochIPKs = EpochIPKPool]]
    /\ certificates      = [cert \in {} |-> NoCertificate]
    /\ allocatedKeyPairs = {}
    /\ paseSessions      = {}
    /\ caseSessions      = {}

-----------------------------------------------------------------------------
\* Single-subject CASE ACL candidates, to bound WriteACL's `aclEntry` parameter.
ACLEntryCandidates ==
    {[fabric |-> fabric, privilege |-> priv, authMode |-> "CASE", subjects |-> {subject}] :
        fabric \in FabricPool, priv \in Privileges, subject \in SubjectType}

CoreNext ==
    \/ \E entity \in Entities, keyPair \in KeyPairPool :
           GenerateKeyPair(entity, keyPair)
    \/ \E issuer, holder \in Entities, issuerCert \in CertificatePool \cup {SelfSigned},
          newCert \in CertificatePool, kind \in CertificateKinds, subjectKey \in PublicKeyPool,
          fabricId \in FabricIdPool \cup {NoFabricId}, nodeId \in NodeIdPool \cup {NoNodeId},
          cats \in SUBSET CATPool :
           IssueCertificate(issuer, holder, issuerCert, newCert, kind, subjectKey, fabricId, nodeId, cats)
    \/ \E commissioner, dev, signer \in Entities, issuerCert, deviceNOC \in CertificatePool,
          deviceKeyPair \in KeyPairPool, fabricId \in FabricIdPool, deviceNodeId \in NodeIdPool,
          caseAdminSubject \in SubjectType, epochIPK \in EpochIPKPool :
           CommissionOverPASE(commissioner, dev, signer, issuerCert, deviceNOC, deviceKeyPair,
                              fabricId, deviceNodeId, caseAdminSubject, epochIPK)
    \/ \E completer, dev \in Entities, caseSession \in caseSessions, paseSession \in paseSessions :
           CommissioningCompleteOverCASE(completer, dev, caseSession, paseSession)
    \/ \E initiator, dev \in Entities, initiatorNOC, responderNOC \in CertificatePool :
           EstablishCASE(initiator, dev, initiatorNOC, responderNOC)
    \/ \E caseSession \in caseSessions : CloseCASE(caseSession)
    \/ \E entity, dev \in Entities, caseSession \in caseSessions :
           Toggle(entity, dev, caseSession)
    \/ \E entity, dev \in Entities, session \in paseSessions \cup caseSessions,
          aclEntry \in ACLEntryCandidates :
           WriteACL(entity, dev, session, aclEntry) \/ RemoveACLEntry(entity, dev, session, aclEntry)
    \/ \E entity, dev \in Entities, caseSession \in caseSessions :
           OpenCommissioningWindow(entity, dev, caseSession) \/ RevokeCommissioning(entity, dev, caseSession)
    \/ \E entity, dev \in Entities, caseSession \in caseSessions, fabric \in FabricPool :
           RemoveFabric(entity, dev, caseSession, fabric)

CoreSpec == CoreInit /\ [][CoreNext]_coreVars

-----------------------------------------------------------------------------
\* Reachability witnesses (expected to be VIOLATED under -simulate, proving
\* the full commissioning -> CASE -> control path is reachable).
DeviceNeverCommissioned == entities[device].installedFabrics = {}
DeviceNeverOn           == entities[device].onOffStatus = "Off"

==============================================================================
