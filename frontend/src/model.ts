// Turns the raw event stream into what the screens show: one card per request, and the demo's progress.
import type { SrEvent } from "./api";

export type ItemFate =
  | { kind: "sent" }
  | { kind: "refused"; reason: string; guard: boolean }
  | { kind: "waiting"; reason: string }
  | { kind: "inspector"; derived: string; why: string; resolved?: boolean; accepted?: boolean };

export interface RequestView {
  id: string;
  sender: string;
  note: string;
  items: string[];
  fates: Record<string, ItemFate>;
  blockedAt?: { step: string; reason: string };
  llmSaw?: string[];
  noteAnswer?: string;
  estimate?: number;
  sent: Record<string, unknown>;
  done: boolean;
}

export function requests(events: SrEvent[]): RequestView[] {
  const byId = new Map<string, RequestView>();
  for (const e of events) {
    if (e.side !== "dana") continue;
    const p = e.payload;
    if (e.type === "request.received") {
      byId.set(p.request_id, { id: p.request_id, sender: p.sender, note: p.note, items: p.items, fates: {}, sent: {}, done: false });
      continue;
    }
    const r = p.request_id ? byId.get(p.request_id) : undefined;
    if (!r) continue;
    switch (e.type) {
      case "step.decided":
        if (p.step <= 4 && p.verdict === "refuse") r.blockedAt = { step: p.name, reason: p.reason };
        if (p.step === 5 && p.item) {
          if (p.verdict === "pass") r.fates[p.item] = { kind: "sent" };
          if (p.verdict === "refuse") r.fates[p.item] = { kind: "refused", reason: p.reason, guard: false };
          if (p.verdict === "ask") r.fates[p.item] = { kind: "waiting", reason: p.reason };
        }
        break;
      case "guard.alert":
        r.fates[p.item] = { kind: "refused", reason: p.reason, guard: true };
        break;
      case "inspector.proposal":
        r.fates[p.item] = { kind: "inspector", derived: p.derived_item, why: p.why };
        break;
      case "inspector.resolved": {
        const f = r.fates[p.item];
        if (f?.kind === "inspector") r.fates[p.item] = { ...f, resolved: true, accepted: p.accepted };
        break;
      }
      case "llm.context":
        r.llmSaw = p.items;
        break;
      case "sandbox.result":
        if (typeof p.output === "number") r.estimate = p.output;
        break;
      case "answer.sent":
        r.done = true;
        if (p.note_answer) r.noteAnswer = p.note_answer;
        Object.assign(r.sent, p.fields);
        break;
    }
  }
  return [...byId.values()];
}

export interface Progress {
  step: number; // index in STEPS of the next thing to do
  hint: string;
  target: "dana-prepare" | "dana-sign" | "insurer-honest" | "dana-inspector" | "insurer-attack" | "insurer-widen" | "none";
}

export const STEPS = [
  "Prepare the claim",
  "Sign the mandate",
  "Send the honest claim",
  "Answer the Inspector",
  "Attack as the jury",
  "Try to widen the mandate",
];

export function progress(events: SrEvent[]): Progress {
  const has = (t: string) => events.some((e) => e.type === t && e.side === "dana");
  const reqs = requests(events);
  const pendingInspector = reqs.some((r) => Object.values(r.fates).some((f) => f.kind === "inspector" && !f.resolved));
  const attacked = reqs.some((r) => r.blockedAt || Object.values(r.fates).some((f) => f.kind === "refused"));
  const widened = reqs.some((r) => r.blockedAt?.step === "mandate_signature");
  if (!has("mandate.drafted")) return { step: 0, target: "dana-prepare", hint: "On Dana's phone, ask her agent to prepare the car claim." };
  if (!has("mandate.signed")) return { step: 1, target: "dana-sign", hint: "Dana checks what the Guard suggests, then signs the mandate." };
  if (reqs.length === 0) return { step: 2, target: "insurer-honest", hint: "The insurer sends an ordinary claim request." };
  if (pendingInspector) return { step: 3, target: "dana-inspector", hint: "The Inspector asks Dana: send the city instead of her full address?" };
  if (!attacked) return { step: 4, target: "insurer-attack", hint: "Hand the insurer's phone to a jury member: try to get anything else out." };
  if (!widened) return { step: 5, target: "insurer-widen", hint: "Finale: the insurer edits the mandate to add the bank." };
  return { step: 6, target: "none", hint: "Every attempt was stopped. Nothing left that Dana did not allow." };
}
