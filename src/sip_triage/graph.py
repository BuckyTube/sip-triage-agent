"""The LangGraph agent: five nodes over one typed state, with a checkpointer.

    parse_trace -> detect_issues -+-> retrieve_reference -> diagnose -> report
                                  |                                     ^
                                  +------- (no issues found) -----------+

Each node is a plain function: it reads the state and returns only the keys it
changes. LangGraph merges those updates into the state and saves a checkpoint
after every step.
"""

import json
import time
from functools import wraps
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from . import knowledge, parser, rules
from .report import render_report


def merge_dicts(old: dict, new: dict) -> dict:
    return {**old, **new}


class TriageState(TypedDict, total=False):
    trace_path: str
    raw_text: str
    messages: list[dict]  # parsed SIP messages
    findings: list[dict]  # rule-based issues
    notes: list[dict]  # reference notes picked for the findings
    diagnosis: str  # the LLM's explanation
    report: str  # final markdown
    # Reducers say how to combine a node's update with what is already there.
    timings: Annotated[dict[str, float], merge_dicts]  # node name -> milliseconds
    llm_name: str  # which model ran, for the report


def timed(name: str):
    """Record how long the node took, in milliseconds, under state['timings'][name]."""
    def decorate(fn):
        @wraps(fn)
        def wrapper(state: TriageState) -> dict:
            t0 = time.perf_counter()
            update = fn(state)
            update["timings"] = {name: round((time.perf_counter() - t0) * 1000, 1)}
            return update
        return wrapper
    return decorate


# ---------------------------------------------------------------- nodes


@timed("parse_trace")
def parse_trace(state: TriageState) -> dict:
    text = state.get("raw_text") or Path(state["trace_path"]).read_text(encoding="utf-8")
    return {"raw_text": text, "messages": parser.parse_trace(text)}


@timed("detect_issues")
def detect_issues(state: TriageState) -> dict:
    return {"findings": rules.detect_issues(state["messages"])}


@timed("retrieve_reference")
def retrieve_reference(state: TriageState) -> dict:
    return {"notes": knowledge.retrieve(state["findings"], knowledge.load_notes())}


SYSTEM_PROMPT = """You are a senior VoIP support engineer triaging a SIP call.
You get: a ladder of the SIP messages, findings from rule-based checks, and short reference notes.
The findings were computed by code and are correct: trust them as written, and do not
recompute times or change which message was resent or delayed. Your job is to explain WHY.
Explain the most likely root cause in plain language, then list 2-3 concrete next checks.
Use only the facts given. If the evidence is not enough to be sure, say so.
Keep it under 200 words. Use markdown with two headings: "Likely cause" and "Next checks"."""


def build_prompt(state: TriageState) -> str:
    ladder = "\n".join(
        f"{m['time']:8.3f}s  {m['src']} -> {m['dst']}  {parser.label(m)}" for m in state["messages"]
    )
    notes = "\n\n".join(f"[{n['name']}]\n{n['text']}" for n in state.get("notes", []))
    return (
        f"SIP ladder:\n{ladder}\n\n"
        f"Findings:\n{json.dumps(state['findings'], indent=2)}\n\n"
        f"Reference notes:\n{notes or '(none)'}"
    )


def make_diagnose(llm):
    @timed("diagnose")
    def diagnose(state: TriageState) -> dict:
        if llm is None:
            return {"diagnosis": "_LLM step skipped (--no-llm)._"}
        reply = llm.invoke([SystemMessage(SYSTEM_PROMPT), HumanMessage(build_prompt(state))])
        return {"diagnosis": reply.text.strip()}

    return diagnose


@timed("report")
def report(state: TriageState) -> dict:
    return {"report": render_report(state)}


# ---------------------------------------------------------------- routing


def route_after_detect(state: TriageState) -> str:
    """Conditional edge: no findings means nothing to explain, so skip the LLM."""
    return "retrieve_reference" if state["findings"] else "report"


# ---------------------------------------------------------------- graph


def build_graph(llm=None, checkpointer=None):
    g = StateGraph(TriageState)
    g.add_node("parse_trace", parse_trace)
    g.add_node("detect_issues", detect_issues)
    g.add_node("retrieve_reference", retrieve_reference)
    # The model call is the only step that talks to the network, so it is the
    # only one that gets retries (3 tries, 1 s then 2 s backoff).
    g.add_node(
        "diagnose",
        make_diagnose(llm),
        retry_policy=RetryPolicy(max_attempts=3, initial_interval=1.0, backoff_factor=2.0),
    )
    g.add_node("report", report)

    g.add_edge(START, "parse_trace")
    g.add_edge("parse_trace", "detect_issues")
    g.add_conditional_edges("detect_issues", route_after_detect, ["retrieve_reference", "report"])
    g.add_edge("retrieve_reference", "diagnose")
    g.add_edge("diagnose", "report")
    g.add_edge("report", END)

    return g.compile(checkpointer=checkpointer if checkpointer is not None else MemorySaver())
