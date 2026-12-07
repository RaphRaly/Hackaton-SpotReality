// The screens' side of the contract in docs/events.schema.json. Change the schema first.
import { useEffect, useState } from "react";

export type Side = "dana" | "insurer";

export type EventType =
  | "control.reset"
  | "mandate.drafted"
  | "mandate.signed"
  | "mandate.revoked"
  | "request.sent"
  | "request.received"
  | "step.decided"
  | "guard.alert"
  | "inspector.proposal"
  | "inspector.resolved"
  | "llm.context"
  | "sandbox.result"
  | "answer.sent"
  | "answer.received"
  | "leaks.counter";

export interface SrEvent {
  id: string;
  seq: number;
  ts: number;
  side: Side;
  type: EventType;
  // Payload shapes are defined per type in docs/events.schema.json ($defs).
  payload: Record<string, any>;
}

/** Live events from one or both backends (SSE), oldest first. A control.reset clears the list. */
export function useEvents(sides: Side[] = ["dana", "insurer"]): SrEvent[] {
  const [events, setEvents] = useState<SrEvent[]>([]);
  useEffect(() => {
    const sources = sides.map((side) => {
      const es = new EventSource(`/${side}/api/events`);
      es.onmessage = (m) => {
        const e: SrEvent = JSON.parse(m.data);
        setEvents((prev) => {
          if (prev.some((p) => p.id === e.id)) return prev;
          const next = e.type === "control.reset" ? [] : prev;
          return [...next, e].sort((a, b) => a.ts - b.ts);
        });
      };
      return es;
    });
    return () => sources.forEach((s) => s.close());
  }, [sides.join(",")]);
  return events;
}

export async function post(side: Side, path: string, body: unknown = {}): Promise<any> {
  const r = await fetch(`/${side}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail ?? `HTTP ${r.status}`);
  return data;
}

export function last(events: SrEvent[], type: EventType): SrEvent | undefined {
  for (let i = events.length - 1; i >= 0; i--) if (events[i].type === type) return events[i];
  return undefined;
}

export function describe(e: SrEvent): string {
  const p = e.payload;
  switch (e.type) {
    case "step.decided":
      return `step ${p.step} ${p.name}${p.item ? ` [${p.item}]` : ""}: ${p.verdict}, ${p.reason}`;
    case "guard.alert":
      return `Guard: ${p.item} ${p.reason}`;
    case "inspector.proposal":
      return `Inspector: ${p.item} → ${p.derived_item}`;
    case "request.sent":
    case "request.received":
      return `${p.sender} asks ${p.items.join(", ")}${p.note ? ` · "${p.note}"` : ""}`;
    case "answer.sent":
    case "answer.received":
      return `answer: ${Object.keys(p.fields).join(", ") || "nothing"}${p.refused.length ? ` · refused ${p.refused.join(", ")}` : ""}`;
    case "mandate.signed":
      return `mandate signed: ${p.items.join(", ")}`;
    case "leaks.counter":
      return `leaks ${p.count}, blocked ${p.blocked}`;
    default:
      return e.type;
  }
}
