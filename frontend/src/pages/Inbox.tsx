import { useEffect, useRef, useState } from "react";
import { CONTACTS, contactById, GARAGE_THREAD, INSURER_REQUESTS, REQUEST_TYPES, scenarioById, type Contact, type Step } from "../data";
import { go, useStore } from "../store";
import { Thread } from "../components/Thread";
import { Avatar, Button, Icon, Pill, Switch } from "../ui";

/** Requests and messages in one place: who you talk to, what they can see, and what was said. */
export default function Inbox({ id }: { id?: string }) {
  const wide = useWide();
  const showList = wide || !id;
  return (
    <div className="mx-auto grid max-w-6xl gap-6 lg:grid-cols-[420px_minmax(0,1fr)] lg:items-start">
      {showList && <ContactList selected={id} />}
      {id === "examples" ? <NewRequest /> : id ? <Conversation contact={contactById(id)} key={id} /> : wide ? <Empty /> : null}
    </div>
  );
}

function useWide() {
  const [w, setW] = useState(() => window.matchMedia("(min-width: 1024px)").matches);
  useEffect(() => {
    const m = window.matchMedia("(min-width: 1024px)");
    const on = () => setW(m.matches);
    m.addEventListener("change", on);
    return () => m.removeEventListener("change", on);
  }, []);
  return w;
}

function accessOf(c: Contact, revoked: boolean, noa: string) {
  if (revoked) return { tone: "ink", label: "Access revoked" };
  if (c.id === "noa") return noa === "pending" ? { tone: "ask", label: "Waiting for you" } : noa === "shared" ? { tone: "ok", label: "3 items, 5 days left" } : { tone: "ok", label: "2 items, 5 days left" };
  return { tone: c.access === "blocked" ? "block" : c.access === "active" ? "ok" : "ink", label: c.accessLabel };
}

function ContactList({ selected }: { selected?: string }) {
  const st = useStore();
  const groups: { title: string; key: Contact["group"] }[] = [
    { title: "Businesses", key: "business" },
    { title: "People", key: "person" },
  ];
  return (
    <section className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-3">
        <h1 className="m-0 text-3xl font-extrabold wide">Example conversations</h1>
      </div>
      <a href="#live" className={`flex min-h-14 items-center gap-3 rounded-2xl px-4 font-bold ${selected === "live" ? "bg-pen text-white" : "bg-white text-pen shadow-[0_0_0_2px_var(--color-pen)]"}`}>
        <Icon name="plus" size={20} stroke={2.4} /> New request
      </a>
      <a href="#inbox-examples" className="font-semibold text-pen underline">Explore sample mandates</a>
      {groups.map((g) => (
        <div key={g.key} className="flex flex-col gap-2">
          <h2 className="m-0 px-1 text-sm font-semibold text-mute">{g.title}</h2>
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {CONTACTS.filter((c) => c.group === g.key).map((c) => {
              const a = accessOf(c, !!st.revoked[c.id], st.noa);
              const on = selected === c.id;
              return (
                <li key={c.id}>
                  <a href={`#inbox-${c.id}`} className={`flex items-center gap-3 rounded-2xl p-3 ${on ? "bg-pen-soft shadow-[0_0_0_2px_var(--color-pen)]" : "bg-white shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_1px_var(--color-ink)]"}`}>
                    <Avatar c={c} size={46} />
                    <span className="flex min-w-0 flex-1 flex-col gap-1">
                      <span className="truncate font-bold">{c.name}</span>
                      <span className="truncate text-sm text-mute">{c.role}</span>
                    </span>
                    <Pill tone={a.tone}>{a.label}</Pill>
                  </a>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </section>
  );
}

function Empty() {
  return (
    <div className="flex min-h-[420px] flex-col items-center justify-center gap-3 rounded-3xl bg-white p-8 text-center shadow-[0_0_0_1px_var(--color-line)]">
      <Icon name="chat" size={36} />
      <p className="m-0 max-w-sm text-lg text-mute">Pick a conversation, or start a new request. Your AI drafts the mandate, you sign it.</p>
    </div>
  );
}

function Conversation({ contact: c }: { contact: Contact }) {
  const st = useStore();
  const sc = c.scenario ? scenarioById(c.scenario) : undefined;
  const [row, setRow] = useState("claim");
  const [draft, setDraft] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const revoked = !!st.revoked[c.id];
  const a = accessOf(c, revoked, st.noa);

  // history: the scenario transcript (Noa's follows Dana's decision), or the garage thread
  let base: Step[] = [];
  if (sc) {
    for (const s of sc.steps) {
      if (s.choices) {
        if (st.noa === "pending") { base.push(s); break; }
        base.push({ ...s, choices: undefined, verdict: "ok", title: "You decided", why: s.why });
        base.push(...s.choices[st.noa === "shared" ? 0 : 1].then);
      } else base.push(s);
    }
  } else if (c.id === "garage") base = GARAGE_THREAD;
  const steps = [...base, ...(st.extra[c.id] ?? [])];

  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [steps.length]);

  const send = (e: React.FormEvent) => {
    e.preventDefault();
    const t = draft.trim();
    if (!t) return;
    setDraft("");
    st.addMessages(c.id, [
      { who: "you", text: t },
      { who: "gate", verdict: revoked ? "block" : "ok", title: revoked ? "Not sent: access revoked" : "Shared: your message only", why: revoked ? "Restore the access to talk to this contact again." : "No personal data was added to it." },
    ]);
    if (!revoked) setTimeout(() => st.addMessages(c.id, [{ who: "them", text: "Got it, I’ll get back to you shortly." }]), 900);
  };

  return (
    <section className="flex min-w-0 flex-col gap-4">
      <header className="flex flex-wrap items-center gap-3 rounded-3xl bg-white p-4 shadow-[0_0_0_1px_var(--color-line)]">
        <a href="#inbox" aria-label="Back to conversations" className="flex h-11 w-11 items-center justify-center rounded-full hover:bg-line-soft lg:hidden"><Icon name="back" /></a>
        <Avatar c={c} size={52} />
        <div className="flex min-w-[160px] flex-1 flex-col">
          <span className="text-xl font-extrabold">{c.name}</span>
          <span className="text-sm text-mute">{c.role}</span>
        </div>
        <Pill tone={a.tone}>{a.label}</Pill>
        {c.access !== "blocked" && c.access !== "none" && (
          <Button kind={revoked ? "line" : "ghost"} onClick={() => { st.toggleRevoke(c.id); st.flash(revoked ? `Access restored for ${c.name}` : `Access revoked for ${c.name}`); }} className={revoked ? "" : "text-stamp-ink"}>
            {revoked ? "Restore access" : "Revoke access"}
          </Button>
        )}
      </header>

      {c.insurer && (
        <details className="group rounded-3xl bg-white shadow-[0_0_0_1px_var(--color-line)]" open>
          <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-3 px-5 font-bold">
            What people ask {c.name.split(" ")[0]} for
            <span className="text-sm font-semibold text-mute group-open:hidden">Show</span>
          </summary>
          <ul className="m-0 flex list-none flex-col gap-1 px-3 pb-3">
            {INSURER_REQUESTS.map((r) => {
              const on = row === r.id;
              return (
                <li key={r.id}>
                  <button onClick={() => setRow(r.id)} aria-expanded={on} className={`flex w-full flex-col gap-2 rounded-2xl px-3 py-2.5 text-left ${on ? "bg-pen-soft" : "hover:bg-line-soft"}`}>
                    <span className="flex items-center gap-3">
                      <span className="flex-1 font-semibold">{r.label}</span>
                      <span className="hidden h-2 w-24 overflow-hidden rounded-full bg-line-soft sm:block"><span className="block h-full rounded-full bg-pen" style={{ width: `${(r.pct / 38) * 100}%` }} /></span>
                      <span className="w-12 text-right text-sm text-mute">{r.pct}%</span>
                    </span>
                    {on && (
                      <span className="grid gap-2 text-sm sm:grid-cols-2">
                        <span className="rounded-xl bg-white p-2.5"><b className="block text-pass-ink">Your AI shares</b>{r.share}</span>
                        <span className="rounded-xl bg-white p-2.5"><b className="block text-stamp-ink">Stays private</b>{r.priv}</span>
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
          <div className="px-5 pb-4">
            <Button onClick={() => { st.addMessages(c.id, [{ who: "you", text: `Start: ${INSURER_REQUESTS.find((r) => r.id === row)!.label.toLowerCase()}.` }, { who: "mine", text: "I’ve drafted the mandate with only those items. Sign it on your phone to send." }]); }} disabled={revoked || c.access === "blocked"}>
              Preview this request
            </Button>
          </div>
        </details>
      )}

      <div className="flex flex-col gap-4 rounded-3xl bg-ground p-4 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-5">
        {sc && (
          <a href={`#scenario-${sc.id}`} className="flex w-fit items-center gap-2 rounded-full bg-white px-3 py-1.5 text-sm font-semibold text-pen shadow-[0_0_0_1px_var(--color-line)]">
            <Icon name="play" size={14} /> Replay step by step
          </a>
        )}
        {steps.length ? <Thread steps={steps} them={c.name.split(" ")[0]} onChoice={(i) => { st.decideNoa(i === 0 ? "shared" : "declined"); }} /> : <p className="m-0 text-mute">No messages yet.</p>}
        <div ref={end} />
        <form onSubmit={send} className="flex items-center gap-2">
          <label htmlFor="msg" className="sr-only">Message to pass on</label>
          <input id="msg" value={draft} onChange={(e) => setDraft(e.target.value)} placeholder={`Ask your AI to tell ${c.name.split(" ")[0]} something`} className="min-h-12 min-w-0 flex-1 rounded-[3px] border-2 border-mute bg-white px-4 text-base" />
          <button type="submit" aria-label="Send" className="flex h-12 w-12 shrink-0 items-center justify-center rounded-[3px] bg-pen text-white"><Icon name="send" size={20} /></button>
        </form>
      </div>
    </section>
  );
}

function NewRequest() {
  const st = useStore();
  const [type, setType] = useState<string | null>(null);
  const [off, setOff] = useState<Record<string, boolean>>({});
  const t = REQUEST_TYPES.find((r) => r.id === type);

  if (!t) {
    return (
      <section className="flex flex-col gap-4 rounded-3xl bg-white p-5 shadow-[0_0_0_1px_var(--color-line)] sm:p-6">
        <a href="#inbox" className="flex w-fit items-center gap-1 font-semibold text-mute lg:hidden"><Icon name="back" size={18} /> Conversations</a>
        <h2 className="m-0 text-2xl font-extrabold wide">Sample mandates</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {REQUEST_TYPES.map((r) => {
            const c = contactById(r.to);
            return (
              <button key={r.id} onClick={() => { setType(r.id); setOff({}); }} className="flex items-center gap-3 rounded-2xl p-4 text-left shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_2px_var(--color-pen)]">
                <Avatar c={c} size={40} />
                <span className="flex flex-col"><span className="font-bold">{r.label}</span><span className="text-sm text-mute">to {c.name}</span></span>
              </button>
            );
          })}
        </div>
      </section>
    );
  }

  const c = contactById(t.to);
  const items = t.items.filter((i) => !off[i]);
  return (
    <section className="flex flex-col gap-5 rounded-3xl bg-white p-5 shadow-[0_0_0_1px_var(--color-line)] sm:p-6">
      <button onClick={() => setType(null)} className="flex w-fit items-center gap-1 font-semibold text-mute"><Icon name="back" size={18} /> Change request</button>
      <div className="flex items-center gap-3">
        <Avatar c={c} size={48} />
        <div><div className="text-sm text-mute">Mandate for {c.name}</div><h2 className="m-0 text-2xl font-extrabold wide">{t.label}</h2></div>
      </div>
      <div className="flex flex-col">
        <h3 className="m-0 mb-1 text-sm font-semibold text-mute">Your AI may share</h3>
        {t.items.map((i) => (
          <div key={i} className="flex min-h-12 items-center justify-between gap-3 border-b border-line-soft">
            <span className={off[i] ? "text-mute line-through" : "font-semibold"}>{i}</span>
            <Switch on={!off[i]} onChange={() => setOff({ ...off, [i]: !off[i] })} label={`Share ${i}`} />
          </div>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="mr-1 text-sm font-semibold text-mute">Never shared:</span>
        {t.never.map((n) => <span key={n} className="inline-flex items-center gap-1 rounded-[3px] border border-line bg-line-soft px-2.5 py-1 text-sm font-semibold text-mute"><Icon name="lock" size={13} stroke={2.2} />{n}</span>)}
      </div>
      <p className="m-0 text-sm text-mute">Valid {st.duration}, revocable at any time. Your key stays on your phone.</p>
      <Button
        disabled={!items.length}
        className="min-h-13 text-lg"
        onClick={() => {
          st.addMessages(c.id, [
            { who: "you", text: t.label + "." },
            { who: "gate", verdict: "ok", title: "Mandate signed and sent", why: `Shared: ${items.join(", ")}. Never: ${t.never.join(", ")}.`, shared: items },
          ]);
          st.flash(`Mandate signed and sent to ${c.name}`);
          go(`inbox-${c.id}`);
        }}
      >
        Sign and send to {c.name}
      </Button>
    </section>
  );
}
