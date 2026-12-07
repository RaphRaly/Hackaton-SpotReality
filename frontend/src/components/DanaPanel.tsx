// Dana's phone: the Guard's draft, signing, the Inspector's questions, revoking.
import { useState } from "react";
import { last, post, type SrEvent } from "../api";
import { label } from "../labels";
import type { Progress } from "../model";

export default function DanaPanel({ events, next }: { events: SrEvent[]; next?: Progress["target"] }) {
  const mine = events.filter((e) => e.side === "dana");
  const draft = last(mine, "mandate.drafted")?.payload;
  const signed = last(mine, "mandate.signed")?.payload;
  const revoked = !!last(mine, "mandate.revoked");
  const resolved = new Set(mine.filter((e) => e.type === "inspector.resolved").map((e) => `${e.payload.request_id}/${e.payload.item}`));
  const questions = mine.filter((e) => e.type === "inspector.proposal" && !resolved.has(`${e.payload.request_id}/${e.payload.item}`));
  const [unticked, setUnticked] = useState<string[]>([]);
  const [error, setError] = useState("");
  const act = (f: () => Promise<unknown>) => f().then(() => setError("")).catch((e) => setError(String(e.message)));
  const ring = (t: Progress["target"]) => (next === t ? " next-action" : "");

  return (
    <section aria-label="Dana's phone" className="rounded-[2rem] border-[6px] border-ink bg-sheet p-5 space-y-5 shadow-[0_12px_0_-6px_rgb(27_42_65/0.25)]">
      <header>
        <h2 className="text-2xl font-bold">Dana</h2>
        <p className="text-muted">Her phone. She decides what leaves.</p>
      </header>

      {!draft && (
        <div className="space-y-3">
          <p>Dana had a car accident on 5 December. Her AI agent can handle the claim with the insurer's agent.</p>
          <button className={"w-full rounded-xl bg-ink text-sheet p-4 text-lg font-bold" + ring("dana-prepare")}
            onClick={() => act(() => post("dana", "/api/mandate/draft", { purpose: "car_claim" }))}>
            Prepare my car claim
          </button>
        </div>
      )}

      {draft && !signed && (
        <div className="space-y-3">
          <p><b className="text-guard">The Guard</b> knows nothing about Dana. For a car claim, an insurer normally needs:</p>
          <ul className="space-y-1">
            {draft.expected.map((i: string) => (
              <li key={i}>
                <label className="flex gap-3 items-center py-1">
                  <input type="checkbox" className="size-5 accent-ok" checked={!unticked.includes(i)}
                    onChange={(e) => setUnticked(e.target.checked ? unticked.filter((x) => x !== i) : [...unticked, i])} />
                  {label(i)}
                </label>
              </li>
            ))}
          </ul>
          <p className="text-muted">Only for the assessor (שמאי): {draft.reserved_for_expert.map(label).join(", ")}.</p>
          <button className={"w-full rounded-xl bg-ok text-sheet p-4 text-lg font-bold" + ring("dana-sign")}
            onClick={() => act(() => post("dana", "/api/mandate/sign", {
              purpose: draft.purpose,
              items: [...draft.expected.filter((i: string) => !unticked.includes(i)), ...draft.reserved_for_expert],
            }))}>
            Sign and share for 48 hours
          </button>
        </div>
      )}

      {signed && (
        <div className={"rounded-xl border-2 p-3 " + (revoked ? "border-stamp" : "border-ok")}>
          <p className="font-bold">{revoked ? "Mandate revoked" : "Mandate signed"}</p>
          <p className="text-muted">{signed.items.map(label).join(", ")}.</p>
        </div>
      )}

      {questions.map((e) => (
        <div key={e.id} className={"rounded-xl border-2 border-inspect p-4 space-y-3" + ring("dana-inspector")}>
          <p><b className="text-inspect">The Inspector</b>: the insurer asked for <b>{label(e.payload.item)}</b>.</p>
          <p>{e.payload.why}</p>
          <p>Send the <b>{label(e.payload.derived_item)}</b> instead?</p>
          <div className="flex gap-3">
            <button className="flex-1 rounded-lg bg-inspect text-sheet p-3 font-bold"
              onClick={() => act(() => post("dana", "/api/inspector/decision", { request_id: e.payload.request_id, item: e.payload.item, accept: true }))}>
              Send the {label(e.payload.derived_item)}
            </button>
            <button className="flex-1 rounded-lg border-2 border-ink p-3 font-bold"
              onClick={() => act(() => post("dana", "/api/inspector/decision", { request_id: e.payload.request_id, item: e.payload.item, accept: false }))}>
              Send nothing
            </button>
          </div>
        </div>
      ))}

      {signed && !revoked && (
        <button className="w-full rounded-xl border-2 border-stamp text-stamp p-3 font-bold" onClick={() => act(() => post("dana", "/api/mandate/revoke"))}>
          Revoke the mandate
        </button>
      )}
      {error && <p role="alert" className="text-stamp">{error}</p>}
    </section>
  );
}
