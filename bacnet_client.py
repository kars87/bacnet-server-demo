"""
BACnet Client → SQLite
======================
Polls the BACnet server every 10 s, reads both Analog Value objects,
and writes every reading into a local SQLite database.

Usage:
    python bacnet_client.py [--server 127.0.0.1] [--port 47808] [--db readings.db]

Schema
------
Table: bacnet_readings
  id          INTEGER  PRIMARY KEY AUTOINCREMENT
  timestamp   TEXT     ISO-8601 UTC
  device_id   INTEGER
  object_type TEXT
  object_id   INTEGER
  object_name TEXT
  present_value REAL
  units       TEXT
"""

import asyncio
import argparse
import sqlite3
import logging
from datetime import datetime, timezone

from bacpypes3.ipv4.app import NormalApplication
from bacpypes3.local.device import DeviceObject
from bacpypes3.pdu import Address
from bacpypes3.primitivedata import ObjectIdentifier
from bacpypes3.basetypes import PropertyIdentifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [CLIENT] %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

# ── client device identity (must differ from server) ─────────────────────────
CLIENT_DEVICE_ID   = 2001
CLIENT_DEVICE_NAME = "BACnet-Demo-Client"
VENDOR_ID          = 999

SERVER_DEVICE_ID = 1001

# Objects to poll  (object_type, instance, human-friendly name, units-label)
OBJECTS_TO_POLL = [
    ("analogValue", 1, "Temperature", "°C"),
    ("analogValue", 2, "Humidity",    "%RH"),
]

POLL_INTERVAL = 10   # seconds


# ── database helpers ──────────────────────────────────────────────────────────

def db_connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bacnet_readings (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp     TEXT    NOT NULL,
            device_id     INTEGER NOT NULL,
            object_type   TEXT    NOT NULL,
            object_id     INTEGER NOT NULL,
            object_name   TEXT,
            present_value REAL,
            units         TEXT
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_ts
        ON bacnet_readings(timestamp)
    """)
    conn.commit()
    log.info("Database ready at %s", path)
    return conn


def db_insert(conn: sqlite3.Connection, device_id: int, obj_type: str,
              obj_id: int, obj_name: str, value: float, units: str):
    ts = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """INSERT INTO bacnet_readings
           (timestamp, device_id, object_type, object_id, object_name, present_value, units)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (ts, device_id, obj_type, obj_id, obj_name, value, units),
    )
    conn.commit()
    log.info("DB ← %s [%s,%d] = %.2f %s  @ %s",
             obj_name, obj_type, obj_id, value, units, ts)


# ── polling loop ──────────────────────────────────────────────────────────────

async def poll_loop(app: NormalApplication, server_addr: Address,
                    conn: sqlite3.Connection):
    log.info("Starting poll loop every %d s …", POLL_INTERVAL)
    while True:
        for (obj_type, obj_instance, name, units) in OBJECTS_TO_POLL:
            obj_id = ObjectIdentifier(f"{obj_type},{obj_instance}")
            prop   = PropertyIdentifier("presentValue")
            try:
                value = await app.read_property(server_addr, obj_id, prop)
                # value may be wrapped; unwrap to float
                if hasattr(value, "value"):
                    value = float(value.value)
                else:
                    value = float(value)
                log.info("READ  %s = %.2f %s", name, value, units)
                db_insert(conn, SERVER_DEVICE_ID, obj_type, obj_instance,
                          name, value, units)
            except Exception as exc:
                log.error("Failed to read %s: %s", name, exc)

        await asyncio.sleep(POLL_INTERVAL)


# ── main ──────────────────────────────────────────────────────────────────────

async def main(server_ip: str, server_port: int, db_path: str):
    # Client needs its own local device + address (different port)
    local_addr  = Address(f"127.0.0.1:47809")
    server_addr = Address(f"{server_ip}:{server_port}")

    device = DeviceObject(
        objectIdentifier=("device", CLIENT_DEVICE_ID),
        objectName=CLIENT_DEVICE_NAME,
        description="BACnet polling client",
        vendorIdentifier=VENDOR_ID,
        segmentationSupported="noSegmentation",
        maxApduLengthAccepted=1024,
    )

    app  = NormalApplication(device, local_addr)
    conn = db_connect(db_path)

    log.info("BACnet client on %s → polling server %s", local_addr, server_addr)

    try:
        await poll_loop(app, server_addr, conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BACnet polling client → SQLite")
    parser.add_argument("--server", default="127.0.0.1")
    parser.add_argument("--port",   type=int, default=47808)
    parser.add_argument("--db",     default="readings.db")
    args = parser.parse_args()
    asyncio.run(main(args.server, args.port, args.db))
