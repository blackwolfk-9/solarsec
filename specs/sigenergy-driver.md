# Spec: second driver for Sigenergy (Modbus TCP)

Status: not built. This spec is here to find out if our `Sample` interface really works for a second vendor.

## User story

As the owner of a Sigenergy system, I want to see my current power and today's yield on the local display, so that I do not need the vendor app and cloud for it.

## Why this one

Hoymiles pushes values to us over MQTT. Sigenergy is the opposite: nothing is sent, we have to ask the inverter over Modbus TCP. If `Sample` survives both, the interface is good. If we need to change `Sample`, we learn where it was Hoymiles-shaped without us noticing.

## Requirements (EARS)

1. The driver shall return a `Sample` from `read()`, with the same fields as the Hoymiles driver.
2. When `read()` is called, the driver shall ask the inverter for PV power and daily yield over Modbus TCP.
3. If a value is not a finite number or outside the allowed range, then the driver shall set this field to `None`.
4. If the inverter has not answered for 120 seconds, then the driver shall return a sample with `online=False`.
5. While the inverter reports standby, the driver shall return `asleep=True` and `pv_power_w=None`.
6. The driver shall only read. It shall never write a Modbus register.
7. Where `DRIVER=sigenergy` is set in the environment, the app shall use this driver instead of the Hoymiles one.

## How

- New file `display/drivers/sigenergy_modbus.py`. All Modbus and Sigenergy knowledge stays in there.
- `load()` in `display/drivers/__init__.py` picks the driver from an environment variable. Today it always returns the Hoymiles one. Since #16 this is the only place that has to change, `app.py` stays as it is.
- `model.py`, `web.py` and `index.html` must not change. This is the real test.
- Host and port of the inverter come from environment variables, like the MQTT settings.

## Open questions

- Register addresses: have to come from the official Sigenergy Modbus document. Not looked up yet, so none are written here.
- Modbus TCP has no login. Everyone in the same network can read, and also write. Requirement 6 covers our side, but not other devices in the network.
- We need a Modbus library. `CLAUDE.md` says only aiohttp and aiomqtt without asking, so this needs a group decision first.
- A Sigenergy system usually has a battery. `Sample` has no field for it. Do we leave it out or extend `Sample`?
