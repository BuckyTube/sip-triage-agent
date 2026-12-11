# SIP call triage report

- Trace: `samples/missing_ack.txt`
- Call-ID: `f81d4fae7dec11d0a765@atlanta.example.com`
- Messages: 10, spanning 34.060s
- Model: ChatOllama / qwen2.5:3b

## Ladder

| Time (s) | From | To | Message |
|---:|---|---|---|
| 0.000 | alice | bob | INVITE |
| 0.070 | bob | alice | 100 Trying (INVITE) |
| 0.350 | bob | alice | 180 Ringing (INVITE) |
| 2.000 | bob | alice | 200 OK (INVITE) |
| 2.500 | bob | alice | 200 OK (INVITE) |
| 3.500 | bob | alice | 200 OK (INVITE) |
| 5.500 | bob | alice | 200 OK (INVITE) |
| 9.500 | bob | alice | 200 OK (INVITE) |
| 34.000 | bob | alice | BYE |
| 34.060 | alice | bob | 200 OK (BYE) |

## Findings (rule-based)

- **MEDIUM** `retransmission`: 200 response to the INVITE bob -> alice sent 5 times between 2.000s and 9.500s
- **HIGH** `missing_ack`: 200 OK to INVITE (CSeq 1) was never ACKed; its Contact is <sip:bob@10.20.30.40:5060>

## Diagnosis (LLM)

## Likely cause
The most likely root cause is a missing or unreachable Contact address. The 200 OK responses to the INVITE are being resent due to the callee not receiving an ACK. This could be caused by a private IP address behind NAT that the callee cannot rewrite, or a firewall dropping the ACK. The missing ACK is preventing the callee from acknowledging the INVITE, leading to repeated 200 OK responses and eventually a BYE.

## Next checks
1. Verify the Contact address in the 200 OK responses matches the callee's public IP address.
2. Check for NAT traversal issues, such as a firewall or NAT device that might be dropping the ACK.
3. Ensure the callee has the correct Record-Route headers to forward the ACK correctly.

## Reference notes used

`ack_for_2xx` (score 4)

## Node timings

| Node | ms |
|---|---:|
| parse_trace | 0.4 |
| detect_issues | 0.1 |
| retrieve_reference | 1.0 |
| diagnose | 23886.1 |
| report | 0.1 |

