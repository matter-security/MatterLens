import { InteractionServer, Matter } from "@matter/main";
import { InteractionServerMessenger, MessageType } from "@matter/main/protocol";
import {
    Status,
    TlvDataReport,
    TlvDataReportForSend,
    TlvInvokeResponse,
    TlvOfModel,
    TlvStatusResponse,
    TlvSubscribeResponse,
    TlvWriteResponse,
} from "@matter/main/types";
import { reportInteraction, reportResponse } from "./peer-info.js";

const PATCHED = Symbol.for("matterlens.interactionLogging");
const RESPONSE_PATCHED = Symbol.for("matterlens.responseLogging");
const REQUEST_CONTEXTS = new WeakMap();

function id(value, width = 4) {
    return value === undefined ? "*" : `0x${Number(value).toString(16).toUpperCase().padStart(width, "0")}`;
}

function modelName(model, value, width) {
    return model === undefined ? id(value, width) : `${model.name}(${id(value, width)})`;
}

export function formatAttributePath(path) {
    const cluster = Matter.clusters(path.clusterId);
    const attribute = cluster?.attributes(path.attributeId) ?? Matter.attributes(path.attributeId);
    const listIndex = path.listIndex === undefined ? "" : `[${path.listIndex === null ? "append" : path.listIndex}]`;
    return (
        `endpoint ${path.endpointId ?? "*"}  ` +
        `${modelName(cluster, path.clusterId, 4)}.${modelName(attribute, path.attributeId, 4)}${listIndex}`
    );
}

export function formatEventPath(path) {
    const cluster = Matter.clusters(path.clusterId);
    const event = cluster?.events(path.eventId);
    return (
        `endpoint ${path.endpointId ?? "*"}  ` +
        `${modelName(cluster, path.clusterId, 4)}.${modelName(event, path.eventId, 4)}` +
        `${path.isUrgent ? " urgent" : ""}`
    );
}

export function formatValue(value, maxLength = 600) {
    const text = JSON.stringify(value, (_key, item) => {
        if (typeof item === "bigint") {
            return `0x${item.toString(16).toUpperCase()}`;
        }
        if (item instanceof Uint8Array) {
            return `<bytes:${item.byteLength}>`;
        }
        return item;
    });
    if (text === undefined) {
        return "<unavailable>";
    }
    return text.length <= maxLength ? text : `${text.slice(0, maxLength)}… <truncated>`;
}

function formatWriteValue({ path, data }) {
    if (path.clusterId === undefined || path.attributeId === undefined) {
        return `<TLV elements:${data.length}>`;
    }
    try {
        const cluster = Matter.clusters(path.clusterId);
        const attribute = cluster?.attributes(path.attributeId) ?? Matter.attributes(path.attributeId);
        if (attribute === undefined || path.listIndex !== undefined) {
            return `<TLV elements:${data.length}>`;
        }
        return formatValue(TlvOfModel(attribute).decodeTlv(data));
    } catch {
        return `<TLV elements:${data.length}>`;
    }
}

function requestContext(exchange, message) {
    const session = exchange.session;
    let subject;
    try {
        subject = session.subjectFor(message);
    } catch {
        // Some group transports do not expose an individual authenticated subject.
    }
    const context = { exchange, session, subject };
    REQUEST_CONTEXTS.set(exchange, context);
    return context;
}

function linesForPaths(label, paths, formatter) {
    if (paths === undefined || paths.length === 0) {
        return [`  ${label.padEnd(11)}<none>`];
    }
    return [`  ${label}`, ...paths.map(path => `    - ${formatter(path)}`)];
}

function reportRead(exchange, request, message) {
    reportInteraction("READ  Attributes / Events", requestContext(exchange, message), [
        `  fabricFiltered  ${request.isFabricFiltered}`,
        ...linesForPaths("attributes", request.attributeRequests, formatAttributePath),
        ...linesForPaths("events", request.eventRequests, formatEventPath),
        `  dataFilters     ${request.dataVersionFilters?.length ?? 0}`,
        `  eventFilters    ${request.eventFilters?.length ?? 0}`,
    ]);
}

function reportWrite(exchange, request, message) {
    reportInteraction("WRITE  Attributes", requestContext(exchange, message), [
        `  timed           ${request.timedRequest}`,
        `  suppressReply   ${request.suppressResponse ?? false}`,
        `  moreChunks      ${request.moreChunkedMessages ?? false}`,
        "  attributes",
        ...request.writeRequests.map(
            write => `    - ${formatAttributePath(write.path)} = ${formatWriteValue(write)}`,
        ),
    ]);
}

function reportSubscribe(exchange, request, message) {
    reportInteraction("SUBSCRIBE  Attributes / Events", requestContext(exchange, message), [
        `  intervals       ${request.minIntervalFloorSeconds}s – ${request.maxIntervalCeilingSeconds}s`,
        `  keepExisting    ${request.keepSubscriptions}`,
        `  fabricFiltered  ${request.isFabricFiltered}`,
        ...linesForPaths("attributes", request.attributeRequests, formatAttributePath),
        ...linesForPaths("events", request.eventRequests, formatEventPath),
        `  dataFilters     ${request.dataVersionFilters?.length ?? 0}`,
        `  eventFilters    ${request.eventFilters?.length ?? 0}`,
    ]);
}

function responseContext(messenger) {
    const exchange = messenger.exchange;
    return REQUEST_CONTEXTS.get(exchange) ?? { exchange, session: exchange.session };
}

function formatStatus({ status, clusterStatus }) {
    const statusNumber = Number(status);
    const name = Status[statusNumber] ?? "Unknown";
    const cluster = clusterStatus === undefined ? "" : `, cluster ${clusterStatus}`;
    return `${name} (0x${statusNumber.toString(16).toUpperCase().padStart(2, "0")}${cluster})`;
}

function formatCommandPath(path) {
    const cluster = Matter.clusters(path.clusterId);
    const command = cluster?.commands(path.commandId);
    return (
        `endpoint ${path.endpointId ?? "*"}  ` +
        `${modelName(cluster, path.clusterId, 4)}.${modelName(command, path.commandId, 4)}`
    );
}

function decodeModelValue(model, data) {
    if (data === undefined) {
        return "<none>";
    }
    try {
        const schema = model === undefined ? undefined : TlvOfModel(model);
        return schema === undefined ? `<TLV elements:${data.length}>` : formatValue(schema.decodeTlv(data));
    } catch {
        return `<TLV elements:${data.length}>`;
    }
}

function linesForItems(label, items, formatter) {
    if (items === undefined || items.length === 0) {
        return [`  ${label.padEnd(11)}<none>`];
    }
    return [`  ${label}`, ...items.map(item => `    - ${formatter(item)}`)];
}

function formatAttributeReport(report) {
    if (report.attributeStatus !== undefined) {
        return `${formatAttributePath(report.attributeStatus.path)} → ${formatStatus(report.attributeStatus.status)}`;
    }
    if (report.attributeData !== undefined) {
        const { path, data, dataVersion } = report.attributeData;
        const cluster = Matter.clusters(path.clusterId);
        const attribute = cluster?.attributes(path.attributeId) ?? Matter.attributes(path.attributeId);
        const version = dataVersion === undefined ? "" : ` (version ${dataVersion})`;
        return `${formatAttributePath(path)} = ${decodeModelValue(attribute, data)}${version}`;
    }
    return "<empty attribute report>";
}

function formatEventReport(report) {
    if (report.eventStatus !== undefined) {
        return `${formatEventPath(report.eventStatus.path)} → ${formatStatus(report.eventStatus.status)}`;
    }
    if (report.eventData !== undefined) {
        const { path, data, eventNumber, priority } = report.eventData;
        const cluster = Matter.clusters(path.clusterId);
        const event = cluster?.events(path.eventId);
        return (
            `${formatEventPath(path)} event ${eventNumber} priority ${priority}` +
            ` = ${decodeModelValue(event, data)}`
        );
    }
    return "<empty event report>";
}

export function formatDataReportResponse(dataReport) {
    if (dataReport.subscriptionId !== undefined) {
        return undefined;
    }
    try {
        const decoded = TlvDataReport.decode(TlvDataReportForSend.encode(dataReport));
        return {
            title: "RESPONSE  ReportData (read)",
            body: [
                `  moreChunks      ${decoded.moreChunkedMessages ?? false}`,
                ...linesForItems("attributes", decoded.attributeReports, formatAttributeReport),
                ...linesForItems("events", decoded.eventReports, formatEventReport),
            ],
        };
    } catch (error) {
        return {
            title: "RESPONSE  ReportData (read)",
            body: [`  decodeError     ${error instanceof Error ? error.message : String(error)}`],
        };
    }
}

function formatInvokeResponse(response) {
    return linesForItems("commands", response.invokeResponses, item => {
        if (item.status !== undefined) {
            return `${formatCommandPath(item.status.commandPath)} → ${formatStatus(item.status.status)}`;
        }
        if (item.command !== undefined) {
            const { commandPath, commandFields } = item.command;
            const cluster = Matter.clusters(commandPath.clusterId);
            const command = cluster?.commands(commandPath.commandId);
            return `${formatCommandPath(commandPath)} = ${decodeModelValue(command, commandFields)}`;
        }
        return "<empty command response>";
    });
}

export function formatOutgoingResponse(messageType, payload) {
    const names = {
        [MessageType.StatusResponse]: "StatusResponse",
        [MessageType.SubscribeResponse]: "SubscribeResponse",
        [MessageType.WriteResponse]: "WriteResponse",
        [MessageType.InvokeResponse]: "InvokeResponse",
    };
    const name = names[messageType];
    if (name === undefined) {
        return undefined;
    }

    try {
        switch (messageType) {
            case MessageType.StatusResponse: {
                const response = TlvStatusResponse.decode(payload);
                return { title: `RESPONSE  ${name}`, body: [`  status          ${formatStatus(response)}`] };
            }
            case MessageType.SubscribeResponse: {
                const response = TlvSubscribeResponse.decode(payload);
                return {
                    title: `RESPONSE  ${name}`,
                    body: [
                        `  subscriptionId  ${response.subscriptionId}`,
                        `  maxInterval     ${response.maxInterval}s`,
                    ],
                };
            }
            case MessageType.WriteResponse: {
                const response = TlvWriteResponse.decode(payload);
                return {
                    title: `RESPONSE  ${name}`,
                    body: linesForItems(
                        "attributes",
                        response.writeResponses,
                        item => `${formatAttributePath(item.path)} → ${formatStatus(item.status)}`,
                    ),
                };
            }
            case MessageType.InvokeResponse: {
                const response = TlvInvokeResponse.decode(payload);
                return { title: `RESPONSE  ${name}`, body: formatInvokeResponse(response) };
            }
        }
    } catch (error) {
        return {
            title: `RESPONSE  ${name}`,
            body: [
                `  decodeError     ${error instanceof Error ? error.message : String(error)}`,
                `  payload         <bytes:${payload.byteLength}>`,
            ],
        };
    }
}

function installResponseLogging() {
    const prototype = InteractionServerMessenger.prototype;
    if (prototype[RESPONSE_PATCHED]) {
        return;
    }

    const send = prototype.send;
    const sendDataReportMessage = prototype.sendDataReportMessage;

    prototype.send = function (messageType, payload, options) {
        const response = formatOutgoingResponse(messageType, payload);
        if (response !== undefined) {
            reportResponse(response.title, responseContext(this), response.body);
        }
        return send.call(this, messageType, payload, options);
    };
    prototype.sendDataReportMessage = function (dataReport, waitForAck) {
        const response = formatDataReportResponse(dataReport);
        if (response !== undefined) {
            reportResponse(response.title, responseContext(this), response.body);
        }
        return sendDataReportMessage.call(this, dataReport, waitForAck);
    };
    Object.defineProperty(prototype, RESPONSE_PATCHED, { value: true });
}

export function installInteractionLogging() {
    const prototype = InteractionServer.prototype;
    if (prototype[PATCHED]) {
        return;
    }

    // shortcut: matter.js has no interaction middleware API; replace these patches when one is available.
    const handleReadRequest = prototype.handleReadRequest;
    const handleWriteRequest = prototype.handleWriteRequest;
    const handleSubscribeRequest = prototype.handleSubscribeRequest;
    const handleInvokeRequest = prototype.handleInvokeRequest;
    const handleTimedRequest = prototype.handleTimedRequest;

    prototype.handleReadRequest = function (exchange, request, message) {
        reportRead(exchange, request, message);
        return handleReadRequest.call(this, exchange, request, message);
    };
    prototype.handleWriteRequest = function (exchange, request, messenger, message) {
        reportWrite(exchange, request, message);
        return handleWriteRequest.call(this, exchange, request, messenger, message);
    };
    prototype.handleSubscribeRequest = function (exchange, request, messenger, message) {
        reportSubscribe(exchange, request, message);
        return handleSubscribeRequest.call(this, exchange, request, messenger, message);
    };
    prototype.handleInvokeRequest = function (exchange, request, messenger, message) {
        requestContext(exchange, message);
        return handleInvokeRequest.call(this, exchange, request, messenger, message);
    };
    prototype.handleTimedRequest = function (exchange, request, message) {
        requestContext(exchange, message);
        return handleTimedRequest.call(this, exchange, request, message);
    };
    installResponseLogging();
    Object.defineProperty(prototype, PATCHED, { value: true });
}
