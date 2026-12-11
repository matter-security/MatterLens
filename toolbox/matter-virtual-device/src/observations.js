export const MATTERLENS_PREFIX = "[MATTERLENS]";
export const OBSERVATION_PREFIX = `${MATTERLENS_PREFIX} MATTERLENS_OBSERVATION `;

export function formatObservation(event, data = {}, timestamp = new Date()) {
    return `${OBSERVATION_PREFIX}${JSON.stringify(
        {
            schemaVersion: 1,
            timestamp: timestamp.toISOString(),
            event,
            data,
        },
        (_key, value) => {
            if (typeof value === "bigint") {
                return `0x${value.toString(16)}`;
            }
            if (value instanceof Uint8Array) {
                return `<bytes:${value.byteLength}>`;
            }
            return value;
        },
    )}`;
}

export function emitObservation(event, data = {}) {
    console.log(formatObservation(event, data));
}
