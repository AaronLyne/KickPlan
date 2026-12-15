from html import escape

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

library = DrillLibrary()
planner = SessionPlanning(DrillRetriever(library), ai, SafetyCheck(),
                          FallbackPlan(), PlanStore())
identity = DemoIdentity()
app = FastAPI()

# How every page looks. Kept in one place so all pages match.
STYLE = """
<style>
  body { margin: 0; font-family: "Segoe UI", Arial, sans-serif; background: #f3f6f4; color: #1d2b22; }
  header { background: #1b7a43; color: white; padding: 14px 20px; }
  header h1 { margin: 0; font-size: 22px; }
  header p { margin: 2px 0 0; font-size: 13px; opacity: 0.85; }
  main { max-width: 560px; margin: 24px auto; padding: 0 16px; }
  .card { background: white; border-radius: 12px; padding: 20px 24px;
          box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
  h2 { margin-top: 0; }
  label.field { display: block; font-weight: 600; margin: 14px 0 6px; }
  select, input[type=number], input[type=text] { width: 100%; padding: 10px; font-size: 16px;
          border: 1px solid #c9d3cc; border-radius: 8px; box-sizing: border-box; background: white; }
  .row { display: flex; gap: 12px; }
  .row > div { flex: 1; }
  .kit label { display: inline-block; margin: 4px 8px 4px 0; padding: 6px 12px;
               border: 1px solid #c9d3cc; border-radius: 20px; }
  button, .button { display: inline-block; margin-top: 20px; padding: 12px 20px; font-size: 16px;
          background: #1b7a43; color: white; border: none; border-radius: 8px;
          text-decoration: none; cursor: pointer; }
  .button.light { background: white; color: #1b7a43; border: 1px solid #1b7a43; }
  .error { background: #fdecea; color: #a1261b; padding: 10px; border-radius: 8px; }
  .hint { color: #5f6f64; font-size: 13px; }
  .banner { padding: 12px 14px; border-radius: 8px; margin-bottom: 16px; }
  .banner.ai { background: #e6f4ea; border-left: 5px solid #1b7a43; }
  .banner.ready { background: #fff4e0; border-left: 5px solid #e0a100; }
  .activity { display: flex; align-items: center; gap: 14px; padding: 12px 0;
              border-bottom: 1px solid #eef1ef; }
  .minutes { min-width: 56px; text-align: center; background: #1b7a43; color: white;
             border-radius: 8px; padding: 8px 4px; font-weight: 700; }
  .tag { font-size: 12px; background: #eef1ef; border-radius: 10px; padding: 2px 8px; margin-right: 4px; }
  .total { text-align: right; font-weight: 600; margin-top: 12px; }
</style>
"""


def page(body):
    """Wraps a page's content with the KickPlan header and style."""
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>KickPlan</title>{STYLE}</head><body>"
            f"<header><h1>&#9917; KickPlan</h1><p>Training sessions for grassroots coaches</p></header>"
            f"<main>{body}</main></body></html>")


FORM = """
<div class="card">
<h2>Tonight's Session</h2>
<p class="hint">Logged in as: {coach}</p>
{error}
<form method="post" action="/plans">
  <div class="row">
    <div><label class="field">Age group</label>
      <select name="age">
        <option value="7">U7</option><option value="8">U8</option>
        <option value="9">U9</option><option value="10" selected>U10</option>
        <option value="11">U11</option><option value="12">U12</option>
      </select></div>
    <div><label class="field">Focus</label>
      <select name="focus">
        <option>passing</option><option>dribbling</option><option>shooting</option>
                <option value="mix of passing, dribbling and shooting">a mix of all three</option>
      </select></div>
  </div>
  <div class="row">
    <div><label class="field">Players</label>
      <input type="number" name="players" value="14" min="2" max="30"></div>
    <div><label class="field">Minutes</label>
      <input type="number" name="minutes" value="60" min="15" max="120"></div>
  </div>
  <label class="field">Equipment you have</label>
  <div class="kit">
    <label><input type="checkbox" name="equipment" value="cones" checked> Cones</label>
    <label><input type="checkbox" name="equipment" value="bibs" checked> Bibs</label>
    <label><input type="checkbox" name="equipment" value="balls" checked> Balls</label>
    <label><input type="checkbox" name="equipment" value="goals" checked> Goals</label>
  </div>
  <label class="field">Extra notes (optional)</label>
  <input type="text" name="notes" maxlength="100">
  <p class="hint">Never enter player names or contact details.</p>
  <button type="submit">Create Plan</button>
</form>
</div>
"""


def has_personal_info(text):
    """A simple check for risk R1: blocks email addresses and phone numbers."""
    digits = sum(1 for character in text if character.isdigit())
    return "@" in text or digits >= 7


@app.get("/", response_class=HTMLResponse)
def home():
    return page(FORM.format(coach=identity.current_coach(), error=""))


@app.post("/plans")
def create_plan(age: int = Form(), players: int = Form(), minutes: int = Form(),
                focus: str = Form(), equipment: list[str] = Form([]), notes: str = Form("")):
    if has_personal_info(notes):
        message = "<p class='error'>Please don't enter email addresses or phone numbers.</p>"
        return HTMLResponse(page(FORM.format(coach=identity.current_coach(), error=message)))

    details = {"age": age, "players": players, "minutes": minutes,
               "equipment": equipment, "focus": focus}
    plan_id = planner.request_plan(details)
    return RedirectResponse(f"/plans/{plan_id}", status_code=303)


@app.get("/plans/{plan_id}", response_class=HTMLResponse)
def show_plan(plan_id: int):
    plan = planner.get_plan(plan_id)
    if plan is None:
        return HTMLResponse(page("<div class='card'><p>Plan not found.</p></div>"), status_code=404)

    if plan["made_by_ai"]:
        banner = ("<div class='banner ai'><b>AI-generated: check before use.</b><br>"
                  "Safety check passed.</div>")
    else:
        # escape() stops any odd text from the AI being treated as HTML
        banner = ("<div class='banner ready'><b>We couldn't build a custom plan, "
                  "so here's a ready-made one.</b><br>"
                  f"<small>Why: {escape(plan.get('reason', ''), quote=False)}</small></div>")

    rows = ""
    for activity in plan["activities"]:
        drill = library.get(activity["drill_id"])
        kind = drill["kind"] if drill else ""
        size = ""
        if activity.get("players_per_side"):
            size = f"<span class='tag'>{activity['players_per_side']}v{activity['players_per_side']}</span>"
        rows += (f"<div class='activity'><div class='minutes'>{activity['minutes']}<br>"
                 f"<small>min</small></div><div><b>{escape(activity['name'])}</b><br>"
                 f"<span class='tag'>{kind}</span>{size}</div></div>")

    total = sum(activity["minutes"] for activity in plan["activities"])
    return page(f"<div class='card'><h2>Your Plan</h2>{banner}{rows}"
                f"<p class='total'>Total: {total} minutes</p>"
                f"<a class='button' href='/'>Plan another session</a> "
                f"<a class='button light' href='javascript:window.print()'>Print</a></div>")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app)