from plan_generator import AIError


class SessionPlanning:
    """Runs the steps to make a plan, in order.
    Takes in: session details. Gives back: the saved plan's number.
    In the target design this runs in a background worker with a job queue.
    In the prototype it's a normal function call (see deviation log)."""

    def __init__(self, retriever, ai, safety_check, fallback, store):
        self.retriever = retriever
        self.ai = ai
        self.safety_check = safety_check
        self.fallback = fallback
        self.store = store

    def request_plan(self, details):
        drills = self.retriever.find(details)
        reason = ""

        for attempt in range(2):   # give the AI two tries before using the ready-made plan
            try:
                plan = self.ai.make_plan(details, drills)
            except AIError as error:
                print("AI error:", error)   # simple monitoring: shows in the terminal
                reason = "The AI service isn't available right now."
                break   # trying again straight away won't help

            problems = self.safety_check.check(plan, details, drills)
            if not problems:
                return self.store.save(plan)
            print("Safety check problems:", problems)
            reason = "The AI's plan didn't pass the safety check: " + " ".join(problems)

        plan = self.fallback.make_plan(details)
        plan["reason"] = reason
        return self.store.save(plan)

    def get_plan(self, plan_id):
        return self.store.get(plan_id)