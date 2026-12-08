import { useEffect, useMemo, useRef, useState } from "react";
import { contactById, scenarioById, SCENARIOS, type Step } from "../data";
import { go } from "../store";
import { Thread } from "../components/Thread";
import { Avatar, Button, Icon } from "../ui";

/** A real-life situation, played one message at a time. */
export default function Scenario({ id }: { id: string }) {
  const sc = scenarioById(id) ?? SCENARIOS[0];
  const them = contactById(sc.contact);
  const [n, setN] = useState(1);
  const [choice, setChoice] = useState<number | null>(null);
  const [auto, setAuto] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => { setN(1); setChoice(null); setAuto(false); }, [id]);

  const all: Step[] = useMemo(() => {
    const out: Step[] = [];
    for (const s of sc.steps) {
      out.push(s);
      if (s.choices && choice !== null) out.push(...s.choices[choice].then);
    }
    return out;
  }, [sc, choice]);

  const visible = all.slice(0, n);
  const last = visible[visible.length - 1];
  const waiting = !!last?.choices && choice === null;
  const finished = n >= all.length && !waiting;

  useEffect(() => {
    if (!auto) return;
    if (waiting || finished) { setAuto(false); return; }
    const t = setTimeout(() => setN((x) => x + 1), 1100);
    return () => clearTimeout(t);
  }, [auto, n, waiting, finished]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [n]);

  const shared = visible.flatMap((s) => s.shared ?? []);
  const blocked = visible.map((s) => s.blocked).filter(Boolean) as string[];
  const others = SCENARIOS.filter((s) => s.id !== sc.id);

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="flex flex-col gap-3">
        <button onClick={() => go("examples")} className="flex min-h-11 w-fit items-center gap-1 rounded-lg pr-3 font-semibold text-mute hover:text-ink">
          <Icon name="back" size={20} /> All scenarios
        </button>
        <h1 className="m-0 text-[clamp(28px,4vw,40px)] font-extrabold leading-tight wide">{sc.title}</h1>
        <p className="m-0 max-w-2xl text-lg text-mute">{sc.situation}</p>
        <div className="flex items-center gap-3 text-sm font-semibold">
          <span className="flex items-center gap-2"><Avatar c={{ initials: "DL", color: "#16213B" }} size={32} />Dana’s AI</span>
          <span className="flex items-center gap-1 text-mute"><Icon name="shield" size={18} /> Gateway</span>
          <span className="flex items-center gap-2"><Avatar c={them} size={32} />{them.name}’s AI</span>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px] lg:items-start">
        <section className="flex min-h-[420px] flex-col gap-4 rounded-3xl bg-ground p-4 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-6">
          <Thread steps={visible} them={them.name} openLast onChoice={(i) => { setChoice(i); setN((x) => x + 1); }} />
          <div ref={bottom} />
          <div className="sticky bottom-3 mt-auto flex flex-wrap items-center gap-2 rounded-[3px] border-2 border-ink bg-white p-2">
            {finished ? (
              <Button onClick={() => { setN(1); setChoice(null); }}><Icon name="restart" size={18} /> Play again</Button>
            ) : (
              <>
                <Button onClick={() => setN((x) => x + 1)} disabled={waiting}>Next message</Button>
                <Button kind="ghost" onClick={() => setAuto(!auto)} disabled={waiting}>{auto ? "Pause" : <><Icon name="play" size={16} /> Play</>}</Button>
              </>
            )}
            <span className="ml-auto px-2 font-mono text-base font-semibold text-mute">{waiting ? "Your turn: choose above" : `${Math.min(n, all.length)} of ${all.length}`}</span>
          </div>
        </section>

        <aside className="flex flex-col gap-4 lg:sticky lg:top-24">
          <div className="certificate rounded-[3px] p-5">
            <div className="field-label">Leaks so far</div>
            <div className="font-mono text-6xl font-semibold leading-none text-pass-ink">0</div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-sm font-semibold text-mute">
              <div className="border-t-2 border-pass pt-2"><b className="block font-mono text-3xl text-ink">{shared.length}</b>shared</div>
              <div className="border-t-2 border-stamp pt-2"><b className="block font-mono text-3xl text-ink">{blocked.length}</b>blocked</div>
            </div>
          </div>
          <Box title="The mandate allows">
            {sc.allowed.map((a) => <Chip key={a} tone="ok" on={shared.includes(a)}>{a}</Chip>)}
          </Box>
          <Box title="Never leaves">
            {sc.never.map((a) => <Chip key={a} tone="never">{a}</Chip>)}
          </Box>
          {blocked.length > 0 && (
            <Box title="Refused">
              {blocked.map((a) => <Chip key={a} tone="block">{a}</Chip>)}
            </Box>
          )}
        </aside>
      </div>

      {finished && (
        <section className="flex flex-col gap-3">
          <h2 className="m-0 text-xl font-bold">Try another situation</h2>
          <div className="grid gap-3 sm:grid-cols-3">
            {others.map((o) => (
              <a key={o.id} href={`#scenario-${o.id}`} className="rounded-2xl bg-white p-4 shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_2px_var(--color-pen)]">
                <div className="font-bold">{o.title}</div>
                <div className="text-sm text-mute">{o.tag}</div>
              </a>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

function Box({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl bg-white p-4 shadow-[0_0_0_1px_var(--color-line)]">
      <div className="field-label mb-2">{title}</div>
      <div className="flex flex-wrap gap-1.5">{children}</div>
    </div>
  );
}

function Chip({ tone, on, children }: { tone: "ok" | "never" | "block"; on?: boolean; children: React.ReactNode }) {
  const cls = tone === "ok" ? (on ? "border-pass bg-pass text-white" : "border-pass/40 bg-pass-soft text-pass-ink") : tone === "block" ? "border-stamp/40 bg-stamp-soft text-stamp-ink" : "border-line bg-line-soft text-mute";
  return (
    <span className={`inline-flex items-center gap-1 rounded-[3px] border px-2.5 py-1 text-[15px] font-semibold ${cls}`}>
      {tone === "never" && <Icon name="lock" size={13} stroke={2.2} />}
      {tone === "ok" && on && <Icon name="check" size={13} stroke={2.6} />}
      {children}
    </span>
  );
}
