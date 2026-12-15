class PlanStore:

    def __init__(self):
        self.plans = {}

    def save(self, plan):
        plan_id = len(self.plans) + 1
        self.plans[plan_id] = plan
        return plan_id

    def get(self, plan_id):
        return self.plans.get(plan_id)