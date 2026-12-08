package spotreality.tasks_test

import data.spotreality.tasks
import rego.v1

base := {"items": ["given_name"], "granted": ["given_name", "tel"], "never": ["card_number"], "site": "pizza.example",
	"recipient": "pizza.example", "active": true, "reads_left": 3}

decide(over) := d if {
	d := tasks.decisions with input as object.union(base, over)
}

test_granted_item_passes if {
	decide({})["given_name"].verdict == "pass"
}

test_item_not_granted_refused if {
	decide({"items": ["national_id"]})["national_id"].verdict == "refuse"
}

test_never_refused_even_if_granted if {
	decide({"items": ["card_number"], "granted": ["card_number"]})["card_number"].reason == "never released to an agent: Dana types it herself"
}

test_other_site_refused if {
	decide({"site": "evil.example"})["given_name"].verdict == "refuse"
}

test_inactive_refused if {
	decide({"active": false})["given_name"].verdict == "refuse"
}

test_missing_active_refused if {
	d := tasks.decisions with input as object.remove(base, ["active"])
	d["given_name"].verdict == "refuse"
}

test_budget_used_refused if {
	decide({"reads_left": 0})["given_name"].verdict == "refuse"
}
