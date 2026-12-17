
import os
import argparse
from datetime import datetime, timedelta, timezone

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from config.firebase import get_db


PROJECTS = [
    {
        "projectId": "demo-project-1",
        "name": "Community Library Van",
        "description": "A mobile library bringing books to local communities.",
        "creatorName": "Amina N.",
        "goalAmount": 100000,
        "amountRaised": 62000,
        "daysLeft": 12,
    },
    {
        "projectId": "demo-project-2",
        "name": "Short Film: Nairobi Nights",
        "description": "An independent short film about life in Nairobi.",
        "creatorName": "Kevin O.",
        "goalAmount": 200000,
        "amountRaised": 70000,
        "daysLeft": 24,
    },
    {
        "projectId": "demo-project-3",
        "name": "Solar Dryer for Farmers",
        "description": "A solar-powered dryer to help farmers preserve produce.",
        "creatorName": "Grace M.",
        "goalAmount": 50000,
        "amountRaised": 44000,
        "daysLeft": 3,
    },
    {
        "projectId": "demo-project-4",
        "name": "Kids Coding Club",
        "description": "Teaching children programming and technology skills.",
        "creatorName": "Brian K.",
        "goalAmount": 50000,
        "amountRaised": 10000,
        "daysLeft": 30,
    },
    {
        "projectId": "demo-project-5",
        "name": "Handmade Sandals Startup",
        "description": "Supporting a local handmade footwear business.",
        "creatorName": "Faith N.",
        "goalAmount": 150000,
        "amountRaised": 76500,
        "daysLeft": 18,
    },
    {
        "projectId": "demo-project-6",
        "name": "Debut Album: Mtaani",
        "description": "Funding the production of an independent music album.",
        "creatorName": "Otieno J.",
        "goalAmount": 150000,
        "amountRaised": 111000,
        "daysLeft": 9,
    },
]


def create_pledgers(project_id, total_amount, now):
    """Generate fictional pledgers for development testing."""

    backers_count = 10
    amount, remainder = divmod(total_amount, backers_count)

    return [
        {
            "name": f"Demo Backer {i + 1}",
            "email": f"{project_id}-backer-{i + 1}@example.com",
            "phoneNumber": "",
            "amount": amount + (1 if i < remainder else 0),
            "pledgedAt": now,
        }
        for i in range(backers_count)
    ]


def seed_projects(expected_project, apply=False):
    db = get_db()

    if db.project != expected_project:
        raise RuntimeError("Firebase project ID does not match.")

    print(f"Firebase project: {db.project}")
    print("Mode:", "WRITE" if apply else "DRY RUN")

    now = datetime.now(timezone.utc)
    created = 0
    skipped = 0

    for index, project in enumerate(PROJECTS, start=1):
        project_id = project["projectId"]

        document = db.collection("projects").document(project_id)

        if document.get().exists:
            print(f"Skipped: {project['name']}")
            skipped += 1
            continue

        pledgers = create_pledgers(
            project_id,
            project["amountRaised"],
            now,
        )

        project_data = {
            "projectId": project_id,
            "name": project["name"],
            "description": project["description"],
            "creatorId": f"demo-creator-{index}",
            "creatorName": project["creatorName"],
            "goalAmount": project["goalAmount"],
            "amountRaised": sum(p["amount"] for p in pledgers),
            "backersCount": len({p["email"] for p in pledgers}),
            "deadline": now + timedelta(days=project["daysLeft"]),
            "imageUrl": f"https://picsum.photos/seed/{project_id}/800/450",
            "status": "active",
            "createdAt": now,
            "pledgers": pledgers,
            "comments": [],
        }

        if apply:
            document.create(project_data)
            print(f"Created: {project['name']}")
        else:
            print(f"Would create: {project['name']}")

        created += 1

    print("\nSeed operation completed.")
    print(f"{'Created' if apply else 'Would create'}: {created}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    seed_projects(args.project_id, args.apply)
