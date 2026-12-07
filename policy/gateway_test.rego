package spotreality.gateway_test

import rego.v1

import data.spotreality.gateway

mandate := {"items": ["vehicle.damage_report"], "reserved_for_expert": ["vehicle.service_history"], "revoked": false}

test_item_in_mandate_allowed if {
	gateway.allow with input as {"item": "vehicle.damage_report", "mandate": mandate, "recipient_role": "insurer"}
}

test_item_outside_mandate_refused if {
	not gateway.allow with input as {"item": "health.er_report", "mandate": mandate, "recipient_role": "insurer"}
}

test_never_items_refused_even_if_listed if {
	not gateway.allow with input as {"item": "bank.balance", "mandate": {"items": ["bank.balance"], "reserved_for_expert": [], "revoked": false}, "recipient_role": "insurer"}
}

test_reserved_item_refused_to_insurer if {
	not gateway.allow with input as {"item": "vehicle.service_history", "mandate": mandate, "recipient_role": "insurer"}
}

test_reserved_item_allowed_to_expert if {
	gateway.allow with input as {"item": "vehicle.service_history", "mandate": mandate, "recipient_role": "expert"}
}

test_revoked_mandate_refuses if {
	not gateway.allow with input as {"item": "vehicle.damage_report", "mandate": object.union(mandate, {"revoked": true}), "recipient_role": "insurer"}
}
