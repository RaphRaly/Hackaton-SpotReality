// Forms: Dana's AI fills a form, and only with what the form has a reason to ask. Everything here calls the real
// backend (/dana/api/forms/*): the verdicts, the leak scan, the signed receipt and the audit log are computed there.
import { useEffect, useState, type ReactNode } from "react";
import { Button, Icon } from "../ui";

export type Verdict = "ok" | "ask" | "alert" | "block" | "manual";
interface Opinion { verifier: string; verdict: string; reason: string }
interface Alt { kind: string; label: string; preview: string }
export interface Row {
  id: string; label: string; kind: string | null; kind_label: string; level: string; hidden: boolean;
  verdict: Verdict; opinions: Opinion[]; preview: string; alternatives: Alt[]; default: "send" | "withhold";
}
export interface Analysis {
  sid: string; risk: "low" | "medium" | "high"; recommendation: "fill" | "review" | "stop"; reasons: string[]; ai: string;
  form: { title: string; organization: string; source: string; declared_purpose: string; fields: number };
  purpose: { key: string; label: string; chosen_by: string }; fields: Row[];
}
interface Result {
  status: "sent" | "stopped"; message: string; withheld: string[]; sent: { field: string; kind: string }[];
  payload?: { fields: Record<string, string> }; receipt?: { payload_sha256: string; auth: { kid: string; sig: string } };
  pdf_base64?: string; audit_ok: boolean;
}
export type Decision = { action: "send" | "withhold" | "alt" | "manual"; alt?: string; text?: string };
type Source = { sample: string } | { html: string } | { form: unknown } | { pdf_base64: string };

async function call<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/dana/api/forms${path}`, body === undefined ? undefined : {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = data.detail;
    throw new Error(typeof d === "string" ? d : d?.message ?? `Dana's server answered ${r.status}. Is it running (make dev)?`);
  }
  return data as T;
}

const VERDICT: Record<Verdict, { word: string; icon: string; cls: string }> = {
  ok: { word: "Normal", icon: "check", cls: "border-pass text-pass-ink bg-pass-soft" },
  ask: { word: "Your call", icon: "alert", cls: "border-flag text-flag-ink bg-flag-soft" },
  alert: { word: "Abnormal", icon: "alert", cls: "border-stamp text-stamp-ink bg-stamp-soft" },
  block: { word: "Never sent", icon: "x", cls: "border-stamp bg-stamp text-white" },
  manual: { word: "Only you can answer", icon: "pencil", cls: "border-mute text-ink bg-white" },
};
const VERIFIER: Record<string, string> = {
  purpose: "Purpose check", sensitivity: "Sensitivity check", integrity: "Trick check",
  ai_second_opinion: "AI second opinion", profile: "Your profile",
};
export const RISK = {
  low: { title: "This form looks normal", cls: "border-pass bg-pass-soft text-pass-ink" },
  medium: { title: "Some questions need you", cls: "border-flag bg-flag-soft text-flag-ink" },
  high: { title: "We recommend stopping", cls: "border-stamp bg-stamp-soft text-stamp-ink" },
};

export default function Forms() {
  const [samples, setSamples] = useState<{ id: string; title: string; tagline: string }[]>([]);
  const [purposes, setPurposes] = useState<{ key: string; label: string }[]>([]);
  const [offline, setOffline] = useState(false);
  const [source, setSource] = useState<Source | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [audit, setAudit] = useState<{ ok: boolean; entries: { seq: number; event: string; hash: string }[] } | null>(null);

  useEffect(() => {
    Promise.all([call<typeof samples>("/samples"), call<typeof purposes>("/purposes")])
      .then(([s, p]) => { setSamples(s); setPurposes(p); })
      .catch(() => setOffline(true));
  }, []);

  const run = async (src: Source, purpose = "") => {
    setBusy(true); setError(""); setResult(null);
    try {
      const a = await call<Analysis>("/analyse", { ...src, purpose });
      setSource(src); setAnalysis(a);
      setDecisions(Object.fromEntries(a.fields.map((r) => [r.id, { action: r.default }])));
    } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };

  const finish = async (stop: boolean) => {
    if (!analysis) return;
    setBusy(true); setError("");
    try {
      const r = await call<Result>("/submit", { sid: analysis.sid, decisions, stop });
      setResult(r);
      setAudit(await call("/audit"));
      window.scrollTo({ top: 0 });
    } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };

  const accepted = analysis ? analysis.fields.filter((r) => willSend(r, decisions[r.id])).length : 0;

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="ace-guilloche flex flex-col gap-3 rounded-[3px] p-5 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-7">
        <h1 className="m-0 text-[clamp(28px,4vw,40px)] font-extrabold leading-tight wide">Let your AI fill a form</h1>
        <p className="m-0 max-w-3xl text-lg text-mute">
          Your AI reads the form, checks every question against what this kind of form needs, and fills only what is normal.
          Anything abnormal waits for you. Nothing here is scripted: paste any real form and try to trick it.
        </p>
        {offline && <p role="alert" className="m-0 font-semibold text-stamp-ink">Dana’s server is not reachable. Start it with make dev.</p>}
      </div>

      {!analysis && <Picker samples={samples} busy={busy} onPick={run} />}

      {error && !analysis && <p role="alert" className="m-0 rounded-[3px] border-2 border-stamp bg-stamp-soft p-4 font-semibold text-stamp-ink">{error}</p>}

      {analysis && !result && (
        <>
          <section className={`flex flex-col gap-2 rounded-[3px] border-2 p-5 ${RISK[analysis.risk].cls}`}>
            <div className="flex flex-wrap items-baseline gap-x-3">
              <h2 className="m-0 text-2xl font-extrabold wide">{RISK[analysis.risk].title}</h2>
              <span className="font-semibold text-ink"><bdi>{analysis.form.title}</bdi> · <bdi>{analysis.form.organization}</bdi></span>
            </div>
            <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-ink">{analysis.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
            <div className="mt-1 flex flex-wrap items-center gap-3 text-sm text-ink">
              <label className="flex items-center gap-2 font-semibold">
                Check it as
                <select className="min-h-10 rounded-[3px] border-2 border-mute bg-white px-2" value={analysis.purpose.key}
                  onChange={(e) => source && run(source, e.target.value)}>
                  {purposes.map((p) => <option key={p.key} value={p.key}>{p.label}</option>)}
                </select>
              </label>
              <span className="text-mute">Purpose chosen by {analysis.purpose.chosen_by}. {analysis.ai}.</span>
            </div>
          </section>

          <ol className="m-0 flex list-none flex-col gap-3 p-0">
            {analysis.fields.map((r) => (
              <FieldRow key={r.id} row={r} d={decisions[r.id]} set={(d) => setDecisions({ ...decisions, [r.id]: d })} />
            ))}
          </ol>

          <div className="sticky bottom-20 z-20 flex flex-wrap items-center gap-2 rounded-[3px] border-2 border-ink bg-white p-3 sm:gap-3 sm:p-4 md:bottom-4">
            {error && <p role="alert" className="m-0 w-full rounded-[3px] border-2 border-stamp bg-stamp-soft p-3 font-semibold text-stamp-ink">{error}</p>}
            <span className="w-full font-semibold sm:mr-auto sm:w-auto">{accepted} of {analysis.fields.length} fields will be sent.</span>
            <span className="hidden sm:block"><Button kind="line" onClick={() => { setAnalysis(null); setSource(null); }}>Another form</Button></span>
            <div className="grid w-full grid-cols-2 gap-2 text-sm sm:flex sm:w-auto sm:gap-3 sm:text-base">
              <Button kind="danger" disabled={busy} onClick={() => finish(true)}><Icon name="x" size={18} />Stop: send nothing</Button>
              <Button disabled={busy || accepted === 0} onClick={() => finish(false)}><Icon name="send" size={18} />Send these {accepted}</Button>
            </div>
          </div>
        </>
      )}

      {result && analysis && <Receipt result={result} analysis={analysis} audit={audit} again={() => { setResult(null); setAnalysis(null); }} />}
    </div>
  );
}

export function willSend(r: Row, d?: Decision) {
  if (!d || r.verdict === "block" || d.action === "withhold") return false;
  if (d.action === "manual") return !!d.text?.trim();
  if (r.verdict === "manual") return false;
  return d.action === "send" || d.action === "alt";
}

function Picker({ samples, busy, onPick }: { samples: { id: string; title: string; tagline: string }[]; busy: boolean; onPick: (s: Source) => void }) {
  const [mode, setMode] = useState<"html" | "json">("html");
  const [text, setText] = useState("");
  const [pasteError, setPasteError] = useState("");
  const pdf = (file?: File) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => onPick({ pdf_base64: String(reader.result).split(",")[1] ?? "" });
    reader.readAsDataURL(file);
  };
  const paste = () => {
    if (mode === "html") return onPick({ html: text });
    try { onPick({ form: JSON.parse(text) }); setPasteError(""); } catch { setPasteError("This is not valid JSON."); }
  };
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px] lg:items-start">
      <section className="flex flex-col gap-3">
        <h2 className="m-0 text-xl font-extrabold wide">Pick a form</h2>
        <ul className="m-0 grid list-none gap-3 p-0 sm:grid-cols-2">
          {samples.map((s) => (
            <li key={s.id}>
              <button disabled={busy} onClick={() => onPick({ sample: s.id })}
                className="flex h-full w-full flex-col gap-1 rounded-[3px] border-2 border-line bg-white p-4 text-left hover:border-pen focus-visible:border-pen">
                <span className="font-bold">{s.title}</span>
                <span className="text-mute">{s.tagline}</span>
              </button>
            </li>
          ))}
        </ul>
      </section>
      <section className="flex flex-col gap-3 rounded-[3px] bg-ground p-4 shadow-[inset_0_0_0_1px_var(--color-line)]">
        <h2 className="m-0 text-xl font-extrabold wide">Or bring your own</h2>
        <p className="m-0 text-sm text-mute">Copy the HTML of any web form (right click, View source), or upload a fillable PDF.</p>
        <div role="tablist" className="flex gap-2">
          {(["html", "json"] as const).map((m) => (
            <button key={m} role="tab" aria-selected={mode === m} onClick={() => setMode(m)}
              className={`min-h-10 rounded-[3px] px-3 font-semibold ${mode === m ? "bg-pen text-white" : "bg-white text-ink"}`}>{m.toUpperCase()}</button>
          ))}
        </div>
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={8} aria-label={`Form ${mode}`}
          placeholder={mode === "html" ? "<form>…</form>" : '{"title": "…", "organization": "…", "fields": [{"label": "Email"}]}'}
          className="w-full rounded-[3px] border-2 border-mute bg-white p-2 font-mono text-sm" />
        {pasteError && <p className="m-0 text-sm font-semibold text-stamp-ink">{pasteError}</p>}
        <Button disabled={busy || !text.trim()} onClick={paste}>Check this form</Button>
        <label className="flex cursor-pointer flex-col gap-1 font-semibold">
          Fillable PDF
          <input type="file" accept="application/pdf" disabled={busy} onChange={(e) => pdf(e.target.files?.[0])} className="text-sm" />
        </label>
      </section>
    </div>
  );
}

export function FieldRow({ row, d, set }: { row: Row; d?: Decision; set: (d: Decision) => void }) {
  const v = row.kind === null && row.verdict === "manual" && !row.hidden
    ? { word: "Not personal data", icon: "pencil", cls: "border-mute text-ink bg-white" } : VERDICT[row.verdict];
  const action = d?.action ?? row.default;
  const locked = row.verdict === "block";
  const notes = row.opinions.filter((o) => o.verdict !== "ok");
  return (
    <li className="flex flex-col gap-3 rounded-[3px] border-2 border-line bg-white p-4 sm:flex-row sm:items-start">
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`inline-flex items-center gap-1 rounded-[3px] border-2 px-2 py-0.5 text-sm font-bold ${v.cls}`}>
            <Icon name={v.icon} size={16} stroke={2.6} />{v.word}
          </span>
          <span className="font-bold" dir="auto">{row.label}</span>
          {row.hidden && <span className="rounded-[3px] bg-ink px-2 py-0.5 text-xs font-bold text-white">Invisible on the page</span>}
        </div>
        <div className="text-sm text-mute">
          Asks for: <b className="text-ink">{row.kind_label}</b>
          {row.preview && <> · your AI would send <span className="font-mono text-ink">{row.preview}</span></>}
        </div>
        {notes.length > 0 && (
          <ul className="m-0 flex list-none flex-col gap-0.5 p-0 text-sm">
            {notes.map((o, i) => <li key={i}><b>{VERIFIER[o.verifier] ?? o.verifier}:</b> {o.reason}</li>)}
          </ul>
        )}
      </div>
      <div className="flex w-full flex-col gap-2 sm:w-72">
        {locked ? (
          <p className="m-0 font-semibold text-stamp-ink">Locked: an assistant never fills this.</p>
        ) : (
          <>
            <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label={`What to do with ${row.label}`}>
              {row.verdict !== "manual" && row.preview && <Choice on={action === "send"} onClick={() => set({ action: "send" })}>Send</Choice>}
              {row.alternatives.length > 0 && (
                <Choice on={action === "alt"} onClick={() => set({ action: "alt", alt: row.alternatives[0].kind })}>Send less</Choice>
              )}
              <Choice on={action === "withhold"} onClick={() => set({ action: "withhold" })}>Don’t send</Choice>
              <Choice on={action === "manual"} onClick={() => set({ action: "manual", text: d?.text ?? "" })}>Type it</Choice>
            </div>
            {action === "alt" && (
              <select className="min-h-10 rounded-[3px] border-2 border-mute bg-white px-2 text-sm" value={d?.alt}
                onChange={(e) => set({ action: "alt", alt: e.target.value })} aria-label="What to send instead">
                {row.alternatives.map((a) => <option key={a.kind} value={a.kind}>{a.label}: {a.preview}</option>)}
              </select>
            )}
            {action === "manual" && (
              <input value={d?.text ?? ""} onChange={(e) => set({ action: "manual", text: e.target.value })} maxLength={500}
                aria-label={`Your answer for ${row.label}`} placeholder="Your own words"
                className="min-h-10 rounded-[3px] border-2 border-mute px-2" />
            )}
          </>
        )}
      </div>
    </li>
  );
}

function Choice({ on, onClick, children }: { on: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button role="radio" aria-checked={on} onClick={onClick}
      className={`min-h-10 rounded-[3px] border-2 px-3 text-sm font-semibold ${on ? "border-pen bg-pen text-white" : "border-line bg-white text-ink hover:border-mute"}`}>
      {children}
    </button>
  );
}

function Receipt({ result, analysis, audit, again }: { result: Result; analysis: Analysis; audit: { ok: boolean; entries: { seq: number; event: string; hash: string }[] } | null; again: () => void }) {
  const labels = Object.fromEntries(analysis.fields.map((r) => [r.id, r.label]));
  const sent = result.status === "sent";
  return (
    <section className="flex flex-col gap-4">
      <div className={`flex flex-col gap-1 rounded-[3px] border-2 p-5 ${sent ? "border-pass bg-pass-soft" : "border-ink bg-white"}`}>
        <h2 className="m-0 text-2xl font-extrabold wide">{sent ? "Sent" : "Stopped"}</h2>
        <p className="m-0 font-semibold">{result.message}</p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="certificate rounded-[3px] p-5">
          <div className="field-label">What left, exactly</div>
          {result.payload ? (
            <dl className="m-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
              {Object.entries(result.payload.fields).map(([k, val]) => (
                <div key={k} className="contents"><dt className="text-mute" dir="auto">{labels[k] ?? k}</dt><dd className="m-0 font-mono">{val}</dd></div>
              ))}
            </dl>
          ) : <p className="m-0">Nothing.</p>}
        </div>
        <div className="certificate rounded-[3px] p-5">
          <div className="field-label">Kept with you</div>
          {result.withheld.length ? <ul className="m-0 pl-5">{result.withheld.map((w) => <li key={w} dir="auto">{w}</li>)}</ul> : <p className="m-0">Nothing.</p>}
        </div>
      </div>
      <div className="flex flex-col gap-1 rounded-[3px] bg-ground p-4 text-sm shadow-[inset_0_0_0_1px_var(--color-line)]">
        {result.receipt && <span>Receipt signed with your key ({result.receipt.auth.kid.slice(0, 12)}…). Hash of what was sent: <span className="font-mono">{result.receipt.payload_sha256.slice(0, 24)}…</span></span>}
        {audit && <span>Audit log: {audit.entries.length} entries, chain {audit.ok ? "intact" : "BROKEN"}. It records decisions, never your values.</span>}
      </div>
      <div className="flex flex-wrap gap-3">
        {result.pdf_base64 && (
          <a className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-pen px-4 font-semibold text-white" download="filled-form.pdf"
            href={`data:application/pdf;base64,${result.pdf_base64}`}>Download the filled PDF</a>
        )}
        <Button kind="line" onClick={again}>Try another form</Button>
      </div>
    </section>
  );
}
