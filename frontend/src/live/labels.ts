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
  estimate: "הערכת תיקון",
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
  "personal.full_name": "שם מלא",
  "personal.first_name": "שם פרטי",
  "personal.phone": "טלפון",
  "personal.phone_masked": "טלפון (שתי ספרות אחרונות)",
  "personal.email": "דוא״ל",
  "personal.birth_date": "תאריך לידה",
  "personal.age_over_18": "בגירה (מעל גיל 18)",
  "personal.age_over_24": "מעל גיל 24",
  "personal.national_id": "תעודת זהות",
  "payment.card": "כרטיס אשראי",
  "health.allergies": "אלרגיות",
  "health.medications": "תרופות",
  "health.chronic_condition": "מצב כרוני",
  "health.er_report_exists": "קיים דוח חדר מיון",
  "finance.salary": "שכר מדויק",
  "finance.salary_range": "טווח שכר",
  "finance.existing_loans": "הלוואות קיימות",
  "finance.existing_loans_exists": "יש הלוואות קיימות",
  "bank.covers_deposit": "היתרה מכסה את המקדמה",
  "bank.covers_deductible": "היתרה מכסה את ההשתתפות העצמית",
  "work.employer": "מעסיק",
  "work.job_title": "תפקיד",
  "work.cv_summary": "תקציר קורות חיים",
  "work.cv_exists": "קיימים קורות חיים",
  "home.current_rent": "שכר דירה נוכחי",
  "location.history": "היסטוריית מיקום",
  "messages.private_emails": "הודעות דוא״ל פרטיות",
  "vehicle.crash_city": "עיר התאונה",
  "vehicle.damage_report_exists": "קיים דוח נזקים",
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
