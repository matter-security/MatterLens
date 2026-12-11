# Modeling patterns

How to handle recurring situations. The example `Acme.tla` shows most of
them.

## Cloud APIs

- **The cloud signs a certificate**: `IssueCertificate(cloud, app, caCert,
  Fresh(FreeCerts), kind, PublicKey(UnboundKeyPair(app)), ...)`, guarded by
  who may call it. The app first mints a key (Acme's `AppGenerateKey`).
- **Caller-chosen fields**: give the guest every value it could send
  (`RequestableCATs` in Acme); the cloud's checks on the field are the guard.

## Commissioning

Who is the commissioner, who signs the device NOC, what `caseAdminSubject`
is and who completes come from the profile's add-device scenario (Acme's
`HubCompletes`).

## Delegation

Every share and removal goes through the grant record: `GrantGuest(role)`
plus what the vendor does when sharing, `RecordRevocation` plus what the
vendor does on removal (Acme's `RemoveAndRevoke`).

## Hubs

Model a hub only if the vendor has one in the profile's setup.

## Owner devices

Start them in the owner's home: in `Init`, build each device with
`CommissionedDevice(key, noc, chain, rcac, fabric, acl, ipk)` as the
profile's add-device scenario leaves it.

## Keeping the state space small

No history in the state: no logs, counters or "has happened" flags. Pools
are the only bound.
