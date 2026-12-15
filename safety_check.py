# Most players on each team in a game, by age (FAI Player Development Plan, 2015)
MAX_PLAYERS_PER_SIDE = {7: 4, 8: 5, 9: 5, 10: 7, 11: 7, 12: 9}


class SafetyCheck:
    """Checks a plan before the coach sees it.
    Takes in: a plan, the session details and the approved drills.
    Gives back: a list of problems (an empty list means the plan passed)."""

    def check(self, plan, details, approved_drills):
        problems = []

        # A real session needs a few different parts, not one long drill
        if len(plan["activities"]) < 3:
            problems.append("The plan needs at least 3 activities.")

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

            # Game size must follow the FAI format for the age group
            per_side = activity.get("players_per_side")
            biggest = MAX_PLAYERS_PER_SIDE[details["age"]]
            if per_side and per_side > biggest:
                problems.append(f"{activity['name']} is {per_side}v{per_side}, but "
                                f"U{details['age']} games should be at most {biggest}v{biggest}.")

        return problems