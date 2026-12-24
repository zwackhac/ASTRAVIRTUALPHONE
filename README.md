# AstraVirtualPhone

A cloud Android workspace that can be opened by its owner and, with explicit authorization, inspected through a ChatGPT-connected integration.

## Current milestone: browser Android control + inventory API

The repository now includes:
- `server/`: Express + SQLite API, one-time pairing codes, hashed device tokens, inventory snapshots, install/remove event history, owner-only inventory/revoke endpoints.
- `runtime/`: browser dashboard + FastAPI/ADB control service for installing, launching, stopping, and interacting with Android apps.
- `docs/API.md`: API contract.
- `.github/workflows/ci.yml`: Node.js syntax-check workflow.

## Important distinction

GitHub hosts source code and CI. GitHub Pages/Actions are **not** a persistent Android phone and do not provide a continuously running Android OS. A separate Android-capable runtime host is required for a real, persistent device.

## How inventory reporting will work

1. Owner starts the API and creates a short-lived pairing code.
2. The Android agent pairs once and receives a device token.
3. Agent reports package metadata snapshots and package-change events.
4. Owner dashboard and authorized ChatGPT tools read the latest inventory.

The API reports app names/package IDs and versions only. It does not collect app contents, messages, passwords, or personal files. ChatGPT does not watch continuously in the background; it can inspect the latest state when its connected tool is called.

## Run the API locally

```sh
cd server
cp .env.example .env
npm install
# Set a long random ADMIN_TOKEN in .env
npm start
```

Then verify `GET /health`. Use the owner token to call `POST /api/pairing-codes`; pair the Android agent with the returned one-time code. See [docs/API.md](docs/API.md).

## Not deployed yet

The browser control dashboard and ADB runtime service are now in the repository, but neither is deployed yet. A separate Linux VM with KVM and an Android AVD is still required; the ADB connection must remain private. The ChatGPT MCP bridge is also not implemented/deployed yet, so ChatGPT cannot yet control the emulator directly. Do not expose it publicly until TLS, rate limiting, secret management, backups, and an authenticated dashboard are configured.

## Security requirements

- Use HTTPS/WSS in deployment.
- Keep device tokens and MCP credentials in environment secrets, never in Git.
- Require owner approval for install/uninstall or other device-changing actions.
- Provide disconnect/revoke controls and audit logs.

## Browser Android runtime

The `runtime/` service is inspired by the VirtualPhone project. It serves a browser dashboard at port 8001 and provides authenticated endpoints for device discovery, screenshots, tap/swipe, navigation keys, constrained text input, APK installation, installed-app listing, app launch, and force-stop.

Configure `RUNTIME_TOKEN` and `ADB_SERVER_SOCKET` in the deployment environment, then run `docker compose -f docker-compose.runtime.yml up --build`. The runtime container is only an ADB client: provide a Linux/KVM Android emulator host and a private ADB route. Do not expose TCP 5037 publicly. See [runtime/README.md](runtime/README.md) and [docs/emulator-runtime.md](docs/emulator-runtime.md).
