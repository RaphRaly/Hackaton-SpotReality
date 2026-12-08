# Step 5 of the gateway ("mandate_and_guard"): one decision per requested item. Spike S5.
#
# Called by backend/src/spotreality/policy.py (one `opa eval` per request). The gateway follows the
# verdict and publishes guard.alert when `alert` is true. Rules: docs/06-catalogue.md, "Règles, étape 5".
#
# data.spotreality.catalogue is generated from backend/src/spotreality/catalogue.py (policy/catalogue.json):
# never edit lists here by hand.
#
# input: {"mandate": {"purpose", "items", "reserved_for_expert", "revoked"}, "recipient_role", "items"}
# output: decisions[item] = {"verdict": "pass" | "refuse" | "ask" | "derive", "reason": string, "alert": bool}
package spotreality.gateway

import rego.v1

cat := data.spotreality.catalogue

purpose := input.mandate.purpose

label := cat.purpose_labels[purpose] if purpose in object.keys(cat.purpose_labels)

else := purpose

expected := {i | some i in cat.purpose_templates[purpose]}

# Fail closed: anything but an explicit `revoked: false` counts as revoked.
revoked if not input.mandate.revoked == false

in_mandate(item) if item in input.mandate.items

granted_to_expert(item) if {
	input.recipient_role == "expert"
	item in input.mandate.reserved_for_expert
}

refuse(reason, alert) := {"verdict": "refuse", "reason": reason, "alert": alert}

decisions[item] := decision(item) if some item in input.items

# The first matching branch wins, top to bottom.
decision(item) := refuse("mandate revoked by Dana", false) if {
	revoked
} else := refuse("not in the catalogue", false) if {
	not item in object.keys(cat.items)
} else := refuse(sprintf("not expected for a %s, and never shared", [label]), true) if {
	item in cat.never
	not item in expected
} else := refuse("never shared, whatever the mandate says", true) if {
	item in cat.never
} else := {"verdict": "pass", "reason": "in the mandate, readable by the expert only", "alert": false} if {
	item in cat.reserved_for_expert
	granted_to_expert(item)
} else := refuse("reserved for the expert (assessor)", false) if {
	item in cat.reserved_for_expert
	not input.recipient_role == "expert"
} else := refuse("reserved for the expert, and not granted in this mandate", false) if {
	item in cat.reserved_for_expert
} else := {"verdict": "pass", "reason": "in the mandate", "alert": false} if {
	not item in cat.reserved_for_expert
	in_mandate(item)
} else := {"verdict": "derive", "reason": sprintf("only %s is in the mandate", [cat.derivations[item]]), "alert": false} if {
	in_mandate(cat.derivations[item])
} else := {"verdict": "ask", "reason": "expected for this purpose: waiting for Dana", "alert": false} if {
	item in expected
} else := {"verdict": "ask", "reason": sprintf("not expected for a %s: flagged, Dana decides", [label]), "alert": true}
