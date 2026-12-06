import asyncio
import logging
import os

from display.drivers.hoymiles_mqtt import HoymilesMqtt


async def main():
    driver = HoymilesMqtt(
        host=os.environ["MQTT_HOST"],
        port=int(os.environ.get("MQTT_PORT", "1883")),
        base_topic=os.environ["MQTT_BASE_TOPIC"],
        user=os.environ.get("MQTT_USER"),
        password=os.environ.get("MQTT_PASSWORD"),
    )
    task = asyncio.create_task(driver.run())
    try:
        while True:
            print(await driver.read())
            await asyncio.sleep(1)
    finally:
        task.cancel()


logging.basicConfig(level=logging.INFO)
asyncio.run(main())
