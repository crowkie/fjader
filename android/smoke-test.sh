#!/bin/bash
# Installs the app in an emulator and checks that it starts, stays up and gets uBlock Origin running.
set -eu
cd "$(dirname "$0")"
adb install app/build/outputs/apk/release/app-release.apk
adb logcat -c
adb shell am start -W -n se.fjader.android/.ManagerActivity
for _ in $(seq 60); do
  log=$(adb logcat -d)
  if grep -q 'FATAL EXCEPTION' <<< "$log"; then grep -A25 'FATAL EXCEPTION' <<< "$log"; exit 1; fi
  if grep -q 'Fjader *: ready uBlock0' <<< "$log"; then sleep 5; adb shell pidof se.fjader.android; echo "The app runs with uBlock Origin."; exit 0; fi
  sleep 3
done
echo "uBlock Origin did not start in time." >&2
adb logcat -d | grep -E 'Fjader|Gecko' | tail -40
exit 1
