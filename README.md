# Document Expiry Reminder

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Track documents (name, type, expiry date, owner) and see them bucketed against a reference date (defaults to today): expired, expiring within 7 / 30 / 90 days, or OK.

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded. Documents live in the browser until you save a summary (saved locally under `data/items.json`).

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules

- Days-left = expiry date minus reference date. 0 means it expires today; negative means already expired.
- Buckets: expired (< 0), within 7 days (0–7), within 30 days (8–30), within 90 days (31–90), OK (> 90).
- Pure date arithmetic on the documents you entered — no renewal rule is invented; renewal deadlines are your own.