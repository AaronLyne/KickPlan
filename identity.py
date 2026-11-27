class DemoIdentity:
    """Pretend login (mocked). Always says the demo coach is logged in."""

    def current_coach(self):
        return "Demo Coach"