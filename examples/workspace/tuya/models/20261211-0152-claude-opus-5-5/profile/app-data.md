# App storage: tuya

Locations found in the code (static-recon, session 01), then what the
snapshots showed after each scenario. App data dir: `/data/data/com.tuya.smart/`.

## Matter material

| File | What it holds (decoded) | Phone | Appeared after | Evidence |
| --- | --- | --- | --- | --- |
| `files/thingmmkv/MatterKeyValueStorageManager<uid>` (+`.crc`) | The **CHIP SDK key-value store** (`chip.platform.KeyValueStoreManager` implemented on MMKV by `matterlib.pqdppqd`): fabric table, controller NOC/ICAC/RCAC as stored by the SDK, IPK epoch keys, session resumption, last-known-good time. One store per Tuya uid. **code**; MMKV-encrypted, so content needs Frida | both (owner uid `az1796938208220Rxxxx`, guest uid `az1772409059432Cxxxx`) | already present at baseline | [pqdppqd](evidence/01-code-matterlib-pqdppqd-chip-kvs.java); [owner baseline](evidence/01-owner-storage-baseline.txt), [guest baseline](evidence/01-guest-storage-baseline.txt) |
| `files/thingmmkv/thing_matter_kv<uid>` (+`.crc`) | Vendor Matter cache (`matterlib.ddbdqbd`, map `thing_matter_kv` + uid). Holds `FABRIC_v2_<gid>` = JSON of `FabricInfo {fabricId, nodeId, noc, icac, rcac, ownerId}` (controller NOC chain from `m.thing.matter.noc.issue`) and `FABRIC_v2_<devId>` for devices shared on their own. **code** | both | present at baseline | [ddbdqbd](evidence/01-code-matterlib-ddbdqbd-thing_matter_kv.java); `presenter.pdqppqb#bdpdqbp(long,FabricInfo)` in [FabricManager](evidence/01-code-matter-presenter-pdqppqb-FabricManager.java) |
| `files/thingmmkv/thing_matter_kv` (no uid) | Same map when no uid could be resolved (logged out / store not ready). **code** | guest only | present at baseline | [guest baseline](evidence/01-guest-storage-baseline.txt) |
| `shared_prefs/chip.platform.ConfigurationManager.xml` | CHIP `PreferencesConfigurationManager` (counters, config values) | both | present at baseline | baselines |
| NFC handoff (`ThingPendingNfcMatterDevice`, via `matterlib.dddbppd`) | node id, fabric id, space id, vid/pid, discriminator, SSID of an NFC commissioning in progress. **code**, store not traced | | | `dqddqdp#qpppdqb(long)` |

**MMKV encryption** (**code**): `MMKVManager` opens each map with
`MMKV.mmkvWithID(mapId, 2, SecuredStore.securityUserKey(mapId))`
(`com.thingclips.smart.android.base.mmkv.manager.MMKVManager#openLocked`), so
the files are encrypted with per-map keys from Tuya's `SecuredStore`. `strings`
on the files will not show the content. Read it with Frida at
`pqdppqd#get/set` and `ddbdqbd#bdpdqbp(String)/pdqppqb(String,String)`, or at
`MMKVManager#getString`.

**Storage baselines** (session 01, before any Matter work in this run):
[owner](evidence/01-owner-storage-baseline.txt) (284 files),
[owner user_de](evidence/01-owner-storage-de-baseline.txt) (empty),
[guest](evidence/01-guest-storage-baseline.txt) (385 files),
[guest user_de](evidence/01-guest-storage-de-baseline.txt). Content not
analysed yet. The home has no Matter devices, so whether the fabric stores
already hold a fabric is open.

## Observed (session 02)

- **Both phones already held a controller identity on the home fabric**
  before this run: the app's CHIP fabric table (logged at controller start,
  tag `thing-matter`) shows on the owner phone fabric index 1 = fabric
  `0x026607C5`, node `0x0CA280D2`; on the guest phone index 1 = fabric
  `0x01E1B4B3`, node `0x10000`, and index 2 = fabric `0x026607C5`, node
  `0x059E1314`. Keys read: `f/<i>/n`, `f/<i>/r`, `f/<i>/m`, `f/<i>/k/0`
  (IPK), `f/<i>/s/<node>` (session resumption, one for an earlier device
  `0x100000000` that both phones deleted at start-up), `g/lkgt`, `g/fidx`,
  `AndroidDeviceControllerKey`. The SDK deletes `f/<i>/i` (no ICAC).
  These live in `MatterKeyValueStorageManager<uid>` (**observed** log +
  **code**) ([owner log](evidence/02-owner-logcat-add-thing-matter.txt),
  [guest log](evidence/02-guest-logcat-control-thing-matter.txt)).
- Neither phone's Matter files changed between the session-01 baseline and
  the start of session 02 (**observed**, hash diff).
- Owner adds a device: owner `MatterKeyValueStorageManager<uid>` and
  `thing_matter_kv<uid>` change; the guest's `thing_matter_kv<uid>` changes
  too, without the guest acting. Guest app restart + control: the guest's
  CHIP KVS and `thing_matter_kv` change. Device removal: both phones'
  `thing_matter_kv<uid>` change, no CHIP KVS change
  ([add](evidence/02-storage-diff-owner-add.txt),
  [control](evidence/02-storage-diff-control.txt),
  [remove](evidence/02-storage-diff-remove.txt)) (**observed**).
- The MMKV files are encrypted (`strings` shows no JSON or keys)
  (**observed**); content could not be read because Frida is blocked.

## Observed (session 03)

- Guest role change (Administrator → Common Member → Administrator, with app
  restarts): on both phones `MatterKeyValueStorageManager<uid>` and
  `thing_matter_kv<uid>` were rewritten, but so were most other MMKV files at
  each app start, and the content is encrypted, so no Matter change can be
  attributed to the role change from hashes. The guest's CHIP fabric table
  (from its log) kept index 2 = fabric `0x026607C5`, node `0x059E1314` as
  Common Member (**observed**;
  [before](evidence/03-guest-storage-before-rolechange.txt),
  [end](evidence/03-guest-storage-end.txt),
  [guest log](evidence/03-guest-logcat-thing-matter.txt)).

## Observed (session 04)

- Opening commissioning windows, Refresh, Matter Service and removing
  another ecosystem's fabric (guest, app not restarted): **no change** to the
  guest's Matter files (`MatterKeyValueStorageManager<uid>`,
  `thing_matter_kv<uid>`) (**observed**,
  [diff](evidence/04-storage-diff-share.txt)). The owner's changed, but the
  owner app was restarted in the same interval, so not attributable. The
  setup code is not cached in a readable file (MMKV encrypted; no new file).
- Owner adds a device and the guest removes it, then both apps restart:
  only encrypted MMKV files changed, the same set as any restart
  ([diff](evidence/04-storage-diff-light2.txt)).

## Observed (session 05)

- Guest adds a device, opens a window, is removed, apps restart: on both
  phones only the encrypted Matter MMKV files (`MatterKeyValueStorageManager<uid>`,
  `thing_matter_kv<uid>`) and generic files changed; no Matter file was added
  or deleted ([diff](evidence/05-storage-diff-removal.txt); snapshots
  `evidence/05-*-storage-{before,after-removal,after-reshare}.txt`). Same after
  the re-share.

## Storage review (session 06)

Full copies of both phones' `/data/data/com.tuya.smart` (except `cache`,
`code_cache`, `app_webview`) were inventoried
([inventory](evidence/06-storage-inventory.txt)). Owner: 279 files. Guest:
371 files (more ad-SDK and APM files). `/data/user_de/0/com.tuya.smart` holds
no Matter files on either phone.

**Matter files on the phones now** (**observed**: presence, size; content
encrypted):

| File | Owner | Guest | Notes |
| --- | --- | --- | --- |
| `files/thingmmkv/MatterKeyValueStorageManager<uid>` | 1677 B of data | 3981 B | CHIP KVS. Guest holds two fabrics (index 1 own home `0x01E1B4B3`, node `0x10000`; index 2 TestHome `0x026607C5`, node `0x059E1314`, from its CHIP log), owner one, hence the size difference (**inferred**) |
| `files/thingmmkv/thing_matter_kv<uid>` | 3174 B | 4043 B (8 KiB file) | vendor `FABRIC_v2_<gid>` / device-node cache |
| `files/thingmmkv/thing_matter_kv` (no uid) | absent | **0 B (empty)**, unchanged since 2026-10-08 | settles the earlier question: it holds nothing |
| `files/thingmmkv/MMMANAGER_THING_KV_1` | plaintext | plaintext | MMKV's index of map ids: lists the two Matter maps per uid (and the guest's uid-less `thing_matter_kv`); no values |
| `shared_prefs/chip.platform.ConfigurationManager.xml` | `chip-factory:uniqueId` only | same (other value) | CHIP config; no fabric data |
| Android Keystore, app uid | `OperationalKeypair` | `OperationalKeypair`, `preference_alias_aes_key` | [aliases](evidence/06-keystore-aliases.txt). **One** controller key alias per phone, also on the guest with two fabrics, so both of the guest's NOCs certify the same key (**inferred** from the single alias and `OperationalKeypairDelegate` code). The guest's list comes from a copy of `persistent.sqlite` without its WAL, so an alias may be missing (the owner's Tuya AES alias is absent, likely for that reason or because the owner phone runs without a Keystore-wrapped store) |

**Searched and found no Matter material** (**observed**): every file except
`oat/` and the web view was grepped for `matter`, `fabric`, `rcac`, `noc`,
`thingclipsmatter`, the fabric id and the node ids in decimal, `MT:` codes
and `passcode`. Hits were only the MMKV index, i18n string tables,
React Native / a2ui bundles and AI model binaries. SQLite databases
(`RKStorage`, `mqttAndroidService.db` with 0 stored MQTT messages, scene
and AI databases) have no Matter tables. `files/lan_monitor/relay.log` is a
plaintext log without Matter lines.

**App logs**: `files/log/main/*.xlog` are Tencent Mars xlogs, magic `0x07`
(compressed and encrypted to a 64-byte ECDH public key in the header). They
cannot be read on the phone or the Mac. The vendor-level Matter logs
(`L.i("new_device_list", …)` of the AclWriter / MatterDeviceRepository) go
there, not to logcat (**code** `xc4#d`, `L#i`; **observed**: no such lines
in logcat).

**Why the MMKV content is unreadable** (**code**): the per-map key comes
from `SecuredStore#readOrCreateBusinessKey`, stored in the
`GLOBAL_SECURITY_KEY` MMKV. That map is opened with a key from the
`SecuredPreferenceStore` / `thing_local_store_v1` chain, whose root is an
Android Keystore key (`SecuredStore#getMMKVManagerInternal`,
`#ensureSecurityKeyMapLoaded`). Decrypting the Matter maps needs the app's
Keystore on the phone (Frida, which is blocked) and cannot be done from file
copies.

**Session 06 actions**: the owner opening Matter Service changed nothing in
the owner's storage. The guest's app restart rewrote only its two Matter
MMKV files (as at every start)
([diff](evidence/06-storage-diff.txt)).

### Matter material per phone, by origin (summary of 01–06)

| Material | Where | Put there by | Owner | Guest (Administrator; removed and re-joined in 05) |
| --- | --- | --- | --- | --- |
| Controller key | Keystore `OperationalKeypair` | first controller start (before this run) | yes | yes (one alias for both fabrics) |
| Home fabric NOC/RCAC (no ICAC), IPK epoch key, fabric metadata | CHIP KVS `f/<i>/…` | `noc.issue type=2` at a controller start (before this run) | index 1 | index 2 (and index 1 = own home) |
| CASE resumption records `f/<i>/s/<node>` | CHIP KVS | CASE sessions to devices (02–05) | yes | from before the removal (no CASE since 05) |
| Vendor fabric cache `FABRIC_v2_<gid>` (NOC chain JSON), device-node cache | `thing_matter_kv<uid>` | home load / `noc.issue` (**code**) | yes | yes |
| Device NOC chains, CSRs, setup passcodes | not stored | n/a | — | — |

## Left on a removed guest's phone

**Observed (session 05)**: after the owner removed the guest and the guest's
app restarted, the guest's CHIP controller still read **fabric index 2**
(`0x026607C5`, node `0x059E1314`, keys `f/2/n`, `f/2/r`, …) from its KVS
(`MatterKeyValueStorageManager<uid>`), validated the chain, but started the
controller on its own home's fabric (index 1)
([log](evidence/05-guest-logcat-restart-after-removal-thing-matter.txt)).
So the removed guest's phone keeps the home's controller NOC chain (and the
SDK's copy of the IPK epoch key) and its Keystore key; the devices' ACLs
still name that node (see [owner-remove-guest](scenarios/owner-remove-guest.md)).
No file was deleted at the removal. Matches the code: nothing in the
member-removal path clears `thing_matter_kv<uid>` or the CHIP KVS
(`ddbdqbd#bdpdqbp()` and `bpbbqdb#qqpdpbp()` are the only wipes seen).
After re-joining, the same entry is used again (same node id). **Session 06**: after a restart
the re-joined guest's controller **joins fabric index 2** (TestHome) again
([log](evidence/06-guest-logcat-restart-thing-matter.txt)). So the home
identity stays loaded and usable on the phone. Only the cloud's `control`
flag keeps the app from opening CASE (see
[owner-remove-guest](scenarios/owner-remove-guest.md)). The storage review
found nothing more on the guest's phone than the encrypted MMKV maps and the
Keystore key above.

## Not on disk

- **Controller operational key**: Android Keystore alias `OperationalKeypair`
  (EC P-256, sign only), used through `OperationalKeypairDelegate#ecdsaSignMessage`
  for CASE. Not extractable from files (**code**;
  [copy](evidence/01-code-OperationalKeypairDelegate.java)).
- **IPK**: not stored by the vendor. It is the constant `thingclipsmatter` in
  code; the SDK may persist it in its KVS (`f/<idx>/k/0`) (**code** /
  **inferred**).
- **Device NOC chains**: issued by the cloud, handed straight to the SDK
  (`onNOCChainGeneration`), not stored by the vendor (**code**).
- **Session / request keys**: `sid` and `ecode` from the login (in
  `Login_user_main` MMKV, **inferred** from the name); request encryption
  keys are derived natively per request.

## Open questions

- Content of `MatterKeyValueStorageManager<uid>` and `thing_matter_kv<uid>`
  (vendor `FABRIC_v2_<gid>`, `DEVICE_NODE_<devId>`): not read. Frida works
  by spawn since session 07 (Java hooks after 15–20 s), so hooking the KVS
  getters (`pqdppqd#get`, `ddbdqbd`) is possible but was not done. The CHIP
  fabric entries are known from the SDK's log (above). Whether a home
  fabric existed before any Matter device: yes for both phones (session 02,
  LKGT before the run).
- (Settled 06: the guest's `thing_matter_kv` (no uid) is empty, datalen 0.)
- What stays on the guest phone after removal: the CHIP fabric entry is
  confirmed (session 05); the vendor caches (`FABRIC_v2_<gid>`,
  `DEVICE_NODE_<devId>`) inside the encrypted MMKV are not readable.
