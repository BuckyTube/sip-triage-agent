keywords: 486, 600, 603, busy, decline
# Busy and decline responses (RFC 3261 sections 21.4.24, 21.6.1, 21.6.2)

486 Busy Here: the callee's endpoint was reached but will not take another call right now. Other endpoints or voicemail might still take it. 600 Busy Everywhere: the callee is busy at every location. 603 Decline: the callee chose not to answer.

These are normal call outcomes, not network faults: signalling worked end to end. If users report "always busy", check the endpoint's call limit or do-not-disturb setting, the call-waiting setting, or a concurrent-call limit on the trunk or PBX that answers 486 on the callee's behalf.
