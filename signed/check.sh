#!/bin/sh
# The signed release on an emulator: over the last test version, then on other screen shapes.
mkdir -p shots; P=com.rawr.doom
shot() { adb exec-out screencap -p > "shots/$1.png"; }
key() { adb shell input keyevent "$1"; sleep "${2:-1}"; }
size() { S=$(adb shell wm size | grep -o '[0-9]*x[0-9]*' | tail -1); H=${S%x*}; W=${S#*x}; }
start() { adb shell am force-stop $P; adb shell am start -W -n $P/.IntroActivity; }
tap() { adb shell input tap $((W/2 + H*$1/1000)) $((H*$2/1000)); sleep "${3:-1}"; }
pause() { adb shell input keyevent 4; sleep 1; }
adb shell getprop ro.product.cpu.abilist > shots/result.txt
adb shell settings put secure immersive_mode_confirmations confirmed
adb install signed/old-0.4.3.apk >> shots/result.txt 2>&1; adb shell pm grant $P android.permission.CAMERA; adb logcat -c; size
start; sleep 5; key 27 14; shot 01_old_game; pause; shot 02_old_pause; tap -300 760; shot 03_old_music_off
echo "update:" >> shots/result.txt; adb install -r signed/rawr-doom-1.0.apk >> shots/result.txt 2>&1
adb shell dumpsys package $P | grep -E 'versionName|versionCode|firstInstall|lastUpdate' >> shots/result.txt
start; sleep 5; shot 04_new_entrance; key 27 14; shot 05_new_start; tap 0 330 3; shot 06_new_game; pause; shot 07_new_pause_music_still_off
for s in 1080x1920:420 1600x2560:320 1440x3200:560; do
  adb shell wm size ${s%:*}; adb shell wm density ${s#*:}; sleep 3; size; N=${s%:*}
  start; sleep 5; shot "10_${N}_entrance"; key 27 14; tap 0 330 4; shot "11_${N}_game"; pause; shot "12_${N}_pause"
done
adb shell wm size reset; adb shell wm density reset; sleep 3; size
echo "fresh install, no camera permission:" >> shots/result.txt; adb uninstall $P >> shots/result.txt; adb install signed/rawr-doom-1.0.apk >> shots/result.txt 2>&1
start; sleep 3; shot 20_asks_for_camera; key 4 7; shot 21_without_camera
adb shell input tap 985 2240; sleep 4; shot 22_about; adb shell input tap 160 2110; sleep 4; shot 22b_licence; key 4 3
start; sleep 3; key 4 7; shot 22c_dinosaur_without_camera; key 27 14; shot 23_game_without_camera
adb shell pidof $P && echo "still running" >> shots/result.txt
adb logcat -d | grep -E 'RawrDoom|AndroidRuntime|FATAL|DEBUG' > shots/logcat.txt
true
