# Authentication API

Base path: `/api/auth/`

Harambee uses custom JWT Bearer authentication. Tokens are signed with HS256 and expire after **7 days**.

## `POST /api/auth/signup`

Request:
```json
{ "name": "Jane Doe", "email": "jane@example.com", "password": "securepass123" }
```

Rules: name is required and non-blank; email must be valid and is trimmed/lowercased; password must be at least 8 characters.

Responses:
- `201`: `{ "token": "...", "user": { "id": "jane@example.com", "name": "Jane Doe", "email": "jane@example.com" } }`
- `400`: invalid JSON or validation error.
- `409`: email already exists.
- `500`: unexpected server error.

## `POST /api/auth/login`

Request:
```json
{ "email": "jane@example.com", "password": "securepass123" }
```

Responses: `200` session; `400` invalid JSON; `401` invalid email/password; `500` unexpected server error.

## Using the token

Protected requests must include:
```http
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json
```

Token claims include `sub`, `email`, `name`, `iat` and `exp`. Do not commit tokens or secrets to Git.
