"""Render the final markdown report from the graph state."""

from .parser import label


def render_report(state: dict) -> str:
    msgs = state.get("messages", [])
    findings = state.get("findings", [])
    out: list[str] = []

    out.append("# SIP call triage report")
    out.append("")
    call_ids = sorted({m["call_id"] for m in msgs if m["call_id"]})
    duration = (msgs[-1]["time"] - msgs[0]["time"]) if msgs else 0.0
    out.append(f"- Trace: `{state.get('trace_path', '-')}`")
    out.append(f"- Call-ID: `{', '.join(call_ids) or '-'}`")
    out.append(f"- Messages: {len(msgs)}, spanning {duration:.3f}s")
    out.append(f"- Model: {state.get('llm_name', '-')}")
    out.append("")

    out.append("## Ladder")
    out.append("")
    out.append("| Time (s) | From | To | Message |")
    out.append("|---:|---|---|---|")
    for m in msgs:
        out.append(f"| {m['time']:.3f} | {m['src']} | {m['dst']} | {label(m)} |")
    out.append("")

    out.append("## Findings (rule-based)")
    out.append("")
    if findings:
        for f in findings:
            out.append(f"- **{f['severity'].upper()}** `{f['type']}`: {f['summary']}")
    else:
        out.append("No issues found. The call flow looks normal, so the LLM step was skipped.")
    out.append("")

    if findings:
        out.append("## Diagnosis (LLM)")
        out.append("")
        out.append(state.get("diagnosis") or "_No diagnosis: the LLM step did not complete._")
        out.append("")
        notes = state.get("notes", [])
        out.append("## Reference notes used")
        out.append("")
        out.append(", ".join(f"`{n['name']}` (score {n['score']})" for n in notes) or "none")
        out.append("")

    timings = state.get("timings", {})
    if timings:
        out.append("## Node timings")
        out.append("")
        out.append("| Node | ms |")
        out.append("|---|---:|")
        for name, ms in timings.items():
            out.append(f"| {name} | {ms:.1f} |")
        out.append("")

    return "\n".join(out)
