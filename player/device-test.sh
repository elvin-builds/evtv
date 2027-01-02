#!/bin/bash
# Runs the playback tests on the emulator that is open, then opens the final APK there. Needs the folder apk.
# With LINK set it plays that one real channel in the old and the new player side by side for 12 minutes instead.
LINK="${LINK:-}"
set -u
adb install -r -g apk/app-debug.apk && adb install -r apk/app-debug-androidTest.apk || exit 1
adb logcat -c
[ -n "$LINK" ] && WHAT="-e class io.github.axon07.channelbox.player.PlaybackTest#realLinksSideBySide -e link $LINK -e minutes 12" || WHAT=""
adb logcat -G 16M
adb shell am instrument -w -r $WHAT io.github.elvinbuilds.channelbox.test/androidx.test.runner.AndroidJUnitRunner > out.txt
adb logcat -d > log.txt
grep -oE 'PLAY .*' log.txt | sort -u
grep -E 'INSTRUMENTATION_STATUS: (test|stack)=|AssertionError|INSTRUMENTATION_STATUS_CODE: -2|^OK|^FAILURES|Tests run' out.txt | sed 's/^/DEVICE /' | uniq
# what happened inside each test that failed
for t in $(tr -d '\r' < out.txt | awk -F'test=' '/STATUS: test=/{t=$2} /STATUS_CODE: -2/{print t}' | sort -u) ${LINK:+realLinksSideBySide}; do
  echo "WHY ==== $t"
  sed -n "/TestRunner: started: $t(/,/TestRunner: finished: $t(/p" log.txt | grep -E ' (Ours|Stock) *:|SERVER|FATAL|CodecException|PlaybackTest.kt|MediaCodecRenderer|ExoPlayerImplInternal' | grep -vE 'loadStarted|downstreamFormat|volume|surfaceSize|      at |: +(period|window|group) \[|: +\]|: \]|timeline|Metadata|loading \[|audioAttributes|audioSession' | cut -c7-240 | head -$([ -n "$LINK" ] && echo 150 || echo 110) | sed 's/^/WHY /'
done
grep -E 'PlaybackTest.kt:' out.txt | sort -u | sed 's/^/DEVICE /'
tail -5 out.txt | sed 's/^/DEVICE /'
result=0; grep -q '^OK (' out.txt || result=1
if [ "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" -ge 30 ]; then
  f=apk/app-release.apk   # the ARM build for real boxes, where the emulator can translate it
  adb shell getprop ro.product.cpu.abilist | grep -q arm || { f=apk/app-debug.apk; echo "OPEN no ARM here: the same code built for this processor"; }
  bash apk/open-test.sh $f || result=1
fi
exit $result
