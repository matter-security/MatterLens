// Writes the device's current Matter state to a JSON file whenever it changes,
// so that tools outside the process (the `vdev state` command) can read it.
// Certificates are public and included (base64 CHIP TLV) along with their
// decoded identity fields. Each fabric's IPK (the epoch key the commissioner
// sent, and the derived operational key) is included too: this is a research
// device, and where the IPK comes from is part of what is being profiled. The
// device's own private keys are never written.

import { renameSync, writeFileSync } from "node:fs";
import { FabricManager, Icac, Noc, Rcac } from "@matter/main/protocol";
import { AccessControl, AdministratorCommissioning } from "@matter/main/clusters";
import { describeSubjectId } from "./peer-info.js";

function hex(value) {
    if (value === null || value === undefined) {
        return undefined;
    }
    return `0x${BigInt(value).toString(16).toUpperCase()}`;
}

function base64(bytes) {
    return bytes === null || bytes === undefined ? undefined : Buffer.from(bytes).toString("base64");
}

// Matter certificate times are seconds since 2000-01-01T00:00:00Z; 0 means "no expiry".
function matterTime(seconds) {
    if (seconds === undefined || seconds === null) return undefined;
    if (Number(seconds) === 0) return "none";
    return new Date((946684800 + Number(seconds)) * 1000).toISOString();
}

function enumName(enumeration, value) {
    return enumeration[value] ?? `Unknown(${value})`;
}

function describeIdentity(fields) {
    if (fields === undefined) {
        return undefined;
    }
    const identity = {};
    for (const key of ["nodeId", "fabricId", "icacId", "rcacId"]) {
        if (fields[key] !== undefined) {
            identity[key] = hex(fields[key]);
        }
    }
    if (fields.caseAuthenticatedTags?.length) {
        identity.cats = fields.caseAuthenticatedTags.map(tag => describeSubjectId((0xfffffffdn << 32n) | BigInt(tag)));
    }
    return identity;
}

function decode(kind, bytes) {
    if (bytes === null || bytes === undefined) {
        return undefined;
    }
    try {
        const certificate = kind.fromTlv(bytes).cert;
        return {
            subject: describeIdentity(certificate.subject),
            issuer: describeIdentity(certificate.issuer),
            notBefore: matterTime(certificate.notBefore),
            notAfter: matterTime(certificate.notAfter),
            tlvBase64: base64(bytes),
        };
    } catch (error) {
        return { error: String(error), tlvBase64: base64(bytes) };
    }
}

function formatTarget(target) {
    const result = {};
    if (target.endpoint !== null && target.endpoint !== undefined) result.endpoint = target.endpoint;
    if (target.cluster !== null && target.cluster !== undefined) result.cluster = hex(target.cluster);
    if (target.deviceType !== null && target.deviceType !== undefined) result.deviceType = hex(target.deviceType);
    return result;
}

function ipks(server) {
    const result = {};
    try {
        for (const fabric of server.env.get(FabricManager).fabrics) {
            result[fabric.fabricIndex] = {
                ipkEpochKey: Buffer.from(fabric.identityProtectionKey).toString("hex"),
                operationalIpk: Buffer.from(fabric.operationalIdentityProtectionKey).toString("hex"),
            };
        }
    } catch {
        // Not available in this matter.js version: leave the IPKs out.
    }
    return result;
}

export function snapshot(server, config, sessions) {
    const commissioning = server.state.commissioning;
    const credentials = server.state.operationalCredentials;
    const window = server.state.administratorCommissioning;
    const fabricIpks = ipks(server);
    return {
        schemaVersion: 1,
        updatedAt: new Date().toISOString(),
        device: {
            uniqueId: config.uniqueId,
            port: config.port,
            discriminator: config.discriminator,
            vendorId: hex(config.vendorId),
            productId: hex(config.productId),
            productName: config.productName,
        },
        commissioned: commissioning.commissioned,
        pairingCodes: commissioning.pairingCodes,
        commissioningWindow: {
            status: enumName(AdministratorCommissioning.CommissioningWindowStatus, window.windowStatus),
            adminFabricIndex: window.adminFabricIndex,
            adminVendorId: window.adminVendorId,
        },
        fabrics: credentials.fabrics.map(fabric => ({
            fabricIndex: fabric.fabricIndex,
            fabricId: hex(fabric.fabricId),
            nodeId: hex(fabric.nodeId),
            vendorId: hex(fabric.vendorId),
            label: fabric.label,
            rootPublicKeyBase64: base64(fabric.rootPublicKey),
            ...fabricIpks[fabric.fabricIndex],
        })),
        nocs: credentials.nocs.map(entry => ({
            fabricIndex: entry.fabricIndex,
            noc: decode(Noc, entry.noc),
            icac: decode(Icac, entry.icac),
        })),
        trustedRoots: credentials.trustedRootCertificates.map(root => decode(Rcac, root)),
        acl: server.state.accessControl.acl.map(entry => ({
            fabricIndex: entry.fabricIndex,
            privilege: enumName(AccessControl.AccessControlEntryPrivilege, entry.privilege),
            authMode: enumName(AccessControl.AccessControlEntryAuthMode, entry.authMode),
            subjects: entry.subjects === null ? null : entry.subjects.map(describeSubjectId),
            targets: entry.targets === null ? null : entry.targets.map(formatTarget),
        })),
        sessions: [...sessions.values()],
    };
}

// Keep `path` up to date. Writes are coalesced and atomic (temp file + rename).
export function installStateFile(server, endpoint, config, path) {
    const sessions = new Map();
    let pending = false;

    const write = () => {
        pending = false;
        try {
            const text = JSON.stringify(
                { ...snapshot(server, config, sessions), onOff: endpoint.state.onOff.onOff },
                (_key, value) => (typeof value === "bigint" ? hex(value) : value),
                2,
            );
            writeFileSync(`${path}.tmp`, `${text}\n`);
            renameSync(`${path}.tmp`, path);
        } catch (error) {
            console.error(`[MATTERLENS] cannot write state file: ${error}`);
        }
    };
    const schedule = () => {
        if (!pending) {
            pending = true;
            setTimeout(write, 50);
        }
    };

    const sessionKey = session => `${session.name}`;
    const sessionSummary = session => ({
        name: session.name,
        peerNodeId: hex(session.peerNodeId),
        fabricIndex: session.fabric?.fabricIndex,
    });

    server.lifecycle.online.on(schedule);
    server.lifecycle.commissioned.on(schedule);
    server.lifecycle.decommissioned.on(schedule);
    server.events.commissioning.fabricsChanged.on(schedule);
    server.events.accessControl.acl$Changed.on(schedule);
    server.events.administratorCommissioning.windowStatus$Changed.on(schedule);
    server.events.operationalCredentials.nocs$Changed.on(schedule);
    server.events.operationalCredentials.trustedRootCertificates$Changed.on(schedule);
    server.events.sessions.opened.on(session => {
        sessions.set(sessionKey(session), sessionSummary(session));
        schedule();
    });
    server.events.sessions.closed.on(session => {
        sessions.delete(sessionKey(session));
        schedule();
    });
    endpoint.events.onOff.onOff$Changed.on(schedule);
}
