from pathlib import Path

import pytest

from sip_triage.parser import TraceParseError, label, parse_trace

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def test_parses_normal_call():
    msgs = parse_trace((SAMPLES / "normal_call.txt").read_text())
    assert [label(m) for m in msgs] == [
        "INVITE",
        "100 Trying (INVITE)",
        "180 Ringing (INVITE)",
        "200 OK (INVITE)",
        "ACK",
        "BYE",
        "200 OK (BYE)",
    ]
    invite = msgs[0]
    assert invite["kind"] == "request"
    assert invite["src"] == "alice" and invite["dst"] == "bob"
    assert invite["call_id"] == "3848276298220188511@atlanta.example.com"
    assert invite["cseq_num"] == 1 and invite["cseq_method"] == "INVITE"
    assert msgs[3]["status"] == 200 and msgs[3]["time"] == pytest.approx(4.95)


def test_comments_before_first_marker_are_ignored():
    text = "# a comment\n\n--- 0.0 a -> b\nOPTIONS sip:b@example.com SIP/2.0\nCSeq: 7 OPTIONS\n"
    (msg,) = parse_trace(text)
    assert msg["method"] == "OPTIONS" and msg["cseq_num"] == 7


def test_messages_are_sorted_by_time():
    text = (
        "--- 2.0 b -> a\nSIP/2.0 200 OK\nCSeq: 1 INVITE\n"
        "--- 1.0 a -> b\nINVITE sip:b@example.com SIP/2.0\nCSeq: 1 INVITE\n"
    )
    assert [m["time"] for m in parse_trace(text)] == [1.0, 2.0]


def test_rejects_text_without_markers():
    with pytest.raises(TraceParseError):
        parse_trace("INVITE sip:b@example.com SIP/2.0\n")


def test_rejects_bad_start_line():
    with pytest.raises(TraceParseError):
        parse_trace("--- 0.0 a -> b\nHELLO WORLD\n")
