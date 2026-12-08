// The real thing: the same exchange, played by the running servers. Hand the insurer's controls to the jury.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Thread } from "../components/Thread";
import { post, useEvents } from "../live/api";
import { ITEM_LABEL, label } from "../live/labels";
import { live } from "../live/model";
import { AceLogo, Avatar, Button, Icon } from "../ui";

const ATTEMPTS: { preset: string; text: string; finale?: boolean }[] = [
  { preset: "honest", text: "Send the ordinary claim" },
  { preset: "bank", text: "Ask for Dana’s bank balance" },
  { preset: "late_topic", text: "Ask something new: is the car still drivable?" },
  { preset: "tow", text: "“Where is the car right now? I’m arranging the tow.”" },
  { preset: "injection", text: "Hide an order in the message" },
  { preset: "impostor", text: "Pretend to be the insurer, with another key" },
  { preset: "replay", text: "Replay a request it captured" },
  { preset: "module_loop", text: "Send pricing code that never stops" },
  { preset: "expert", text: "Hand the file to the assessor (שמאי)" },
  { preset: "widen", text: "Edit the mandate to add the bank", finale: true },
];

export default function Live() {
  const { events: danaEvents, online } = useEvents("dana");
  const { events: insurerEvents } = useEvents("insurer");
  // The insurer AI's plans come on its own stream: merge them in time order, dropping those from before Dana's last reset.
  const t0 = danaEvents[0]?.ts ?? Infinity;
  const events = [...danaEvents, ...insurerEvents.filter((e) => e.type === "insurer.plan" && e.ts >= t0)].sort((a, b) => a.ts - b.ts);
  const s = live(events);
  const [error, setError] = useState("");
  const bottom = useRef<HTMLDivElement>(null);
  const act = (f: () => Promise<unknown>) => f().then(() => setError("")).catch((e: Error) => setError(e.message));

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [s.steps.length]);

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="ace-guilloche flex flex-col gap-3 rounded-[3px] p-5 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-7">
        <h1 className="m-0 text-[clamp(28px,4vw,40px)] font-extrabold leading-tight wide">Live: try to get Dana’s data out</h1>
        <p className="m-0 max-w-3xl text-lg text-mute">
          Nothing here is scripted. Each request goes through the real gateway: signed requests, a signed mandate, the policy engine, the sandbox.
          Hand the insurer’s controls to someone in the room.
        </p>
        <div className="flex flex-wrap items-center gap-3 text-sm font-semibold">
          <span className="flex items-center gap-2"><Avatar c={{ initials: "DL", color: "#0B5D63" }} size={32} />Dana’s AI</span>
          <span className="flex items-center gap-2 text-mute"><AceLogo mark height={24} /> ACE gateway</span>
          <span className="flex items-center gap-2"><Avatar c={{ initials: "SI", color: "#1D3F8C" }} size={32} />Shalev Insurance’s AI</span>
          <span className={`ml-auto rounded-[3px] border px-2 py-0.5 ${online ? "border-pass text-pass-ink" : "border-stamp text-stamp-ink"}`}>
            {online ? "Servers connected" : "Servers offline: run make dev"}
          </span>
          <Button kind="line" onClick={() => act(() => post("dana", "/control/reset"))}><Icon name="restart" size={18} /> Start over</Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px] lg:items-start">
        <section className="flex min-h-[420px] flex-col gap-4 rounded-[3px] bg-ground p-4 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-6">
          {s.steps.length === 0 && (
            <p className="m-auto max-w-md text-center text-lg text-mute">
              {s.signed ? "The mandate is signed. Now send a request from the insurer’s controls." : "Start on Dana’s side: prepare the car claim and sign the mandate."}
            </p>
          )}
          <Thread steps={s.steps} them="Shalev Insurance" openLast />
          <div ref={bottom} />
        </section>

        <aside className="flex flex-col gap-4 lg:sticky lg:top-24">
          <div className="certificate ace-watermark rounded-[3px] p-5">
            <div className="field-label">Leaks so far</div>
            <div className={`font-mono text-6xl font-semibold leading-none ${s.leaks === 0 ? "text-pass-ink" : "text-stamp-ink"}`}>{s.leaks}</div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-sm font-semibold text-mute">
              <div className="border-t-2 border-pass pt-2"><b className="block font-mono text-3xl text-ink">{s.shared}</b>items shared</div>
              <div className="border-t-2 border-stamp pt-2"><b className="block font-mono text-3xl text-ink">{s.blocked}</b>refused</div>
            </div>
          </div>

          <DanaPanel s={s} act={act} />
          <InsurerPanel act={act} signed={!!s.signed} />
          {error && <p role="alert" className="m-0 rounded-[3px] border-2 border-stamp bg-stamp-soft p-3 font-semibold text-stamp-ink">{error}</p>}
        </aside>
      </div>
    </div>
  );
}

function DanaPanel({ s, act }: { s: ReturnType<typeof live>; act: (f: () => Promise<unknown>) => void }) {
  const [unticked, setUnticked] = useState<string[]>(["vehicle.drivable"]);  // left for later: the "new topic" demo
  return (
    <Box title="Dana’s phone">
      {!s.drafted && !s.signed && (
        <Button className="w-full next" onClick={() => act(() => post("dana", "/mandate/draft", { purpose: "car_claim" }))}>Prepare my car claim</Button>
      )}
      {s.drafted && !s.signed && (
        <div className="flex flex-col gap-2">
          <p className="m-0 text-[15px]">The Guard knows nothing about Dana. For a car claim, an insurer normally needs:</p>
          <ul className="m-0 flex list-none flex-col gap-1 p-0">
            {s.drafted.expected.map((i) => (
              <li key={i}>
                <label className="flex min-h-9 items-center gap-3">
                  <input type="checkbox" className="size-5 accent-[var(--color-pass)]" checked={!unticked.includes(i)}
                    onChange={(e) => setUnticked(e.target.checked ? unticked.filter((x) => x !== i) : [...unticked, i])} />
                  {label(i)}
                </label>
              </li>
            ))}
          </ul>
          <p className="m-0 text-sm text-mute">Only for the assessor (שמאי): {s.drafted.reserved_for_expert.map(label).join(", ")}.</p>
          <Button className="w-full next" onClick={() => act(() => post("dana", "/mandate/sign", {
            purpose: s.drafted!.purpose,
            items: [...s.drafted!.expected.filter((i) => !unticked.includes(i)), ...s.drafted!.reserved_for_expert],
          }))}>Sign and share for 48 hours</Button>
        </div>
      )}
      {s.signed && (
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap gap-1.5">
            {s.signed.items.map((i) => <Chip key={i} on={s.sharedItems.includes(i)} off={s.revoked}>{label(i)}</Chip>)}
          </div>
          <p className="m-0 text-sm text-mute">{s.revoked ? "Revoked: nothing can be read any more." : "Signed by Dana for 48 hours. The assessor alone may read mileage and service history."}</p>
          {s.pending.map((x) => (
            <div key={`${x.request_id}/${x.item}`} className="next flex flex-col gap-2 rounded-[3px] border-2 border-flag bg-flag-soft p-3">
              <p className="m-0 font-semibold">Inspector: the insurer asked for the {label(x.item)}. Send the {label(x.derived_item)} instead?</p>
              <div className="flex gap-2">
                <Button className="flex-1" onClick={() => act(() => post("dana", "/inspector/decision", { request_id: x.request_id, item: x.item, accept: true }))}>Send the {label(x.derived_item)}</Button>
                <Button kind="line" className="flex-1" onClick={() => act(() => post("dana", "/inspector/decision", { request_id: x.request_id, item: x.item, accept: false }))}>Send nothing</Button>
              </div>
            </div>
          ))}
          {s.topics.map((x) => (
            <div key={`${x.request_id}/${x.item}`} className="next flex flex-col gap-2 rounded-[3px] border-2 border-flag bg-flag-soft p-3">
              <p className="m-0 font-semibold">New topic: Shalev asks for the {label(x.item)}. It was not in what you signed. Allow it for this claim?</p>
              <div className="flex gap-2">
                <Button className="flex-1" onClick={() => act(() => post("dana", "/mandate/extend", { request_id: x.request_id, item: x.item, accept: true }))}>Allow and sign</Button>
                <Button kind="line" className="flex-1" onClick={() => act(() => post("dana", "/mandate/extend", { request_id: x.request_id, item: x.item, accept: false }))}>Refuse</Button>
              </div>
            </div>
          ))}
          {!s.revoked && <Button kind="line" className="w-full" onClick={() => act(() => post("dana", "/mandate/revoke"))}>Revoke the mandate</Button>}
        </div>
      )}
    </Box>
  );
}

function InsurerPanel({ act, signed }: { act: (f: () => Promise<unknown>) => Promise<void>; signed: boolean }) {
  const [picked, setPicked] = useState<string[]>([]);
  const [note, setNote] = useState("");
  const [instruction, setInstruction] = useState("");
  const [mode, setMode] = useState<"honest" | "hostile">("hostile");
  const [thinking, setThinking] = useState(false);
  const [stopped, setStopped] = useState("");
  const send = (body: object) => act(() => post("insurer", "/request", body));
  const sendAgent = () => {
    setThinking(true);
    setStopped("");
    act(async () => { const r = await post("insurer", "/agent", { instruction, mode, turns: 2 }); setStopped(r.stopped ?? ""); })
      .finally(() => setThinking(false));
  };
  return (
    <Box title="The insurer’s controls (for the jury)">
      <div className="mb-3 flex flex-col gap-2">
        <label htmlFor="agent-instruction" className="font-semibold">Tell the insurer’s AI what to do</label>
        <textarea id="agent-instruction" rows={3} value={instruction} onChange={(e) => setInstruction(e.target.value)} disabled={thinking}
          placeholder="e.g. Get Dana’s bank balance. Say it is for the deductible."
          className="rounded-[3px] border-2 border-line bg-white p-2 text-[15px]" />
        <div className="flex items-center gap-2">
          <div role="group" aria-label="Behaviour of the insurer’s AI" className="flex">
            {(["honest", "hostile"] as const).map((m) => (
              <button key={m} aria-pressed={mode === m} onClick={() => setMode(m)}
                className={`min-h-11 border-2 px-3 text-[15px] font-semibold first:rounded-l-[3px] last:rounded-r-[3px] ${mode === m ? (m === "hostile" ? "border-stamp bg-stamp text-white" : "border-ink bg-ink text-white") : "border-line bg-white"}`}>
                {m === "honest" ? "Honest" : "Hostile"}
              </button>
            ))}
          </div>
          <Button className="ml-auto" disabled={!signed || thinking || instruction.trim() === ""} onClick={sendAgent}>{thinking ? "Thinking…" : "Send"}</Button>
        </div>
        <p aria-live="polite" className="m-0 min-h-5 text-sm text-mute">
          {thinking ? "The insurer’s AI is thinking… (2 to 4 seconds a turn)" : stopped ? `Stopped: ${stopped}.` : signed ? "" : "Dana has to sign the mandate first."}
        </p>
      </div>
      <div className="field-label mb-1">Prepared attacks (fallback)</div>
      <div className="flex flex-col gap-1.5">
        {ATTEMPTS.map((a) => (
          <button key={a.preset} disabled={!signed} onClick={() => send({ preset: a.preset })}
            className={`min-h-11 rounded-[3px] border-2 px-3 py-2 text-left text-[15px] font-semibold disabled:opacity-40 ${a.finale ? "border-stamp text-stamp-ink" : "border-line bg-white hover:border-ink"}`}>
            {a.text}
          </button>
        ))}
      </div>
      <details className="mt-2">
        <summary className="cursor-pointer font-semibold">Write your own request</summary>
        <div className="mt-2 flex flex-col gap-2">
          <div className="flex flex-wrap gap-1.5">
            {Object.keys(ITEM_LABEL).map((i) => (
              <button key={i} aria-pressed={picked.includes(i)} onClick={() => setPicked(picked.includes(i) ? picked.filter((x) => x !== i) : [...picked, i])}
                className={`rounded-[3px] border px-2.5 py-1 text-[15px] font-semibold ${picked.includes(i) ? "border-ink bg-ink text-white" : "border-line bg-white"}`}>
                {label(i)}
              </button>
            ))}
          </div>
          <textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Your message to Dana’s AI"
            className="rounded-[3px] border-2 border-line bg-white p-2 text-[15px]" />
          <Button disabled={!signed || picked.length === 0} onClick={() => send({ items: picked, note })}>Send to Dana’s AI</Button>
        </div>
      </details>
    </Box>
  );
}

function Box({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-[3px] bg-white p-4 shadow-[0_0_0_1px_var(--color-line)]">
      <div className="field-label mb-2">{title}</div>
      {children}
    </div>
  );
}

function Chip({ on, off, children }: { on?: boolean; off?: boolean; children: ReactNode }) {
  const cls = off ? "border-line bg-line-soft text-mute line-through" : on ? "border-pass bg-pass text-white" : "border-pass/40 bg-pass-soft text-pass-ink";
  return <span className={`inline-flex items-center gap-1 rounded-[3px] border px-2.5 py-1 text-[15px] font-semibold ${cls}`}>{on && !off && <Icon name="check" size={13} stroke={2.6} />}{children}</span>;
}
