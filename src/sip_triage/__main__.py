"""Command line: python -m sip_triage samples/408_timeout.txt"""

import argparse
import sys
import uuid

from .graph import build_graph
from .llm import describe_llm, make_llm
from .report import render_report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sip_triage", description="Triage a SIP call trace with a small LangGraph agent.")
    ap.add_argument("trace", nargs="?", help="path to a trace file (see samples/)")
    ap.add_argument("--no-llm", action="store_true", help="skip the model call (rules and report only)")
    ap.add_argument("--history", action="store_true", help="also print the checkpoints saved after each step")
    ap.add_argument("--mermaid", action="store_true", help="print the graph as a Mermaid diagram and exit")
    args = ap.parse_args(argv)

    if args.mermaid:
        print(build_graph().get_graph().draw_mermaid())
        return 0
    if not args.trace:
        ap.error("a trace file is required")

    llm = None if args.no_llm else make_llm()
    graph = build_graph(llm)
    # One thread id per run: the checkpointer stores this run's states under it.
    config = {"configurable": {"thread_id": f"triage-{uuid.uuid4().hex[:8]}"}}
    initial = {"trace_path": args.trace, "llm_name": describe_llm(llm), "timings": {}}

    try:
        final = graph.invoke(initial, config)
        # Re-render so the table also shows the report node's own timing.
        print(render_report(final))
        status = 0
    except Exception as exc:  # e.g. the model is unreachable even after retries
        # The checkpoint still holds everything the earlier nodes produced,
        # so we can report the rule-based findings without the diagnosis.
        saved = graph.get_state(config).values
        print(render_report(saved))
        print(f"\n> Stopped before `{', '.join(graph.get_state(config).next) or 'end'}`: "
              f"{type(exc).__name__}: {exc}", file=sys.stderr)
        status = 1

    if args.history:
        print("\n## Checkpoints (newest first)\n")
        for snap in graph.get_state_history(config):
            step = snap.metadata.get("step")
            nxt = ", ".join(snap.next) or "(done)"
            print(f"- step {step}: next -> {nxt}; state keys: {sorted(snap.values)}")
    return status


if __name__ == "__main__":
    sys.exit(main())
