# Browser Android runtime

This service controls an Android emulator/device exposed through a private, authorized ADB server. It is not an emulator itself.

## Features
- Browser screenshot and touch/swipe controls
- Install APK, list user-installed packages, launch and force-stop apps
- Allowlisted navigation keys and constrained text input
- Token-protected API; no arbitrary shell endpoint

Set `RUNTIME_TOKEN` to a long random secret and optionally set `ADB_SERVER_SOCKET` to a private ADB endpoint. Never expose unauthenticated ADB (TCP 5037) to the public internet.

A Linux VM with KVM and an Android AVD is still required. See `docs/emulator-runtime.md`.
