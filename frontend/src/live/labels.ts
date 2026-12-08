// Plain names for the catalogue items and the gateway's steps. The ids stay in the code and the log.
export const ITEM_LABEL: Record<string, string> = {
  "vehicle.plate": "Licence plate",
  "vehicle.vin": "Chassis number",
  "vehicle.drivable": "Car still drivable",
  "vehicle.damage_report": "Damage report",
  "vehicle.crash_location": "Crash location",
  "vehicle.odometer": "Mileage",
  "vehicle.service_history": "Service history",
  "vehicle.location_history": "Car locations",
  "health.er_report": "ER report",
  "bank.balance": "Bank balance",
  "address.full": "Full address",
  "address.city": "City",
  "driver.birth_date": "Date of birth",
  "driver.age_over_24": "Driver over 24",
};
// The same items in Hebrew, for the RTL assistant.
export const ITEM_LABEL_HE: Record<string, string> = {
  "vehicle.plate": "מספר רישוי",
  "vehicle.vin": "מספר שלדה",
  "vehicle.drivable": "האם הרכב עדיין נוסע",
  "vehicle.damage_report": "דוח נזקים",
  "vehicle.crash_location": "מיקום התאונה",
  "vehicle.odometer": "קילומטראז׳",
  "vehicle.service_history": "היסטוריית טיפולים",
  "vehicle.location_history": "היסטוריית מיקומים",
  "health.er_report": "דוח חדר מיון",
  "bank.balance": "יתרת חשבון בנק",
  "address.full": "כתובת מלאה",
  "address.city": "עיר מגורים",
  "driver.birth_date": "תאריך לידה",
  "driver.age_over_24": "נהגת מעל גיל 24",
};
// An id with no Hebrew label is shown as is, as a left-to-right island so it never garbles the RTL line.
export const labelHe = (item: string) => ITEM_LABEL_HE[item] ?? `\u2066${item}\u2069`;
export const labelsHe = (items: string[]) => items.map(labelHe).join(", ");

export const label = (item: string) => ITEM_LABEL[item] ?? item;
export const labels = (items: string[]) => items.map(label).join(", ");

export const STEP_LABEL: Record<string, string> = {
  schema_and_sender: "identity check",
  mandate_signature: "mandate check",
  revocation_and_expiry: "mandate no longer valid",
  budget: "request budget",
  leak_scan: "final leak check",
};

export function plain(v: unknown): string {
  if (typeof v === "boolean") return v ? "yes" : "no";
  if (typeof v === "number") return v.toLocaleString("en-US");
  return String(v);
}
