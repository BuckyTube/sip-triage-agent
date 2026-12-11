"""Rule-based checks over parsed SIP messages. No LLM here: plain, testable logic.

Each finding is a dict:
    {"type": ..., "severity": "high" | "medium" | "low", "summary": ..., "keywords": [...]}
The keywords are what the retrieval step uses to pick reference notes.
"""

from collections import Counter

PDD_THRESHOLD_S = 5.0  # post-dial delay above this is flagged


def _invite_responses(messages: list[dict]) -> list[dict]:
    return [m for m in messages if m["kind"] == "response" and m["cseq_method"] == "INVITE"]


def check_error_responses(messages: list[dict]) -> list[dict]:
    findings = []
    seen = set()
    for m in _invite_responses(messages):
        if m["status"] >= 400 and m["cseq_num"] not in seen:
            seen.add(m["cseq_num"])  # one finding per INVITE, even if the error is resent
            klass = f"{m['status'] // 100}xx"
            severity = "low" if m["status"] in (486, 600, 603) else "high"
            findings.append({
                "type": "error_response",
                "severity": severity,
                "summary": f"INVITE failed with {m['status']} {m['reason']} from {m['src']} at {m['time']:.3f}s",
                # reason words too, e.g. "Busy Here" -> "busy", "here"
                "keywords": ["error_response", str(m["status"]), klass, *m["reason"].lower().split()],
            })
    return findings


def check_retransmissions(messages: list[dict]) -> list[dict]:
    """The same message (same direction, method/status and CSeq) seen more than once."""
    def key(m: dict) -> tuple:
        return (m["src"], m["dst"], m["kind"], m["method"], m["status"], m["cseq_num"], m["cseq_method"])

    counts = Counter(key(m) for m in messages)
    findings = []
    for k, n in counts.items():
        if n < 2:
            continue
        src, dst, kind, method, status, _, cseq_method = k
        what = f"{method} request" if kind == "request" else f"{status} response to the {cseq_method}"
        times = [m["time"] for m in messages if key(m) == k]
        findings.append({
            "type": "retransmission",
            "severity": "medium",
            "summary": f"{what} {src} -> {dst} sent {n} times between {times[0]:.3f}s and {times[-1]:.3f}s",
            "keywords": ["retransmission", (method or str(status)).lower()],
        })
    return findings


def check_missing_ack(messages: list[dict]) -> list[dict]:
    """Every final response to an INVITE needs an ACK with the same CSeq number."""
    acked = {m["cseq_num"] for m in messages if m["kind"] == "request" and m["method"] == "ACK"}
    findings = []
    seen = set()
    for m in _invite_responses(messages):
        if m["status"] >= 200 and m["cseq_num"] not in acked and m["cseq_num"] not in seen:
            seen.add(m["cseq_num"])
            contact = m["headers"].get("contact", "")
            findings.append({
                "type": "missing_ack",
                "severity": "high",
                "summary": (
                    f"{m['status']} {m['reason']} to INVITE (CSeq {m['cseq_num']}) was never ACKed"
                    + (f"; its Contact is {contact}" if contact else "")
                ),
                "keywords": ["missing_ack", "ack", str(m["status"])],
            })
    return findings


def check_no_final_response(messages: list[dict]) -> list[dict]:
    invites = {m["cseq_num"] for m in messages if m["kind"] == "request" and m["method"] == "INVITE"}
    answered = {m["cseq_num"] for m in _invite_responses(messages) if m["status"] >= 200}
    return [
        {
            "type": "no_final_response",
            "severity": "high",
            "summary": f"INVITE (CSeq {n}) never got a final response",
            "keywords": ["no_final_response", "timeout"],
        }
        for n in sorted(invites - answered)
    ]


def check_post_dial_delay(messages: list[dict], threshold_s: float = PDD_THRESHOLD_S) -> list[dict]:
    """Time from the first INVITE to the first 180/183, or to the 200 OK if no ringing came first."""
    invites = [m for m in messages if m["kind"] == "request" and m["method"] == "INVITE"]
    if not invites:
        return []
    start = invites[0]["time"]
    progress = [m for m in _invite_responses(messages) if m["status"] in (180, 183, 200)]
    if not progress:
        return []
    first = progress[0]
    pdd = first["time"] - start
    if pdd <= threshold_s:
        return []
    return [{
        "type": "post_dial_delay",
        "severity": "medium",
        "summary": (
            f"Post-dial delay {pdd:.2f}s: the INVITE was sent at {start:.3f}s and the first "
            f"{first['status']} {first['reason']} arrived at {first['time']:.3f}s (threshold {threshold_s:.1f}s)"
        ),
        "keywords": ["post_dial_delay", "slow", str(first["status"])],
    }]


ALL_CHECKS = (
    check_error_responses,
    check_retransmissions,
    check_missing_ack,
    check_no_final_response,
    check_post_dial_delay,
)


def detect_issues(messages: list[dict]) -> list[dict]:
    findings: list[dict] = []
    for check in ALL_CHECKS:
        findings.extend(check(messages))
    return findings
