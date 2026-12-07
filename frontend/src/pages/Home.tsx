import { contactById, SCENARIOS } from "../data";
import { go, useStore } from "../store";
import { Avatar, Button, Icon } from "../ui";

const TONE_BADGE: Record<string, string> = { ok: "bg-pass-soft text-pass-ink", block: "bg-stamp-soft text-stamp-ink", ask: "bg-flag-soft text-flag-ink" };
const SCENE_ICON: Record<string, string> = { accident: "car", trap: "alert", rental: "house", sale: "car" };

export default function Home() {
  const st = useStore();
  const active = ["shalev", "garage", "david"].filter((id) => !st.revoked[id]).length;
  const noa = contactById("noa");

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-10">
      {/* one sentence, one status */}
      <section className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_400px] lg:items-end">
        <div className="flex flex-col gap-4">
          <h1 className="m-0 max-w-[18ch] text-[clamp(34px,5.2vw,58px)] font-extrabold leading-[1.02] tracking-tight wide">
            Your AI shares the answer, never your data.
          </h1>
          <p className="m-0 max-w-xl text-lg text-mute">It talks to insurers, landlords and buyers for you. A gateway checks every question against what you signed.</p>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => go("scenario-accident")}><Icon name="play" size={16} /> See it in action</Button>
            <Button kind="line" onClick={() => go("inbox-new")}><Icon name="plus" size={18} /> New request</Button>
          </div>
        </div>
        <div className="certificate flex items-center gap-5 rounded-[3px] p-6">
          <div className="flex flex-col">
            <span className="font-mono text-7xl font-semibold leading-none text-pass-ink">0</span>
            <span className="text-sm font-semibold text-mute">leaks this week</span>
          </div>
          <div className="flex flex-col gap-1 border-l border-line pl-5 text-[17px]">
            <span><b>7</b> attempts blocked</span>
            <a href="#profile" className="text-ink underline-offset-2 hover:underline"><b>{active}</b> contacts have access</a>
          </div>
        </div>
      </section>

      {/* the only thing that needs Dana */}
      {st.noa === "pending" && (
        <section className="flex flex-wrap items-center gap-4 rounded-[3px] border border-flag/40 border-l-[6px] border-l-flag bg-flag-soft p-4 sm:p-5">
          <Avatar c={noa} size={48} />
          <div className="min-w-0 flex-1">
            <div className="font-bold">Noa Levi asks for your ID document</div>
            <div className="text-sm text-flag-ink">It’s set to Never. You can share your full name instead.</div>
          </div>
          <div className="flex gap-2">
            <Button onClick={() => { st.decideNoa("shared"); st.flash("Full name shared with Noa Levi"); }} className="bg-ink hover:bg-ink">Share name only</Button>
            <Button kind="line" onClick={() => { st.decideNoa("declined"); st.flash("Declined. Nothing was sent."); }}>Decline</Button>
          </div>
        </section>
      )}

      {/* concrete situations */}
      <section id="scenarios" className="flex flex-col gap-4">
        <div className="flex flex-col gap-1">
          <h2 className="m-0 text-2xl font-extrabold wide">See it in real situations</h2>
          <p className="m-0 text-mute">Each one plays message by message. Tap a gateway decision to see why.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {SCENARIOS.map((s) => {
            const c = contactById(s.contact);
            return (
              <a key={s.id} href={`#scenario-${s.id}`} className="group flex rounded-3xl bg-white shadow-[0_0_0_1px_var(--color-line)] transition-shadow hover:shadow-[0_0_0_2px_var(--color-pen)]">
                <span className="flex flex-1 flex-col gap-3 p-5">
                  <span className="flex items-center justify-between gap-3">
                    <span className={`flex items-center gap-2 rounded-[3px] border border-current/30 px-3 py-1 text-sm font-semibold ${TONE_BADGE[s.tone]}`}><Icon name={SCENE_ICON[s.id]} size={16} />{s.tag}</span>
                    <Avatar c={c} size={34} />
                  </span>
                  <span className="text-xl font-bold leading-snug">{s.title}</span>
                  <span className="text-base leading-relaxed text-mute">{s.situation}</span>
                  <span className="mt-auto flex items-center gap-2 font-semibold text-pen group-hover:underline"><Icon name="play" size={14} /> Play the scenario</span>
                </span>
              </a>
            );
          })}
        </div>
      </section>
    </div>
  );
}
