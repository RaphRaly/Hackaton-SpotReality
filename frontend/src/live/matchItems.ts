import { ITEM_LABEL } from "./labels";

// Suggestions for the form. Dana's policy checks every field the user actually submits.
const terms: Record<string, string[]> = {
  "vehicle.plate": ["license plate", "plate number", "number plate", "immatriculation", "plaque"],
  "vehicle.vin": ["vin", "numero de chassis"],
  "vehicle.drivable": ["drivable", "roulante", "peut rouler"],
  "vehicle.damage_report": ["damage", "damages", "degats", "dommages"],
  "vehicle.crash_location": ["accident location", "lieu de l accident"],
  "vehicle.odometer": ["odometer", "kilometrage"],
  "vehicle.service_history": ["maintenance history", "historique d entretien"],
  "vehicle.location_history": ["location history", "historique des trajets"],
  "health.er_report": ["emergency room", "rapport des urgences"],
  "bank.balance": ["account balance", "solde bancaire", "solde du compte"],
  "address.full": ["street address", "adresse complete"],
  "address.city": ["ville"],
  "driver.birth_date": ["birthday", "birth date", "date de naissance"],
  "driver.age_over_24": ["over 24", "plus de 24 ans"],
};

function words(text: string) {
  return text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
}

export function matchingItems(message: string) {
  const text = ` ${words(message)} `;
  return Object.keys(ITEM_LABEL).filter(id =>
    [ITEM_LABEL[id], id, ...terms[id] ?? []].some(term => text.includes(` ${words(term)} `))
  );
}
