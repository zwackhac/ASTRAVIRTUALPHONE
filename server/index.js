import express from "express";
import helmet from "helmet";
import cors from "cors";
import Database from "better-sqlite3";
import crypto from "node:crypto";

const app = express();
app.disable("x-powered-by");
app.use(helmet());
const allowedOrigins = (process.env.DASHBOARD_ORIGINS || "http://localhost:8080,http://127.0.0.1:8080,https://zwackhac.github.io").split(",").map(x => x.trim());
app.use(cors({ origin(origin, callback) { if (!origin || allowedOrigins.includes(origin)) return callback(null, true); callback(new Error("Origin not allowed by AstraVirtualPhone CORS policy")); }, methods: ["GET","POST","DELETE","OPTIONS"], allowedHeaders: ["Content-Type","Authorization"] }));
app.use(express.json({ limit: "256kb" }));

const db = new Database(process.env.DB_PATH || "astra.sqlite");
db.pragma("journal_mode = WAL");
db.exec(`
CREATE TABLE IF NOT EXISTS devices (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, token_hash TEXT NOT NULL,
  paired_at TEXT NOT NULL, last_seen TEXT
);
CREATE TABLE IF NOT EXISTS apps (
  device_id TEXT NOT NULL, package_name TEXT NOT NULL, label TEXT,
  version_name TEXT, version_code TEXT, first_install_time TEXT,
  last_update_time TEXT, seen_at TEXT NOT NULL,
  PRIMARY KEY(device_id, package_name)
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT NOT NULL,
  event TEXT NOT NULL, package_name TEXT, version_name TEXT, observed_at TEXT NOT NULL
);
`);

const hash = value => crypto.createHash("sha256").update(value).digest("hex");
const safeEqual = (a, b) => {
  const x = Buffer.from(a || ""), y = Buffer.from(b || "");
  return x.length === y.length && crypto.timingSafeEqual(x, y);
};
const deviceAuth = (req, res, next) => {
  const token = (req.headers.authorization || "").replace(/^Bearer /i, "");
  if (!token) return res.status(401).json({ error: "Device token required" });
  const device = db.prepare("SELECT id,name,token_hash FROM devices WHERE token_hash=?").get(hash(token));
  if (!device || !safeEqual(device.token_hash, hash(token))) return res.status(401).json({ error: "Invalid device token" });
  req.device = device; next();
};
const adminAuth = (req, res, next) => {
  const expected = process.env.ADMIN_TOKEN;
  const token = (req.headers.authorization || "").replace(/^Bearer /i, "");
  if (!expected) return res.status(503).json({ error: "Set ADMIN_TOKEN before using owner endpoints" });
  if (!safeEqual(token, expected)) return res.status(401).json({ error: "Owner token required" });
  next();
};

app.get("/health", (_req, res) => res.json({ ok: true, service: "AstraVirtualPhone API", version: "0.1.0" }));

// Owner creates a one-time pairing code. Pairing codes expire after 10 minutes.
const pairCodes = new Map();
app.post("/api/pairing-codes", adminAuth, (_req, res) => {
  const code = String(crypto.randomInt(100000, 999999));
  pairCodes.set(code, Date.now() + 10 * 60 * 1000);
  res.json({ code, expires_in_seconds: 600 });
});
app.post("/api/pair", (req, res) => {
  const { code, device_name } = req.body || {};
  const expiry = pairCodes.get(String(code || ""));
  if (!expiry || expiry < Date.now()) return res.status(400).json({ error: "Pairing code invalid or expired" });
  pairCodes.delete(String(code));
  const id = crypto.randomUUID();
  const token = crypto.randomBytes(32).toString("base64url");
  db.prepare("INSERT INTO devices(id,name,token_hash,paired_at) VALUES(?,?,?,?)")
    .run(id, String(device_name || "Astra Android").slice(0,80), hash(token), new Date().toISOString());
  res.status(201).json({ device_id: id, device_token: token, warning: "Save this token securely; it will not be shown again." });
});

app.post("/api/device/snapshot", deviceAuth, (req, res) => {
  const list = req.body?.apps;
  if (!Array.isArray(list) || list.length > 3000) return res.status(400).json({ error: "apps must be an array of at most 3000 entries" });
  const now = new Date().toISOString();
  const tx = db.transaction(() => {
    db.prepare("DELETE FROM apps WHERE device_id=?").run(req.device.id);
    const put = db.prepare(`INSERT INTO apps(device_id,package_name,label,version_name,version_code,first_install_time,last_update_time,seen_at)
      VALUES(@device_id,@package_name,@label,@version_name,@version_code,@first_install_time,@last_update_time,@seen_at)`);
    for (const item of list) {
      if (!item || typeof item.package_name !== "string" || !/^[A-Za-z0-9_.]+$/.test(item.package_name)) continue;
      put.run({ device_id:req.device.id, package_name:item.package_name, label:String(item.label || "").slice(0,160),
        version_name:String(item.version_name || "").slice(0,80), version_code:String(item.version_code || "").slice(0,40),
        first_install_time:item.first_install_time || null, last_update_time:item.last_update_time || null, seen_at:now });
    }
    db.prepare("UPDATE devices SET last_seen=? WHERE id=?").run(now, req.device.id);
  });
  tx();
  res.json({ ok:true, accepted:db.prepare("SELECT count(*) n FROM apps WHERE device_id=?").get(req.device.id).n, observed_at:now });
});
app.post("/api/device/events", deviceAuth, (req, res) => {
  const { event, package_name, version_name } = req.body || {};
  if (!["package_added","package_removed","package_replaced","snapshot_synced"].includes(event)) return res.status(400).json({ error:"Unsupported event" });
  const at = new Date().toISOString();
  db.prepare("INSERT INTO events(device_id,event,package_name,version_name,observed_at) VALUES(?,?,?,?,?)")
    .run(req.device.id, event, String(package_name || "").slice(0,200), String(version_name || "").slice(0,80), at);
  db.prepare("UPDATE devices SET last_seen=? WHERE id=?").run(at, req.device.id);
  res.status(201).json({ ok:true, observed_at:at });
});

app.get("/api/owner/devices", adminAuth, (_req,res) =>
  res.json(db.prepare("SELECT id,name,paired_at,last_seen FROM devices ORDER BY paired_at DESC").all()));
app.get("/api/owner/devices/:id/apps", adminAuth, (req,res) =>
  res.json(db.prepare("SELECT package_name,label,version_name,version_code,first_install_time,last_update_time,seen_at FROM apps WHERE device_id=? ORDER BY label COLLATE NOCASE").all(req.params.id)));
app.get("/api/owner/devices/:id/events", adminAuth, (req,res) =>
  res.json(db.prepare("SELECT event,package_name,version_name,observed_at FROM events WHERE device_id=? ORDER BY id DESC LIMIT 100").all(req.params.id)));
app.delete("/api/owner/devices/:id", adminAuth, (req,res) => {
  const tx=db.transaction(()=>{ db.prepare("DELETE FROM apps WHERE device_id=?").run(req.params.id); db.prepare("DELETE FROM events WHERE device_id=?").run(req.params.id); return db.prepare("DELETE FROM devices WHERE id=?").run(req.params.id).changes; });
  res.json({ revoked:tx()===1 });
});

const port = Number(process.env.PORT || 8080);
app.listen(port, "0.0.0.0", () => console.log(`AstraVirtualPhone API listening on :${port}`));
