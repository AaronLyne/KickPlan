class AIError(Exception):
    """Raised when the AI can't make a plan (e.g. the AI service is down)."""


class PlanGenerator:
    """The AI component's interface.
    Takes in: session details + a list of drills. Gives back: a session plan."""

    def make_plan(self, details, drills):
        raise NotImplementedError("Each AI version must write its own make_plan")


class MockPlanGenerator(PlanGenerator):
    """A pretend AI for Deliverable 2. It follows fixed rules instead of
    calling a real AI, so the app can be built and tested without one.
    The real AI (D3) will be a new class with the same make_plan method."""

    def make_plan(self, details, drills):
        # Pick the first drill of each kind, in session order
        chosen = []
        for kind in ["warm-up", "skill", "game", "cool-down"]:
            for drill in drills:
                if drill["kind"] == kind:
                    chosen.append(drill)
                    break

        if not chosen:
            raise AIError("No drills to build a plan from")

        # Share the session time equally between the activities
        minutes_each = details["minutes"] // len(chosen)
        activities = []
        for drill in chosen:
            activities.append({"drill_id": drill["id"],
                               "name": drill["name"],
                               "minutes": minutes_each})

        # Any leftover minutes go to the last activity
        activities[-1]["minutes"] += details["minutes"] - minutes_each * len(chosen)

        return {"activities": activities, "made_by_ai": True}