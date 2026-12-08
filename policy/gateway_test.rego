package spotreality.gateway_test

import rego.v1

import data.spotreality.gateway

# The catalogue data is policy/catalogue.json, generated from backend/src/spotreality/catalogue.py.

mandate := {
	"purpose": "car_claim",
	"items": ["vehicle.plate", "vehicle.damage_report", "address.city"],
	"reserved_for_expert": ["vehicle.service_history"],
	"revoked": false,
}

decide(item, role) := d if {
	d := gateway.decisions[item] with input as {"mandate": mandate, "recipient_role": role, "items": [item]}
}

test_item_in_mandate_passes if {
	decide("vehicle.damage_report", "insurer") == {"verdict": "pass", "reason": "in the mandate", "alert": false}
}

test_reserved_item_refused_to_insurer if {
	decide("vehicle.service_history", "insurer") == {"verdict": "refuse", "reason": "reserved for the expert (assessor)", "alert": false}
}

test_reserved_item_passes_for_expert if {
	decide("vehicle.service_history", "expert").verdict == "pass"
}

test_reserved_item_not_granted_to_expert_refused if {
	decide("vehicle.odometer", "expert").verdict == "refuse"
}

test_reserved_item_listed_as_plain_item_still_refused_to_insurer if {
	gateway.decisions["vehicle.odometer"].verdict == "refuse" with input as {
		"mandate": object.union(mandate, {"items": ["vehicle.odometer"]}),
		"recipient_role": "insurer", "items": ["vehicle.odometer"],
	}
}

test_derived_form_in_mandate_derives if {
	decide("address.full", "insurer") == {"verdict": "derive", "reason": "only address.city is in the mandate", "alert": false}
}

test_expected_but_not_in_mandate_asks_dana if {
	decide("vehicle.vin", "insurer") == {"verdict": "ask", "reason": "expected for this purpose: waiting for Dana", "alert": false}
}

test_unexpected_item_asks_dana_instead_of_refusing if {
	# driver.birth_date is not expected and driver.age_over_24 is not in the mandate: Dana is asked (team decision 4)
	d := decide("driver.birth_date", "insurer")
	d.verdict == "ask"
	d.unexpected
	not d.alert
}

test_purpose_never_in_scope_refused_with_alert if {
	gateway.decisions["health.er_report"] == {"verdict": "refuse", "reason": "never shared for a mortgage application", "alert": true} with input as {
		"mandate": object.union(mandate, {"purpose": "mortgage"}),
		"recipient_role": "insurer", "items": ["health.er_report"],
	}
}

test_mortgage_balance_threshold_derives if {
	gateway.decisions["bank.balance"].verdict == "derive" with input as {
		"mandate": object.union(mandate, {"purpose": "mortgage", "items": ["bank.covers_deposit"]}),
		"recipient_role": "insurer", "items": ["bank.balance"],
	}
}

test_salary_derives_to_its_range if {
	gateway.decisions["finance.salary"] == {"verdict": "derive", "reason": "only finance.salary_range is in the mandate", "alert": false} with input as {
		"mandate": object.union(mandate, {"purpose": "mortgage", "items": ["finance.salary_range"]}),
		"recipient_role": "insurer", "items": ["finance.salary"],
	}
}

test_unexpected_item_refused_with_guard_alert if {
	decide("vehicle.odometer", "insurer").verdict == "refuse"
	decide("vehicle.location_history", "insurer").alert
}

test_never_items_refused_with_alert if {
	decide("bank.balance", "insurer") == {"verdict": "refuse", "reason": "not expected for a car insurance claim, and never shared", "alert": true}
}

test_never_items_refused_even_if_listed if {
	every item in ["bank.balance", "vehicle.location_history"] {
		gateway.decisions[item].verdict == "refuse" with input as {
			"mandate": object.union(mandate, {"items": [item], "reserved_for_expert": [item]}),
			"recipient_role": "expert", "items": [item],
		}
	}
}

test_revoked_mandate_refuses_everything if {
	d := gateway.decisions with input as {
		"mandate": object.union(mandate, {"revoked": true}),
		"recipient_role": "insurer", "items": ["vehicle.plate", "vehicle.vin"],
	}
	d["vehicle.plate"] == {"verdict": "refuse", "reason": "mandate revoked by Dana", "alert": false}
	d["vehicle.vin"].verdict == "refuse"
}

test_missing_revoked_flag_is_treated_as_revoked if {
	gateway.decisions["vehicle.plate"].verdict == "refuse" with input as {
		"mandate": object.remove(mandate, ["revoked"]),
		"recipient_role": "insurer", "items": ["vehicle.plate"],
	}
}

test_unknown_item_refused if {
	decide("vehicle.*", "insurer") == {"verdict": "refuse", "reason": "not in the catalogue", "alert": false}
}

test_unknown_purpose_label_falls_back_to_its_id if {
	gateway.decisions["vehicle.vin"].reason == "not expected for a home_claim" with input as {
		"mandate": object.union(mandate, {"purpose": "home_claim"}),
		"recipient_role": "insurer", "items": ["vehicle.vin"],
	}
}

test_one_decision_per_requested_item if {
	d := gateway.decisions with input as {"mandate": mandate, "recipient_role": "insurer", "items": ["vehicle.plate", "bank.balance", "vehicle.vin"]}
	count(d) == 3
}
