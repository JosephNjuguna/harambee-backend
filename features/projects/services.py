from config.firebase import get_db

def calculate_amount_raised(pledgers):
    """Calculate the total amount contributed."""

    return sum(
        pledger.get("amount", 0)
        for pledger in pledgers
    )

def calculate_backers_count(pledgers):
    """Count unique backers."""

    unique_backers = {
        pledger["email"].strip().lower()
        for pledger in pledgers
        if pledger.get("email")
    }

    return len(unique_backers)

def calculate_progress(amount_raised, goal_amount):
    """Calculate the project's funding percentage."""

    if goal_amount <= 0:
        return 0
    
    return round((amount_raised / goal_amount) * 100, 2)

def get_projects():
    """Retrieve projects and calculate funding statistics."""

    db = get_db()

    documents = db.collection("projects").stream()

    projects = []

    for document in documents:
        project = document.to_dict()

        pledgers = project.get("pledgers", [])
        goal_amount = project.get("goalAmount", 0)

        amount_raised = calculate_amount_raised(pledgers)
        backers_count = calculate_backers_count(pledgers)

        progress_percent = calculate_progress(
            amount_raised,
            goal_amount,
        )

        project["id"] = document.id
        project["amountRaised"] = amount_raised
        project["backersCount"] = backers_count
        project["progressPercent"] = progress_percent

        projects.append(project)

    return projects
