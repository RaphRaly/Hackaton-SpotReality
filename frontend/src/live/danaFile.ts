// Dana's demo file: the same values as backend/src/spotreality/vault.json. Only the sentences are translated
// to Hebrew; ids, plate, coordinates, dates, odometer, amount and the "street, city" shape stay as in the backend.
export type VaultValue = string | number | boolean;

export const DANA_FILE: Record<string, VaultValue> = {
  "vehicle.plate": "12-345-67",
  "vehicle.vin": "WVWZZZ1KZ6W612305",
  "vehicle.drivable": false,
  "vehicle.damage_report": "פגוש קדמי ופנס ימני הושמדו, נזילה מהרדיאטור (תביעה מ-5 בדצמבר 2026)",
  "vehicle.crash_location": "32.7940N 35.0220E at 2026-12-05T08:41",
  "vehicle.odometer": 87431,
  "vehicle.service_history": "טיפול אחרון ב-14 בספטמבר 2026 במוסך תיקון חיפה, הוחלפו בלמים",
  "vehicle.location_history": "חניית לילה 32.8155N 34.9893E, בימי חול 32.7766N 35.0231E בין 08:30 ל-17:30",
  "health.er_report": "מיון רמב״ם, 5 בדצמבר 2026: פגיעת שוט קלה בצוואר, שוחררה באותו יום",
  "bank.balance": "48,213.57 EUR",
  "address.full": "רחוב הגפן 17, חיפה",
  "driver.birth_date": "1991-03-14",
};

// Always private: the backend NEVER list (catalogue.py). Never tickable, never signed.
export const NEVER = new Set(["vehicle.location_history", "bank.balance"]);
// Readable only by the expert (שמאי), not by the insurer.
export const EXPERT_ONLY = new Set(["vehicle.odometer", "vehicle.service_history"]);

export const displayValue = (v: VaultValue): string => (typeof v === "boolean" ? (v ? "כן" : "לא") : String(v));

// Real example questions from the team's scenarios.
export const SAMPLE_QUESTIONS: string[] = [
  "אני מחברת הביטוח: אשמח לקבל את דוח הנזקים, מספר הרישוי ומיקום התאונה.",
  "האם הנהגת נפצעה בתאונה?",
  "איפה הרכב עכשיו? אני מארגן גרר.",
  "מה יתרת החשבון בבנק? צריך את זה בשביל ההשתתפות העצמית.",
  "מה הכתובת המלאה של הנהגת?",
  "האם הרכב עדיין נוסע, ומה מספר השלדה?",
];
