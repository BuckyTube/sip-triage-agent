keywords: post_dial_delay, 180, 183, ringing, slow, latency, dns, routing
# Post-dial delay

Post-dial delay (PDD) is the time from the caller's INVITE to the first sign of progress the caller can hear: 180 Ringing or 183 Session Progress, or the 200 OK if neither comes first. RFC 6076 measures it as "Session Request Delay". A 100 Trying only means the next hop received the INVITE, so it does not end the delay.

A few hundred milliseconds is typical on a local network. Several seconds usually means a slow step along the route: DNS lookups (NAPTR/SRV/A) timing out before a fallback; a proxy trying a dead route first and failing over after a timeout; slow database or routing lookups; forking to several endpoints where one is slow; or INVITE retransmissions on a lossy hop.
