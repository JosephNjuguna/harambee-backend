# Profile API

All profile endpoints require `Authorization: Bearer YOUR_TOKEN`. Missing, invalid or expired tokens return `401` and a `WWW-Authenticate: Bearer realm="api"` header.

## `GET /api/profile/profile`

Returns the authenticated user's profile and created projects:
```json
{ "name": "Jane Doe", "email": "jane@example.com", "projectsCount": 1, "projects": [] }
```

## `GET /api/profile/pledges`

Returns profile information and projects the user has supported. Private pledger records are removed from project summaries.

## `POST /api/profile/createproject`

Request:
```json
{
  "name": "Community Water Project",
  "description": "Help bring clean water to our community.",
  "goalAmount": 500000,
  "deadline": "2027-06-30",
  "imageUrl": "https://example.com/water.jpg"
}
```

Validation: name required (3–80 characters); description optional (max 500); goalAmount positive whole number; deadline valid future date/datetime; imageUrl valid HTTP(S) URL (max 2,048 characters, no spaces).

Responses: `201` created; `400` invalid JSON or `{ "detail": "Validation failed.", "errors": { ... } }`; `401` unauthorized; `409` duplicate project (same name by the same creator, or same name, description and goalAmount as an existing project) with `{ "detail": "...", "errors": { "name": "..." } }`; `500` unexpected server error.
