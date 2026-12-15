import json


class DrillLibrary:

    def __init__(self, filename="drills.json"):
        with open(filename) as file:
            self.drills = json.load(file)

    def all_drills(self):
        return self.drills

    def get(self, drill_id):
        for drill in self.drills:
            if drill["id"] == drill_id:
                return drill
        return None