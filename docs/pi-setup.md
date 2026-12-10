# Raspberry Pi setup notes

Work in progress. Commands marked "to verify" have not been tested on the device yet.
No passwords, SSIDs or IP addresses belong in this file.

## Hardware

- Raspberry Pi 4
- Waveshare 7inch DSI LCD (C)
- OS: Raspberry Pi OS (64-bit) with desktop (not Lite), written with Raspberry Pi Imager

## 1. Flash the OS (done at home)

Raspberry Pi Imager settings:

- Model: Raspberry Pi 4
- OS: Raspberry Pi OS (64-bit), desktop version
- Customisation: hostname, locale, user account, Wi-Fi (home network for now), SSH enabled
- Raspberry Pi Connect: off (SSH is enough for now)

After the first boot, check the connection from the laptop:

```bash
ssh <user>@<hostname>.local
cat /etc/os-release     # note the OS version, paths in later steps depend on it
python3 --version       # must be 3.11 or higher
```

Status: done. The Pi boots, joins the home Wi-Fi and accepts SSH.

- OS: Debian GNU/Linux 13 (trixie), 13.8
- Python: 3.13.5 (meets the 3.11+ requirement)

## 2. Display (not done yet, to verify)

Power the Pi off before connecting the display cable.
The wiki has sections per OS version; check which one applies to Debian 13 (trixie).

Follow the Waveshare wiki for the 7inch DSI LCD (C):
https://waveshare.com/wiki/7inch_DSI_LCD_(C)

Lines added to `/boot/firmware/config.txt`: _(fill in after trying)_

## 3. Get the project (not done yet, to verify)

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/blackwolfk-9/solarsec.git
cd solarsec
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest      # expect 16 passed
```

## 4. Test the page on the display (not done yet, to verify)

Without a broker the page loads but shows no numbers (state "Live").

```bash
MQTT_HOST=localhost MQTT_BASE_TOPIC=test .venv/bin/python -m display.app
chromium --kiosk http://127.0.0.1:8080     # may be chromium-browser on older OS versions
```

Leave kiosk mode with Alt+F4.

## 5. Autostart (not done yet)

- systemd service `solarsec.service` running `python -m display.app`
- Settings in an env file outside the repo (`MQTT_HOST`, `MQTT_BASE_TOPIC`, `MQTT_USER`, `MQTT_PASSWORD`)
- Chromium kiosk started by the desktop session autostart

## 6. Only possible on site (not done yet)

- Record the real MQTT messages (step 1 of the build plan)
- Network: check how the Pi gets on the university network and whether devices can reach each other there
- Broker: use the existing one, or run Mosquitto on the Pi (agree with whoever looks after OpenDTU)
- Final check: after a power cycle the display shows real values on its own

## Expo mode (fake data)

For the expo, the display can run without the real inverter. A fake OpenDTU sends the same MQTT messages to a local broker, and the normal driver and page read them unchanged. The fake values use their own topic (`fake`), so they never mix with real OpenDTU data.

Needs Mosquitto as a local broker (one time):

```bash
sudo apt install -y mosquitto     # Pi; on a Mac: brew install mosquitto && brew services start mosquitto
```

Start (one command). Port 8080 must be free, so stop the normal display first if it runs as a service (`sudo systemctl stop solarsec`, once step 5 exists):

```bash
.venv/bin/python -m display.expo
```

- In expo mode the page shows a yellow bar "Demo data, not a real system", so nobody takes the numbers for real ones.
- The fake day is a sunny summer day (sunrise 6:00, sunset 20:00, peak about 780 W at 13:00), with occasional cloud dips.
- `FAKE_SPEED=60 .venv/bin/python -m display.expo` runs one day in 24 minutes, so visitors see the curve and the night ("System asleep"). The maximum is 3600 (one day in 24 seconds).
- If the broker is not running at start, the page shows "Offline" and the log says "is Mosquitto running?". If it stops later, the page keeps the last values for up to 2 minutes before it says "Offline" (same as with the real inverter). Once the broker runs again, values come back without a restart.

## Next steps

1. Clone the repo on the Pi, install requirements, run the tests (step 3 above)
2. Connect and configure the display (step 2)
3. Test the page in Chromium kiosk mode (step 4)
4. Autostart (step 5)

## Problems and fixes

_(add as they come up)_
