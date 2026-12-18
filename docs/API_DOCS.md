# Harambee Backend — API Endpoint Documentation

- **Base URL (Local):** `http://127.0.0.1:8000`
- **Base URL (Production):** `https://harambee-backend.vercel.app`
- **Frontend Demo:** `https://harambee-frontend-sage.vercel.app`
- **OpenAPI / Swagger Spec:** `docs/openapi.json`
- **Database ERD:** `docs/erd.png`

## Authentication

- `POST /api/auth/signup` — Register a new user account.
- `POST /api/auth/login` — Authenticate a user and return session/token credentials.

## Projects

- `GET /api/projects` — List available Harambee projects.

## Project Detail

- `GET /api/project-detail/projects/<project_id>` — Fetch details for a single project.
- `GET /api/project-detail/projects/<project_id>/comments` — List comments for a project.
- `POST /api/project-detail/projects/<project_id>/comments` — Add a comment to a project.

## Profile

- `GET /api/profile/profile` — Fetch current user profile data.
- `GET /api/profile/pledges` — Fetch projects pledged/supported by the user.
- `POST /api/profile/createproject` — Create a new fundraising project.
  ```json
  {
    "title": "Community Borehole",
    "description": "Solar-powered borehole providing clean water...",
    "target_amount": 5000,
    "deadline": "2027-03-01",
    "image_url": "https://example.com/borehole.jpg"
  }
  ```
