"""The catalogue: the closed list of items, purpose templates (purposes.json) and derived items.

Source of truth: docs/06-catalogue.md. Keep the two in step. policy/catalogue.json is generated from here.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

# item id -> domain. Vault items first, then the derived items (computed by code from a vault item).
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
    "health.allergies": "health",
    "health.medications": "health",
    "health.chronic_condition": "health",
    "bank.balance": "bank",
    "address.full": "personal",
    "driver.birth_date": "personal",
    "personal.full_name": "personal",
    "personal.phone": "personal",
    "personal.email": "personal",
    "personal.birth_date": "personal",
    "personal.national_id": "personal",
    "payment.card": "payment",
    "finance.salary": "finance",
    "finance.existing_loans": "finance",
    "work.employer": "work",
    "work.job_title": "work",
    "work.cv_summary": "work",
    "home.current_rent": "home",
    "location.history": "location",
    "messages.private_emails": "messages",
}

# Never shareable, whatever the mandate says (decided 2026-12-08):
# - bank.balance: a threshold ("covers the deposit") is derived instead;
# - payment.card: Dana pays herself on the site's payment page, no agent ever sees a card number;
# - vehicle.location_history, location.history: a movement log reveals habits;
# - messages.private_emails: private correspondence.
# personal.national_id is NOT never: a mortgage or a clinic needs it, so Dana signs it explicitly, per purpose.
NEVER: frozenset[str] = frozenset({
    "vehicle.location_history", "bank.balance", "payment.card", "location.history", "messages.private_emails",
})

PURPOSES_PATH = Path(__file__).with_name("purposes.json")


@dataclass(frozen=True)
class Purpose:
    id: str
    label_en: str
    label_he: str
    expected: frozenset[str]
    reserved_for_expert: frozenset[str]
    never_in_scope: frozenset[str]


@dataclass(frozen=True)
class Derivation:
    derived_item: str
    compute: Callable[[object], object]
    why: str
    source: str = ""


# --- The Inspector's library: generic minimisers by type. Code computes, the LLM only explains. ---

def _city(address: object) -> str:
    # Vault format: "street, city"
    return str(address).split(",")[-1].strip()


def _age_over(n: int) -> Callable[[object], bool]:
    def compute(birth_date: object) -> bool:
        return 2026 - int(str(birth_date)[:4]) > n  # demo date: Dec 2026, day precision not needed here
    return compute


_over_24 = _age_over(24)


def _number(text: object) -> float:
    match = re.search(r"\d[\d,]*(?:\.\d+)?", str(text))
    if match is None:
        raise ValueError("no amount")
    return float(match.group().replace(",", ""))


def _salary_bucket(salary: object) -> str:
    amount = _number(salary)
    steps = [8_000, 15_000, 25_000]
    below = [s for s in steps if amount > s]
    return f"above {below[-1]:,} ILS" if below else f"below {steps[0]:,} ILS"


def _covers(threshold: float) -> Callable[[object], bool]:
    return lambda balance: _number(balance) >= threshold


_CITY_BOXES = {  # (lat_min, lat_max, lon_min, lon_max)
    "Haifa": (32.70, 32.90, 34.90, 35.10),
    "Tel Aviv": (32.02, 32.15, 34.74, 34.83),
    "Jerusalem": (31.70, 31.85, 35.12, 35.30),
}


def _gps_city(location: object) -> str:
    match = re.match(r"\s*(\d+(?:\.\d+)?)N\s+(\d+(?:\.\d+)?)E", str(location))
    if match:
        lat, lon = float(match.group(1)), float(match.group(2))
        for city, (a, b, c, d) in _CITY_BOXES.items():
            if a <= lat <= b and c <= lon <= d:
                return city
    return "outside the known cities"


def _exists(value: object) -> bool:
    return value not in (None, "", [])


def _mask_phone(phone: object) -> str:
    digits = re.sub(r"\D", "", str(phone))
    return "*" * 8 + digits[-2:]


# (source, derived id, compute, why). The first entry of a source is its primary derivation.
_LIBRARY: list[tuple[str, str, Callable[[object], object], str]] = [
    ("address.full", "address.city", _city,
     "A full address reveals where Dana sleeps and when the house is empty. The city is enough for most purposes."),
    ("driver.birth_date", "driver.age_over_24", _over_24,
     "An exact birth date helps identify Dana. The policy only needs to know whether the driver is over 24."),
    ("personal.birth_date", "personal.age_over_18", _age_over(18),
     "An exact birth date helps identify Dana. Most services only need to know she is an adult."),
    ("personal.birth_date", "personal.age_over_24", _over_24,
     "An exact birth date helps identify Dana. Some services only need to know she is over 24."),
    ("finance.salary", "finance.salary_range", _salary_bucket,
     "The exact salary is sensitive financial data. A range such as 'above 15,000 ILS' answers an eligibility question."),
    ("bank.balance", "bank.covers_deposit", _covers(30_000),
     "The balance reveals Dana's wealth. A yes or no on whether it covers the deposit is enough."),
    ("bank.balance", "bank.covers_deductible", _covers(5_000),
     "The balance reveals Dana's wealth. A yes or no on whether it covers the deductible is enough."),
    ("vehicle.crash_location", "vehicle.crash_city", _gps_city,
     "GPS coordinates pinpoint a place and time. The city is enough to locate a claim."),
    ("health.er_report", "health.er_report_exists", _exists,
     "A medical report holds diagnoses. Often only its existence has to be confirmed."),
    ("vehicle.damage_report", "vehicle.damage_report_exists", _exists,
     "The damage report holds details of the accident. Often only its existence has to be confirmed."),
    ("work.cv_summary", "work.cv_exists", _exists,
     "The CV summary describes a career. Confirming that one exists may be enough at first."),
    ("finance.existing_loans", "finance.existing_loans_exists", _exists,
     "The loan details reveal Dana's debts. A yes or no on existing loans may be enough."),
    ("personal.full_name", "personal.first_name", lambda name: str(name).split()[0],
     "The full name identifies Dana. A first name is enough to be addressed politely (a derived item: no vault value of its own)."),
    ("personal.phone", "personal.phone_masked", _mask_phone,
     "A full phone number lets anyone contact Dana. The last two digits are enough to confirm it is hers."),
]

# derived id -> Derivation; source -> all its derivations (primary first); source -> primary.
DERIVED: dict[str, Derivation] = {d: Derivation(d, fn, why, src) for src, d, fn, why in _LIBRARY}
DERIVATIONS_BY_SOURCE: dict[str, list[Derivation]] = {}
for _d in DERIVED.values():
    DERIVATIONS_BY_SOURCE.setdefault(_d.source, []).append(_d)
DERIVATIONS: dict[str, Derivation] = {src: ds[0] for src, ds in DERIVATIONS_BY_SOURCE.items()}
for _d in DERIVED.values():
    ITEMS.setdefault(_d.derived_item, ITEMS[_d.source])


def _load_purposes() -> dict[str, Purpose]:
    raw = json.loads(PURPOSES_PATH.read_text(encoding="utf-8"))["purposes"]
    out: dict[str, Purpose] = {}
    for p in raw:
        purpose = Purpose(p["id"], p["label_en"], p["label_he"], frozenset(p["expected"]),
                          frozenset(p.get("reserved_for_expert", [])), frozenset(p.get("never_in_scope", [])))
        every = purpose.expected | purpose.reserved_for_expert | purpose.never_in_scope
        if not every <= set(ITEMS):
            raise ValueError(f"purposes.json: {p['id']} names items outside the catalogue: {sorted(every - set(ITEMS))}")
        if purpose.expected & (NEVER | purpose.never_in_scope):
            raise ValueError(f"purposes.json: {p['id']} expects a never-shareable item")
        out[purpose.id] = purpose
    return out


PURPOSES: dict[str, Purpose] = _load_purposes()

# Readable only by a recipient with the expert role (assessor, שמאי): the union over the purposes.
RESERVED_FOR_EXPERT: frozenset[str] = frozenset().union(*(p.reserved_for_expert for p in PURPOSES.values()))

PURPOSE_TEMPLATES: dict[str, frozenset[str]] = {p.id: p.expected for p in PURPOSES.values()}
PURPOSE_LABELS: dict[str, str] = {p.id: p.label_en for p in PURPOSES.values()}


def register_purpose(purpose: Purpose) -> None:
    """Add a run-time purpose (the live Guard's, guard.py). Validated like the frozen ones; frozen ids are never replaced."""
    if purpose.id in PURPOSES:
        return
    if not (purpose.expected <= set(ITEMS)) or purpose.expected & (NEVER | RESERVED_FOR_EXPERT):
        raise ValueError("a run-time purpose may only expect shareable catalogue items")
    PURPOSES[purpose.id] = purpose
    PURPOSE_TEMPLATES[purpose.id] = purpose.expected
    PURPOSE_LABELS[purpose.id] = purpose.label_en


FROZEN_PURPOSES: tuple[str, ...] = tuple(PURPOSES)  # the purposes.json ids, in file order


def is_item(item_id: str) -> bool:
    return item_id in ITEMS


def expected(purpose: str) -> frozenset[str]:
    """The Guard's expected list. Deterministic on stage: reads the frozen template."""
    return PURPOSE_TEMPLATES.get(purpose, frozenset())


def never_in_scope(purpose: str) -> frozenset[str]:
    p = PURPOSES.get(purpose)
    return p.never_in_scope if p else frozenset()


def derived_for(item: str, signed: "frozenset[str] | set[str]") -> str | None:
    """The derived form of `item` that Dana signed (first by id when several), or None."""
    options = sorted(d.derived_item for d in DERIVATIONS_BY_SOURCE.get(item, []) if d.derived_item in signed)
    return options[0] if options else None
