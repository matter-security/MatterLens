import assert from "node:assert/strict";
import test from "node:test";
import { describeSubjectId, formatPeerBlock, peerInfoOf } from "../src/peer-info.js";

test("formats node and CAT subjects distinctly", () => {
    assert.equal(describeSubjectId(0x1234n), "node 0x0000000000001234 (4660)");
    assert.equal(
        describeSubjectId(0xfffffffd00120003n),
        "CAT id=0x0012 ver=0x0003 [0xFFFFFFFD00120003]",
    );
});

test("describes an in-process action without inventing a peer", () => {
    assert.equal(formatPeerBlock(undefined), "  source    local (in-process, no network peer)");
});

test("reports the network and authenticated Matter identity", () => {
    const info = peerInfoOf({
        exchange: {
            id: 22,
            channel: { networkAddress: { ip: "192.0.2.10", port: 5540 } },
        },
        session: {
            id: 11,
            peerAddress: { nodeId: 0x1234n },
            fabric: { fabricIndex: 1, fabricId: 0xabcdn, label: "Test Fabric" },
        },
        subject: { kind: "node", id: 0x1234n, catSubjects: [0xfffffffd00120003n] },
    });

    assert.deepEqual(info, {
        origin: "192.0.2.10:5540",
        nodeId: "0x0000000000001234 (4660)",
        fabric: 'index 1 id 0x000000000000ABCD label "Test Fabric"',
        subject: "node 0x0000000000001234 (4660) + CAT id=0x0012 ver=0x0003 [0xFFFFFFFD00120003]",
        session: "session 11 exchange 22",
    });
});
