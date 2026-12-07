// The single demo page: insurer outside on the left, the gateway in the middle, Dana inside on the right.
import { post, useEvents } from "../api";
import DanaPanel from "../components/DanaPanel";
import GatewayPanel from "../components/GatewayPanel";
import InsurerPanel from "../components/InsurerPanel";
import { progress, STEPS } from "../model";

export default function Demo() {
  const events = useEvents();
  const p = progress(events);
  return (
    <div className="min-h-screen flex flex-col">
      <header className="px-6 py-4 border-b-2 border-line bg-sheet space-y-3">
        <div className="flex items-center justify-between gap-4">
          <h1 className="text-2xl font-bold">SpotReality</h1>
          <button className="rounded-lg border-2 border-ink px-4 py-2 font-bold" onClick={() => post("dana", "/api/control/reset")}>
            Start over
          </button>
        </div>
        <ol className="flex flex-wrap gap-2" aria-label="Demo script">
          {STEPS.map((s, i) => (
            <li key={s} aria-current={i === p.step ? "step" : undefined}
              className={"rounded-full px-3 py-1 border-2 " + (i < p.step ? "border-ok text-ok" : i === p.step ? "border-guard bg-guard text-sheet font-bold" : "border-line text-muted")}>
              {i + 1}. {s}
            </li>
          ))}
        </ol>
      </header>
      <p className="px-6 py-3 text-xl bg-guard/15 border-b-2 border-guard/40" aria-live="polite">{p.hint}</p>

      <main className="flex-1 grid gap-6 p-6 lg:grid-cols-[minmax(18rem,1fr)_minmax(28rem,1.6fr)_minmax(18rem,1fr)] items-start">
        <InsurerPanel events={events} next={p.target} />
        <GatewayPanel events={events} />
        <DanaPanel events={events} next={p.target} />
      </main>
    </div>
  );
}
