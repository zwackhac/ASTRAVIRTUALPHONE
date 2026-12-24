# AstraVirtualPhone

A cloud Android workspace that can be opened by its owner and, with explicit authorization, inspected through a ChatGPT-connected MCP integration.

## Important distinction

GitHub hosts source code and CI. GitHub Pages/Actions are **not** a persistent Android phone and do not provide a continuously running Android OS. A separate Android-capable runtime host is required for a real, persistent device.

## Planned components

- `web/`: phone dashboard and remote-view UI
- `server/`: authenticated device API and real-time event stream
- `android-agent/`: companion agent running inside the Android environment
- `mcp-server/`: tools that let an authorized ChatGPT connection inspect device status and installed-app inventory
- `.github/workflows/`: build and test automation

## Live app visibility

The Android agent will report package inventory changes and device status to the server. The dashboard and authorized MCP tools can then read those updates. This is **not** automatic access to a user's phone: the owner must pair the device, grant relevant Android permissions, and authorize the ChatGPT integration. The integration should expose app names/package IDs and install events only by default—not app contents, messages, passwords, or personal files.

## Development status

This repository currently contains project scaffolding and design documentation. A working cloud Android runtime and live connection have not yet been deployed.

## Security requirements

- Pair devices using short-lived one-time codes.
- Use HTTPS/WSS in deployment.
- Keep device tokens and MCP credentials in server environment secrets, never in Git.
- Require owner approval for install/uninstall or other device-changing actions.
- Provide disconnect/revoke controls and an audit log.
