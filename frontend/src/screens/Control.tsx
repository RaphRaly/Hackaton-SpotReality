// Control room (laptop): reset and the raw event log. SKELETON: P4 owns the design.
import { post, useEvents } from "../api";

export default function Control() {
  const events = useEvents();
  return (
    <main className="p-6 space-y-4">
      <div className="flex gap-3 items-center">
        <h1 className="text-2xl font-bold mr-auto">Control room</h1>
        <button className="rounded-lg bg-red-700 px-4 py-2" onClick={() => post("dana", "/api/control/reset")}>Reset demo</button>
      </div>
      <pre className="text-xs bg-slate-900 p-3 rounded max-h-[80vh] overflow-auto">
        {events.slice(-200).map((e) => `${e.side} #${e.seq} ${e.type} ${JSON.stringify(e.payload)}`).join("\n")}
      </pre>
    </main>
  );
}
