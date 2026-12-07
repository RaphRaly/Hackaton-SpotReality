# Step 5 of the gateway: is the item allowed by the mandate for this recipient?
# TODO(P2, spike S5): the gateway calls this instead of its Python check.
package spotreality.gateway

import rego.v1

never := {"vehicle.location_history", "bank.balance"}

reserved_for_expert := {"vehicle.odometer", "vehicle.service_history"}

default allow := false

allow if {
	not input.item in never
	not input.mandate.revoked
	input.item in input.mandate.items
}

allow if {
	input.recipient_role == "expert"
	input.item in reserved_for_expert
	input.item in input.mandate.reserved_for_expert
	not input.mandate.revoked
}
