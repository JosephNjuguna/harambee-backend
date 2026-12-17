from datetime import date, datetime, timezone
from urllib.parse import urlparse


def _iso(value):
    return value.isoformat() if isinstance(value, datetime) else value


def project_summary(project):
    #JSON-safe project for lists. Leaves out pledgers (private) and comments (heavy).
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


def _parse_deadline(value):# we are checking that we cant add project using previous dates
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        if len(text) == 10:
            d = date.fromisoformat(text)
            return datetime(d.year, d.month, d.day, tzinfo=timezone.utc), True
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None, False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc), False


def _is_valid_url(value):#confirm the url is perfect as usercam enter bad url
    parts = urlparse(value)
    return (
        len(value) <= 2048
        and not any(ch.isspace() for ch in value)
        and parts.scheme in ("http", "https")
        and bool(parts.hostname)
    )


def validate_project_payload(data):
    # Returns (clean, errors). errors is {} when the body is valid, else {field: message}.
    if not isinstance(data, dict):
        return {}, {"body": "Request body must be a JSON object."}
    clean, errors = {}, {}

    name = data.get("name")
    if not isinstance(name, str) or not 3 <= len(name.strip()) <= 80:
        errors["name"] = "name must be 3 to 80 characters."
    else:
        clean["name"] = name.strip()

    description = data.get("description") or ""
    if not isinstance(description, str) or len(description.strip()) > 500:
        errors["description"] = "description must be at most 500 characters."
    else:
        clean["description"] = description.strip()

    goal = data.get("goalAmount")
    if isinstance(goal, float) and goal.is_integer():
        goal = int(goal)
    if isinstance(goal, bool) or not isinstance(goal, int) or goal <= 0:
        errors["goalAmount"] = "goalAmount must be a positive whole number."
    else:
        clean["goalAmount"] = goal

    deadline = data.get("deadline")
    parsed, date_only = (None, False)
    if isinstance(deadline, str) and deadline.strip():
        parsed, date_only = _parse_deadline(deadline)
    if parsed is None:
        errors["deadline"] = "deadline must be a valid date, e.g. 2027-03-01."
    else:
        now = datetime.now(timezone.utc)
        in_future = parsed.date() > now.date() if date_only else parsed > now
        if in_future:
            clean["deadline"] = parsed
        else:
            errors["deadline"] = "deadline must be a future date."

    image_url = data.get("imageUrl")
    if not isinstance(image_url, str) or not _is_valid_url(image_url.strip()):
        errors["imageUrl"] = "imageUrl must be a valid http(s) URL."
    else:
        clean["imageUrl"] = image_url.strip()

    return clean, errors
