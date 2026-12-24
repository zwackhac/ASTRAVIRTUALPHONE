# Android inventory agent (starter)

This module is the Android-side companion for the cloud Android runtime. It reports only installed-package metadata to the paired AstraVirtualPhone API.

## Required configuration
- API base URL (HTTPS in production)
- One-time pairing code
- Device display name

The Android host/runtime must allow installing and running this companion app. The first implementation should use PackageManager for a full inventory where the host permits it, then send a snapshot and package-change events. Android 11+ package visibility restrictions apply; the runtime owner must configure package visibility appropriately. Do not attempt to bypass OS restrictions.

This repository currently contains the API contract and starter server; the Android APK/agent implementation is the next milestone.
