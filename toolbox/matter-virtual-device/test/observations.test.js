import assert from "node:assert/strict";
import test from "node:test";
import {
    formatObservation,
    MATTERLENS_PREFIX,
    OBSERVATION_PREFIX,
} from "../src/observations.js";

test("formats binary and Matter integer values safely", () => {
    const line = formatObservation(
        "test.event",
        { nodeId: 0x1234n, certificate: new Uint8Array([1, 2, 3]) },
        new Date("2026-01-02T03:04:05.000Z"),
    );

    assert.ok(line.startsWith(`${MATTERLENS_PREFIX} MATTERLENS_OBSERVATION `));
    assert.ok(line.startsWith(OBSERVATION_PREFIX));
    assert.deepEqual(JSON.parse(line.slice(OBSERVATION_PREFIX.length)), {
        schemaVersion: 1,
        timestamp: "2026-01-02T03:04:05.000Z",
        event: "test.event",
        data: {
            nodeId: "0x1234",
            certificate: "<bytes:3>",
        },
    });
});
