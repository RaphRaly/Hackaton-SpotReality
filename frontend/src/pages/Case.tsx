// One of the ten use cases: what happened, the scenario, step by step without and with us, and what is built today.
import { CASES, caseByN, ORIGIN_LABEL, STATUS_LABEL, type Case as CaseT, type Status } from "../cases";
import { go } from "../store";
import { Button, Icon } from "../ui";

const STATUS_CLS: Record<Status, string> = {
  built: "border-pass text-pass-ink bg-pass-soft",
  partly: "border-flag text-flag-ink bg-flag-soft",
  illustration: "border-line text-mute bg-line-soft",
};

export function OriginBadge({ c }: { c: CaseT }) {
  const cls = c.origin === "risk" ? "border-flag/50 text-flag-ink bg-flag-soft" : "border-pen/40 text-pen-ink bg-pen-soft";
  return <span className={`w-fit rounded-[3px] border px-2.5 py-0.5 text-sm font-semibold ${cls}`}>{ORIGIN_LABEL[c.origin]}</span>;
}

export default function Case({ n }: { n: number }) {
  const c = caseByN(n) ?? CASES[0];
  const prev = caseByN(c.n - 1);
  const next = caseByN(c.n + 1);

  return (
    <article className="mx-auto flex max-w-6xl flex-col gap-8">
      <div className="ace-guilloche flex flex-col gap-3 rounded-[3px] p-5 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-7">
        <button onClick={() => go("examples")} className="flex min-h-11 w-fit items-center gap-1 rounded-lg pr-3 font-semibold text-mute hover:text-ink">
          <Icon name="back" size={20} /> All ten cases
        </button>
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-mono text-lg font-semibold text-mute">Case {c.n} of {CASES.length}</span>
          <OriginBadge c={c} />
        </div>
        <h1 className="m-0 max-w-[30ch] text-[clamp(28px,4vw,42px)] font-extrabold leading-tight wide">{c.title}</h1>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="flex flex-col gap-2">
          <div className="field-label">{c.origin === "risk" ? "The risk" : "What happened"}</div>
          <p className="m-0 max-w-[65ch] text-lg leading-relaxed">{c.what}</p>
        </section>
        <section className="flex flex-col gap-2">
          <div className="field-label">The scenario</div>
          <p className="m-0 max-w-[65ch] text-lg leading-relaxed">{c.scenario}</p>
        </section>
      </div>

      <section className="flex flex-col gap-3">
        <div className="field-label">Step by step</div>
        <div className="overflow-x-auto rounded-[3px] bg-white shadow-[0_0_0_1px_var(--color-line)]">
          <table className="w-full min-w-[720px] border-collapse text-left text-[17px]">
            <thead>
              <tr className="bg-ink text-white">
                <th scope="col" className="w-[24%] p-3 font-semibold">Step</th>
                <th scope="col" className="w-[30%] p-3 font-semibold">Without our solution</th>
                <th scope="col" className="p-3 font-semibold">With our solution</th>
              </tr>
            </thead>
            <tbody>
              {c.rows.map((r) => (
                <tr key={r.step} className="border-t border-line align-top">
                  <th scope="row" className="p-3 font-semibold">{r.step}</th>
                  <td className="border-l-4 border-stamp/70 bg-stamp-soft/60 p-3">{r.without}</td>
                  <td className="border-l-4 border-pass bg-pass-soft/60 p-3">
                    {r.part && <b className="text-pass-ink">{r.part}: </b>}{r.with}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="certificate ace-watermark flex flex-col gap-2 rounded-[3px] p-6 pr-28">
        <div className="field-label">The result</div>
        <p className="m-0 text-xl font-bold leading-snug">{c.result}</p>
        <p className="m-0 text-mute"><b className="text-ink">Kept home:</b> {c.saved}. <b className="text-ink">Stopped by:</b> {c.stoppedBy}.</p>
      </section>

      <section className="flex flex-col gap-3">
        <div className="field-label">What is built today</div>
        <ul className="m-0 flex list-none flex-col gap-2 p-0">
          {c.status.map((s) => (
            <li key={s.text} className="flex flex-wrap items-start gap-3">
              <span className={`shrink-0 rounded-[3px] border px-2 py-0.5 text-sm font-semibold ${STATUS_CLS[s.kind]}`}>{STATUS_LABEL[s.kind]}</span>
              <span className="min-w-0 flex-1 basis-80">{s.text}</span>
            </li>
          ))}
        </ul>
        {c.live && (
          <div className="flex flex-wrap items-center gap-3 rounded-[3px] border-2 border-ink bg-white p-4">
            <span className="flex-1 basis-72">In the live demo, press <b>{c.live}</b> on the insurer’s controls.</span>
            <Button onClick={() => go("lab")}><Icon name="play" size={16} /> Try it live</Button>
          </div>
        )}
      </section>

      <nav aria-label="Other cases" className="flex flex-wrap justify-between gap-3 border-t border-line pt-4">
        {prev ? <a href={`#case-${prev.n}`} className="flex min-h-11 items-center gap-1 font-semibold text-pen hover:underline"><Icon name="back" size={18} /> {prev.n}. {prev.title}</a> : <span />}
        {next && <a href={`#case-${next.n}`} className="flex min-h-11 items-center gap-1 text-right font-semibold text-pen hover:underline">{next.n}. {next.title} <Icon name="back" size={18} className="rotate-180" /></a>}
      </nav>
    </article>
  );
}
