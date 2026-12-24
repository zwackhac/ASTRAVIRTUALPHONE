# Real-time installed-app inventory

## Event format

The agent sends a minimal event after it detects an install, update, or removal:

```json
{
  "device_id": "paired-device-id",
  "event": "package_added",
  "package_name": "com.example.app",
  "version_name": "1.0.0",
  "observed_at": "2026-12-25T00:00:00Z"
}
```

A full snapshot contains only package name, display label (when available), version, and install/update timestamps when Android exposes them.

## Android implementation notes

- Use PackageManager to query the installed package inventory.
- Register for package added/removed/replaced broadcasts where supported.
- Refresh inventory after each event and periodically to recover missed broadcasts.
- Android package-visibility rules vary by OS version and manifest declarations; do not assume an ordinary app can enumerate every package without the appropriate declarations/permissions or platform privileges.
- Do not collect app data, login sessions, messages, or private files.

## User controls

The owner must be able to pause reporting, inspect the fields being shared, clear event history, and revoke the connection. The default integration is read-only.
