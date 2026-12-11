import { AdministratorCommissioning, GeneralCommissioning, OperationalCredentials } from "@matter/main/clusters";
import { RootRequirements } from "@matter/main/endpoints";
import { describeSubjectId, reportInteraction } from "./peer-info.js";

function enumName(enumeration, value) {
    return `${enumeration[value] ?? "Unknown"}(${value})`;
}

export class LoggingGeneralCommissioningServer extends RootRequirements.GeneralCommissioningServer {
    armFailSafe(request) {
        reportInteraction("COMMAND  GeneralCommissioning.armFailSafe", this.context, [
            `  expiry      ${request.expiryLengthSeconds}s`,
            `  breadcrumb  ${request.breadcrumb}`,
        ]);
        return super.armFailSafe(request);
    }

    async setRegulatoryConfig(request) {
        reportInteraction("COMMAND  GeneralCommissioning.setRegulatoryConfig", this.context, [
            `  regulatory  ${enumName(GeneralCommissioning.RegulatoryLocationType, request.newRegulatoryConfig)}`,
            `  country     ${request.countryCode}`,
            `  breadcrumb  ${request.breadcrumb}`,
        ]);
        return super.setRegulatoryConfig(request);
    }

    async commissioningComplete() {
        reportInteraction("COMMAND  GeneralCommissioning.commissioningComplete", this.context);
        return super.commissioningComplete();
    }
}

export class LoggingOperationalCredentialsServer extends RootRequirements.OperationalCredentialsServer {
    async attestationRequest(request) {
        reportInteraction("COMMAND  OperationalCredentials.attestationRequest", this.context, [
            `  nonce       ${request.attestationNonce.byteLength} bytes`,
        ]);
        return super.attestationRequest(request);
    }

    async certificateChainRequest(request) {
        reportInteraction("COMMAND  OperationalCredentials.certificateChainRequest", this.context, [
            `  type        ${enumName(OperationalCredentials.CertificateChainType, request.certificateType)}`,
        ]);
        return super.certificateChainRequest(request);
    }

    async csrRequest(request) {
        reportInteraction("COMMAND  OperationalCredentials.csrRequest", this.context, [
            `  nonce       ${request.csrNonce.byteLength} bytes`,
            `  updateNoc   ${request.isForUpdateNoc ?? false}`,
        ]);
        return super.csrRequest(request);
    }

    async addTrustedRootCertificate(request) {
        reportInteraction("COMMAND  OperationalCredentials.addTrustedRootCertificate", this.context, [
            `  certificate ${request.rootCaCertificate.byteLength} bytes (content not logged)`,
        ]);
        return super.addTrustedRootCertificate(request);
    }

    async addNoc(request) {
        reportInteraction("COMMAND  OperationalCredentials.addNoc", this.context, [
            `  caseAdminSubject  ${describeSubjectId(request.caseAdminSubject)}`,
            `  adminVendorId     0x${request.adminVendorId.toString(16).toUpperCase()} (${request.adminVendorId})`,
            `  nocValue          ${request.nocValue.byteLength} bytes`,
            `  icacValue         ${request.icacValue === undefined ? "<absent>" : `${request.icacValue.byteLength} bytes`}`,
            `  ipkValue          ${Buffer.from(request.ipkValue).toString("hex")} (IPK epoch key)`,
        ]);
        return super.addNoc(request);
    }

    async updateNoc(request) {
        reportInteraction("COMMAND  OperationalCredentials.updateNoc", this.context, [
            `  nocValue     ${request.nocValue.byteLength} bytes`,
            `  icacValue    ${request.icacValue === undefined ? "<absent>" : `${request.icacValue.byteLength} bytes`}`,
        ]);
        return super.updateNoc(request);
    }

    async updateFabricLabel(request) {
        reportInteraction("COMMAND  OperationalCredentials.updateFabricLabel", this.context, [
            `  label        ${JSON.stringify(request.label)}`,
        ]);
        return super.updateFabricLabel(request);
    }

    async removeFabric(request) {
        reportInteraction("COMMAND  OperationalCredentials.removeFabric", this.context, [
            `  fabricIndex  ${request.fabricIndex}`,
        ]);
        return super.removeFabric(request);
    }

    async setVidVerificationStatement(request) {
        reportInteraction("COMMAND  OperationalCredentials.setVidVerificationStatement", this.context, [
            `  vendorId     ${request.vendorId === undefined ? "<absent>" : `0x${request.vendorId.toString(16).toUpperCase()} (${request.vendorId})`}`,
            `  statement    ${request.vidVerificationStatement === undefined ? "<absent>" : `${request.vidVerificationStatement.byteLength} bytes (content not logged)`}`,
            `  vvsc         ${request.vvsc === undefined ? "<absent>" : `${request.vvsc.byteLength} bytes (content not logged)`}`,
        ]);
        return super.setVidVerificationStatement(request);
    }

    async signVidVerificationRequest(request) {
        reportInteraction("COMMAND  OperationalCredentials.signVidVerificationRequest", this.context, [
            `  fabricIndex  ${request.fabricIndex}`,
            `  challenge    ${request.clientChallenge.byteLength} bytes (content not logged)`,
        ]);
        return super.signVidVerificationRequest(request);
    }
}

export class LoggingAdministratorCommissioningServer extends RootRequirements.AdministratorCommissioningServer {
    async openCommissioningWindow(request) {
        reportInteraction("COMMAND  AdministratorCommissioning.openCommissioningWindow", this.context, [
            `  discriminator  ${request.discriminator}`,
            `  timeout        ${request.commissioningTimeout}s`,
            `  iterations     ${request.iterations}`,
            `  verifier       ${request.pakePasscodeVerifier.byteLength} bytes (content not logged)`,
            `  salt           ${request.salt.byteLength} bytes (content not logged)`,
        ]);
        return super.openCommissioningWindow(request);
    }

    async openBasicCommissioningWindow(request) {
        reportInteraction("COMMAND  AdministratorCommissioning.openBasicCommissioningWindow", this.context, [
            `  timeout        ${request.commissioningTimeout}s`,
        ]);
        return super.openBasicCommissioningWindow(request);
    }

    async revokeCommissioning() {
        reportInteraction("COMMAND  AdministratorCommissioning.revokeCommissioning", this.context);
        return super.revokeCommissioning();
    }
}
