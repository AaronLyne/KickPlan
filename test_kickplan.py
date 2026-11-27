from drill_retriever import DrillRetriever
from drill_library import DrillLibrary
import pytest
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
from web import app, has_personal_info

client = TestClient(app)


def test_web_form_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Tonight's Session" in response.text


def test_web_creates_and_shows_a_plan():
    form = {"age": 10, "players": 14, "minutes": 60, "focus": "passing",
            "equipment": ["cones", "bibs", "balls"]}
    response = client.post("/plans", data=form)
    assert "Your Plan" in response.text
    assert "AI-generated" in response.text


def test_personal_info_is_blocked():
    assert has_personal_info("call me on 087 123 4567")
    assert has_personal_info("email mary@example.com")
    assert not has_personal_info("two new beginners")