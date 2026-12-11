import { emitObservation } from "./observations.js";

export function installInstrumentation(server, endpoint) {
    const stateSummary = () => {
        const operationalCredentials = server.state.operationalCredentials;
        const administratorCommissioning = server.state.administratorCommissioning;
        return {
            fabricCount: Object.keys(server.state.commissioning.fabrics).length,
            aclEntryCount: server.state.accessControl.acl.length,
            commissioningWindowStatus: administratorCommissioning.windowStatus,
            commissionedFabricCount: operationalCredentials.commissionedFabrics,
            nocCount: operationalCredentials.nocs.length,
            trustedRootCertificateCount: operationalCredentials.trustedRootCertificates.length,
            sessionCount: Object.keys(server.state.sessions.sessions).length,
        };
    };

    server.lifecycle.online.on(() => emitObservation("lifecycle.online", stateSummary()));
    server.lifecycle.offline.on(() => emitObservation("lifecycle.offline"));
    server.lifecycle.commissioned.on(() => emitObservation("lifecycle.commissioned"));
    server.lifecycle.decommissioned.on(() => emitObservation("lifecycle.decommissioned"));

    server.events.commissioning.fabricsChanged.on((fabricIndex, action) => {
        emitObservation("commissioning.fabric_changed", { fabricIndex, action, ...stateSummary() });
    });

    server.events.accessControl.acl$Changed.on(acl => {
        emitObservation("access_control.acl_changed", { entryCount: acl.length });
    });

    server.events.administratorCommissioning.windowStatus$Changed.on(status => {
        emitObservation("commissioning_window.status_changed", { status });
    });

    server.events.operationalCredentials.nocs$Changed.on(nocs => {
        emitObservation("operational_credentials.nocs_changed", { count: nocs.length });
    });

    server.events.operationalCredentials.trustedRootCertificates$Changed.on(certificates => {
        emitObservation("operational_credentials.roots_changed", { count: certificates.length });
    });

    const sessionSummary = session => ({
        name: session.name,
        peerNodeId: session.peerNodeId,
        fabricIndex: session.fabric?.fabricIndex,
        activeSubscriptions: session.numberOfActiveSubscriptions,
    });

    server.events.sessions.opened.on(session => emitObservation("session.opened", sessionSummary(session)));
    server.events.sessions.closed.on(session => emitObservation("session.closed", sessionSummary(session)));
    server.events.sessions.subscriptionsChanged.on(session =>
        emitObservation("session.subscriptions_changed", sessionSummary(session)),
    );

    endpoint.events.onOff.onOff$Changed.on(value =>
        emitObservation("endpoint.on_off_changed", { value }),
    );

}
