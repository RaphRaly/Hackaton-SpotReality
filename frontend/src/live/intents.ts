// The home page's six example intents, one per frozen purpose, and the client-side hint that maps a typed intent
// to a purpose. No match: the intent goes to Dana's live Guard as free text (it becomes a custom purpose).
export const INTENT_CHIPS: { text: string; purpose: string }[] = [
  { text: "תזמין לי פיצה משפחתית עם זיתים", purpose: "food_delivery" },
  { text: "תגיש תביעה על התאונה מה-5 בדצמבר", purpose: "car_claim" },
  { text: "תבדוק זכאות למשכנתא", purpose: "mortgage" },
  { text: "תגיש מועמדות למשרת מנהלת פרויקטים", purpose: "job_application" },
  { text: "תקבע לי תור לרופא עור", purpose: "medical_appointment" },
  { text: "תגיש בקשה לשכור דירה בחיפה", purpose: "apartment_rental" },
];

const KEYWORDS: [string, RegExp][] = [
  ["mortgage", /משכנתא|משכנתה/],
  ["car_claim", /תאונה|תביעה|ביטוח|פוליסה/],
  ["job_application", /מועמדות|משרת|משרה|קורות חיים|מחפשת עבודה/],
  ["medical_appointment", /תור ל|רופא|מרפאה|קופת חולים/],
  ["apartment_rental", /לשכור|שכירות|שוכרת/],
  ["food_delivery", /פיצה|המבורגר|סושי|משלוח|תזמין|פלאפל|שווארמה/],
];

/** A purpose id when the intent is one of the chips or clearly names a frozen purpose; null: let the live Guard decide. */
export function purposeHint(intent: string): string | null {
  const text = intent.trim();
  const chip = INTENT_CHIPS.find(c => c.text === text);
  if (chip) return chip.purpose;
  return KEYWORDS.find(([, re]) => re.test(text))?.[0] ?? null;
}

// Where an item shows in Dana's memory view.
export const DOMAINS: { id: string; label: string }[] = [
  { id: "identity", label: "זהות" }, { id: "address", label: "כתובת" }, { id: "vehicle", label: "רכב" },
  { id: "health", label: "בריאות" }, { id: "finance", label: "כספים" }, { id: "work", label: "עבודה" },
  { id: "home", label: "בית" }, { id: "messages", label: "הודעות" },
];
export function domainOf(item: string): string {
  const head = item.split(".")[0];
  if (head === "personal" || item === "driver.birth_date") return "identity";
  if (head === "address" || head === "location") return "address";
  if (head === "bank" || head === "payment" || head === "finance") return "finance";
  return head;
}

// NEVER items worth showing as "always private" on a purpose's checklist, besides the ones its template names.
export const NEVER_NEARBY: Record<string, string[]> = {
  car_claim: ["vehicle.location_history", "bank.balance"], mortgage: ["bank.balance"], food_delivery: ["payment.card"],
  apartment_rental: ["bank.balance"], job_application: ["messages.private_emails"], medical_appointment: ["payment.card"],
};
