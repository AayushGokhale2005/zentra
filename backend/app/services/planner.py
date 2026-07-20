from datetime import date

from app.models import JobProfile

CURRICULUM = [
    ("Arrays & Strings", "Build pattern fluency with two pointers and frequency counting."),
    ("Hash Maps", "Turn lookup-heavy problems into linear solutions."),
    ("Sliding Window", "Recognize and implement fixed and dynamic window patterns."),
    ("Binary Search", "Search monotonic answer spaces with confidence."),
    ("Trees & Graphs", "Traverse, model, and reason about connected structures."),
    ("Dynamic Programming", "Derive state transitions from brute-force recurrences."),
]


def plan_for(profile: JobProfile, daily_minutes: int) -> tuple[str, int, list[dict[str, object]]]:
    days = max(0, (profile.interview_date - date.today()).days)
    if days <= 1:
        strategy, readiness, chosen = "blitz", 58, CURRICULUM[:3]
    elif days <= 7:
        strategy, readiness, chosen = "focused", 67, CURRICULUM[:5]
    else:
        strategy, readiness, chosen = "curriculum", 72, CURRICULUM
    nodes = [
        {"topic": topic, "objective": objective, "position": index, "estimated_minutes": daily_minutes,
         "status": "active" if index == 0 else "locked"}
        for index, (topic, objective) in enumerate(chosen)
    ]
    return strategy, readiness, nodes
