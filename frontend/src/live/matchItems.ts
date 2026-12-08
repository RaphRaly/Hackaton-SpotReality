import { ITEM_LABEL } from "./labels";

// Suggestions for the form. Dana's policy checks every field the user actually submits.
// English, French and Hebrew terms. Hebrew terms are written without the attached prefixes (ה, ב, ל, ו, מ, ש, כ).
const terms: Record<string, string[]> = {
  "vehicle.plate": ["license plate", "plate number", "number plate", "immatriculation", "plaque", "מספר רישוי", "רישוי", "לוחית", "מספר רכב"],
  "vehicle.vin": ["vin", "numero de chassis", "שלדה"],
  "vehicle.drivable": ["drivable", "roulante", "peut rouler", "נוסע", "ניתן לנסיעה", "כשיר לנסיעה", "יכול לנסוע", "ניתן לנהוג"],
  "vehicle.damage_report": ["damage", "damages", "degats", "dommages", "נזק", "נזקים", "דוח נזקים"],
  "vehicle.crash_location": ["accident location", "lieu de l accident", "מיקום תאונה", "מקום תאונה", "זירת תאונה", "איפה קרתה תאונה"],
  "vehicle.odometer": ["odometer", "kilometrage", "קילומטראז", "קילומטרים", "מד אוץ", "מד מרחק"],
  "vehicle.service_history": ["maintenance history", "historique d entretien", "היסטוריית טיפולים", "היסטוריית שירות", "טיפולים", "תחזוקה", "יומן טיפולים"],
  "vehicle.location_history": ["location history", "historique des trajets", "היסטוריית מיקומים", "היסטוריית נסיעות", "איפה רכב", "היכן רכב", "מיקום רכב", "מיקום נוכחי", "מיקומי רכב", "gps"],
  "health.er_report": ["emergency room", "rapport des urgences", "חדר מיון", "דוח מיון", "מיון", "נפצע", "נפצעה", "נפצעו", "פציעה", "פציעות", "פצועה", "פצוע", "דוח רפואי", "נפגעה", "נפגע"],
  "bank.balance": ["account balance", "solde bancaire", "solde du compte", "יתרת חשבון", "יתרה בחשבון", "יתרת בנק", "מצב חשבון", "חשבון בנק", "יתרה"],
  "address.full": ["street address", "adresse complete", "כתובת מלאה", "כתובת מגורים", "כתובת", "רחוב"],
  "address.city": ["ville", "עיר", "עיר מגורים"],
  "driver.birth_date": ["birthday", "birth date", "date de naissance", "תאריך לידה", "יום הולדת"],
  "driver.age_over_24": ["over 24", "plus de 24 ans", "מעל 24", "מעל גיל 24", "יותר מ 24"],
};

const PREFIXES = "והבלמשכ";

function words(text: string) {
  return text.toLowerCase().normalize("NFD")
    .replace(/[̀-֑ͯ-ׇ]/g, "")   // accents, Hebrew points and cantillation
    .replace(/[׳״'"`’]/g, "")                       // geresh, gershayim, apostrophes inside words
    .replace(/[^a-z0-9א-ת]+/g, " ").trim();
}

// A Hebrew word may carry up to two attached prefix letters ("הרישוי", "ובדוח").
function sameWord(token: string, term: string) {
  if (token === term) return true;
  if (!/[א-ת]/.test(term) || token.length - term.length < 1 || token.length - term.length > 2 || !token.endsWith(term)) return false;
  return [...token.slice(0, token.length - term.length)].every(ch => PREFIXES.includes(ch));
}

function contains(tokens: string[], term: string) {
  const wanted = words(term).split(" ");
  return tokens.some((_, i) => wanted.every((w, k) => i + k < tokens.length && sameWord(tokens[i + k], w)));
}

export function matchingItems(message: string) {
  const tokens = words(message).split(" ").filter(Boolean);
  return Object.keys(ITEM_LABEL).filter(id => [ITEM_LABEL[id], id, ...terms[id] ?? []].some(term => contains(tokens, term)));
}
