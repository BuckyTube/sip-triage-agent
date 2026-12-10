from pathlib import Path

import pytest

from sip_triage.parser import parse_trace
from sip_triage.rules import detect_issues

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def findings_for(name: str) -> list[dict]:
    return detect_issues(parse_trace((SAMPLES / name).read_text()))


def types(findings: list[dict]) -> set[str]:
    return {f["type"] for f in findings}


def test_normal_call_has_no_findings():
    assert findings_for("normal_call.txt") == []


def test_busy_is_a_low_severity_error_response():
    (f,) = findings_for("486_busy.txt")
    assert f["type"] == "error_response" and f["severity"] == "low"
    assert "486" in f["keywords"] and "busy" in f["keywords"]


def test_timeout_flags_408_and_invite_retransmissions():
    findings = findings_for("408_timeout.txt")
    assert types(findings) == {"error_response", "retransmission"}
    retrans = next(f for f in findings if f["type"] == "retransmission")
    assert "INVITE" in retrans["summary"] and "6 times" in retrans["summary"]


def test_missing_ack_is_detected_with_contact():
    findings = findings_for("missing_ack.txt")
    assert types(findings) == {"missing_ack", "retransmission"}
    ack = next(f for f in findings if f["type"] == "missing_ack")
    assert "10.20.30.40" in ack["summary"]


def test_slow_post_dial_delay_is_measured_to_180():
    (f,) = findings_for("slow_post_dial.txt")
    assert f["type"] == "post_dial_delay"
    assert "8.42s" in f["summary"] and "180" in f["summary"]


@pytest.mark.parametrize("ringing_at, flagged", [(4.9, False), (5.1, True)])
def test_post_dial_delay_threshold(ringing_at, flagged):
    text = (
        "--- 0.0 a -> b\nINVITE sip:b@example.com SIP/2.0\nCSeq: 1 INVITE\n"
        f"--- {ringing_at} b -> a\nSIP/2.0 180 Ringing\nCSeq: 1 INVITE\n"
        "--- 9.0 b -> a\nSIP/2.0 200 OK\nCSeq: 1 INVITE\n"
        "--- 9.1 a -> b\nACK sip:b@example.com SIP/2.0\nCSeq: 1 ACK\n"
    )
    assert ("post_dial_delay" in types(detect_issues(parse_trace(text)))) is flagged


def test_invite_with_no_final_response():
    text = "--- 0.0 a -> b\nINVITE sip:b@example.com SIP/2.0\nCSeq: 1 INVITE\n"
    assert types(detect_issues(parse_trace(text))) == {"no_final_response"}
