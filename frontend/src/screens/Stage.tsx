// Projector screen. SKELETON: P4 owns the real design (both agents, conversation, slides).
import { describe, last, useEvents } from "../api";

export default function Stage() {
  const events = useEvents();
  const counter = last(events, "leaks.counter")?.payload ?? { count: 0, blocked: 0 };
  const context = last(events, "llm.context")?.payload;
  const feed = events.filter((e) => e.type !== "leaks.counter").slice(-14);
  return (
    <main className="min-h-screen p-8 grid grid-cols-3 gap-8">
      <section className="col-span-2 space-y-2 font-mono text-lg">
        {feed.map((e) => (
          <div key={e.id} className={verdictColor(e)}>
            <span className="text-slate-500">{e.side} · </span>{describe(e)}
          </div>
        ))}
      </section>
      <aside className="space-y-8">
        <div className="text-center">
          <div className="text-3xl text-slate-400">Leaks</div>
          <div className={`text-[10rem] leading-none font-black ${counter.count === 0 ? "text-emerald-400" : "text-red-500"}`}>{counter.count}</div>
          <div className="text-slate-500">blocked by the leak scan: {counter.blocked}</div>
        </div>
        <div>
          <div className="text-xl text-slate-400 mb-2">What the LLM sees</div>
          <div className="font-mono text-sm">{context ? context.items.join(", ") || "nothing" : "—"}</div>
        </div>
      </aside>
    </main>
  );
}

function verdictColor(e: { type: string; payload: Record<string, any> }): string {
  if (e.type === "guard.alert") return "text-amber-400";
  if (e.type === "inspector.proposal") return "text-sky-400";
  if (e.type !== "step.decided") return "text-slate-200";
  return { refuse: "text-red-400", ask: "text-amber-300", derive: "text-sky-300", withhold: "text-sky-300" }[e.payload.verdict as string] ?? "text-emerald-300";
}
