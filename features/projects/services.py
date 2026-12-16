# Firebase is configured once in config/firebase.py - import from there, never initialise it here.
from config.firebase import get_db

def calculate_progress(amount_raised, goal_amount):
    """Calculate the project's funding percentage."""

    if goal_amount <= 0:
        return 0
    
    return round((amount_raised / goal_amount) * 100, 2)

def get_projects():
    """Retrieve all projects from Firestore."""

    db = get_db()

    documents = db.collection("projects").stream()

    projects = []

    for document in documents:
        project = document.to_dict()

        project["id"] = document.id

        amount_raised = project.get("amountRaised", 0)
        goal_amount = project.get("goalAmount", 0)

        project["progressPercent"] = calculate_progress(
            amount_raised,
            goal_amount,
        )

        projects.append(project)

    return projects
