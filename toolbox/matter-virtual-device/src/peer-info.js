import { Subject } from "@matter/main/protocol";
import { MATTERLENS_PREFIX } from "./observations.js";

const RULE = "─".repeat(78);
const CAT_SUBSPACE = 0xfffffffdn << 32n;
const UPPER32 = 0xffffffffn << 32n;

function remoteActorOf(context) {
    if (context !== undefined && "exchange" in context && "session" in context) {
        return context;
    }
}

function hex64(value) {
    return `0x${BigInt(value).toString(16).toUpperCase().padStart(16, "0")}`;
}

export function describeSubjectId(value) {
    const id = BigInt(value);
    if ((id & UPPER32) === CAT_SUBSPACE) {
        const low = id & 0xffffffffn;
        const identifier = low >> 16n;
        const version = low & 0xffffn;
        return (
            `CAT id=0x${identifier.toString(16).toUpperCase().padStart(4, "0")} ` +
            `ver=0x${version.toString(16).toUpperCase().padStart(4, "0")} [${hex64(id)}]`
        );
    }
    return `node ${hex64(id)} (${id})`;
}

export function peerInfoOf(context) {
    const remote = remoteActorOf(context);
    if (remote === undefined) {
        return undefined;
    }

    const { session, exchange, subject } = remote;
    let origin = "<unknown>";
    try {
        const address = exchange.channel.networkAddress;
        if (address !== undefined) {
            origin = `${address.ip}:${address.port}`;
        }
    } catch {
        // BLE and group sessions do not necessarily have an IP channel.
    }

    let subjectText;
    if (subject === undefined) {
        subjectText = "<none>";
    } else if (Subject.isNode(subject)) {
        subjectText = [subject.id, ...(subject.catSubjects ?? [])].map(describeSubjectId).join(" + ");
    } else {
        subjectText = `group ${subject.id} endpoints [${subject.endpoints.join(", ")}]`;
    }

    const fabric = session.fabric;
    const peerNodeId = session.peerAddress.nodeId;
    return {
        origin,
        nodeId: `${hex64(peerNodeId)} (${peerNodeId})`,
        fabric:
            fabric === undefined
                ? "<none — PASE / uncommissioned>"
                : `index ${fabric.fabricIndex} id ${hex64(fabric.fabricId)} label ${JSON.stringify(fabric.label)}`,
        subject: subjectText,
        session: `session ${session.id} exchange ${exchange.id}`,
    };
}

export function formatPeerBlock(context, indent = "  ", peerLabel = "from") {
    const info = peerInfoOf(context);
    if (info === undefined) {
        return `${indent}source    local (in-process, no network peer)`;
    }
    return [
        `${indent}${peerLabel.padEnd(10)}${info.origin}`,
        `${indent}nodeId    ${info.nodeId}`,
        `${indent}fabric    ${info.fabric}`,
        `${indent}subject   ${info.subject}`,
        `${indent}${info.session}`,
    ].join("\n");
}

export function reportInteraction(title, context, body = []) {
    report("▶", "from", title, context, body);
}

export function reportResponse(title, context, body = []) {
    report("◀", "to", title, context, body);
}

function report(marker, peerLabel, title, context, body) {
    console.log(
        [
            `\n${MATTERLENS_PREFIX} ${marker} ${title}`,
            RULE,
            formatPeerBlock(context, "  ", peerLabel),
            ...body,
            `${RULE}\n`,
        ].join("\n"),
    );
}
