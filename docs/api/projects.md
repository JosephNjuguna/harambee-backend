# Projects API

## `GET /api/projects/projects`

Public endpoint; no authentication required. Returns a JSON array.

Example project:
```json
{
  "id": "project-123",
  "name": "Community Water Project",
  "description": "Clean water for the community.",
  "goalAmount": 500000,
  "amountRaised": 150000,
  "backersCount": 25,
  "deadline": "2027-06-30T00:00:00",
  "imageUrl": "https://example.com/water.jpg",
  "creatorId": "user-123",
  "creatorName": "Jane Doe",
  "status": "active",
  "createdAt": "2026-12-18T10:00:00",
  "progressPercent": 30
}
```

Email-like `creatorId` values are hidden (`null`) by the public serializer.

Errors: `500` returns `{ "error": "Unable to retrieve projects." }`.

Note: this endpoint currently uses `backersCount`; the project detail endpoint uses `pledgers` for its public count.
