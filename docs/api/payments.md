# Payments API — M-Pesa Daraja

Amounts are in Kenyan shillings (KES). `MPESA_ENV` selects sandbox by default or production when configured accordingly.

## `POST /api/payments/initiate`

Requires Bearer authentication.

Request:
```json
{ "project_id": "project-123", "amount": 500, "phone": "0712345678" }
```
`projectId` is also accepted. Phone is normalized to `254XXXXXXXXX`; amount must be greater than zero.

Success (`201`):
```json
{
  "status": "pending",
  "reference": "pledge_a1b2c3d4e5f6",
  "phone": "254712345678",
  "message": "STK prompt message",
  "mpesa_dispatched": true,
  "reason": null
}
```
The pledge is saved as `pending` even if Daraja dispatch fails. Check `mpesa_dispatched` and `reason`; `201` does not guarantee the STK prompt was dispatched.

Errors: `400` invalid JSON or invalid project ID/amount/phone; `401` unauthorized.

## `GET /api/payments/pledges/{reference}/status`

Currently public; no authentication check is performed.

Returns:
```json
{ "reference": "pledge_a1b2c3d4e5f6", "status": "pending", "project_id": "project-123", "amount": 500 }
```
Errors: `400` missing reference; `404` pledge not found.

## `GET /api/payments/pledges/{reference}/query`

Currently public. Queries Daraja using the stored CheckoutRequestID.

Returns:
```json
{
  "reference": "pledge_a1b2c3d4e5f6",
  "stored_status": "pending",
  "checkout_request_id": "ws_CO_...",
  "daraja_query_result": {}
}
```
Errors: `400` missing reference or no CheckoutRequestID stored; `404` pledge not found. Daraja errors may appear inside `daraja_query_result`.

## `POST /api/payments/webhooks/payments`

Public Daraja callback. It expects `Body.stkCallback.CheckoutRequestID`, `ResultCode` and `ResultDesc`.

Successful callbacks mark the pledge `success` and update project totals and pledger records. Duplicate success callbacks are handled. Terminal failure codes mark a pledge `failed`; ambiguous callback results leave it `pending` for later checking.

Responses: `200` processed/ignored; `400` invalid JSON or missing CheckoutRequestID.

## Production security review

Before production:
1. Restrict status/query access using an appropriate authorization policy.
2. Verify callback authenticity and apply appropriate network controls; do not trust arbitrary public callback JSON.
3. Avoid logging phone numbers and sensitive payment data.
4. Ensure the production callback URL is HTTPS and correctly configured.
