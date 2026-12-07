// Plain-language names for catalogue items and gateway steps. The ids stay in the code and the log.
export const ITEM_LABEL: Record<string, string> = {
  "vehicle.plate": "Licence plate",
  "vehicle.vin": "Chassis number",
  "vehicle.drivable": "Car still drivable",
  "vehicle.damage_report": "Damage report",
  "vehicle.crash_location": "Where the crash happened",
  "vehicle.odometer": "Mileage",
  "vehicle.service_history": "Service history",
  "vehicle.location_history": "Where the car goes every day",
  "health.er_report": "ER report",
  "bank.balance": "Bank balance",
  "address.full": "Full home address",
  "address.city": "City",
  "driver.birth_date": "Date of birth",
  "driver.age_over_24": "Driver is over 24",
};

export const label = (item: string) => ITEM_LABEL[item] ?? item;

export const STEP_LABEL: Record<string, string> = {
  schema_and_sender: "Identity check",
  mandate_signature: "Mandate signature",
  revocation_and_expiry: "Mandate still valid",
  budget: "Request budget",
};

export function plainValue(v: unknown): string {
  if (typeof v === "boolean") return v ? "yes" : "no";
  if (typeof v === "number") return v.toLocaleString("en-US");
  return String(v);
}
