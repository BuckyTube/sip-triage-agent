# SIP call-flow triage agent

A small [LangGraph](https://langchain-ai.github.io/langgraph/) agent that reads a SIP call trace, finds what went wrong with plain rule-based checks, looks up short reference notes, and asks an LLM to explain the likely cause in plain language.

I built it in one evening, with AI assistance, to learn LangGraph. My background is C/C++ VoIP signalling (SIP, session border controllers, IP-PBX call control), so the domain is familiar and the framework is new. It is a learning project, not a product.

## What it does

```
$ python -m sip_triage samples/missing_ack.txt
```

1. **Parses** a text trace into SIP messages: method or status, CSeq, Call-ID, timestamps.
2. **Detects** problems with deterministic rules: error final responses, retransmissions, a missing ACK, an INVITE with no final response, and long post-dial delay.
3. **Retrieves** the most relevant notes from a tiny local knowledge base (`knowledge/`, short summaries of RFC 3261 behaviour written for this repo).
4. **Diagnoses**: one LLM call explains the likely root cause and suggests next checks, using only the findings and notes it is given.
5. **Reports** a markdown summary: ladder, findings, diagnosis, notes used and time per node.

If the rules find nothing, the graph skips steps 3 and 4 and goes straight to the report. No model call is made for a healthy call.

## The graph

```mermaid
graph TD;
    START([start]) --> parse_trace
    parse_trace --> detect_issues
    detect_issues -. issues found .-> retrieve_reference
    detect_issues -. no issues .-> report
    retrieve_reference --> diagnose
    diagnose --> report
    report --> END([end])
```

(`python -m sip_triage --mermaid` prints the diagram LangGraph generates from the compiled graph.)

Design points:

- **Typed shared state** (`TriageState` in `graph.py`). Each node returns only the keys it changes. `timings` uses a reducer, so each node's timing is merged into the dict, not overwritten.
- **Deterministic first, LLM last.** Parsing and detection are plain Python with unit tests. The LLM only explains facts the rules already found, and it is told to say so when the evidence is thin.
- **Conditional edge** after `detect_issues`: no findings, no LLM call.
- **Retries where the network is.** Only `diagnose` calls out over the network, so only it has a `RetryPolicy` (3 tries, 1 s then 2 s backoff). The Anthropic client's own retries are turned off, so retrying happens in one place.
- **Checkpointing.** The graph is compiled with a `MemorySaver` checkpointer, which saves the state after every step. `--history` lists the checkpoints. If the model is down even after retries, the CLI reads the last checkpoint and still prints the rule-based findings.
- **Per-node timings** in the state and the report, so you can see where time goes. Almost all of it is the model call.
- **Swappable model.** `llm.py` returns a LangChain chat model for Ollama (local, free) or Anthropic (Claude). The graph does not care which.

## Run it

Needs [uv](https://docs.astral.sh/uv/) (it fetches Python 3.12 and the dependencies).

```bash
uv sync
cp .env.example .env              # then pick a provider in .env
```

**Option 1: local model, free.** Install [Ollama](https://ollama.com), then:

```bash
ollama pull qwen2.5:3b
uv run python -m sip_triage samples/408_timeout.txt
```

**Option 2: Claude.** In `.env`, set `LLM_PROVIDER=anthropic` and your `ANTHROPIC_API_KEY`.

**No model at all:**

```bash
uv run python -m sip_triage samples/486_busy.txt --no-llm
```

Other flags: `--history` (print the saved checkpoints) and `--mermaid` (print the graph).

### Sample traces

All traces are **synthetic**, written for this repo and loosely modelled on the RFC 3665 call flows (SDP bodies left out).

| File | What happens | What the rules find |
|---|---|---|
| `normal_call.txt` | Call answered, then hung up | Nothing (LLM skipped) |
| `486_busy.txt` | Callee busy | 486 error response (low severity) |
| `408_timeout.txt` | INVITE never answered; proxy gives up after 32 s | 408 plus 6 INVITE retransmissions |
| `missing_ack.txt` | 200 OK never ACKed; callee sends BYE after 32 s | Missing ACK plus 200 OK retransmissions; Contact is a private IP |
| `slow_post_dial.txt` | 8.4 s of silence before ringing | Post-dial delay above 5 s |

Trace format: each message starts with `--- <seconds> <from> -> <to>`, followed by the SIP start line and headers.

## Tests

```bash
uv run pytest
```

The parser and rule tests need no model. The graph tests use LangChain's `FakeListChatModel`, including one where the model fails once and the `RetryPolicy` recovers.

## Layout

```
src/sip_triage/
  parser.py     text trace -> message dicts
  rules.py      rule-based checks -> findings
  knowledge.py  keyword retrieval over knowledge/*.md
  llm.py        pick Ollama or Claude from .env
  graph.py      state, nodes, edges, retry policy, checkpointer
  report.py     markdown report
  __main__.py   command line
knowledge/      short reference notes (keywords on the first line)
samples/        synthetic SIP traces
tests/          pytest
```

## What it does not do

- No pcap or live capture. It reads a simple text format. A real tool would read pcap files (for example with pyshark or `tshark -T json`) and handle bodies, multiple dialogs, forking and TCP/TLS.
- The rules cover a handful of patterns, not the SIP state machines in full.
- Retrieval is keyword overlap over five notes. A larger version would use embeddings and a vector store, and cite the RFC sections.
- `MemorySaver` keeps checkpoints in memory only, for one run. A durable checkpointer (SQLite or Postgres) would let a failed run resume after a restart.
- No evaluation set, auth, rate limiting or production hardening.

## Licence

MIT
