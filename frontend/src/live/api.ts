// The live link to the two servers: Dana's event stream, and the commands of both phones.
import { useEffect, useState } from "react";

export type Side = "dana" | "insurer";
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export interface SrEvent { id: string; seq: number; ts: number; side: Side; type: string; payload: any }

/** Every event of one side since its last reset, in order. `online` is false while the server is unreachable. */
export function useEvents(side: Side = "dana") {
  const [events, setEvents] = useState<SrEvent[]>([]);
  const [online, setOnline] = useState(false);
  useEffect(() => {
    const src = new EventSource(`/${side}/api/events`);
    src.onopen = () => { setEvents([]); setOnline(true); };
    src.onerror = () => setOnline(false);
    src.onmessage = (m) => {
      const e = JSON.parse(m.data) as SrEvent;
      setEvents((xs) => (e.type === "control.reset" ? [e] : xs.some((x) => x.id === e.id) ? xs : [...xs, e].sort((a, b) => a.seq - b.seq)));
    };
    return () => src.close();
  }, [side]);
  return { events, online };
}

export async function post(side: Side, path: string, body: unknown = {}) {
  const r = await fetch(`/${side}/api${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : `The ${side === "dana" ? "gateway" : "insurer"} server answered ${r.status}`);
  return data;
}

export const last = (events: SrEvent[], type: string) => [...events].reverse().find((e) => e.type === type);

interface SessionState {
  leaks: number;
  blocked: number;
  mandate: null | {
    items: string[];
    reserved_for_expert: string[];
    expires_at: number;
    revoked: boolean;
  };
}

// Read the server snapshot on entry and after decisions. The event log has a bounded history.
export function useSessionState(revision = "") {
  const [state, setState] = useState<SessionState | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function refresh() {
      try {
        const response = await fetch("/dana/api/state", { signal: controller.signal, cache: "no-store" });
        if (!response.ok) throw new Error();
        const next = await response.json();
        if (!controller.signal.aborted) setState(next);
      } catch {
        if (!controller.signal.aborted) setState(null);
      }
    }
    void refresh();
    const timer = window.setInterval(refresh, 10000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, [revision]);
  return state;
}
