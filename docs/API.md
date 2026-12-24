# AstraVirtualPhone API v0.1

All production traffic must use HTTPS. The owner API requires `Authorization: Bearer ADMIN_TOKEN`. The paired agent uses its device token as a bearer token.

- `GET /health` — liveness probe.
- `POST /api/pairing-codes` — owner-only; returns a one-use code valid for 10 minutes.
- `POST /api/pair` — body: `{ "code": "123456", "device_name": "Cloud Android" }`; returns device ID and one-time device token.
- `POST /api/device/snapshot` — agent-only; body: `{ "apps": [{ "package_name": "com.example.app", "label": "Example", "version_name": "1.0" }] }`.
- `POST /api/device/events` — agent-only; event is `package_added`, `package_removed`, `package_replaced`, or `snapshot_synced`.
- `GET /api/owner/devices` — owner-only.
- `GET /api/owner/devices/:id/apps` — owner-only app inventory.
- `GET /api/owner/devices/:id/events` — owner-only latest 100 events.
- `DELETE /api/owner/devices/:id` — owner-only revoke and erase inventory/history.

This version uses SQLite and in-memory pairing codes. A production deployment should add rate limiting, TLS termination, persistent secret management, backups, audit logs, and an authenticated owner dashboard before public exposure.
