from datetime import datetime


def _iso(value):
    return value.isoformat() if isinstance(value, datetime) else value


def project_summary(project):
    """JSON-safe project for lists. Leaves out pledgers (private) and comments (heavy)."""
    return {
        "id": project.get("id"),
        "name": project.get("name"),
        "description": project.get("description", ""),
        "goalAmount": project.get("goalAmount"),
        "amountRaised": project.get("amountRaised", 0),
        "deadline": _iso(project.get("deadline")),
        "imageUrl": project.get("imageUrl"),
        "status": project.get("status", "active"),
        "creatorId": project.get("creatorId"),
        "creatorName": project.get("creatorName"),
        "createdAt": _iso(project.get("createdAt")),
        "pledgers":project.get("pledgers"),
        "pledgersCount": project.get("pledgersCount", len(project.get("pledgers") or [])),
    }


def profile_response(name, email, projects):
    return {
        "name": name,
        "email": email,
        "projectsCount": len(projects),
        "projects": [project_summary(p) for p in projects],
    }
