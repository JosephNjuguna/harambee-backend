"""Seed fake projects into Firestore.

Run from the harambee-backend folder:

    python seed_data.py            # add/refresh the fake projects
    python seed_data.py --clear    # delete the fake projects again

Fake documents use fixed ids (seed-project-1, seed-project-2, ...), so running the
script twice overwrites them instead of creating duplicates, and --clear only removes
these documents - never real projects created through the API.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.firebase import get_db  # noqa: E402

PROJECTS_COLLECTION = "projects"
ID_PREFIX = "seed-project-"

# (name, description, goalAmount KES, amountRaised KES, backersCount, days until deadline)
PROJECTS = [
    ("Clean Water for Kitui Village",
     "Drill and install a borehole with a solar pump so 400 households get clean water close to home.",
     850000, 312000, 64, 45),
    ("Mama Mboga Cold Storage",
     "A shared solar-powered cold room for market women in Gikomba to keep vegetables fresh for longer.",
     450000, 120500, 28, 30),
    ("Nairobi Youth Coding Bootcamp",
     "Eight weeks of free coding classes and laptops for 30 young people from Mathare.",
     600000, 480000, 112, 21),
    ("Lake Naivasha Clean-Up Drive",
     "Boats, gloves and recycling bins to clear plastic from the lake shore and pay local collectors.",
     200000, 35000, 9, 60),
    ("Mobile Library for Turkana",
     "Convert a second-hand van into a travelling library serving six primary schools.",
     1200000, 90000, 17, 90),
    ("Solar Lights for Maasai Homesteads",
     "Affordable solar lamps so children can study after dark in off-grid homesteads near Narok.",
     300000, 275000, 80, 14),
    ("Kibera Community Football Pitch",
     "Level and fence a pitch, buy goalposts and kits, and train volunteer coaches for 150 young players.",
     500000, 150000, 41, 50),
    ("Mombasa Fishermen's Cooperative Boat",
     "A shared fibreglass fishing boat and cold box for a 12-member cooperative in Old Town.",
     750000, 410000, 55, 35),
    ("School Feeding Programme, Kakamega",
     "One hot meal a day for 250 pupils for a full school term.",
     400000, 60000, 22, 40),
    ("Eldoret Women's Dairy Cooperative",
     "Buy a milk cooler and pasteurizer so 40 farmers can sell directly to nearby towns.",
     950000, 205000, 37, 75),
]

CREATORS = [
    ("amina.wanjiru@example.com", "Amina Wanjiru"),
    ("brian.otieno@example.com", "Brian Otieno"),
    ("grace.mutua@example.com", "Grace Mutua"),
    ("kevin.kiprop@example.com", "Kevin Kiprop"),
]


COMMENT_TEXTS = [
    "This is exactly what our community needs. Pledged!",
    "Great initiative, please keep us updated on progress.",
    "Shared with my family and friends. Harambee!",
    "How will the funds be tracked? Would love a breakdown.",
    "Small contribution from me, wishing you the best.",
    "Proud to see this happening. God bless the team.",
    "Is there a way to support with materials instead of money?",
    "Just backed this, can't wait to see the first photos.",
]


def make_comments(project_index, project_id, now):
    """2-4 fake comments per project, oldest first."""
    count = 2 + project_index % 3
    comments = []
    for j in range(count):
        user_id, user_name = CREATORS[(project_index + j + 1) % len(CREATORS)]
        comments.append({
            "id": f"{project_id}-comment-{j + 1}",
            "userId": user_id,
            "userName": user_name,
            "text": COMMENT_TEXTS[(project_index + j) % len(COMMENT_TEXTS)],
            "createdAt": now - timedelta(days=count - j, hours=project_index),
        })
    return comments


FIRST_NAMES = ["Wanjiru", "Otieno", "Achieng", "Kamau", "Mutua", "Njeri", "Kiprop", "Akinyi",
               "Mwangi", "Chebet", "Odhiambo", "Wafula", "Naliaka", "Karanja", "Atieno", "Kiptoo"]
LAST_NAMES = ["Maina", "Ouma", "Kariuki", "Wekesa", "Mutiso", "Njoroge", "Rotich", "Omondi",
              "Waweru", "Cheruiyot", "Onyango", "Barasa"]
WEIGHTS = [0.4, 0.7, 1.0, 1.3, 1.6]


def make_pledgers(project_index, backers, raised, now):
    """`backers` fake pledgers whose amounts add up exactly to `raised` (KES)."""
    weights = [WEIGHTS[(project_index + k) % len(WEIGHTS)] for k in range(backers)]
    unit = raised / sum(weights)
    amounts = [max(50, int(round(w * unit / 10)) * 10) for w in weights]
    amounts[-1] = max(50, amounts[-1] + raised - sum(amounts))  # absorb rounding difference
    pledgers = []
    for k, amount in enumerate(amounts):
        first = FIRST_NAMES[(project_index * 3 + k) % len(FIRST_NAMES)]
        last = LAST_NAMES[(project_index + k * 5) % len(LAST_NAMES)]
        pledgers.append({
            "name": f"{first} {last}",
            "email": f"{first}.{last}{project_index}{k}@example.com".lower(),
            "phoneNumber": f"+254700{(project_index * 7919 + k * 104729) % 1000000:06d}",
            "amount": amount,
            "pledgedAt": now - timedelta(days=(k % 20) + 1, hours=k % 24),
        })
    return pledgers


def seed():
    db = get_db()
    now = datetime.now(timezone.utc)
    for i, (name, description, goal, raised, backers, days) in enumerate(PROJECTS, start=1):
        creator_id, creator_name = CREATORS[(i - 1) % len(CREATORS)]
        project_id = f"{ID_PREFIX}{i}"
        db.collection(PROJECTS_COLLECTION).document(project_id).set({
            "projectId": project_id,
            "name": name,
            "description": description,
            "goalAmount": goal,
            "deadline": now + timedelta(days=days),
            "imageUrl": f"https://picsum.photos/seed/harambee{i}/800/450",
            "creatorId": creator_id,
            "creatorName": creator_name,
            "amountRaised": raised,
            "backersCount": backers,
            "status": "active",
            "createdAt": now - timedelta(days=(i * 2) % 17 + 1),
            "comments": make_comments(i, project_id, now),
            "pledgers": make_pledgers(i, backers, raised, now),
        })
    print(f"Seeded {len(PROJECTS)} projects into '{PROJECTS_COLLECTION}'.")


def clear():
    db = get_db()
    for i in range(1, len(PROJECTS) + 1):
        db.collection(PROJECTS_COLLECTION).document(f"{ID_PREFIX}{i}").delete()
    print(f"Removed the {len(PROJECTS)} seeded projects.")


if __name__ == "__main__":
    clear() if "--clear" in sys.argv else seed()
