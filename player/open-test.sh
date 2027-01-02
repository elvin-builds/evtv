#!/bin/bash
# Does what is done on the TV: installs the APK on the emulator that is open, opens it, types nothing.
# The channels have to come and the first one and Xəzər TV (number 4) have to play. Usage: open-test.sh FILE.apk
set -u
command -v compare convert >/dev/null || { echo 'OPEN FAILED: ImageMagick is missing'; exit 1; }
app=io.github.elvinbuilds.channelbox; bad=0
say() { echo "OPEN $*"; }
fail() { echo "OPEN FAILED: $*"; bad=1; }
pic() { adb exec-out screencap -p > "$1.png"; convert "$1.png" -resize 560x -quality 45 "$1.jpg" && echo "IMG $1 $(base64 -w0 "$1.jpg")"; }
running() { adb shell pidof $app >/dev/null; }
# A standing picture is the same to the last point; a playing one differs, even in a quiet dark scene.
moves() {
  adb exec-out screencap -p > m1.png; sleep 3; adb exec-out screencap -p > m2.png
  d=$(compare -metric AE -fuzz 2% m1.png m2.png null: 2>&1 | awk '{printf "%d", $1}'); seen="$seen $d"; [ "${d:-0}" -gt 500 ]
}
seen=
adb uninstall $app.test >/dev/null 2>&1; adb uninstall $app >/dev/null 2>&1
adb install "$1" | tail -1 | sed 's/^/OPEN install: /'
adb logcat -c
adb shell am start -W -n $app/io.github.axon07.channelbox.MainActivity | grep -E 'Status|TotalTime' | sed 's/^/OPEN /'
sleep 60; pic start
running && say "runs after 1 minute" || fail "not running"
moves && say "first channel plays" || { sleep 20; moves && say "first channel plays" || fail "first channel: no moving picture"; }
adb shell input keyevent KEYCODE_4; sleep 25; pic xezer
still=0; for i in $(seq 1 20); do moves || still=$((still+1)); sleep 6; done
say "channel 4, looked 20 times in 3 minutes, without movement: $still (points that changed:$seen)"; [ $still -le 2 ] || fail "channel 4 stands still"
pic end; running || fail "stopped"
adb logcat -d | grep -A15 -E "FATAL EXCEPTION|ANR in $app" | sed 's/^/OPEN /' | head -40 | grep . && bad=1
[ $bad = 0 ] && say "ALL GOOD"; exit $bad
