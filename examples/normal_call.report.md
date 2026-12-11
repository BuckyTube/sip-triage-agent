# SIP call triage report

- Trace: `samples/normal_call.txt`
- Call-ID: `3848276298220188511@atlanta.example.com`
- Messages: 7, spanning 64.260s
- Model: ChatOllama / qwen2.5:3b

## Ladder

| Time (s) | From | To | Message |
|---:|---|---|---|
| 0.000 | alice | bob | INVITE |
| 0.080 | bob | alice | 100 Trying (INVITE) |
| 0.410 | bob | alice | 180 Ringing (INVITE) |
| 4.950 | bob | alice | 200 OK (INVITE) |
| 5.010 | alice | bob | ACK |
| 64.200 | bob | alice | BYE |
| 64.260 | alice | bob | 200 OK (BYE) |

## Findings (rule-based)

No issues found. The call flow looks normal, so the LLM step was skipped.

## Node timings

| Node | ms |
|---|---:|
| parse_trace | 0.9 |
| detect_issues | 0.1 |
| report | 0.0 |

