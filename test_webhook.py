import hashlib
import hmac
import json
import urllib.request

secret = "YOUR_PAYSTACK_SECRET_KEY"
payload = {
    "event": "charge.success",
    "data": {
        "reference": "pledge_98aca39ee0be",
        "amount": 100000,
        "status": "success",
    },
}
body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
sig = hmac.new(secret.encode("utf-8"), body, hashlib.sha512).hexdigest()

req = urllib.request.Request(
    "http://127.0.0.1:8000/webhooks/paystack",
    data=body,
    headers={
        "Content-Type": "application/json",
        "x-paystack-signature": sig,
    },
    method="POST",
)
with urllib.request.urlopen(req) as resp:
    print(resp.status, resp.read().decode())
