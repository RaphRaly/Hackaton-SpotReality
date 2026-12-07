// Dana's phone: the Guard's draft, sign, Inspector proposals, revoke. SKELETON: P4 owns the design.
import { useState } from "react";
import { last, post, useEvents } from "../api";

export default function Dana() {
  const events = useEvents(["dana"]);
  const draft = last(events, "mandate.drafted")?.payload;
  const signed = last(events, "mandate.signed")?.payload;
  const resolved = new Set(events.filter((e) => e.type === "inspector.resolved").map((e) => `${e.payload.request_id}/${e.payload.item}`));
  const proposals = events.filter((e) => e.type === "inspector.proposal" && !resolved.has(`${e.payload.request_id}/${e.payload.item}`));
  const [ticked, setTicked] = useState<string[] | null>(null);
  const [error, setError] = useState("");
  const items: string[] = ticked ?? draft?.expected ?? [];

  const act = (f: () => Promise<unknown>) => f().then(() => setError("")).catch((e) => setError(String(e.message)));

  return (
    <main className="p-5 space-y-5 text-lg max-w-md mx-auto">
      <h1 className="text-2xl font-bold">Dana</h1>
      {!draft && (
        <button className="w-full rounded-xl bg-sky-600 p-4" onClick={() => act(() => post("dana", "/api/mandate/draft", { purpose: "car_claim" }))}>
          Prepare my car claim
        </button>
      )}
      {draft && !signed && (
        <section className="space-y-2">
          <p className="text-slate-400">The Guard expects these items for a car claim:</p>
          {draft.expected.map((i: string) => (
            <label key={i} className="flex gap-3 items-center">
              <input type="checkbox" checked={items.includes(i)}
                onChange={(e) => setTicked(e.target.checked ? [...items, i] : items.filter((x) => x !== i))} />
              <span className="font-mono text-base">{i}</span>
            </label>
          ))}
          {draft.unexpected.length > 0 && <p className="text-amber-400">Not expected: {draft.unexpected.join(", ")}</p>}
          <button className="w-full rounded-xl bg-emerald-600 p-4"
            onClick={() => act(() => post("dana", "/api/mandate/sign", { purpose: draft.purpose, items: [...items, ...draft.reserved_for_expert] }))}>
            Sign (48 h)
          </button>
        </section>
      )}
      {signed && <p className="text-emerald-400">Mandate signed: {signed.items.length} items.</p>}
      {proposals.map((e) => (
        <section key={e.id} className="rounded-xl border border-sky-500 p-4 space-y-3">
          <p>The insurer asked for <b>{e.payload.item}</b>. {e.payload.why}</p>
          <p>Send <b>{e.payload.derived_item}</b> instead?</p>
          <div className="flex gap-3">
            <button className="flex-1 rounded-lg bg-sky-600 p-3" onClick={() => act(() => post("dana", "/api/inspector/decision", { request_id: e.payload.request_id, item: e.payload.item, accept: true }))}>Yes</button>
            <button className="flex-1 rounded-lg bg-slate-700 p-3" onClick={() => act(() => post("dana", "/api/inspector/decision", { request_id: e.payload.request_id, item: e.payload.item, accept: false }))}>Keep it</button>
          </div>
        </section>
      ))}
      {signed && (
        <button className="w-full rounded-xl bg-red-700 p-3" onClick={() => act(() => post("dana", "/api/mandate/revoke"))}>Revoke</button>
      )}
      {error && <p className="text-red-400">{error}</p>}
    </main>
  );
}
