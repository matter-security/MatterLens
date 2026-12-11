#!/bin/sh
# usage: probe.sh <serial> <json-file>   -> writes the command file into the app's files dir (app uid + SELinux context)
s=$1; f=$2
if [ "$s" = emulator-5554 ]; then R="su 0 sh -c"; else R="su -c"; fi
D=/data/data/com.tuya.smart/files
uid=$(adb -s $s shell "$R 'stat -c %u $D'" | tr -d '\r')
ctx=$(adb -s $s shell "$R 'ls -Zd $D'" | awk '{print $1}' | tr -d '\r')
adb -s $s push "$f" /data/local/tmp/mlens_probe.json >/dev/null
adb -s $s shell "$R 'cp /data/local/tmp/mlens_probe.json $D/mlens_probe.json.tmp && chown $uid:$uid $D/mlens_probe.json.tmp && chcon $ctx $D/mlens_probe.json.tmp && mv $D/mlens_probe.json.tmp $D/mlens_probe.json; rm /data/local/tmp/mlens_probe.json'"
echo "queued $f on $s (uid $uid ctx $ctx)"
