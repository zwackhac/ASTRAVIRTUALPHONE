# Android emulator runtime host

The `runtime/` container is an ADB client and browser control API. It is not an Android OS or emulator. To run Android apps, provide a separate Linux VM/host with hardware virtualization (KVM) and an Android Virtual Device (AVD).

## Required topology

Browser -> HTTPS reverse proxy -> Astra runtime API -> private ADB network -> Android emulator host.

1. Provision a Linux VM with KVM support and Android SDK command-line tools/platform-tools.
2. Create an Android AVD (Android 14 / API 34 is a sensible initial target).
3. Start the emulator and wait for boot completion.
4. Keep the ADB server reachable only on a private network or through an SSH tunnel.
5. Set `ADB_SERVER_SOCKET` for the runtime container to the private ADB server endpoint (for example `tcp:adb-host.internal:5037`).
6. Set a long random `RUNTIME_TOKEN` and expose the runtime dashboard only over HTTPS with access controls.

Example headless emulator command on the VM:

```sh
emulator -avd astra_api34 -no-window -no-audio -gpu swiftshader_indirect -no-boot-anim
adb devices
adb -s emulator-5554 shell getprop ro.build.version.sdk
```

## Important limits

- GitHub Pages and GitHub Actions do not provide a persistent Android emulator.
- A Linux VM/provider that supports KVM is required; a phone browser cannot host this cloud emulator.
- Never expose unauthenticated ADB TCP port 5037 to the public internet.
- Do not paste runtime tokens or ADB credentials into public issues or chat.
- The browser runtime supports APK install, app listing, launch/stop, screenshots, touch/swipe, safe keys, and constrained text entry.
- The ChatGPT MCP connector is a separate integration milestone. Until it is deployed and explicitly connected, ChatGPT cannot send controls to the runtime automatically.
