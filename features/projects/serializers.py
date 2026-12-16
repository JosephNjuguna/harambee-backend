def serialize_datetime(value):
    """Convert Firestore timestamps to ISO format."""

    if value is None:
        return None

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value

def serialize_project(project):
    """Convert a project into a public API response."""

    creator_id = project.get("creatorId", "")

    # Do not expose email addresses as public identifiers.
    if not isinstance(creator_id, str) or "@" in creator_id:
        creator_id = None

    return {
        "id": project.get("id", ""),
        "name": project.get("name", ""),
        "description": project.get("description", ""),
        "goalAmount": project.get("goalAmount", 0),
        "amountRaised": project.get("amountRaised", 0),
        "backersCount": project.get("backersCount", 0),
        "deadline": serialize_datetime(project.get("deadline")),
        "imageUrl": project.get("imageUrl", ""),
        "creatorId": creator_id,
        "creatorName": project.get("creatorName", ""),
        "status": project.get("status", ""),
        "createdAt": serialize_datetime(project.get("createdAt")),
        "progressPercent": project.get("progressPercent", 0),
    }

def serialize_projects(projects):
    """Serialize a list of projects."""

    return [serialize_project(project) for project in projects]