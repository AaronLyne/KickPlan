# A safe plan that suits every age group from U7 to U12
READY_MADE = [
    {"drill_id": "D03", "name": "Gate passing"},
    {"drill_id": "D08", "name": "Small-sided game"},
    {"drill_id": "D10", "name": "Cool-down and chat"},
]


class FallbackPlan:
    """Gives a ready-made plan from the library when the AI fails.
    Takes in: session details. Gives back: a plan (not made by AI)."""

    def make_plan(self, details):
        minutes_each = details["minutes"] // len(READY_MADE)
        activities = []
        for drill in READY_MADE:
            activities.append({"drill_id": drill["drill_id"],
                               "name": drill["name"],
                               "minutes": minutes_each})
        activities[-1]["minutes"] += details["minutes"] - minutes_each * len(READY_MADE)
        return {"activities": activities, "made_by_ai": False}