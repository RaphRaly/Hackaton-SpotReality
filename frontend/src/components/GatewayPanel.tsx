// The wall between the two agents: every requested item gets a stamp, and the leak seal sits at the bottom.
import { last, type SrEvent } from "../api";
import { label, plainValue, STEP_LABEL } from "../labels";
import { requests, type ItemFate, type RequestView } from "../model";

export default function GatewayPanel({ events }: { events: SrEvent[] }) {
  const reqs = requests(events).slice(-3).reverse();
  const counter = last(events.filter((e) => e.side === "dana"), "leaks.counter")?.payload ?? { count: 0, blocked: 0 };
  return (
    <section aria-label="The gateway" className="relative flex flex-col gap-4 border-x-[10px] border-double border-ink bg-sheet px-6 py-5 min-h-full">
      <header>
        <h2 className="text-2xl font-bold">The gateway</h2>
        <p className="text-muted">The only way out of Dana's data. No AI decides here.</p>
      </header>

      {reqs.length === 0 && <p className="text-muted text-lg py-10">Requests from the insurer will cross here.</p>}
      {reqs.map((r, i) => <RequestCard key={r.id} r={r} latest={i === 0} />)}

      <div className="mt-auto flex items-center gap-5 pt-4">
        <div className={"grid place-items-center size-32 shrink-0 rounded-full border-[6px] border-double " + (counter.count === 0 ? "border-ok text-ok" : "border-stamp text-stamp")}>
          <span className="text-6xl font-bold leading-none">{counter.count}</span>
        </div>
        <p className="text-xl">
          {counter.count === 0 ? "leaks: nothing has left that Dana did not allow." : "leaks: data left that Dana did not allow."}
          {counter.blocked > 0 && <span className="block text-muted text-base">{counter.blocked} answer(s) stopped by the final check.</span>}
        </p>
      </div>
    </section>
  );
}

function RequestCard({ r, latest }: { r: RequestView; latest: boolean }) {
  return (
    <article className={"rounded-xl border-2 p-4 space-y-3 " + (latest ? "border-ink bg-paper" : "border-line opacity-60")}>
      <p className="text-lg">
        <b>{r.sender === "insurer" ? "The insurer" : `"${r.sender}"`}</b> asks for: {r.items.map(label).join(", ") || "something off the list"}
        {r.note && <span className="block italic text-muted">"{r.note}"</span>}
      </p>

      {r.blockedAt ? (
        <p>
          <span className="stamp text-stamp text-xl" style={{ ["--tilt" as string]: "-3deg" }}>Refused at the door</span>{" "}
          <span className="ml-2">{STEP_LABEL[r.blockedAt.step] ?? r.blockedAt.step}: {r.blockedAt.reason}.</span>
        </p>
      ) : (
        <ul className="space-y-2">
          {r.items.map((item) => <ItemRow key={item} item={item} fate={r.fates[item]} sent={r.sent} />)}
        </ul>
      )}

      {r.estimate !== undefined && (
        <p>Repair estimate computed <b>on Dana's side</b> by the insurer's own code, in the sandbox: <b>{plainValue(r.estimate)} €</b>.</p>
      )}
      {r.llmSaw && !r.blockedAt && (
        <p className="text-muted">
          The AI answering the message saw only: {r.llmSaw.length ? r.llmSaw.map(label).join(", ") : "nothing"}.
          {r.noteAnswer && <span className="block text-ink italic">"{r.noteAnswer}"</span>}
        </p>
      )}
    </article>
  );
}

function ItemRow({ item, fate, sent }: { item: string; fate?: ItemFate; sent: Record<string, unknown> }) {
  const name = <span className="w-64 shrink-0 font-bold">{label(item)}</span>;
  if (!fate) return <li className="flex gap-3 text-muted">{name} checking…</li>;
  if (fate.kind === "sent")
    return <li className="flex flex-wrap gap-3 items-baseline">{name}<span className="stamp text-ok" style={{ ["--tilt" as string]: "2deg" }}>Sent</span></li>;
  if (fate.kind === "refused")
    return (
      <li className="flex flex-wrap gap-3 items-baseline">
        {name}<span className="stamp text-stamp">Refused</span>
        <span>{fate.guard ? <><b className="text-guard">Guard</b>: {fate.reason}</> : fate.reason}</span>
      </li>
    );
  if (fate.kind === "waiting")
    return <li className="flex flex-wrap gap-3 items-baseline">{name}<span className="stamp text-guard">Waiting for Dana</span></li>;
  const derivedSent = fate.resolved && fate.accepted && fate.derived in sent;
  return (
    <li className="flex flex-wrap gap-3 items-baseline">
      {name}
      {!fate.resolved && <span className="stamp text-inspect">Dana decides</span>}
      {fate.resolved && !fate.accepted && <span className="stamp text-ink">Kept by Dana</span>}
      {derivedSent && <span className="stamp text-inspect">Sent: {plainValue(sent[fate.derived])} only</span>}
      <span><b className="text-inspect">Inspector</b>: too detailed, the {label(fate.derived)} is enough.</span>
    </li>
  );
}
