keywords: retransmission, invite, timer_a, timer_b, timeout, 408, no_final_response, udp
# INVITE client transaction timers (RFC 3261 section 17.1.1)

Over UDP the caller resends an unanswered INVITE on Timer A. It starts at T1 (500 ms by default) and doubles after each resend: 0.5 s, 1 s, 2 s, 4 s, and so on. Any provisional response (such as 100 Trying) stops the resends. Timer B, 64 x T1 = 32 s, caps the whole wait: when it fires the transaction ends with a timeout, which a proxy reports as 408 Request Timeout.

Several INVITE resends with no response at all mean the next hop never received the INVITE, or its replies never came back. Common causes: the next hop is down or unreachable, a firewall or NAT drops the packets, the destination address or port is wrong, or the packet is too large and gets fragmented over UDP.
