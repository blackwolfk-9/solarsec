import asyncio
import logging
import os

# "from display import web", not "import web": plain "web" could be
# confused with aiohttp's own web module.
from display import drivers, web


async def main():
    # Which vendor we talk to is decided in display/drivers/, not here.
    # This file only knows that a driver has run() and read().
    driver = drivers.load(os.environ)
    # NEW: start the web server (127.0.0.1:8080). It keeps running in the
    # background; "app" holds the connected browsers, "runner" is for cleanup.
    app, runner = await web.start()
    # Start the driver loop in the background.
async def main(demo=False):
    # Settings come from environment variables, never from the code.
    driver = HoymilesMqtt(
        host=os.environ["MQTT_HOST"],
        port=int(os.environ.get("MQTT_PORT", "1883")),
        base_topic=os.environ["MQTT_BASE_TOPIC"],
        user=os.environ.get("MQTT_USER"),
        password=os.environ.get("MQTT_PASSWORD"),
    )
    # NEW: start the web server (127.0.0.1:8080). It keeps running in the
    # background; "app" holds the connected browsers, "runner" is for cleanup.
    app, runner = await web.start(demo=demo)
    # Start the MQTT loop in the background.
    task = asyncio.create_task(driver.run())
    try:
        # Once per second: read the latest sample, print it, and
        # NEW: push it to every connected browser.
        while True:
            sample = await driver.read()
            print(sample)
            await web.broadcast(app, sample)
            await asyncio.sleep(1)
    finally:
        # On exit (Ctrl+C), stop the background task and the web server.
        task.cancel()
        await runner.cleanup()


# Only start when run directly (python -m display.app), not on import.
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())