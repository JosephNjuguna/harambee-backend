# Project Details API

Base path: `/api/project-detail/projects/{project_id}`

## `GET /api/project-detail/projects/{project_id}`

Public project detail response fields: `id`, `projectId`, `name`, `creator`, `creatorId`, `createdAt`, `category`, `status`, `location`, `deadline`, `imageUrl`, `amountRaised`, `goalAmount`, `pledgers`, `daysLeft`, `description`, `mission`.

Responses: `200` project; `404` project not found; `500` retrieval failure.

## `GET /api/project-detail/projects/{project_id}/comments`

Public endpoint. Returns a JSON array:
```json
[
  { "id": "comment-123", "name": "Jane Doe", "date": "18 Dec 2026", "message": "Keep up the good work!" }
]
```
Responses: `200` list; `404` project not found; `500` retrieval failure.

## `POST /api/project-detail/projects/{project_id}/comments`

Requires Bearer authentication.

Request:
```json
{ "text": "Keep up the good work!" }
```
Text must be a non-blank string and no longer than 2,000 characters.

Responses: `201` created comment; `400` invalid JSON/body/text; `401` authentication required; `404` project not found; `500` creation failure.

## `GET /api/project-detail/projects/{project_id}/pledgers`

Public endpoint. Returns:
```json
{
  "count": 1,
  "pledgers": [
    { "name": "Njeri", "amount": 500, "pledgedAt": "2026-12-18T10:00:00+00:00" }
  ]
}
```
Email, phone and M-Pesa receipt information are deliberately excluded.

Responses: `200` list; `404` project not found; `500` retrieval failure.
