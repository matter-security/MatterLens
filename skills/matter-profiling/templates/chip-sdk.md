# CHIP SDK use: <vendor>

## SDK

Version and packaging (Java/Kotlin wrapper classes, native libraries).

## Commissioning

Who commissions (phone, hub, cloud-assisted); the call path in the app; who
issues the device's NOC and from what (CSR to cloud, local CA key, ...);
`CaseAdminSubject` and CATs; who sends CommissioningComplete.

## Other Matter operations

ACL writes, OpenCommissioningWindow, RemoveFabric, and other cluster commands
the app sends; call sites and when they are used.

## Controller identity

Where the controller's key pair is generated (Android Keystore or software);
CSR and attestation; the controller NOC (node id, CATs) and who signs it.

## IPK

Where the IPK / epoch key comes from (cloud response, hard-coded in Java or a
native library, derived) and how the operational IPK is formed.

## Open questions
