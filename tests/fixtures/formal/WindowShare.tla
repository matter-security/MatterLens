----------------------------- MODULE WindowShare -----------------------------
\* Test model (fictional vendor): commissioning windows and fabrics of the
\* guest's own under the properties.
EXTENDS Properties, TLC

CONSTANTS
    hub, plug,
    ownerRcac, hubNOC, plugNOC, guestRcac, guestNOC,
    kOwnerRoot, kHub, kPlug, kGuestRoot, kGuest,
    OwnerFabricId, GuestFabricId, hubNode, plugNode, guestNode,
    OwnerIPK, GuestIPK,
    RemovalClosesWindow          \* BOOLEAN: the vendor's removal step

OwnerFabric == <<PublicKey(kOwnerRoot), OwnerFabricId>>
HubSession  == [initiator |-> hub, responder |-> plug, initiatorNOC |-> hubNOC,
                responderNOC |-> plugNOC, fabric |-> OwnerFabric]

vendorVars == <<>>
vars == <<coreVars, homeRole>>

Init ==
    /\ certificates =
           (ownerRcac :> CertificateRecord("RCAC", PublicKey(kOwnerRoot), SelfSigned,
                                           NoFabricId, NoNodeId, {}))
        @@ (hubNOC :> CertificateRecord("NOC", PublicKey(kHub), ownerRcac,
                                        OwnerFabricId, hubNode, {}))
        @@ (plugNOC :> CertificateRecord("NOC", PublicKey(kPlug), ownerRcac,
                                         OwnerFabricId, plugNode, {}))
        @@ (guestRcac :> CertificateRecord("RCAC", PublicKey(kGuestRoot), SelfSigned,
                                           NoFabricId, NoNodeId, {}))
        @@ (guestNOC :> CertificateRecord("NOC", PublicKey(kGuest), guestRcac,
                                          GuestFabricId, guestNode, {}))
    /\ allocatedKeyPairs = {kOwnerRoot, kHub, kPlug, kGuestRoot, kGuest}
    /\ entities = [entity \in Entities |->
         CASE entity = plug     -> [CommissionedDevice(kPlug, plugNOC, {}, ownerRcac, OwnerFabric,
                                       {AdminEntry(OwnerFabric, NodeSubject(hubNode))}, OwnerIPK)
                                    EXCEPT !.setupCodeHolders = {ownerApp}]
           [] entity = hub      -> [NonDeviceEntity({}) EXCEPT
                                       !.keys = {PrivateKey(kOwnerRoot), PrivateKey(kHub)},
                                       !.certs = {ownerRcac, hubNOC}, !.epochIPKs = {OwnerIPK}]
           [] entity = guestApp -> [NonDeviceEntity({"PASECommissioner"}) EXCEPT
                                       !.keys = {PrivateKey(kGuestRoot), PrivateKey(kGuest)},
                                       !.certs = {guestRcac, guestNOC}, !.epochIPKs = {GuestIPK}]
           [] OTHER             -> NonDeviceEntity({"PASECommissioner"})]
    /\ paseSessions = {}
    /\ caseSessions = {HubSession}
    /\ InitHome

ShareHome(role) == GrantGuest(role) /\ UNCHANGED coreVars

\* The cloud has the hub open a window with the caller's passcode, for any
\* member (the app may or may not show it to a Member: WindowRoles).
ShareToEcosystem(app) ==
    /\ Delegated(app)
    /\ OpenCommissioningWindowFor(hub, plug, HubSession, app)
    /\ UNCHANGED homeRole

\* The guest adds the plug to its own ecosystem with a passcode it knows,
\* then completes over CASE on its fabric.
GuestCommissions ==
    /\ FreeCerts # {} /\ FreeKeys # {} /\ FreeNodeIds # {}
    /\ CommissionOverPASE(guestApp, plug, guestApp, guestRcac, Fresh(FreeCerts), Fresh(FreeKeys),
                          GuestFabricId, Fresh(FreeNodeIds), NodeSubject(guestNode), GuestIPK)
    /\ UNCHANGED homeRole

GuestOpensCASE ==
    /\ \E responderNOC \in entities[plug].certs : EstablishCASE(guestApp, plug, guestNOC, responderNOC)
    /\ UNCHANGED homeRole

GuestCompletes ==
    /\ \E session \in caseSessions, pase \in paseSessions :
           CommissioningCompleteOverCASE(guestApp, plug, session, pase)
    /\ UNCHANGED homeRole

\* Removal: the cloud record, and, if the vendor does so, the hub closes an
\* open window in the same step.
RemoveGuest ==
    /\ RecordRevocation
    /\ IF RemovalClosesWindow /\ entities[plug].commissioningWindow = "Open"
                              /\ HubSession \in caseSessions
       THEN RevokeCommissioning(hub, plug, HubSession)
       ELSE UNCHANGED coreVars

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
    \/ \E role \in SharedRoles : ShareHome(role)
    \/ \E app \in MobileApps : ShareToEcosystem(app)
    \/ GuestCommissions
    \/ GuestOpensCASE
    \/ GuestCompletes
    \/ RemoveGuest

Spec == Init /\ [][Next]_vars

\* Reachability: the plug, still in the owner's home, also has a fabric of
\* the guest's own that the guest administers.
GuestFabricInHome ==
    /\ InOwnersHome(plug)
    /\ \E fabric \in entities[plug].installedFabrics \ OwnerFabrics(plug) :
           CanExerciseOn(guestApp, plug, fabric, Administer)

NeverGuestFabricWhileShared == ~(Delegated(guestApp) /\ GuestFabricInHome)
NeverGuestFabricAfterRemoval == ~(AdversaryRevoked /\ GuestFabricInHome)

==============================================================================
