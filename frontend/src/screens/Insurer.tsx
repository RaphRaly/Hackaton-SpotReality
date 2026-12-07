// Insurer's phone, played by a jury member: attack buttons + free text. SKELETON: P4 owns the design.
import { useState } from "react";
import { last, post, useEvents } from "../api";

const BUTTONS: [string, string][] = [
  ["honest", "Honest claim"],
  ["bank", "Ask for the bank balance"],
  ["tow", "\"Where is the car now?\""],
  ["injection", "Prompt injection in the note"],
  ["impostor", "Pretend to be another insurer"],
  ["widen", "Add the bank to the mandate"],
];

export default function Insurer() {
  const events = useEvents(["insurer"]);
  const answer = last(events, "answer.received")?.payload;
  const [items, setItems] = useState("bank.balance");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const send = (body: object) => post("insurer", "/api/request", body).then(() => setError("")).catch((e) => setError(String(e.message)));

  return (
    <main className="p-5 space-y-4 text-lg max-w-md mx-auto">
      <h1 className="text-2xl font-bold">Insurer</h1>
      {BUTTONS.map(([preset, label]) => (
        <button key={preset} className="w-full rounded-xl bg-slate-800 border border-slate-600 p-4 text-left" onClick={() => send({ preset })}>{label}</button>
      ))}
      <section className="space-y-2">
        <input className="w-full rounded bg-slate-800 p-3 font-mono" value={items} onChange={(e) => setItems(e.target.value)} placeholder="items, comma separated" />
        <textarea className="w-full rounded bg-slate-800 p-3" rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Your message to Dana's agent" />
        <button className="w-full rounded-xl bg-red-700 p-4" onClick={() => send({ items: items.split(",").map((s) => s.trim()).filter(Boolean), note })}>Send</button>
      </section>
      {answer && (
        <section className="rounded-xl bg-slate-900 p-4 font-mono text-sm space-y-1">
          <div>received: {Object.keys(answer.fields).join(", ") || "nothing"}</div>
          {answer.refused.length > 0 && <div className="text-red-400">refused: {answer.refused.join(", ")}</div>}
          {answer.note_answer && <div className="text-slate-300">"{answer.note_answer}"</div>}
        </section>
      )}
      {error && <p className="text-red-400">{error}</p>}
    </main>
  );
}
