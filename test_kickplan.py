import pytest
from drill_library import DrillLibrary
from drill_retriever import DrillRetriever
from plan_generator import MockPlanGenerator, AIError
from safety_check import SafetyCheck
from fallback import FallbackPlan
from plan_store import PlanStore
from identity import DemoIdentity
from plan_generator import PlanGenerator
from session_planning import SessionPlanning


def test_library_loads_all_drills():
    library = DrillLibrary()
    assert len(library.all_drills()) == 10


def test_library_finds_drill_by_id():
    library = DrillLibrary()
    assert library.get("D03")["name"] == "Gate passing"
    assert library.get("D99") is None


U8_DETAILS = {"age": 8, "players": 10, "minutes": 45,
              "equipment": ["cones", "balls"], "focus": "dribbling"}


def test_retriever_only_returns_drills_for_the_right_age():
    drills = DrillRetriever(DrillLibrary()).find(U8_DETAILS)
    for drill in drills:
        assert drill["min_age"] <= 8 <= drill["max_age"]


def test_retriever_skips_drills_needing_missing_equipment():
    drills = DrillRetriever(DrillLibrary()).find(U8_DETAILS)
    ids = [drill["id"] for drill in drills]
    assert "D08" not in ids   # small-sided game needs bibs
    assert "D07" not in ids   # shooting gallery needs goals


def test_retriever_puts_focus_drills_first():
    drills = DrillRetriever(DrillLibrary()).find(U8_DETAILS)
    assert drills[0]["focus"] == "dribbling"


def test_mock_ai_plan_fills_the_session_time():
    drills = DrillRetriever(DrillLibrary()).find(U8_DETAILS)
    plan = MockPlanGenerator().make_plan(U8_DETAILS, drills)
    total = sum(activity["minutes"] for activity in plan["activities"])
    assert total == 45


def test_mock_ai_only_uses_drills_it_was_given():
    drills = DrillRetriever(DrillLibrary()).find(U8_DETAILS)
    plan = MockPlanGenerator().make_plan(U8_DETAILS, drills)
    given_ids = [drill["id"] for drill in drills]
    for activity in plan["activities"]:
        assert activity["drill_id"] in given_ids


def test_mock_ai_with_no_drills_raises_error():
    with pytest.raises(AIError):
        MockPlanGenerator().make_plan(U8_DETAILS, [])


def u8_drills():
    return DrillRetriever(DrillLibrary()).find(U8_DETAILS)


def test_safety_check_passes_a_good_plan():
    plan = {"activities": [{"drill_id": "D01", "name": "Traffic lights", "minutes": 15},
                           {"drill_id": "D05", "name": "Dribble gates", "minutes": 25},
                           {"drill_id": "D10", "name": "Cool-down and chat", "minutes": 5}],
            "made_by_ai": True}
    assert SafetyCheck().check(plan, U8_DETAILS, u8_drills()) == []


def test_safety_check_catches_made_up_drill():
    plan = {"activities": [{"drill_id": "D99", "name": "Invented drill", "minutes": 45}],
            "made_by_ai": True}
    problems = SafetyCheck().check(plan, U8_DETAILS, u8_drills())
    assert "D99 is not an approved drill." in problems


def test_safety_check_catches_drill_for_older_players():
    # Rondo 4v1 (D04) is for ages 9 to 12, so it shouldn't be used with U8s
    plan = {"activities": [{"drill_id": "D04", "name": "Rondo 4v1", "minutes": 45}],
            "made_by_ai": True}
    problems = SafetyCheck().check(plan, U8_DETAILS, DrillLibrary().all_drills())
    assert "Rondo 4v1 is not suitable for this age group." in problems


def test_safety_check_catches_wrong_session_length():
    plan = {"activities": [{"drill_id": "D01", "name": "Traffic lights", "minutes": 30}],
            "made_by_ai": True}
    problems = SafetyCheck().check(plan, U8_DETAILS, u8_drills())
    assert "The plan lasts 30 minutes, not 45." in problems


def test_fallback_plan_fills_the_session_time():
    plan = FallbackPlan().make_plan(U8_DETAILS)
    total = sum(activity["minutes"] for activity in plan["activities"])
    assert total == 45
    assert plan["made_by_ai"] is False


def test_fallback_plan_passes_the_safety_check_for_every_age():
    for age in [7, 8, 9, 10, 11, 12]:
        details = {"age": age, "players": 14, "minutes": 60,
                   "equipment": ["cones", "bibs", "balls"], "focus": "passing"}
        plan = FallbackPlan().make_plan(details)
        assert SafetyCheck().check(plan, details, DrillLibrary().all_drills()) == []


def test_plan_store_saves_and_gets_a_plan():
    store = PlanStore()
    plan = {"activities": [], "made_by_ai": True}
    plan_id = store.save(plan)
    assert store.get(plan_id) == plan


def test_plan_store_unknown_plan_gives_none():
    assert PlanStore().get(999) is None


def test_identity_returns_demo_coach():
    assert DemoIdentity().current_coach() == "Demo Coach"


class BrokenAI(PlanGenerator):
    """A fake AI that is always 'down'."""
    def make_plan(self, details, drills):
        raise AIError("AI service is down")


class BadAI(PlanGenerator):
    """A fake AI that makes up a drill."""
    def make_plan(self, details, drills):
        return {"activities": [{"drill_id": "D99", "name": "Invented drill", "minutes": 45}],
                "made_by_ai": True}


def make_planner(ai):
    return SessionPlanning(DrillRetriever(DrillLibrary()), ai, SafetyCheck(),
                           FallbackPlan(), PlanStore())


def test_planning_uses_ai_plan_when_it_is_safe():
    planner = make_planner(MockPlanGenerator())
    plan = planner.get_plan(planner.request_plan(U8_DETAILS))
    assert plan["made_by_ai"] is True


def test_planning_uses_ready_made_plan_when_ai_is_down():
    planner = make_planner(BrokenAI())
    plan = planner.get_plan(planner.request_plan(U8_DETAILS))
    assert plan["made_by_ai"] is False


def test_planning_rejects_unsafe_ai_plan():
    planner = make_planner(BadAI())
    plan = planner.get_plan(planner.request_plan(U8_DETAILS))
    assert plan["made_by_ai"] is False


from fastapi.testclient import TestClient
import web
from web import app, has_personal_info

client = TestClient(app)


def test_web_form_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Tonight's Session" in response.text


def test_web_creates_and_shows_a_plan():
    web.planner.ai = MockPlanGenerator()   # tests use the pretend AI, so they don't need the internet
    form = {"age": 10, "players": 14, "minutes": 60, "focus": "passing",
            "equipment": ["cones", "bibs", "balls"]}
    response = client.post("/plans", data=form)
    assert "Your Plan" in response.text
    assert "AI-generated" in response.text


def test_personal_info_is_blocked():
    assert has_personal_info("call me on 087 123 4567")
    assert has_personal_info("email mary@example.com")
    assert not has_personal_info("two new beginners")


from plan_generator import GeminiPlanGenerator


def test_real_ai_prompt_only_lists_the_drills_it_was_given():
    drills = u8_drills()
    prompt = GeminiPlanGenerator().build_prompt(U8_DETAILS, drills)
    for drill in drills:
        assert drill["id"] in prompt
    assert "D08" not in prompt   # not one of the U8 drills, so the AI never sees it


def test_real_ai_without_a_key_raises_ai_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(AIError):
        GeminiPlanGenerator().make_plan(U8_DETAILS, u8_drills())


from safety_check import MAX_PLAYERS_PER_SIDE


def test_safety_check_catches_game_too_big_for_age():
    # 7v7 is fine for U10s but too big for U8s (FAI: at most 5v5)
    plan = {"activities": [{"drill_id": "D05", "name": "Dribble gates", "minutes": 15},
                           {"drill_id": "D01", "name": "Traffic lights", "minutes": 30,
                            "players_per_side": 7}],
            "made_by_ai": True}
    problems = SafetyCheck().check(plan, U8_DETAILS, u8_drills())
    assert "Traffic lights is 7v7, but U8 games should be at most 5v5." in problems


def test_safety_check_allows_game_exactly_at_the_limit():
    plan = {"activities": [{"drill_id": "D05", "name": "Dribble gates", "minutes": 15},
                           {"drill_id": "D01", "name": "Traffic lights", "minutes": 25,
                            "players_per_side": MAX_PLAYERS_PER_SIDE[8]},
                           {"drill_id": "D10", "name": "Cool-down and chat", "minutes": 5}],
            "made_by_ai": True}
    assert SafetyCheck().check(plan, U8_DETAILS, u8_drills()) == []


class BadThenGoodAI(PlanGenerator):
    """A fake AI that gets it wrong the first time, then right."""
    def __init__(self):
        self.tries = 0

    def make_plan(self, details, drills):
        self.tries += 1
        if self.tries == 1:
            return BadAI().make_plan(details, drills)
        return MockPlanGenerator().make_plan(details, drills)


def test_planning_gives_the_ai_a_second_try():
    planner = make_planner(BadThenGoodAI())
    plan = planner.get_plan(planner.request_plan(U8_DETAILS))
    assert plan["made_by_ai"] is True


def test_ready_made_plan_says_why_it_was_used():
    planner = make_planner(BadAI())
    plan = planner.get_plan(planner.request_plan(U8_DETAILS))
    assert "safety check" in plan["reason"]
    assert "D99 is not an approved drill." in plan["reason"]


# ---- Step 4: AI failure tests (a fake Gemini, so no internet is needed) ----
import plan_generator
from types import SimpleNamespace


def fake_gemini(monkeypatch, reply=None, error=None):
    """Swaps Google's client for a fake one that gives back `reply`, or raises `error`."""
    class FakeModels:
        def generate_content(self, **kwargs):
            if error:
                raise error
            return SimpleNamespace(text=reply)

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(plan_generator.genai, "Client", FakeClient)


def test_real_ai_timeout_raises_ai_error(monkeypatch):
    fake_gemini(monkeypatch, error=TimeoutError("504 DEADLINE_EXCEEDED"))
    with pytest.raises(AIError):
        GeminiPlanGenerator().make_plan(U8_DETAILS, u8_drills())


def test_real_ai_nonsense_reply_raises_ai_error(monkeypatch):
    fake_gemini(monkeypatch, reply="Sorry, I can't help with that.")
    with pytest.raises(AIError):
        GeminiPlanGenerator().make_plan(U8_DETAILS, u8_drills())


def test_real_ai_reply_missing_activities_raises_ai_error(monkeypatch):
    fake_gemini(monkeypatch, reply='{"plan": "warm up then play a match"}')
    with pytest.raises(AIError):
        GeminiPlanGenerator().make_plan(U8_DETAILS, u8_drills())


def test_web_shows_ready_made_plan_and_why_when_ai_times_out(monkeypatch):
    fake_gemini(monkeypatch, error=TimeoutError("504 DEADLINE_EXCEEDED"))
    monkeypatch.setattr(web.planner, "ai", GeminiPlanGenerator())
    client = TestClient(app)
    response = client.post("/plans", data={"age": 8, "players": 10, "minutes": 45,
                                           "focus": "dribbling", "equipment": ["cones", "balls"]})
    assert "ready-made" in response.text
    assert "Why: The AI service isn't available right now." in response.text


def test_real_ai_switches_to_backup_model_when_main_is_busy(monkeypatch):
    good_reply = ('{"activities": [{"drill_id": "D05", "name": "Dribble gates", '
                  '"minutes": 45, "players_per_side": null}]}')

    class FakeModels:
        def generate_content(self, model, **kwargs):
            if model == "gemini-4-hydrogen":
                raise RuntimeError("503 UNAVAILABLE. This model is currently experiencing high demand.")
            return SimpleNamespace(text=good_reply)

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(plan_generator.genai, "Client", FakeClient)
    plan = GeminiPlanGenerator().make_plan(U8_DETAILS, u8_drills())
    assert plan["model"] == "gemini-3.5-flash-lite"


# ---- Walkthrough finding: testers wanted passing, dribbling AND shooting in one session ----
def test_mixed_focus_gets_drills_for_all_three_skills():
    details = {"age": 10, "players": 14, "minutes": 60,
               "equipment": ["cones", "bibs", "balls", "goals"],
               "focus": "mix of passing, dribbling and shooting"}
    drills = DrillRetriever(DrillLibrary()).find(details)
    focuses = {drill["focus"] for drill in drills}
    assert {"passing", "dribbling", "shooting"} <= focuses


def test_web_makes_a_plan_with_mixed_focus():
    web.planner.ai = MockPlanGenerator()
    client = TestClient(app)
    response = client.post("/plans", data={"age": 10, "players": 14, "minutes": 60,
                                           "focus": "mix of passing, dribbling and shooting",
                                           "equipment": ["cones", "bibs", "balls", "goals"]})
    assert "AI-generated" in response.text


# ---- Found while testing: the AI once gave a 60-minute "Cool-down and chat" ----
def test_safety_check_catches_one_long_activity():
    plan = {"activities": [{"drill_id": "D10", "name": "Cool-down and chat", "minutes": 45}],
            "made_by_ai": True}
    problems = SafetyCheck().check(plan, U8_DETAILS, u8_drills())
    assert "The plan needs at least 3 activities." in problems