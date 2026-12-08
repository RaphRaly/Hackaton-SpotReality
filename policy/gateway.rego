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

# Purposes are DATA (backend/src/spotreality/purposes.json, frozen): nothing about a purpose is written here.
label := cat.purposes[purpose].label_en if purpose in object.keys(cat.purposes)

else := purpose

expected := {i | some i in object.get(cat.purposes, [purpose, "expected"], [])}

scope_never := {i | some i in object.get(cat.purposes, [purpose, "never_in_scope"], [])}

# Fail closed: anything but an explicit `revoked: false` counts as revoked.
revoked if not input.mandate.revoked == false

in_mandate(item) if item in input.mandate.items

granted_to_expert(item) if {
	input.recipient_role == "expert"
	item in input.mandate.reserved_for_expert
}

# The first derived form of the item (sorted by id) that Dana signed.
derived_in_mandate(item) := ds[0] if {
	ds := sort([d | some d in object.get(cat.derivations, item, []); in_mandate(d)])
	count(ds) > 0
}

refuse(reason, alert) := {"verdict": "refuse", "reason": reason, "alert": alert}

decisions[item] := decision(item) if some item in input.items

# The first matching branch wins, top to bottom.
decision(item) := refuse("mandate revoked by Dana", false) if {
	revoked
} else := refuse("not in the catalogue", false) if {
	not item in object.keys(cat.items)
} else := {"verdict": "derive", "reason": sprintf("only %s is in the mandate", [derived_in_mandate(item)]), "alert": false} if {
	item in cat.never
	derived_in_mandate(item)
} else := refuse(sprintf("not expected for a %s, and never shared", [label]), true) if {
	item in cat.never
	not item in expected
} else := refuse("never shared, whatever the mandate says", true) if {
	item in cat.never
} else := refuse(sprintf("never shared for a %s", [label]), true) if {
	item in scope_never
} else := {"verdict": "pass", "reason": "in the mandate, readable by the expert only", "alert": false} if {
	item in cat.reserved_for_expert
	granted_to_expert(item)
} else := refuse("reserved for the expert (assessor)", false) if {
	item in cat.reserved_for_expert
} else := {"verdict": "pass", "reason": "in the mandate", "alert": false} if {
	not item in cat.reserved_for_expert
	in_mandate(item)
} else := {"verdict": "derive", "reason": sprintf("only %s is in the mandate", [derived_in_mandate(item)]), "alert": false} if {
	derived_in_mandate(item)
} else := {"verdict": "ask", "reason": "expected for this purpose: waiting for Dana", "alert": false} if {
	item in expected
} else := refuse(sprintf("not expected for a %s", [label]), true) if {
	not purpose in object.keys(cat.purposes)
} else := {"verdict": "ask", "unexpected": true, "alert": false, "reason": sprintf("not predicted for a %s and looks unusual: waiting for Dana", [label])}
