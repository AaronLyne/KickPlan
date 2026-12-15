from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from drill_library import DrillLibrary
from drill_retriever import DrillRetriever
from plan_generator import GeminiPlanGenerator
from safety_check import SafetyCheck
from fallback import FallbackPlan
from plan_store import PlanStore
from identity import DemoIdentity
from session_planning import SessionPlanning

# Connect the components together.
# The real AI (D3). To go back to the pretend AI, use MockPlanGenerator() instead:
ai = GeminiPlanGenerator()

planner = SessionPlanning(DrillRetriever(DrillLibrary()), ai, SafetyCheck(),
                          FallbackPlan(), PlanStore())
identity = DemoIdentity()
app = FastAPI()

FORM = """
<h1>Tonight's Session</h1>
<p>Logged in as: {coach}</p>
<p style="color:red">{error}</p>
<form method="post" action="/plans">
  <p>Age group:
    <select name="age">
      <option value="7">U7</option><option value="8">U8</option>
      <option value="9">U9</option><option value="10" selected>U10</option>
      <option value="11">U11</option><option value="12">U12</option>
    </select></p>
  <p>Players: <input type="number" name="players" value="14" min="2" max="30"></p>
  <p>Minutes: <input type="number" name="minutes" value="60" min="15" max="120"></p>
  <p>Equipment:
    <label><input type="checkbox" name="equipment" value="cones" checked> Cones</label>
    <label><input type="checkbox" name="equipment" value="bibs" checked> Bibs</label>
    <label><input type="checkbox" name="equipment" value="balls" checked> Balls</label>
    <label><input type="checkbox" name="equipment" value="goals" checked> Goals</label></p>
  <p>Focus:
    <select name="focus">
      <option>passing</option><option>dribbling</option><option>shooting</option>
    </select></p>
  <p>Extra notes (optional): <input name="notes" maxlength="100"></p>
  <p><small>Never enter player names or contact details.</small></p>
  <button type="submit">Create Plan</button>
</form>
"""


def has_personal_info(text):
    """A simple check for risk R1: blocks email addresses and phone numbers."""
    digits = sum(1 for character in text if character.isdigit())
    return "@" in text or digits >= 7


@app.get("/", response_class=HTMLResponse)
def home():
    return FORM.format(coach=identity.current_coach(), error="")


@app.post("/plans")
def create_plan(age: int = Form(), players: int = Form(), minutes: int = Form(),
                focus: str = Form(), equipment: list[str] = Form([]), notes: str = Form("")):
    if has_personal_info(notes):
        message = "Please don't enter email addresses or phone numbers."
        return HTMLResponse(FORM.format(coach=identity.current_coach(), error=message))

    details = {"age": age, "players": players, "minutes": minutes,
               "equipment": equipment, "focus": focus}
    plan_id = planner.request_plan(details)
    return RedirectResponse(f"/plans/{plan_id}", status_code=303)


@app.get("/plans/{plan_id}", response_class=HTMLResponse)
def show_plan(plan_id: int):
    plan = planner.get_plan(plan_id)
    if plan is None:
        return HTMLResponse("<p>Plan not found.</p>", status_code=404)

    if plan["made_by_ai"]:
        label = "AI-generated: check before use. Safety check passed."
    else:
        label = "We couldn't build a custom plan, so here's a ready-made one."
        label += f"<br><small>Why: {plan.get('reason', '')}</small>"

    rows = ""
    for activity in plan["activities"]:
        rows += f"<li>{activity['minutes']} min: {activity['name']} (drill {activity['drill_id']})</li>"

    return f"<h1>Your Plan</h1><p><b>{label}</b></p><ul>{rows}</ul><a href='/'>Plan another session</a>"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app)