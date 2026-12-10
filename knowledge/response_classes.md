keywords: error_response, 4xx, 5xx, 6xx, 408, 480, 503, 404, final
# SIP response classes (RFC 3261 section 21)

1xx provisional (in progress), 2xx success, 3xx redirect, 4xx client error (the request failed at this server, and changing the request might help), 5xx server error (the server failed on a valid request), 6xx global failure (no server will succeed).

Codes seen often in triage: 404 Not Found (unknown user), 408 Request Timeout (no answer in time, often made locally by a proxy when its Timer B fires), 480 Temporarily Unavailable (user not registered or not reachable), 503 Service Unavailable (overloaded or no route; a Retry-After header may say when to try again).
