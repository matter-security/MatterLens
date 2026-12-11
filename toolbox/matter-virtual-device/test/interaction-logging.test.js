import assert from "node:assert/strict";
import test from "node:test";
import { Matter } from "@matter/main";
import { MessageType } from "@matter/main/protocol";
import {
    Status,
    TlvAttributeReport,
    TlvInvokeResponse,
    TlvOfModel,
    TlvStatusResponse,
    TlvSubscribeResponse,
    TlvWriteResponse,
} from "@matter/main/types";
import {
    formatAttributePath,
    formatDataReportResponse,
    formatEventPath,
    formatOutgoingResponse,
    formatValue,
} from "../src/interaction-logging.js";

test("resolves standard Matter attribute and event paths", () => {
    assert.equal(
        formatAttributePath({ endpointId: 0, clusterId: 0x3e, attributeId: 0 }),
        "endpoint 0  OperationalCredentials(0x003E).Nocs(0x0000)",
    );
    assert.equal(
        formatEventPath({ endpointId: 0, clusterId: 0x1f, eventId: 0 }),
        "endpoint 0  AccessControl(0x001F).AccessControlEntryChanged(0x0000)",
    );
});

test("formats wildcard paths and redacts binary values", () => {
    assert.equal(formatAttributePath({}), "endpoint *  *.*");
    assert.equal(
        formatValue({ nodeId: 0x1234n, key: new Uint8Array([1, 2, 3]) }),
        '{"nodeId":"0x1234","key":"<bytes:3>"}',
    );
});

test("formats read and write responses", () => {
    const path = { endpointId: 1, clusterId: 0x06, attributeId: 0x00 };
    const attribute = Matter.clusters(path.clusterId).attributes(path.attributeId);
    const read = formatDataReportResponse({
        interactionModelRevision: 1,
        attributeReports: [
            TlvAttributeReport.encodeTlv({
                attributeData: {
                    path,
                    dataVersion: 7,
                    data: TlvOfModel(attribute).encodeTlv(true),
                },
            }),
        ],
    });
    assert.equal(read.title, "RESPONSE  ReportData (read)");
    assert.match(read.body.join("\n"), /OnOff\(0x0006\)\.OnOff\(0x0000\) = true \(version 7\)/);

    const write = formatOutgoingResponse(
        MessageType.WriteResponse,
        TlvWriteResponse.encode({
            writeResponses: [{ path, status: { status: Status.Success } }],
            interactionModelRevision: 1,
        }),
    );
    assert.equal(write.title, "RESPONSE  WriteResponse");
    assert.match(write.body.join("\n"), /OnOff\(0x0006\)\.OnOff\(0x0000\) → Success \(0x00\)/);
});

test("omits subscription reports", () => {
    assert.equal(
        formatDataReportResponse({ subscriptionId: 1, interactionModelRevision: 1 }),
        undefined,
    );
});

test("formats command, subscribe, and status responses", () => {
    const commandPath = { endpointId: 0, clusterId: 0x3e, commandId: 0x08 };
    const command = Matter.clusters(commandPath.clusterId).commands(commandPath.commandId);
    const invoke = formatOutgoingResponse(
        MessageType.InvokeResponse,
        TlvInvokeResponse.encode({
            suppressResponse: false,
            invokeResponses: [
                {
                    command: {
                        commandPath,
                        commandFields: TlvOfModel(command).encodeTlv({
                            statusCode: 0,
                            fabricIndex: 1,
                            debugText: "",
                        }),
                    },
                },
            ],
            interactionModelRevision: 1,
        }),
    );
    assert.match(invoke.body.join("\n"), /OperationalCredentials.*NocResponse/);
    assert.match(invoke.body.join("\n"), /"statusCode":0/);

    const subscribe = formatOutgoingResponse(
        MessageType.SubscribeResponse,
        TlvSubscribeResponse.encode({ subscriptionId: 12, maxInterval: 60, interactionModelRevision: 1 }),
    );
    assert.deepEqual(subscribe.body, ["  subscriptionId  12", "  maxInterval     60s"]);

    const status = formatOutgoingResponse(
        MessageType.StatusResponse,
        TlvStatusResponse.encode({ status: Status.InvalidAction, interactionModelRevision: 1 }),
    );
    assert.deepEqual(status.body, ["  status          InvalidAction (0x80)"]);
});
