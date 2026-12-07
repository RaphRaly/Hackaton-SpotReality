import { CASES } from "../cases";
import { contactById } from "../data";
import { OriginBadge } from "./Case";
import { go, useStore } from "../store";
import { AceLogo, Avatar, Button, Icon } from "../ui";
import aceToken from "../assets/ace-token.webp";


export default function Home() {
  const st = useStore();
  const active = ["shalev", "garage", "david"].filter((id) => !st.revoked[id]).length;
  const noa = contactById("noa");

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-10">
      {/* one sentence, one status */}
      <section className="ace-band grid gap-6 rounded-[4px] p-6 sm:p-10 lg:grid-cols-[minmax(0,1fr)_380px] lg:items-center lg:py-8">
        <div className="flex flex-col gap-5">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <AceLogo tone="dark" height={34} />
            <span className="border-l border-band-mute/50 pl-4 text-base font-semibold text-band-mute">AI advises. Code and cryptography enforce. <span className="text-teal">Dana decides.</span></span>
          </div>
          <h1 className="m-0 max-w-[20ch] text-[clamp(32px,4.4vw,52px)] font-extrabold leading-[1.06] wide">
            Your AI shares the answer, never your data.
          </h1>
          <p className="m-0 max-w-xl text-lg text-band-mute">It talks to insurers, landlords and buyers for you. A gateway checks every question against what you signed.</p>
          <div className="flex flex-wrap gap-2">
            <Button kind="bright" onClick={() => go("scenario-accident")}><Icon name="play" size={16} /> See it in action</Button>
            <Button kind="ondark" onClick={() => go("inbox-new")}><Icon name="plus" size={18} /> New request</Button>
          </div>
        </div>
        <div className="flex flex-col items-center">
          {/* the ACE mark as a token: teal enamel halves, a silver spade (Blender render) */}
          <img src={aceToken} alt="" width={670} height={640} className="ace-token -mb-6 hidden h-auto w-[230px] lg:block xl:w-[250px]" />
          <div className="certificate relative flex w-full items-center gap-5 rounded-[3px] p-5">
            <div className="flex flex-col">
              <span className="font-mono text-7xl font-semibold leading-none text-pass-ink">0</span>
              <span className="text-sm font-semibold text-mute">leaks this week</span>
            </div>
            <div className="flex flex-col gap-1 border-l border-line pl-5 text-[17px]">
              <span><b>7</b> attempts blocked</span>
              <a href="#profile" className="text-ink underline-offset-2 hover:underline"><b>{active}</b> contacts have access</a>
            </div>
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

      {/* the ten cases */}
      <section id="cases" className="flex flex-col gap-6">
        <div className="flex flex-col gap-1">
          <h2 className="m-0 text-2xl font-extrabold wide">Ten cases, and what stays home</h2>
          <p className="m-0 max-w-2xl text-mute">Five already happened or were measured. Five are the risks we built against. Each one: without us, with us, and what is built today.</p>
        </div>
        {[{ h: "It already happened", list: CASES.filter((c) => c.origin !== "risk") }, { h: "The risks we stop", list: CASES.filter((c) => c.origin === "risk") }].map((g) => (
          <div key={g.h} className="flex flex-col gap-3">
            <h3 className="m-0 text-lg font-bold">{g.h}</h3>
            <ol className="m-0 grid list-none gap-3 p-0 sm:grid-cols-2 lg:grid-cols-3">
              {g.list.map((c) => (
                <li key={c.n}>
                  <a href={`#case-${c.n}`} className="group flex h-full gap-3 rounded-[3px] bg-white p-4 shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_2px_var(--color-ink)]">
                    <span className="font-mono text-3xl font-semibold leading-none text-mute">{c.n}</span>
                    <span className="flex min-w-0 flex-col gap-2">
                      <OriginBadge c={c} />
                      <span className="text-lg font-bold leading-snug group-hover:underline">{c.title}</span>
                      <span className="mt-auto text-[15px] text-mute"><b className="text-pass-ink">Kept home:</b> {c.saved}</span>
                    </span>
                  </a>
                </li>
              ))}
            </ol>
          </div>
        ))}
      </section>
    </div>
  );
}
