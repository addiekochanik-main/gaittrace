import asyncio
from bleak import BleakScanner, BleakClient

DEVICE_NAME = "GaitTrace-V2"

TX_UUID = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"


def notification_handler(sender, data):
    message = data.decode("utf-8", errors="replace")
    print(message, end="", flush=True)


async def main():
    print("Searching for GaitTrace V2...")

    device = await BleakScanner.find_device_by_filter(
        lambda d, adv: (
            adv.local_name or d.name
        ) == DEVICE_NAME,
        timeout=15.0
    )

    if device is None:
        print("GaitTrace V2 not found.")
        return

    print("Device found. Connecting...")

    async with BleakClient(device) as client:
        print(f"Connected: {client.is_connected}")

        await client.start_notify(
            TX_UUID, notification_handler
        )

        print("Receiving wireless messages...\n")

        await asyncio.sleep(15)

        await client.stop_notify(TX_UUID)

    print("\nTest complete. Disconnected.")


asyncio.run(main())