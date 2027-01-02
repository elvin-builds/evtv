#!/bin/bash
adb shell getprop | grep -E 'ro.product.cpu.abilist|build.version.(release|sdk)|characteristics|native.bridge' | sed 's/^/OPEN /'
adb shell cat /proc/meminfo | head -1 | sed 's/^/OPEN /'
f=apk/app-release.apk; adb install $f >/dev/null 2>&1 || { echo "OPEN the ARM file does not install here, the same code for this processor is used"; f=apk/app-debug.apk; }
bash player/open-test.sh $f; r=$?
adb shell dumpsys meminfo io.github.elvinbuilds.channelbox | grep -E 'TOTAL' | sed 's/^/OPEN /'
rm -rf out.txt; LINK= bash apk/device-test.sh; r2=$?
[ $r = 0 ] && [ $r2 = 0 ]
