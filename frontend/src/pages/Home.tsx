import { CASES } from "../cases";
import { useSessionState } from "../live/api";
import { OriginBadge } from "./Case";
import { go } from "../store";
import { AceLogo, Button, Icon } from "../ui";


export default function Home() {
  const session = useSessionState();

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-10">
      {/* one sentence, one status */}
      <section className="ace-band grid gap-8 rounded-[4px] p-6 sm:p-10 lg:grid-cols-[minmax(0,1fr)_400px] lg:items-end">
        <div className="flex flex-col gap-5">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <AceLogo tone="dark" height={52} />
            <span className="border-l border-band-mute/50 pl-5 text-base font-semibold text-band-mute">AI advises. Code and cryptography enforce. <span className="text-teal">Dana decides.</span></span>
          </div>
          <h1 className="m-0 max-w-[20ch] text-[clamp(32px,4.6vw,54px)] font-extrabold leading-[1.06] wide">
            Your AI shares the answer, never your data.
          </h1>
          <p className="m-0 max-w-xl text-lg text-band-mute">Write a request to Dana as her insurer. Choose the data you need and see what her signed mandate allows.</p>
          <div className="flex flex-wrap gap-2">
            <Button kind="bright" onClick={() => go("live")}><Icon name="plus" size={18} /> New request</Button>
            <Button kind="ondark" onClick={() => go("scenario-accident")}><Icon name="play" size={16} /> Guided example</Button>
          </div>
        </div>
        <div className="certificate ace-watermark flex items-center gap-5 rounded-[3px] p-6">
          <div className="flex flex-col">
            <span className="font-mono text-7xl font-semibold leading-none text-pass-ink">{session?.leaks ?? "—"}</span>
            <span className="text-sm font-semibold text-mute">leaks this session</span>
          </div>
          <div className="flex flex-col gap-1 border-l border-line pl-5 text-[17px]">
            <span><b>{session?.blocked ?? "—"}</b> blocked</span>
            <a href="#live" className="text-ink underline-offset-2 hover:underline">{session ? "View live session" : "Check connection"}</a>
          </div>
        </div>
      </section>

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
