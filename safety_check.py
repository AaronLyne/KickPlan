class SafetyCheck:
    """Checks a plan before the coach sees it.
    Takes in: a plan, the session details and the approved drills.
    Gives back: a list of problems (an empty list means the plan passed)."""

    def check(self, plan, details, approved_drills):
        problems = []

        if not plan["activities"]:
            problems.append("The plan has no activities.")

        total = sum(activity["minutes"] for activity in plan["activities"])
        if total != details["minutes"]:
            problems.append(f"The plan lasts {total} minutes, not {details['minutes']}.")

        # Make a quick lookup: drill ID -> drill
        approved = {}
        for drill in approved_drills:
            approved[drill["id"]] = drill

        for activity in plan["activities"]:
            drill = approved.get(activity["drill_id"])
            if drill is None:
                problems.append(f"{activity['drill_id']} is not an approved drill.")
            elif not drill["min_age"] <= details["age"] <= drill["max_age"]:
                problems.append(f"{drill['name']} is not suitable for this age group.")

        return problems