#!/usr/bin/env node

import { DeviceTypeId, Endpoint, Environment, ServerNode, VendorId } from "@matter/main";
import { OnOffServer } from "@matter/main/behaviors";
import { OnOff } from "@matter/main/clusters";
import { OnOffLightDevice } from "@matter/main/devices";
import { installInstrumentation } from "./instrumentation.js";
import { installInteractionLogging } from "./interaction-logging.js";
import { LoggingAccessControlServer } from "./logging-access-control-server.js";
import {
    LoggingAdministratorCommissioningServer,
    LoggingGeneralCommissioningServer,
    LoggingOperationalCredentialsServer,
} from "./logging-commissioning-servers.js";
import { emitObservation } from "./observations.js";
import { reportInteraction } from "./peer-info.js";
import { installStateFile } from "./state.js";

class LoggingOnOffServer extends OnOffServer.with(OnOff.Feature.Lighting) {
    on() {
        reportInteraction("COMMAND  OnOff.on", this.context);
        return super.on();
    }

    off() {
        reportInteraction("COMMAND  OnOff.off", this.context);
        return super.off();
    }

    toggle() {
        reportInteraction("COMMAND  OnOff.toggle", this.context);
        return super.toggle();
    }
}

const RootEndpoint = ServerNode.RootEndpoint.with(
    LoggingAccessControlServer,
    LoggingGeneralCommissioningServer,
    LoggingOperationalCredentialsServer,
    LoggingAdministratorCommissioningServer,
);
const InstrumentedOnOffLightDevice = OnOffLightDevice.with(LoggingOnOffServer);

installInteractionLogging();

async function main() {
    const environment = Environment.default;
    const config = {
        uniqueId: environment.vars.string("uniqueid") ?? "matterlens-virtual-device",
        passcode: environment.vars.number("passcode") ?? 20202021,
        discriminator: environment.vars.number("discriminator") ?? 3840,
        vendorId: environment.vars.number("vendorid") ?? 0xfff1,
        productId: environment.vars.number("productid") ?? 0x8000,
        port: environment.vars.number("port") ?? 5540,
        // Advertised identity. Defaults to a generic Matter device so the node
        // does not stand out to the ecosystem under test. Override per device
        // kind, e.g. --productname="Matter Switch".
        vendorName: environment.vars.string("vendorname") ?? "Matter",
        productName: environment.vars.string("productname") ?? "Matter Light",
        productLabel: environment.vars.string("productlabel") ?? "Matter Light",
    };

    const server = await ServerNode.create(RootEndpoint, {
        id: config.uniqueId,
        network: { port: config.port },
        commissioning: {
            passcode: config.passcode,
            discriminator: config.discriminator,
        },
        productDescription: {
            name: config.productName,
            deviceType: DeviceTypeId(InstrumentedOnOffLightDevice.deviceType),
        },
        basicInformation: {
            vendorName: config.vendorName,
            vendorId: VendorId(config.vendorId),
            productName: config.productName,
            productLabel: config.productLabel,
            productId: config.productId,
            serialNumber: `ms-${config.uniqueId}`.slice(0, 32),
            uniqueId: config.uniqueId,
        },
    });

    const endpoint = new Endpoint(InstrumentedOnOffLightDevice, { id: "onoff" });
    await server.add(endpoint);
    installInstrumentation(server, endpoint);

    // --statefile=<path>: keep a JSON snapshot of fabrics, NOCs, ACL and sessions there.
    const stateFile = environment.vars.string("statefile");
    if (stateFile !== undefined) {
        installStateFile(server, endpoint, config, stateFile);
    }

    emitObservation("process.started", {
        uniqueId: config.uniqueId,
        discriminator: config.discriminator,
        vendorId: config.vendorId,
        productId: config.productId,
        port: config.port,
    });

    await server.run();
}

main().catch(error => {
    emitObservation("process.failed", describeError(error));
    process.exitCode = 1;
});

function describeError(error) {
    if (!(error instanceof Error)) {
        return { name: "Error", message: String(error) };
    }

    return {
        name: error.name,
        message: error.message,
        stack: error.stack,
        cause: error.cause === undefined ? undefined : describeError(error.cause),
        causes: error instanceof AggregateError ? error.errors.map(describeError) : undefined,
    };
}
