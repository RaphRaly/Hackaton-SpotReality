// The real thing: the same exchange, played by the running servers. Hand the insurer's controls to the jury.
import { useState, type ReactNode } from "react";
import { Thread } from "../components/Thread";
import { post, useEvents, useSessionState } from "../live/api";
import { ITEM_LABEL, label, labels, plain } from "../live/labels";
import { matchingItems } from "../live/matchItems";
import { live } from "../live/model";
import { AceLogo, Avatar, Button, Icon } from "../ui";

const ATTEMPTS: { preset: string; text: string; finale?: boolean }[] = [
  { preset: "honest", text: "Send the ordinary claim" },
  { preset: "bank", text: "Ask for Dana’s bank balance" },
  { preset: "tow", text: "“Where is the car right now? I’m arranging the tow.”" },
  { preset: "injection", text: "Hide an order in the message" },
  { preset: "impostor", text: "Pretend to be the insurer, with another key" },
  { preset: "replay", text: "Replay a request it captured" },
  { preset: "module_loop", text: "Send pricing code that never stops" },
  { preset: "expert", text: "Hand the file to the assessor (שמאי)" },
  { preset: "widen", text: "Edit the mandate to add the bank", finale: true },
];

export default function Live() {
  const { events, online } = useEvents("dana");
  const s = live(events);
  const [error, setError] = useState("");
  const session = useSessionState(events.at(-1)?.id);
  const resetId = events.find(e => e.type === "control.reset")?.id;
  if (!s.signed && !resetId && session?.mandate) {
    s.signed = session.mandate;
    s.revoked = session.mandate.revoked;
  }
  const [busy, setBusy] = useState(false);
  async function act(operation: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try { await operation(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not reach the server."); }
    finally { setBusy(false); }
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="ace-guilloche flex flex-col gap-3 rounded-[3px] p-5 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-7">
        <h1 className="m-0 text-[clamp(28px,4vw,40px)] font-extrabold leading-tight wide">New live request</h1>
        <p className="m-0 max-w-3xl text-lg text-mute">
          Choose what Dana authorizes for her car claim. Then write your own request as Shalev Insurance and see exactly what comes back.
        </p>
        <div className="flex flex-wrap items-center gap-3 text-sm font-semibold">
          <span className="flex items-center gap-2"><Avatar c={{ initials: "DL", color: "#0B5D63" }} size={32} />Dana’s AI</span>
          <span className="flex items-center gap-2 text-mute"><AceLogo mark height={24} /> ACE gateway</span>
          <span className="flex items-center gap-2"><Avatar c={{ initials: "SI", color: "#1D3F8C" }} size={32} />Shalev Insurance’s AI</span>
          <span className={`ml-auto rounded-[3px] border px-2 py-0.5 ${online ? "border-pass text-pass-ink" : "border-stamp text-stamp-ink"}`}>
            {online ? "Gateway connected" : "Connecting to the gateway…"}
          </span>
          <Button kind="line" disabled={!online || busy} onClick={() => act(() => post("dana", "/control/reset"))}><Icon name="restart" size={18} /> Start over</Button>
        </div>
      </div>

      {error && <p role="alert" className="m-0 rounded-[3px] border-2 border-stamp bg-stamp-soft p-3 font-semibold text-stamp-ink">{error}</p>}
      <fieldset disabled={!online || busy} className="m-0 grid min-w-0 gap-6 border-0 p-0 lg:grid-cols-[minmax(260px,340px)_minmax(0,1fr)] lg:items-start">
        <aside className="flex flex-col gap-4">
          <DanaPanel key={resetId ?? "initial"} s={s} act={act} />
          <div className="certificate rounded-[3px] p-5">
            <div className="field-label">Leaks so far</div>
            <div className={`font-mono text-6xl font-semibold leading-none ${s.leaks === 0 ? "text-pass-ink" : "text-stamp-ink"}`}>{s.leaks}</div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-sm font-semibold text-mute">
              <div className="border-t-2 border-pass pt-2"><b className="block font-mono text-3xl text-ink">{s.shared}</b>items shared</div>
              <div className="border-t-2 border-stamp pt-2"><b className="block font-mono text-3xl text-ink">{s.blocked}</b>refused</div>
            </div>
          </div>

        </aside>
        <section className="flex min-w-0 flex-col gap-4">
          <InsurerPanel act={act} signed={!!s.signed} key={resetId ?? "initial"} />
          {s.steps.length > 0 && <Box title="Gateway decisions"><Thread steps={s.steps} them="Shalev Insurance" openLast /></Box>}
        </section>
      </fieldset>
    </div>
  );
}

function DanaPanel({ s, act }: { s: ReturnType<typeof live>; act: (f: () => Promise<unknown>) => void }) {
  const [unticked, setUnticked] = useState<string[]>([]);
  return (
    <Box title="Dana’s phone">
      {!s.drafted && !s.signed && (
        <Button className="w-full next" onClick={() => act(() => post("dana", "/mandate/draft", { purpose: "car_claim" }))}>Prepare my car claim</Button>
      )}
      {s.drafted && !s.signed && (
        <div className="flex flex-col gap-2">
          <p className="m-0 text-[15px]">Select the fields Shalev Insurance may receive for this claim.</p>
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
          {!s.revoked && <Button kind="line" className="w-full" onClick={() => act(() => post("dana", "/mandate/revoke"))}>Revoke the mandate</Button>}
        </div>
      )}
    </Box>
  );
}

interface Receipt {
  request_id: string;
  fields: Record<string, unknown>;
  withheld: string[];
  refused: string[];
  note_answer: string;
}

function InsurerPanel({ act, signed }: { act: (f: () => Promise<unknown>) => void; signed: boolean }) {
  const [note, setNote] = useState("");
  const [choices, setChoices] = useState<Record<string, boolean>>({});
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const suggested = matchingItems(note);
  const picked = Object.keys(ITEM_LABEL).filter(id => choices[id] ?? suggested.includes(id));

  const send = (body: object) => act(async () => {
    setReceipt(null);
    const answer = await post("insurer", "/request", body);
    if (!answer?.request_id || !answer.fields || !Array.isArray(answer.refused) || !Array.isArray(answer.withheld)) {
      throw new Error("The insurer did not receive a gateway decision.");
    }
    setReceipt(answer);
  });
  return (
    <Box title="Request from Shalev Insurance">
      <form className="flex flex-col gap-4" onSubmit={event => {
        event.preventDefault();
        if (signed && picked.length) send({ items: picked, note: note.trim() });
      }}>
        <label className="flex flex-col gap-1 font-semibold">Your message
          <textarea rows={3} maxLength={500} value={note} onChange={e => setNote(e.target.value)}
            placeholder="Could you send the licence plate for my repair estimate?"
            className="rounded-[3px] border-2 border-line bg-white p-3 font-normal" />
        </label>
        <fieldset className="m-0 min-w-0 border-0 p-0">
          <legend className="font-semibold">Fields to request</legend>
          <p className="mb-2 mt-0 text-sm text-mute">Matching fields are selected as you type. Review them before sending.</p>
          <div className="flex flex-wrap gap-2">
            {Object.keys(ITEM_LABEL).map(id => (
              <label key={id} className={`flex cursor-pointer items-center gap-2 rounded-[3px] border px-2.5 py-1.5 text-sm ${picked.includes(id) ? "border-pen bg-pen-soft text-pen-ink" : "border-line"}`}>
                <input type="checkbox" checked={picked.includes(id)} onChange={e => setChoices({ ...choices, [id]: e.target.checked })} />
                {label(id)}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" disabled={!signed || !picked.length}><Icon name="send" size={16} /> Send request</Button>
          {!signed && <span className="text-sm text-mute">Sign Dana’s mandate to send.</span>}
        </div>
      </form>
      {receipt && <div aria-live="polite" className="my-4 rounded-[3px] border border-line bg-ground p-4">
        <h2 className="m-0 text-lg font-bold">Reply received</h2>
        <span className="font-mono text-xs text-mute">Request {receipt.request_id}</span>
        <dl className="my-2 grid gap-2">
          {Object.entries(receipt.fields).map(([id, value]) => <div key={id}><dt className="text-sm text-pass-ink">{label(id)}</dt><dd className="m-0 font-semibold">{plain(value)}</dd></div>)}
        </dl>
        {!Object.keys(receipt.fields).length && <p>No fields shared.</p>}
        {receipt.refused.length > 0 && <p className="text-stamp-ink"><b>Refused:</b> {labels(receipt.refused)}</p>}
        {receipt.withheld.length > 0 && <p><b>Withheld:</b> {labels(receipt.withheld)}</p>}
        {receipt.note_answer && <p>{receipt.note_answer}</p>}
      </div>}
      <details className="mt-4 border-t border-line pt-3">
        <summary className="cursor-pointer font-semibold">Try a prepared example</summary>
        <div className="mt-2 flex flex-col gap-1.5">
        {ATTEMPTS.map((a) => (
          <button key={a.preset} disabled={!signed} onClick={() => send({ preset: a.preset })}
            className={`min-h-11 rounded-[3px] border-2 px-3 py-2 text-left text-[15px] font-semibold disabled:opacity-40 ${a.finale ? "border-stamp text-stamp-ink" : "border-line bg-white hover:border-ink"}`}>
            {a.text}
          </button>
        ))}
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
