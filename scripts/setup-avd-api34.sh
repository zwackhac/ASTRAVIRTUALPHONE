#!/usr/bin/env bash
set -euo pipefail

# Run on an x86_64 Linux cloud VM with KVM enabled.
SDK_ROOT="${ANDROID_SDK_ROOT:-$HOME/android-sdk}"
SDKMANAGER="$SDK_ROOT/cmdline-tools/latest/bin/sdkmanager"
AVDMANAGER="$SDK_ROOT/cmdline-tools/latest/bin/avdmanager"
AVD_NAME="${AVD_NAME:-astra_api34}"
IMAGE="system-images;android-34;google_apis;x86_64"

if [[ "$(uname -m)" != "x86_64" ]]; then
  echo "This starter image is x86_64. Use an x86_64 VM for this setup." >&2
  exit 1
fi
if [[ ! -e /dev/kvm ]]; then
  echo "KVM is unavailable (/dev/kvm missing). Choose a VM plan with nested/hardware virtualization." >&2
  exit 1
fi
if [[ ! -x "$SDKMANAGER" || ! -x "$AVDMANAGER" ]]; then
  echo "Install Android command-line tools under $SDK_ROOT/cmdline-tools/latest first." >&2
  exit 1
fi

export ANDROID_SDK_ROOT="$SDK_ROOT"
export PATH="$SDK_ROOT/platform-tools:$SDK_ROOT/emulator:$PATH"

yes | "$SDKMANAGER" --licenses >/dev/null
"$SDKMANAGER" "platform-tools" "emulator" "$IMAGE"
if ! "$AVDMANAGER" list avd | grep -q "Name: $AVD_NAME"; then
  printf 'no\n' | "$AVDMANAGER" create avd --force --name "$AVD_NAME" --package "$IMAGE" --device "pixel_2"
fi

echo
echo "AVD '$AVD_NAME' is ready (Android 14 / API 34)."
echo "Start it with:"
echo "  emulator -avd $AVD_NAME -port 5554 -no-window -no-audio -gpu swiftshader_indirect -no-boot-anim"
echo "Then verify:"
echo "  adb devices"
echo "  adb -s emulator-5554 shell getprop ro.build.version.sdk"
echo
echo "Keep ADB private. Do not open TCP 5037 to the public internet."
