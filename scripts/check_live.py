"""Check the deployed app: LIVE_URL=https://... python scripts/check_live.py

The right passcode is read from APP_PASSCODE in .env and is never printed. Without it, only the closed door is checked.
"""

import os
import sys

import httpx
from dotenv import dotenv_values

url = os.environ.get("LIVE_URL", "").rstrip("/")
if not url.startswith("https://"):
    sys.exit("Set LIVE_URL to the https address of the deployed app")

failed = False


def check(name, ok):
    global failed
    failed |= not ok
    print("ok  " if ok else "FAIL", name)


with httpx.Client(base_url=url, timeout=30) as client:
    page = client.get("/")
    check("the page opens", page.status_code == 200 and '<div id="root">' in page.text)
    check("the API is closed without the passcode", client.get("/api/session").status_code == 401)
    wrong = client.post("/api/login", json={"passcode": "not-the-passcode"})
    check(
        "a wrong passcode says only 'Wrong passcode'",
        wrong.status_code == 401 and wrong.json() == {"detail": "Wrong passcode"},
    )
    passcode = dotenv_values(".env").get("APP_PASSCODE")
    if passcode:
        right = client.post("/api/login", json={"passcode": passcode})
        check("the right passcode opens the app", client.get("/api/session").status_code == 200)
        check("the cookie is https only", "Secure" in right.headers.get("set-cookie", ""))
    else:
        print("NOT CHECKED: the right passcode (no APP_PASSCODE in .env)")

sys.exit(failed)
