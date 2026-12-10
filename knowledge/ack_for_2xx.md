keywords: missing_ack, ack, 200, retransmission, contact, nat, bye
# ACK for a 2xx answer (RFC 3261 sections 13.2.2.4 and 13.3.1.4)

A 2xx answer to an INVITE is acknowledged end to end. The caller sends the ACK straight to the address in the 200 OK's Contact header (through any proxies listed in Record-Route), not back along the Via path. Until the ACK arrives, the callee resends the 200 OK, starting at T1 (500 ms) and doubling up to T2 (4 s). If no ACK arrives within 64 x T1 = 32 s, the callee should end the call by sending BYE.

So a repeating 200 OK followed by a BYE about 32 s later is the classic sign of a lost ACK. The usual cause is an unreachable Contact address: a private IP behind NAT, or an address a gateway or session border controller failed to rewrite. A missing Record-Route, or a firewall dropping the ACK, can do the same.
