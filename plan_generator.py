import json

from google import genai
from google.genai import types
from safety_check import MAX_PLAYERS_PER_SIDE

class AIError(Exception):
    """Raised when a plan generator can't build a plan."""

class PlanGenerator:

    def make_plan(self, details, drills):
        raise NotImplementedError("Each AI version must write its own make_plan")

class MockPlanGenerator(PlanGenerator):

    def make_plan(self, details, drills):
        chosen = []
        for kind in ["warm-up", "skill", "game", "cool-down"]:
            for drill in drills:
                if drill["kind"] == kind:
                    chosen.append(drill)
                    break

        if not chosen:
            raise AIError("No drills to build a plan from")

        minutes_each = details["minutes"] // len(chosen)
        activities = []
        for drill in chosen:
            activities.append({"drill_id": drill["id"],
                               "name": drill["name"],
                               "minutes": minutes_each})

        activities[-1]["minutes"] += details["minutes"] - minutes_each * len(chosen)

        return {"activities": activities, "made_by_ai": True}

class GeminiPlanGenerator(PlanGenerator):
    """The real AI (D3). Sends the session details and ONLY the approved drills
    to Google Gemini, and asks for the plan back as JSON.
    Any problem (no key, no internet, too slow, a strange reply) becomes an
    AIError, so the app shows the ready-made plan instead of crashing."""

    def __init__(self, model="gemini-4-hydrogen", backup_model="gemini-3.5-flash-lite"):
        self.model = model                 # the main model
        self.backup_model = backup_model   # a smaller, less busy model, used if the main one fails

    def make_plan(self, details, drills):
        if not drills:
            raise AIError("No drills to build a plan from")
        try:
            return self.ask(self.model, details, drills)
        except AIError as error:
            print("Main AI model failed, trying the backup model:", error)
            return self.ask(self.backup_model, details, drills)

    def ask(self, model, details, drills):
        """Asks one Gemini model for a plan. Any problem becomes an AIError."""
        try:
            # Gives up after 20 seconds (20,000 milliseconds)
            client = genai.Client(http_options=types.HttpOptions(timeout=20000))
            reply = client.models.generate_content(
                model=model,
                contents=self.build_prompt(details, drills),
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            answer = json.loads(reply.text)

            activities = []
            for item in answer["activities"]:
                activities.append({"drill_id": str(item["drill_id"]),
                                   "name": str(item["name"]),
                                   "minutes": int(item["minutes"]),
                                   "players_per_side": item.get("players_per_side")})
        except Exception as error:
            raise AIError(f"{model} could not make a plan: {error}")

        return {"activities": activities, "made_by_ai": True, "model": model}

    def build_prompt(self, details, drills):
        drill_list = ""
        for drill in drills:
            drill_list += f"- {drill['id']}: {drill['name']} ({drill['kind']}, focus: {drill['focus']})\n"

        return (
            "You are helping a volunteer coach plan a youth football training session.\n"
            f"Age group: U{details['age']}. Players: {details['players']}. "
            f"Session length: {details['minutes']} minutes. Focus: {details['focus']}.\n"
            "Build the session ONLY from these approved drills, using their ids:\n"
            f"{drill_list}"
            "Order it: warm-up, skill drills, a game if one is listed, then cool-down.\n"
            "Use at least 3 different drills.\n"
            f"The minutes must add up to exactly {details['minutes']}.\n"
            "For a game, give players_per_side (the number of players on each team).\n"
            f"Games must be no bigger than {MAX_PLAYERS_PER_SIDE[details['age']]}v"
            f"{MAX_PLAYERS_PER_SIDE[details['age']]} for this age group (FAI guidance).\n"
            'Reply with JSON only, like: {"activities": [{"drill_id": "D01", '
            '"name": "Traffic lights", "minutes": 10, "players_per_side": null}]}'
        )