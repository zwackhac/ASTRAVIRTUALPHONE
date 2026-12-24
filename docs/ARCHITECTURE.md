# Architecture

## Goal

One persistent cloud Android instance is usable from a browser and can share a narrowly scoped, owner-authorized view with ChatGPT through an MCP server.

## Data flow

1. An Android-capable host runs a real Android VM/container with a supported display/input bridge.
2. The owner opens the web dashboard and pairs the Android agent.
3. The agent reads installed package metadata through Android's package manager and sends a snapshot to the device API.
4. The agent reports package-added/package-removed events and periodic refreshes.
5. The API stores the latest snapshot and publishes updates over WebSocket/SSE.
6. The MCP server exposes read-only tools such as `get_device_status` and `list_installed_apps` to an authorized ChatGPT connection.

## Real-time expectation

"Real time" means an event is sent shortly after Android reports a package change, with periodic inventory reconciliation as a fallback. It does not mean ChatGPT watches the device continuously in the background. ChatGPT can inspect current state when a connected tool is invoked, or receive a user-requested update through a supported connected workflow.

## MCP tool boundary

Initial tools should be read-only:
- `get_device_status`
- `list_installed_apps`
- `get_recent_install_events`

Later, owner-approved actions may be added:
- `request_apk_install` (must require explicit confirmation and validate APK source)
- `request_app_uninstall` (must require explicit confirmation)

Never expose shell execution, arbitrary file reads, notification contents, screen capture, contacts, SMS, or credentials as generic tools.

## Pairing and authorization

- Generate a random, short-lived pairing code in the dashboard.
- Bind the agent to a device record after successful pairing.
- Issue a revocable device token; store only a hash server-side.
- Require a separate MCP authorization token with read-only scope.
- Log every MCP read/action with timestamp and caller.
- Allow the owner to revoke either token immediately.

## Runtime limitation

GitHub Pages is static hosting and GitHub Actions jobs are temporary CI workers. Neither is a persistent Android device host. The Android runtime needs a separate provider that supports Android virtualization or a compatible Android container, plus enough CPU/RAM and a persistent disk.
