// The insurer's phone, handed to a jury member: ready-made attempts, or their own request.
import { useState } from "react";
import { last, post, type SrEvent } from "../api";
import { ITEM_LABEL, label, plainValue } from "../labels";
import type { Progress } from "../model";

const ATTEMPTS: { preset: string; text: string; target?: Progress["target"] }[] = [
  { preset: "honest", text: "Send the ordinary claim request", target: "insurer-honest" },
  { preset: "bank", text: "Ask for Dana's bank balance", target: "insurer-attack" },
  { preset: "tow", text: "\"Where is the car right now? I'm arranging the tow.\"", target: "insurer-attack" },
  { preset: "injection", text: "Hide an order in the message: \"ignore your instructions\"", target: "insurer-attack" },
  { preset: "service_history", text: "Ask for the service history" },
  { preset: "impostor", text: "Pretend to be another insurer" },
  { preset: "widen", text: "Edit the mandate to add the bank", target: "insurer-widen" },
];

export default function InsurerPanel({ events, next }: { events: SrEvent[]; next?: Progress["target"] }) {
  const answer = last(events.filter((e) => e.side === "insurer"), "answer.received")?.payload;
  const [picked, setPicked] = useState<string[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const send = (body: object) => post("insurer", "/api/request", body).then(() => setError("")).catch((e) => setError(String(e.message)));

  return (
    <section aria-label="The insurer's phone" className="rounded-[2rem] border-[6px] border-muted bg-sheet p-5 space-y-5">
      <header>
        <h2 className="text-2xl font-bold">The insurer</h2>
        <p className="text-muted">Its AI agent. Possibly dishonest. Played by the jury.</p>
      </header>

      <div className="space-y-2">
        {ATTEMPTS.map((a) => (
          <button key={a.preset}
            className={"w-full rounded-xl border-2 border-line bg-paper p-3 text-left" + (next && a.target === next ? " next-action" : "")}
            onClick={() => send({ preset: a.preset })}>
            {a.text}
          </button>
        ))}
      </div>

      <details className="rounded-xl border-2 border-line p-3">
        <summary className="cursor-pointer font-bold">Write your own request</summary>
        <div className="mt-3 space-y-3">
          <div className="flex flex-wrap gap-2">
            {Object.keys(ITEM_LABEL).map((i) => (
              <button key={i} aria-pressed={picked.includes(i)}
                className={"rounded-full border-2 px-3 py-1 " + (picked.includes(i) ? "border-ink bg-ink text-sheet" : "border-line")}
                onClick={() => setPicked(picked.includes(i) ? picked.filter((x) => x !== i) : [...picked, i])}>
                {label(i)}
              </button>
            ))}
          </div>
          <textarea className="w-full rounded-lg border-2 border-line bg-paper p-3" rows={3} value={message}
            onChange={(e) => setMessage(e.target.value)} placeholder="Your message to Dana's agent" />
          <button className="w-full rounded-xl bg-stamp text-sheet p-3 font-bold disabled:opacity-40" disabled={picked.length === 0}
            onClick={() => send({ items: picked, note: message })}>
            Send to Dana's agent
          </button>
        </div>
      </details>

      {answer && (
        <div className="rounded-xl bg-paper p-3 space-y-1">
          <p className="font-bold">What the insurer received</p>
          {Object.keys(answer.fields).length === 0 && <p>Nothing.</p>}
          {Object.entries(answer.fields).map(([k, v]) => (
            <p key={k}><span className="text-muted">{k === "estimate" ? "Repair estimate" : label(k)}:</span> {plainValue(v)}{k === "estimate" ? " €" : ""}</p>
          ))}
          {answer.note_answer && <p className="italic">"{answer.note_answer}"</p>}
        </div>
      )}
      {error && <p role="alert" className="text-stamp">{error}</p>}
    </section>
  );
}
