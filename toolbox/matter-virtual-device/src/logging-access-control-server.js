import { AccessControl } from "@matter/main/clusters";
import { RootRequirements } from "@matter/main/endpoints";
import { describeSubjectId, reportInteraction } from "./peer-info.js";

function enumName(enumeration, value) {
    return `${enumeration[value] ?? "Unknown"}(${value})`;
}

function formatTarget(target) {
    const parts = [];
    if (target.endpoint !== null && target.endpoint !== undefined) {
        parts.push(`endpoint ${target.endpoint}`);
    }
    if (target.cluster !== null && target.cluster !== undefined) {
        parts.push(`cluster 0x${target.cluster.toString(16)}`);
    }
    if (target.deviceType !== null && target.deviceType !== undefined) {
        parts.push(`deviceType 0x${target.deviceType.toString(16)}`);
    }
    return parts.length === 0 ? "*" : parts.join(" ");
}

function formatEntry(entry, index) {
    const subjects = entry.subjects === null ? "*" : entry.subjects.map(describeSubjectId).join(" + ");
    const targets = entry.targets === null ? "*" : entry.targets.map(formatTarget).join(" | ");
    return (
        `    [${index}] privilege=${enumName(AccessControl.AccessControlEntryPrivilege, entry.privilege)} ` +
        `authMode=${enumName(AccessControl.AccessControlEntryAuthMode, entry.authMode)} ` +
        `fabricIndex=${entry.fabricIndex}\n` +
        `         subjects=${subjects}\n` +
        `         targets=${targets}`
    );
}

export class LoggingAccessControlServer extends RootRequirements.AccessControlServer.with("Extension", "Auxiliary") {
    initialize() {
        super.initialize();

        this.events.acl$Changed.on((newValue, oldValue, context) => {
            reportInteraction("ACL WRITE  AccessControl.acl", context, [
                `  entries   ${oldValue?.length ?? 0} → ${newValue?.length ?? 0}`,
                ...(newValue ?? []).map(formatEntry),
            ]);
        });

        this.events.extension$Changed.on((newValue, oldValue, context) => {
            reportInteraction("ACL EXTENSION WRITE  AccessControl.extension", context, [
                `  entries   ${oldValue?.length ?? 0} → ${newValue?.length ?? 0}`,
                ...(newValue ?? []).map(
                    (entry, index) =>
                        `    [${index}] fabricIndex=${entry.fabricIndex} data=${entry.data.byteLength} bytes`,
                ),
            ]);
        });
    }
}
