# Release step for tasks of Dana's own AI (backend/src/spotreality/tasks.py): one decision per item.
#
# input: {"items": [...], "granted": [...], "never": [...], "site": str, "recipient": str, "active": bool,
#         "reads_left": int}
#   granted: what the Biscuit task mandate grants to this site now (signature, blocks, expiry, recipient checked)
# output: decisions[item] = {"verdict": "pass" | "refuse", "reason": string}
package spotreality.tasks

import rego.v1

refuse(reason) := {"verdict": "refuse", "reason": reason}

decisions[item] := decision(item) if some item in input.items

# The first matching branch wins, top to bottom. Fail closed: anything not explicitly allowed is refused.
decision(item) := refuse("the mandate is revoked or expired") if {
	not input.active == true
} else := refuse("never released to an agent: Dana types it herself") if {
	item in input.never
} else := refuse("asked from another site than the one Dana signed for") if {
	not input.site == input.recipient
} else := refuse("read budget used up") if {
	not input.reads_left > 0
} else := {"verdict": "pass", "reason": "in the mandate Dana signed for this site"} if {
	item in input.granted
} else := refuse("not in the mandate Dana signed")
