#!/bin/sh
# Starts the app on the emulator, takes the dinosaur's picture, plays all three levels a little, and keeps screenshots.
mkdir -p shots
shot() { adb exec-out screencap -p > "shots/$1.png"; }
key() { adb shell input keyevent "$1"; sleep "${2:-1}"; }
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell pm grant com.rawr.doom.test android.permission.CAMERA
adb shell settings put secure immersive_mode_confirmations confirmed   # hides a system message that takes the first tap
adb logcat -c
adb shell am start -W -n com.rawr.doom.test/com.rawr.doom.IntroActivity
sleep 6; adb shell input tap 985 2240; sleep 4; shot 00_about; adb shell dumpsys window | grep -m2 -E 'mCurrentFocus|mFocusedApp' > shots/about.txt
adb shell input tap 985 2240; sleep 3; shot 00b_second_tap; adb shell dumpsys activity top | grep -E 'TextView|DinoScene|TextureView' >> shots/about.txt; adb shell input keyevent 4; sleep 2; shot 00c_back
adb shell am force-stop com.rawr.doom.test; adb shell am start -W -n com.rawr.doom.test/com.rawr.doom.IntroActivity
sleep 3; shot 01_walk; sleep 1; shot 02_focus
key 27 0; shot 03_photo; sleep 12; shot 05_jungle
S=$(adb shell wm size | grep -o '[0-9]*x[0-9]*' | tail -1); H=${S%x*}; W=${S#*x}; echo "$W x $H"
# a place in the game: x in thousandths of the height from the middle, y in thousandths of the height
tap() { adb shell input tap $((W/2 + H*$1/1000)) $((H*$2/1000)); sleep "${3:-1}"; }
adb shell input swipe $((W*6/10)) $((H/2)) $((W*7/10)) $((H/2)) 400; sleep 1; shot 06_turn
adb shell input swipe $((W/14)) $((H*72/100)) $((W/14)) $((H*50/100)) 2500; shot 07_moved
adb shell input tap $((W*93/100)) $((H*72/100)); sleep 1; shot 08_shutter
adb shell input tap $((W/14)) $((H*385/1000)); sleep 1; shot 09_map; adb shell input tap $((W/2)) $((H/2)); sleep 1; shot 10_map_closed
key 130; shot 10b_map_by_record; key 130; shot 10c_closed_by_record
adb shell input swipe $((W*93/100)) $((H*14/100)) $((W*93/100)) $((H*14/100)) 900; sleep 1; shot 11_cameras
key 141; shot 12_all_cameras; adb shell input tap $((W/2)) $((H*95/100)); sleep 1
adb shell input tap $((W/14)) $((H*14/100)); sleep 1; shot 13_pause
audio() { echo "== $1"; adb shell dumpsys audio | sed -n '/players:/,/ducked/p' | grep 'type:android.media.MediaPlayer\|type:android.media.SoundPool' | grep "u/pid:$U"; } >> shots/audio.txt
U=$(adb shell pm list packages -U com.rawr.doom.test | sed 's/.*uid://')
vol() { echo "$1: $(adb shell cmd media_session volume --stream 3 --get | grep 'volume is')"; } >> shots/audio.txt
vol "volume before"; key 25 0; key 25 0; key 25 1; shot 13a_volume; vol "after 3x volume down"; sleep 4
audio "paused, everything on"; tap 0 370 2; audio "playing, everything on"
adb shell input tap $((W/14)) $((H*14/100)); sleep 1; tap -300 760; shot 13b_music_off; tap 0 370 2; audio "playing, music off"
adb shell input tap $((W/14)) $((H*14/100)); sleep 1; tap -300 760; tap 300 760; shot 13c_sounds_off; tap 0 370 2; audio "playing, sounds off"
adb shell input tap $((W/14)) $((H*14/100)); sleep 1; tap 300 760; shot 13d_both_on
tap 300 500; shot 14_levels; tap 0 820; shot 15_hard; tap 0 330 4; shot 16_level1_again
key 142 3; shot 17_won
tap 0 600 5; shot 18_lab
camera() { adb shell input tap $((W*93/100)) $((H*14/100)); sleep 1; }
key 141; camera; shot 19_lab_5x
for n in 1 2 3 4 5 6; do
  adb shell input swipe $((W*93/100)) $((H*72/100)) $((W*93/100)) $((H*72/100)) 1500; sleep 1; shot "20_lab_photo$n"
  adb shell input swipe $((W/14)) $((H*72/100)) $((W/14)) $((H*50/100)) 1500
  camera
done
adb shell input tap $((W/14)) $((H*385/1000)); sleep 1; shot 21_lab_map; key 4
key 142 3; shot 22_lab_won; tap -300 750 3; shot 23_sheet; tap -300 915 1; shot 24_saved; sleep 3
adb shell ls -l "/sdcard/Pictures/Rawr\ Doom/" > shots/saved.txt 2>&1; adb exec-out sh -c 'cat /sdcard/Pictures/Rawr\ Doom/*.png' > shots/25_saved_file.png
tap 300 915; tap 0 600 5; shot 26_city
key 142 3; shot 27_city_won; key 4; key 4
adb shell am force-stop com.rawr.doom.test; adb shell am start -W -n com.rawr.doom.test/com.rawr.doom.IntroActivity; sleep 5; shot 28_visitor; sleep 2; key 27 14; shot 29_start_again
tap 0 630 5; shot 30_city_from_menu
# someone who updates from the first builds, which remembered nothing: the lab must be open
adb shell pm clear com.rawr.doom.test; adb install -r app/build/outputs/apk/debug/app-debug.apk; adb shell pm grant com.rawr.doom.test android.permission.CAMERA
adb shell am start -W -n com.rawr.doom.test/com.rawr.doom.IntroActivity; sleep 7; key 27 14; shot 31_after_update
adb logcat -d | grep -E 'RawrDoom|AndroidRuntime|DEBUG|com.rawr.doom' > shots/logcat.txt
adb shell pidof com.rawr.doom.test && echo "still running" >> shots/logcat.txt
true
