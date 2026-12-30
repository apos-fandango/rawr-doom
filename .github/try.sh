#!/bin/sh
# Starts the app on the emulator, takes the dinosaur's picture, plays a little, and keeps screenshots.
mkdir -p shots
shot() { adb exec-out screencap -p > "shots/$1.png"; }
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell pm grant com.rawr.doom android.permission.CAMERA
adb shell settings put secure immersive_mode_confirmations confirmed   # hides a system message that takes the first tap
adb logcat -c
adb shell am start -W -n com.rawr.doom/.IntroActivity
sleep 3; shot 1_walk; sleep 2; shot 2_roar; sleep 2; shot 3_focus
adb shell input keyevent 27; sleep 1; shot 4_photo; sleep 12; shot 5_game
adb shell input keyevent 25; sleep 1; shot 6_volume
S=$(adb shell wm size | grep -o '[0-9]*x[0-9]*' | tail -1); H=${S%x*}; W=${S#*x}; echo "$W x $H"
adb shell input swipe $((W*6/10)) $((H/2)) $((W*7/10)) $((H/2)) 400; sleep 1; shot 7_turn
adb shell input swipe $((W/14)) $((H*72/100)) $((W/14)) $((H*50/100)) 2500; shot 8_moved
adb shell input tap $((W*93/100)) $((H*72/100)); sleep 1; shot 9_shutter
adb shell input tap $((W/14)) $((H*385/1000)); sleep 1; shot 11_map; adb shell input tap $((W/2)) $((H/2)); sleep 1; shot 12_map_closed
adb shell input tap $((W/14)) $((H*14/100)); sleep 1; shot 10_pause
adb logcat -d | grep -E 'RawrDoom|AndroidRuntime|DEBUG|com.rawr.doom' > shots/logcat.txt
adb shell pidof com.rawr.doom && echo "still running" >> shots/logcat.txt
true
