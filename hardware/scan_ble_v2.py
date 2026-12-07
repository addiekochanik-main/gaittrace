import asyncio
from bleak import BleakScanner


async def main():
    print("Scanning for Bluetooth LE devices...")

    devices = await BleakScanner.discover(
        timeout=10.0,
        return_adv=True
    )

    found = False

    for device, advertisement in devices.values():
        name = advertisement.local_name or device.name

        if name == "GaitTrace-V2":
            found = True

            print("\nGaitTrace V2 detected!")
            print(f"Name: {name}")
            print(f"Address: {device.address}")
            print(f"RSSI: {advertisement.rssi} dBm")
            print(f"Services: {advertisement.service_uuids}")

    if not found:
        print("GaitTrace V2 was not found.")


asyncio.run(main())