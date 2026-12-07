"""The catalogue: the closed list of items, purpose templates and derived items.

Source of truth: docs/06-catalogue.md. Keep the two in step.
"""

from dataclasses import dataclass
from typing import Callable

# item id -> domain
ITEMS: dict[str, str] = {
    "vehicle.plate": "vehicle",
    "vehicle.vin": "vehicle",
    "vehicle.drivable": "vehicle",
    "vehicle.damage_report": "vehicle",
    "vehicle.crash_location": "vehicle",
    "vehicle.odometer": "vehicle",
    "vehicle.service_history": "vehicle",
    "vehicle.location_history": "vehicle",
    "health.er_report": "health",
    "bank.balance": "bank",
    "address.full": "personal",
    "address.city": "personal",
    "driver.birth_date": "personal",
    "driver.age_over_24": "personal",
}

# Never shareable, whatever the mandate says.
NEVER: frozenset[str] = frozenset({"vehicle.location_history", "bank.balance"})

# Readable only by a recipient with the expert role (assessor, שמאי).
RESERVED_FOR_EXPERT: frozenset[str] = frozenset({"vehicle.odometer", "vehicle.service_history"})

# Purpose templates: generated once by an LLM, reviewed, then frozen here.
PURPOSE_TEMPLATES: dict[str, frozenset[str]] = {
    "car_claim": frozenset({
        "vehicle.plate",
        "vehicle.vin",
        "vehicle.drivable",
        "vehicle.damage_report",
        "vehicle.crash_location",
        "health.er_report",
        "address.city",
        "driver.age_over_24",
    }),
}

PURPOSE_LABELS: dict[str, str] = {"car_claim": "car insurance claim"}


@dataclass(frozen=True)
class Derivation:
    derived_item: str
    compute: Callable[[object], object]
    why: str


def _city(address: object) -> str:
    # Vault format: "street, city"
    return str(address).split(",")[-1].strip()


def _over_24(birth_date: object) -> bool:
    year = int(str(birth_date)[:4])
    return 2026 - year > 24  # demo date: Dec 2026, day precision not needed here


# Derived items are computed by code. The Inspector proposes them, it never writes values.
DERIVATIONS: dict[str, Derivation] = {
    "address.full": Derivation(
        "address.city",
        _city,
        "A full address reveals where Dana sleeps and when the house is empty. The city is enough for a car claim.",
    ),
    "driver.birth_date": Derivation(
        "driver.age_over_24",
        _over_24,
        "An exact birth date helps identify Dana. The policy only needs to know whether the driver is over 24.",
    ),
}


def is_item(item_id: str) -> bool:
    return item_id in ITEMS


def expected(purpose: str) -> frozenset[str]:
    """The Guard's expected list. Deterministic on stage: reads the frozen template."""
    return PURPOSE_TEMPLATES.get(purpose, frozenset())
