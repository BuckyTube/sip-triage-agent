"""Run the whole graph with a fake model, so no Ollama or API key is needed."""

from pathlib import Path

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from sip_triage.graph import build_graph

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def run(name: str, llm=None) -> dict:
    graph = build_graph(llm)
    config = {"configurable": {"thread_id": name}}
    return graph.invoke({"trace_path": str(SAMPLES / name), "timings": {}}, config), graph, config


def test_normal_call_skips_retrieval_and_llm():
    fake = FakeListChatModel(responses=["should not be used"])
    final, _, _ = run("normal_call.txt", fake)
    assert final["findings"] == []
    assert "diagnosis" not in final and "notes" not in final
    assert set(final["timings"]) == {"parse_trace", "detect_issues", "report"}
    assert "No issues found" in final["report"]


def test_problem_call_goes_through_every_node():
    fake = FakeListChatModel(responses=["## Likely cause\nACK lost behind NAT."])
    final, _, _ = run("missing_ack.txt", fake)
    assert final["diagnosis"].startswith("## Likely cause")
    assert final["notes"][0]["name"] == "ack_for_2xx"
    assert set(final["timings"]) == {"parse_trace", "detect_issues", "retrieve_reference", "diagnose", "report"}
    assert "ACK lost behind NAT" in final["report"]


def test_checkpoints_are_saved_after_each_step():
    _, graph, config = run("486_busy.txt", FakeListChatModel(responses=["busy"]))
    steps = list(graph.get_state_history(config))
    # input + 5 node steps, plus the empty starting checkpoint
    assert len(steps) == 7
    assert steps[0].next == ()  # newest checkpoint: finished


class FlakyModel(FakeListChatModel):
    """Fails on the first call, then answers: shows the node's RetryPolicy at work."""

    calls: int = 0

    def invoke(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise ConnectionError("model server not reachable")
        return super().invoke(*args, **kwargs)


def test_diagnose_is_retried_after_a_failure():
    flaky = FlakyModel(responses=["recovered"])
    final, _, _ = run("408_timeout.txt", flaky)
    assert flaky.calls == 2
    assert final["diagnosis"] == "recovered"
