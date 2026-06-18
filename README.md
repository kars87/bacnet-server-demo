# BACnet Server + Client → SQLite

A self-contained BACnet demo using **bacpypes3** and **SQLite**.

```
┌─────────────────────────────────┐        UDP/BACnet (47808)
│         bacnet_server.py        │ ◄──────────────────────────┐
│                                 │                            │
│  Device 1001 @ 127.0.0.1:47808  │                            │
│  ┌─────────────────────────┐   │                            │
│  │ AV:1  Temperature (°C)  │   │                            │
│  │ AV:2  Humidity    (%RH) │   │                            │
│  └─────────────────────────┘   │                            │
│  Values updated every 5 s      │                            │
└─────────────────────────────────┘                            │
                                               ReadProperty    │
                                                               │
┌─────────────────────────────────┐                            │
│         bacnet_client.py        │ ───────────────────────────┘
│                                 │
│  Device 2001 @ 127.0.0.1:47809  │        ┌──────────────────┐
│  Polls AV:1 and AV:2 every 10 s │ ──────► │   readings.db    │
└─────────────────────────────────┘  INSERT └──────────────────┘
                                                 SQLite
                                                    │
                                    ┌───────────────┘
                                    ▼
                            db_viewer.py
                        (query / watch the DB)
```

## Files

| File | Purpose |
|------|---------|
| `bacnet_server.py` | BACnet/IP server, two AV objects, simulated sensor data |
| `bacnet_client.py` | BACnet client, polls server, writes to SQLite |
| `db_viewer.py`     | CLI tool to inspect `readings.db` |
| `requirements.txt` | Python dependencies |

## Quick start

### 1 – Install dependencies
```bash
pip install -r requirements.txt
```

### 2 – Start the server (terminal 1)
```bash
python bacnet_server.py
# Optional flags:
#   --address 127.0.0.1   (default)
#   --port    47808       (default)
```

### 3 – Start the client (terminal 2)
```bash
python bacnet_client.py
# Optional flags:
#   --server 127.0.0.1    (default)
#   --port   47808        (default)
#   --db     readings.db  (default)
```

### 4 – Inspect the database (terminal 3)
```bash
# One-shot query
python db_viewer.py

# Auto-refresh every 5 s
python db_viewer.py --watch

# Show last 50 rows
python db_viewer.py --tail 50
```

## Database schema

```sql
CREATE TABLE bacnet_readings (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp     TEXT    NOT NULL,   -- ISO-8601 UTC
    device_id     INTEGER NOT NULL,   -- BACnet device instance
    object_type   TEXT    NOT NULL,   -- e.g. "analogValue"
    object_id     INTEGER NOT NULL,   -- object instance number
    object_name   TEXT,               -- human name
    present_value REAL,               -- polled value
    units         TEXT                -- engineering units label
);
```

## Extending

**Add a new BACnet object** – in `bacnet_server.py` create another
`AnalogValueObject` (or `BinaryValueObject`, `MultiStateValueObject`, …),
`app.add_object()` it, and add a matching entry to `OBJECTS_TO_POLL` in
`bacnet_client.py`.

**Use PostgreSQL instead of SQLite** – replace `sqlite3` with `psycopg2`
and swap the `db_connect` / `db_insert` helpers.  The rest of the code is
identical.

**Run on real hardware** – change `--address` / `--server` to the actual
interface IP of the machine and ensure UDP 47808 is open on the firewall.
