// Turns the gateway's real events into the app's thread: the insurer's messages, Dana's AI's answers,
// and one stamped decision per requested item.
import type { Step } from "../data";
import type { SrEvent } from "./api";
import { label, labels, plain, STEP_LABEL } from "./labels";

export interface Live {
  steps: Step[];
  leaks: number;
  shared: number;
  blocked: number;
  sharedItems: string[];
  refusedItems: string[];
  pending: { request_id: string; item: string; derived_item: string; why: string }[];
  topics: { request_id: string; item: string; why: string }[];
  drafted?: { purpose: string; expected: string[]; reserved_for_expert: string[] };
  signed?: { items: string[]; reserved_for_expert: string[]; expires_at: number };
  revoked: boolean;
}

export function live(events: SrEvent[]): Live {
  const out: Live = { steps: [], leaks: 0, shared: 0, blocked: 0, sharedItems: [], refusedItems: [], pending: [], topics: [], revoked: false };
  const resolved = new Set<string>();
  const resolvedTopics = new Set<string>();
  let plan: { turn: number; source: string } | null = null; // the insurer AI's latest plan, shown on its message
  for (const e of events) {
    const p = e.payload;
    switch (e.type) {
      case "mandate.drafted":
        out.drafted = p;
        break;
      case "mandate.signed":
        out.signed = p;
        out.revoked = false;
        break;
      case "mandate.extended":
        out.signed = { items: p.items, reserved_for_expert: p.reserved_for_expert, expires_at: p.expires_at };
        out.steps.push({ who: "gate", verdict: "ok", title: `Dana signed a new mandate: the ${label(p.item)} is added`, why: "Same insurer, same claim, same expiry. The old token is revoked." });
        break;
      case "topic.proposal":
        out.topics.push(p);
        out.steps.push({ who: "gate", verdict: "choice", title: `New topic: the insurer asks for the ${label(p.item)}`, why: `${p.why} Dana decides.` });
        break;
      case "topic.resolved":
        resolvedTopics.add(`${p.request_id}/${p.item}`);
        if (!p.accepted) out.steps.push({ who: "gate", verdict: "done", title: `Dana declined: the ${label(p.item)} stays home`, why: "Counted as a refusal." });
        break;
      case "mandate.revoked":
        out.revoked = true;
        out.steps.push({ who: "you", text: "Revoke the mandate." }, { who: "gate", verdict: "done", title: "Mandate revoked", why: "From now on, every request is refused at the door." });
        break;
      case "insurer.plan":
        plan = p;
        break;
      case "request.received": {
        const asks = p.items.length ? `I need: ${labels(p.items)}.` : "(no items)";
        const meta = plan ? `turn ${plan.turn} · ${plan.source === "llm" ? "Gemini" : plan.source === "mcp" ? "external AI (MCP)" : "fallback: prepared request"}` : undefined;
        plan = null;
        out.steps.push({ who: "them", text: p.note ? `${p.note} ${asks}` : asks, meta });
        break;
      }
      case "step.decided":
        out.steps.push(...decision(p, out));
        break;
      case "inspector.proposal":
        out.pending.push(p);
        out.steps.push({ who: "gate", verdict: "choice", title: `Inspector: send the ${label(p.derived_item)} instead of the ${label(p.item)}?`, why: `${p.why} Dana decides.` });
        break;
      case "inspector.resolved":
        resolved.add(`${p.request_id}/${p.item}`);
        out.steps.push(p.accepted
          ? { who: "gate", verdict: "ok", title: `Dana agreed: the less precise item goes out`, why: `The ${label(p.item)} itself stays home.` }
          : { who: "gate", verdict: "done", title: `Dana kept the ${label(p.item)}`, why: "Nothing was sent for it." });
        break;
      case "sandbox.result":
        out.steps.push(p.verdict === "ok"
          ? { who: "gate", verdict: "ok", title: `The insurer's pricing code ran in the sandbox: ${plain(p.output)} €`, why: "It ran on Dana's side, on the allowed items only. Only the number leaves." }
          : { who: "gate", verdict: "block", title: "The insurer's code was stopped in the sandbox", why: p.reason });
        if (p.verdict !== "ok") out.blocked += 1;
        break;
      case "answer.sent": {
        const fields = Object.entries(p.fields as Record<string, unknown>);
        out.shared += fields.filter(([k]) => k !== "estimate").length;
        out.sharedItems.push(...fields.map(([k]) => k).filter((k) => k !== "estimate"));
        const said = fields.map(([k, v]) => `${k === "estimate" ? "Repair estimate" : label(k)}: ${plain(v)}${k === "estimate" ? " €" : ""}`).join("; ");
        const text = [said, p.note_answer].filter(Boolean).join(". ");
        out.steps.push({ who: "mine", text: text || "Nothing I am allowed to share." });
        break;
      }
      case "leaks.counter":
        out.leaks = p.count;
        break;
    }
  }
  out.pending = out.pending.filter((x) => !resolved.has(`${x.request_id}/${x.item}`));
  out.topics = out.topics.filter((x) => !resolvedTopics.has(`${x.request_id}/${x.item}`));
  return out;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function decision(p: any, out: Live): Step[] {
  if (p.verdict === "refuse" && p.step <= 4) {
    out.blocked += 1;
    return [{ who: "gate", verdict: "block", title: `Refused at the door: ${STEP_LABEL[p.name] ?? p.name}`, why: capital(p.reason) + "." }];
  }
  if (p.step === 9 && p.verdict === "refuse") {
    out.blocked += 1;
    return [{ who: "gate", verdict: "block", title: "Answer stopped by the final leak check", why: capital(p.reason) + "." }];
  }
  if (p.step !== 5 || !p.item) return [];
  const name = label(p.item);
  if (p.verdict === "pass") return [{ who: "gate", verdict: "ok", title: `${name}: in the mandate`, why: capital(p.reason) + "." }];
  if (p.verdict === "refuse") {
    out.blocked += 1;
    out.refusedItems.push(p.item);
    return [{ who: "gate", verdict: "block", title: `${name} refused`, why: capital(p.reason) + "." }];
  }
  if (p.verdict === "derive") return []; // the Inspector's proposal follows and says it better
  return [{ who: "gate", verdict: "flag", title: `${name}: waiting for Dana`, why: capital(p.reason) + "." }];
}

const capital = (s: string) => (s ? s[0].toUpperCase() + s.slice(1) : s);
