from datetime import date, datetime, timezone


def format_date(value):
    """Convert Firestore dates and timestamps into readable strings."""

    if value is None:
        return ""

    if hasattr(value, "to_datetime"):
        value = value.to_datetime()

    if isinstance(value, (datetime, date)):
        return value.strftime("%d %b %Y")

    if hasattr(value, "strftime"):
        return value.strftime("%d %b %Y")

    return str(value)


def calculate_days_left(deadline):
    """Calculate the number of days remaining until a deadline."""

    if deadline is None:
        return None

    if hasattr(deadline, "to_datetime"):
        deadline = deadline.to_datetime()

    if isinstance(deadline, str):
        try:
            deadline = date.fromisoformat(deadline)
        except ValueError:
            try:
                deadline = datetime.fromisoformat(
                    deadline.replace("Z", "+00:00")
                )
            except ValueError:
                return None

    if isinstance(deadline, datetime):
        if deadline.tzinfo is not None:
            deadline = deadline.astimezone(timezone.utc).date()
        else:
            deadline = deadline.date()

    if isinstance(deadline, date):
        return max((deadline - date.today()).days, 0)

    return None


def get_pledgers_count(data):
    """Read the project's pledger count using available Firestore fields."""

    if data.get("pledgersCount") is not None:
        return data["pledgersCount"]

    if data.get("backersCount") is not None:
        return data["backersCount"]

    pledgers = data.get("pledgers", [])

    if isinstance(pledgers, list):
        return len(pledgers)

    return 0


def serialize_project(project_id, data):
    """Format a Firestore project document for the React frontend."""

    deadline = data.get("deadline")

    return {
        "id": project_id,
        "projectId": data.get("projectId", project_id),
        "name": data.get("name", ""),
        "creator": (
            data.get("creatorName")
            or data.get("creator")
            or "Community member"
        ),
        "creatorId": data.get("creatorId", ""),
        "createdAt": format_date(data.get("createdAt")),
        "category": data.get("category", "Community"),
        "status": data.get("status", "Active"),
        "location": data.get("location", ""),
        "deadline": format_date(deadline),
        "imageUrl": data.get("imageUrl", ""),
        "amountRaised": data.get("amountRaised", 0) or 0,
        "goalAmount": data.get("goalAmount", 0) or 0,
        "pledgers": get_pledgers_count(data),
        "daysLeft": calculate_days_left(deadline),
        "description": data.get("description", ""),
        "mission": data.get("mission", ""),
    }


def serialize_comment(comment_id, data):
    """Format a comment stored in a project's comments array."""

    return {
        "id": comment_id or data.get("id", ""),
        "name": (
            data.get("userName")
            or data.get("name")
            or "Community member"
        ),
        "date": format_date(data.get("createdAt")),
        "message": data.get("text", data.get("message", "")),
    }


def to_iso(value):
    """ISO-8601 string for Firestore timestamps/datetimes (None if missing)."""

    if value is None:
        return None

    if hasattr(value, "to_datetime"):
        value = value.to_datetime()

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return str(value)


def serialize_pledger(data):
    """Public view of one entry in a project's pledgers array.

    Only name, amount and date are exposed. Email, phone number and M-Pesa
    receipt stay on the server.
    """

    return {
        "name": (data.get("name") or "").strip() or "Anonymous",
        "amount": data.get("amount", 0) or 0,
        "pledgedAt": to_iso(data.get("pledgedAt")),
    }

