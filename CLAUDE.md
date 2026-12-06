Keep everything as simple as possible.
- Python 3.11+, only aiohttp and aiomqtt. No other libraries without asking first.
- One file, one job. No classes or folders "for later".
- Vendor knowledge (Hoymiles, OpenDTU, MQTT topics) lives only in display/drivers/.
- Do only the current step. Never commit anything yourself.
- Incoming values are untrusted: validate them, otherwise discard.
- No passwords in code. Read settings from environment variables.
