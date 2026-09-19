import pytest


@pytest.fixture(autouse=True)
def stub_network(monkeypatch):
    monkeypatch.setattr(
        "app.agents.explanation.explain",
        lambda decision, world: (
            f"Zone {decision.get('zone')}. Decision `{decision.get('action')}` "
            f"for {decision.get('conflict_type') or 'none'}."
        ),
    )
    monkeypatch.setattr(
        "app.agents.jev.citation_check",
        lambda *args, **kwargs: {"called": False, "label": "review", "invents_identity": None},
    )
    monkeypatch.setattr(
        "app.agents.explanation.adjudicate_llm",
        lambda _filtered: {
            "called": False,
            "skipped_reason": "test_stub",
            "next_action": "needs_review",
        },
    )
