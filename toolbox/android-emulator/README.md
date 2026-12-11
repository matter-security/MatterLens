# android-emulator

The Android Emulator from the Android SDK runs the phones of a testbed as
Android Virtual Devices (AVDs): one signed in to the owner's account, one to
the guest's. Agents reach them through `mobile-mcp` and `adb`; this folder is
for creating and starting them.

## Image

Every AVD uses `system-images;android-34;google_apis;arm64-v8a` on a Pixel 5
profile, 4 GB RAM and an 8 GB data partition. This image allows `adb root`,
which Frida and HTTP Toolkit's system certificate need. It has no Play Store:
install vendor apps with `adb install` (`adb install-multiple` for split APKs).
Install the image once with Android Studio or
`sdkmanager "system-images;android-34;google_apis;arm64-v8a"`.

## Usage

```console
toolbox/android-emulator/avd.sh create matterlens-owner
toolbox/android-emulator/avd.sh create matterlens-guest
toolbox/android-emulator/avd.sh start matterlens-owner 5554   # adb serial emulator-5554
toolbox/android-emulator/avd.sh start matterlens-guest 5556   # adb serial emulator-5556
toolbox/android-emulator/avd.sh status
toolbox/android-emulator/avd.sh stop 5554
```

Fixed console ports give each phone a stable adb serial.

## Keeping app logins

Accounts are signed in once and must survive restarts, so AVDs are never
started with `-read-only` or `-wipe-data`. `start` uses `-no-snapshot`: every
boot is a cold boot and no snapshot is saved, while the data partition, which
holds app logins, is kept. Stop an AVD with `stop` (or from its window) rather
than killing the process, so the data partition is written out cleanly.

## LAN access (needs sudo)

Matter discovery (mDNS) and CASE need the phone on the same LAN as the
devices. `start` therefore bridges the AVD onto the Mac's default network
interface with `-vmnet-bridged` (override with `MATTERLENS_BRIDGE_INTERFACE`);
the AVD gets its own LAN address on `wlan0`, the emulated Wi-Fi, which
`start` switches on (a fresh AVD boots with Wi-Fi off). `status` lists each
running emulator with its AVD name and LAN address. The SDK emulator lacks Apple's
vmnet entitlement, so bridging requires running it as root: `start` asks for
your sudo password (run the script itself without sudo), and hands ownership of the AVD's files back to you when
the emulator exits. Bluetooth cannot be bridged, so BLE commissioning and hub
onboarding still need a physical phone.

## Wi-Fi name

Inside the AVD the bridged LAN appears as the emulator's built-in Wi-Fi
access point, named `AndroidWifi`. Some vendor apps compare the phone's Wi-Fi
name with the network their hub is on (Xiaomi Home greys out its Matter
gateway otherwise). Give the access point the real network's name:

```console
toolbox/android-emulator/avd.sh start matterlens-owner 5554 "<your Wi-Fi name>"
```

The emulator reads the access point's name from
`<sdk>/emulator/lib/hostapd.conf` when it starts; `start` writes the name
there (`AndroidWifi` when none is given) and, the first time, makes Android
join the renamed network, which it then remembers. The file is shared by all
AVDs, so the name applies to every emulator started afterwards. Traffic still
goes over the same bridged LAN.

Do not use the emulator console's `wifi add` (behind `-feature
WifiConfigurable`): it rewrites that file with BSSID `00:13:10:95:fe:0b`,
while the emulator only serves `00:13:10:85:fe:01`, so from the next start no
AVD can join any Wi-Fi. `start` also puts the BSSID back.

## Troubleshooting

- **LAN works but no internet.** Android sometimes fails to install the Wi-Fi
  default route when Wi-Fi comes up (logcat: `networkAddRouteParcel ...
  0.0.0.0/0 ... Network is unreachable`). `start` retries this; for a running
  AVD, run `avd.sh wifi <port>`.
- **Wi-Fi comes up, then switches itself off within a minute or so** (and
  again after you switch it on). logcat shows `DhcpClient ... NAK` followed by
  `WifiSelfRecovery: STA interface down` and `Recovery has been throttled,
  disable wifi`. The image's own DHCP client (`dhcpclient_wifi`) runs next to
  Android's; the LAN router NAKs it and it takes `wlan0` down. `start` and
  `wifi` stop it; by hand: `adb -s <serial> root`, then
  `adb -s <serial> shell setprop ctl.stop dhcpclient_wifi` and switch Wi-Fi
  on again.
- **A LAN device sees the phone's address change to 10.0.2.15 mid-session**
  and its replies never arrive. That is the emulated mobile data link (`eth0`),
  a second network beside Wi-Fi. `start` and `wifi` switch mobile data off;
  by hand: `adb -s <serial> shell svc data disable`.

## Known issue: two bridged AVDs at once

On a 24 GB Apple Silicon Mac, running two bridged AVDs together exhausted
memory (each emulator took 6 to 8 GB) and the second AVD's Wi-Fi kept dropping;
Android then disables Wi-Fi and throttles retries until a reboot. Whether
memory or bridging two VMs over one Wi-Fi interface is the cause was not
settled. The working setup is one AVD plus a physical phone.
