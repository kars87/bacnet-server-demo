"""
BACnet Server
=============
Exposes two BACnet Analog Value objects:
  - AV:1  Temperature  (deg C)
  - AV:2  Humidity     (% RH)

Values are updated every 5 seconds with simulated sensor data.

Usage:
    python bacnet_server.py [--address 127.0.0.1] [--port 47808]
"""

import asyncio
import argparse
import math
import time
import logging

from bacpypes3.ipv4.app import NormalApplication
from bacpypes3.local.analog import AnalogValueObject
from bacpypes3.local.device import DeviceObject
from bacpypes3.basetypes import EngineeringUnits
from bacpypes3.pdu import Address

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [SERVER] %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

# ── device identity ────────────────────────────────────────────────────────────
DEVICE_ID   = 1001
DEVICE_NAME = "BACnet-Demo-Server"
VENDOR_ID   = 999          # custom / test vendor
ADDRESS     = "127.0.0.1"
PORT        = 47808


async def simulate_values(temp_obj: AnalogValueObject, humi_obj: AnalogValueObject):
    """Update presentValue every 5 s with realistic sine-wave variation."""
    start = time.time()
    while True:
        t = time.time() - start
        temp = round(20.0 + 5.0 * math.sin(t / 30), 2)   # 15–25 °C
        humi = round(50.0 + 15.0 * math.sin(t / 45 + 1), 2)  # 35–65 %RH

        temp_obj.presentValue = temp
        humi_obj.presentValue = humi

        log.info("Updated → Temperature=%.2f°C  Humidity=%.2f%%RH", temp, humi)
        await asyncio.sleep(5)


async def main(address: str, port: int):
    local_addr = Address(f"{address}:{port}")

    # ── device object ──────────────────────────────────────────────────────────
    device = DeviceObject(
        objectIdentifier=("device", DEVICE_ID),
        objectName=DEVICE_NAME,
        description="Demo BACnet server with temperature and humidity",
        vendorIdentifier=VENDOR_ID,
        segmentationSupported="noSegmentation",
        maxApduLengthAccepted=1024,
    )

    # ── BACnet object 1 – Temperature ──────────────────────────────────────────
    temperature = AnalogValueObject(
        objectIdentifier=("analogValue", 1),
        objectName="Temperature",
        presentValue=22.0,
        units=EngineeringUnits("degreesCelsius"),
        description="Room temperature sensor",
        covIncrement=0.5,
    )

    # ── BACnet object 2 – Humidity ─────────────────────────────────────────────
    humidity = AnalogValueObject(
        objectIdentifier=("analogValue", 2),
        objectName="Humidity",
        presentValue=50.0,
        units=EngineeringUnits("percentRelativeHumidity"),
        description="Room humidity sensor",
        covIncrement=1.0,
    )

    # ── application ────────────────────────────────────────────────────────────
    app = NormalApplication(device, local_addr)
    app.add_object(temperature)
    app.add_object(humidity)

    log.info("BACnet server started on %s  device-id=%d", local_addr, DEVICE_ID)
    log.info("  AV:1  Temperature (degreesCelsius)")
    log.info("  AV:2  Humidity    (percentRelativeHumidity)")

    await simulate_values(temperature, humidity)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BACnet demo server")
    parser.add_argument("--address", default=ADDRESS)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    asyncio.run(main(args.address, args.port))
