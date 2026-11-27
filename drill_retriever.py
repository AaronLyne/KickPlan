class DrillRetriever:
    """Finds drills that match tonight's session details."""

    def __init__(self, library):
        self.library = library

    def find(self, details):
        matching = []
        for drill in self.library.all_drills():
            right_age = drill["min_age"] <= details["age"] <= drill["max_age"]
            have_kit = all(item in details["equipment"] for item in drill["equipment"])
            if right_age and have_kit:
                matching.append(drill)

        # Drills that match the coach's focus go first
        focus_drills = [d for d in matching if d["focus"] == details["focus"]]
        other_drills = [d for d in matching if d["focus"] != details["focus"]]
        return focus_drills + other_drills