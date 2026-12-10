"""Turn a text SIP trace into a list of message dicts.

Trace format (see samples/): each message starts with a marker line

    --- <seconds> <from> -> <to>

followed by the SIP start line and headers. Lines starting with '#'
before the first marker are comments. Message bodies (SDP) are ignored.
"""

import re

MARKER = re.compile(r"^---\s+(?P<time>\d+(?:\.\d+)?)\s+(?P<src>\S+)\s+->\s+(?P<dst>\S+)\s*$")
REQUEST_LINE = re.compile(r"^(?P<method>[A-Z]+)\s+(?P<uri>\S+)\s+SIP/2\.0$")
STATUS_LINE = re.compile(r"^SIP/2\.0\s+(?P<status>\d{3})\s*(?P<reason>.*)$")


class TraceParseError(ValueError):
    pass


def split_blocks(text: str) -> list[tuple[re.Match, list[str]]]:
    """Group the trace lines into (marker, lines-after-marker) pairs."""
    blocks: list[tuple[re.Match, list[str]]] = []
    for line in text.splitlines():
        m = MARKER.match(line.strip())
        if m:
            blocks.append((m, []))
        elif blocks:
            blocks[-1][1].append(line.rstrip())
        # anything before the first marker is a comment or blank: skip it
    return blocks


def parse_message(index: int, marker: re.Match, lines: list[str]) -> dict:
    lines = [ln for ln in lines if ln.strip()]  # drop blank lines (no bodies in our samples)
    if not lines:
        raise TraceParseError(f"message {index}: no SIP start line after marker")

    start = lines[0].strip()
    msg: dict = {
        "index": index,
        "time": float(marker["time"]),
        "src": marker["src"],
        "dst": marker["dst"],
    }
    if m := REQUEST_LINE.match(start):
        msg.update(kind="request", method=m["method"], status=None, reason="")
    elif m := STATUS_LINE.match(start):
        msg.update(kind="response", method=None, status=int(m["status"]), reason=m["reason"])
    else:
        raise TraceParseError(f"message {index}: not a SIP start line: {start!r}")

    headers: dict[str, str] = {}
    for ln in lines[1:]:
        name, sep, value = ln.partition(":")
        if sep:
            headers[name.strip().lower()] = value.strip()
    msg["headers"] = headers
    msg["call_id"] = headers.get("call-id", "")

    # CSeq: "1 INVITE" -> number 1, method INVITE. Responses carry the request's CSeq.
    cseq_num, _, cseq_method = headers.get("cseq", "").partition(" ")
    msg["cseq_num"] = int(cseq_num) if cseq_num.isdigit() else None
    msg["cseq_method"] = cseq_method.strip().upper()
    return msg


def parse_trace(text: str) -> list[dict]:
    blocks = split_blocks(text)
    if not blocks:
        raise TraceParseError("no messages found (expected '--- <seconds> <from> -> <to>' markers)")
    messages = [parse_message(i, marker, lines) for i, (marker, lines) in enumerate(blocks)]
    messages.sort(key=lambda m: (m["time"], m["index"]))
    return messages


def label(msg: dict) -> str:
    """Short text for one message, e.g. 'INVITE' or '200 OK (INVITE)'."""
    if msg["kind"] == "request":
        return msg["method"]
    return f"{msg['status']} {msg['reason']} ({msg['cseq_method']})"
