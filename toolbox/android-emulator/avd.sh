#!/usr/bin/env bash
# Manage MatterLens's Android Virtual Devices (see README.md).
#
#   avd.sh create <name>          create an AVD from the pinned system image
#   avd.sh start  <name> <port> [ssid]  boot it on the LAN (bridged; asks for
#                                 sudo itself, do not run the script with sudo);
#                                 <ssid> names its emulated Wi-Fi (default
#                                 AndroidWifi), e.g. like the real network
#   avd.sh wifi   <port> [ssid]   reconnect its Wi-Fi (named <ssid> if it was
#                                 started with one) until it routes out
#   avd.sh stop   <port>          shut it down cleanly
#   avd.sh status                 list AVDs and running emulators
set -euo pipefail

SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Library/Android/sdk}}"
EMULATOR="$SDK/emulator/emulator"
AVDMANAGER="$(ls -d "$SDK"/cmdline-tools/*/bin/avdmanager 2>/dev/null | sort -V | tail -1)"
ADB="$SDK/platform-tools/adb"
# The emulator's built-in access point reads its name from this file, shared
# by all AVDs, when an emulator starts.
HOSTAPD_CONF="$SDK/emulator/lib/hostapd.conf"
DEFAULT_SSID="AndroidWifi"
AP_BSSID="00:13:10:85:fe:01"   # the only BSSID the emulator's Wi-Fi forwarder serves
AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.android/avd}"

IMAGE="system-images;android-34;google_apis;arm64-v8a"   # rootable (adb root), no Play Store
DEVICE="pixel_5"
RAM_MB=4096
DATA_SIZE="8G"

die() { echo "error: $*" >&2; exit 1; }

# The user who owns the AVD files, also when the script is run with sudo.
OWNER="${SUDO_UID:-$(id -u)}:${SUDO_GID:-$(id -g)}"

set_config() {   # set_config <config.ini> <key> <value>
  if grep -q "^$2=" "$1"; then sed -i '' "s|^$2=.*|$2=$3|" "$1"; else echo "$2=$3" >> "$1"; fi
}

create() {
  local name=$1 dir="$AVD_HOME/$1.avd"
  [ -e "$dir" ] && die "AVD $name already exists ($dir)"
  [ -n "$AVDMANAGER" ] || die "avdmanager not found under $SDK/cmdline-tools"
  echo no | "$AVDMANAGER" create avd -n "$name" -k "$IMAGE" -d "$DEVICE" 2>&1 \
    | grep -v "SDK XML\|package.xml parsing" || true
  [ -f "$dir/config.ini" ] || die "avdmanager did not create $dir"
  set_config "$dir/config.ini" hw.ramSize "$RAM_MB"
  set_config "$dir/config.ini" disk.dataPartition.size "$DATA_SIZE"
  set_config "$dir/config.ini" hw.keyboard yes          # lets agents type through adb
  set_config "$dir/config.ini" PlayStore.enabled false
  echo "created $name ($IMAGE, $DEVICE, ${RAM_MB} MB RAM, $DATA_SIZE data)"
}

default_interface() { route -n get default 2>/dev/null | awk '/interface:/{print $2}'; }

start() {
  local name=$1 port=$2 ssid=${3:-$DEFAULT_SSID} dir="$AVD_HOME/$1.avd"
  local iface="${MATTERLENS_BRIDGE_INTERFACE:-$(default_interface)}"
  local log="$AVD_HOME/$name.matterlens.log"
  [ -d "$dir" ] || die "no AVD $name; run: $0 create $name"
  [ -n "$iface" ] || die "no default network interface; set MATTERLENS_BRIDGE_INTERFACE"
  if pgrep -f -- "-avd $name( |$)" >/dev/null; then die "$name is already running"; fi
  # Bridging needs root (the SDK emulator lacks Apple's vmnet entitlement).
  # Everything that needs root happens in one sudo call, since sudo may be set
  # to ask for the password every time (timestamp_timeout=0):
  #  - give back files an earlier root run left behind, including its log;
  #  - start the emulator in the background, immune to the terminal closing;
  #    when it exits, give its files back again.
  # -no-snapshot: always cold boot and never save a snapshot; the data
  # partition, and with it every app login, is kept between runs.
  set_access_point "$ssid"
  local emulator_cmd root_script
  emulator_cmd="$(printf '%q ' "$EMULATOR" -avd "$name" -port "$port" -vmnet-bridged "$iface" \
      -no-snapshot -no-boot-anim)"
  root_script="$(cat <<SCRIPT
chown -R $OWNER $(printf '%q' "$dir")
touch $(printf '%q' "$log") && chown $OWNER $(printf '%q' "$log")
( trap '' HUP; $emulator_cmd; chown -R $OWNER $(printf '%q' "$dir") $(printf '%q' "$log") ) \
    > $(printf '%q' "$log") 2>&1 < /dev/null &
SCRIPT
)"
  sudo sh -c "$root_script"
  echo "starting $name as emulator-$port, bridged on $iface (log: $log)"
  local waited=0
  until [ "$("$ADB" -s "emulator-$port" get-state 2>/dev/null)" = device ]; do
    sleep 2; waited=$((waited + 2))
    if ! pgrep -f -- "-avd $name( |$)" >/dev/null && [ $waited -ge 10 ]; then
      tail -20 "$log" >&2; die "the emulator exited; see $log"
    fi
    [ $waited -lt 300 ] || die "emulator-$port did not come up within 5 minutes; see $log"
  done
  until [ "$("$ADB" -s "emulator-$port" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; do
    sleep 2
  done
  connect_wifi "emulator-$port" "$ssid"
  # Check once more after a while: the drops once seen here shortly after
  # boot came from dhcpclient_wifi (stopped in connect_wifi).
  sleep 25
  if [ -z "$(lan_address "emulator-$port")" ] || ! internet_ok "emulator-$port"; then
    echo "Wi-Fi dropped after boot; reconnecting"
    connect_wifi "emulator-$port" "$ssid"
  fi
}

# Name the emulator's access point. The emulator reads HOSTAPD_CONF when it
# starts, so this affects AVDs started afterwards. The BSSID is pinned too:
# the console's `wifi add` rewrites the file with a different BSSID that the
# emulator does not serve, which leaves every AVD without Wi-Fi.
set_access_point() {
  local ssid=$1
  [ -f "$HOSTAPD_CONF" ] || die "missing $HOSTAPD_CONF"
  case "$ssid" in *[$'\n=']*|"") die "invalid SSID: $ssid" ;; esac
  sed -i '' -e "s|^ssid=.*|ssid=$ssid|" -e "s|^bssid=.*|bssid=$AP_BSSID|" "$HOSTAPD_CONF"
}

# The bridged LAN link is the emulated Wi-Fi, which a fresh AVD boots with
# switched off. Android sometimes installs the Wi-Fi default route before the
# subnet route and drops it ("Network is unreachable"), leaving the LAN but no
# internet; reconnecting fixes that, so retry until a route out exists.
connect_wifi() {
  local serial=$1 ssid=${2:-$DEFAULT_SSID} attempt i address=""
  # Root adbd: choosing a network other than AndroidWifi (Android knows only
  # that one out of the box; any other is then saved) and stopping a service
  # both need it.
  "$ADB" -s "$serial" root >/dev/null && "$ADB" -s "$serial" wait-for-device
  # With virtio Wi-Fi the image starts its own DHCP client on wlan0
  # (dhcpclient_wifi, meant for the emulator's virtual router) next to
  # Android's. Bridged onto a real LAN, the router NAKs its requests and it
  # then takes wlan0 down, about once a minute; Android treats that as a
  # failed interface and soon switches Wi-Fi off for good. Android's own
  # client does the DHCP, so stop the other one.
  "$ADB" -s "$serial" shell setprop ctl.stop dhcpclient_wifi
  # The image's emulated mobile data (eth0, 10.0.2.15) is a second network
  # beside Wi-Fi; an app's UDP traffic to a LAN device can switch to it
  # mid-session, and the device's replies cannot get back. Wi-Fi only.
  "$ADB" -s "$serial" shell svc data disable
  for attempt in 1 2 3; do
    "$ADB" -s "$serial" shell cmd wifi set-wifi-enabled enabled >/dev/null
    if [ "$ssid" != "$DEFAULT_SSID" ]; then
      "$ADB" -s "$serial" shell cmd wifi connect-network "'$ssid'" open >/dev/null 2>&1 || true
    fi
    for i in $(seq 1 30); do
      address="$(lan_address "$serial")"
      [ -n "$address" ] && break
      sleep 2
    done
    sleep 3
    if [ -n "$address" ] && internet_ok "$serial"; then
      echo "Wi-Fi up: \"$ssid\", LAN address $address, internet reachable"
      return
    fi
    [ "$attempt" -lt 3 ] || break
    echo "Wi-Fi not routed yet (attempt $attempt); reconnecting"
    "$ADB" -s "$serial" shell cmd wifi set-wifi-enabled disabled >/dev/null
    sleep 4
  done
  # Leave Wi-Fi on: it often comes up a little later on its own.
  "$ADB" -s "$serial" shell cmd wifi set-wifi-enabled enabled >/dev/null
  echo "warning: no working Wi-Fi route yet (LAN address: ${address:-none});" \
    "check again with: $0 wifi ${serial#emulator-} $ssid" >&2
}

# A real HTTP request rather than ping or the route: with a VPN such as HTTP
# Toolkit's, traffic leaves through tun0, and the VPN may answer ping itself.
internet_ok() {
  "$ADB" -s "$1" shell "(printf 'GET /generate_204 HTTP/1.1\\r\\nHost: connectivitycheck.gstatic.com\\r\\nConnection: close\\r\\n\\r\\n'; sleep 4) | toybox nc -w 8 connectivitycheck.gstatic.com 80 | head -1" 2>/dev/null \
    | grep -q '^HTTP/1.1 204'
}

lan_address() { "$ADB" -s "$1" shell ip -4 -br addr show wlan0 2>/dev/null | awk '{print $3}'; }

stop() {
  local port=$1
  "$ADB" -s "emulator-$port" emu kill >/dev/null 2>&1 || die "emulator-$port is not running"
  echo "stopping emulator-$port (the AVD's data is kept)"
}

wifi() { connect_wifi "emulator-$1" "${2:-$DEFAULT_SSID}"; }

status() {
  local serial name
  echo "AVDs:"; "$EMULATOR" -list-avds | sed 's/^/  /'
  echo "Running:"
  for serial in $("$ADB" devices | awk 'NR>1 && /^emulator-/{print $1}'); do
    name="$("$ADB" -s "$serial" emu avd name 2>/dev/null | head -1 | tr -d '\r')"
    printf "  %-15s %-20s LAN %s\n" "$serial" "${name:-?}" "$(lan_address "$serial" || true)"
  done
}

case "${1:-}" in
  create) [ $# -eq 2 ] || die "usage: $0 create <name>"; create "$2" ;;
  start)  [ $# -ge 3 ] || die "usage: $0 start <name> <port> [ssid]"; start "$2" "$3" "${4:-}" ;;
  wifi)   [ $# -ge 2 ] || die "usage: $0 wifi <port> [ssid]"; wifi "$2" "${3:-}" ;;
  stop)   [ $# -eq 2 ] || die "usage: $0 stop <port>"; stop "$2" ;;
  status) status ;;
  *) sed -n '2,11p' "$0"; exit 1 ;;
esac
