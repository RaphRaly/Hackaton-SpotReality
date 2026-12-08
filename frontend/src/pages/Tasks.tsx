// Tasks: what Dana's own AI (Claude, Gemini... through MCP) asks to do for her, and her decision on each field.
// The agent never sees her profile: after her yes, the gateway signs a Biscuit mandate for that site only,
// and releases the values itself (backend/src/spotreality/tasks.py).
import { useEffect, useState } from "react";
import { Button, Icon } from "../ui";
import { FieldRow, RISK, willSend, type Analysis, type Decision } from "./Forms";

interface LogLine { ts: number; who: string; verdict: string; text: string }
interface Task {
  id: string; intent: string; site: string; status: "reading_site" | "waiting_for_dana" | "approved" | "stopped" | "revoked";
  guard: { label: string; source: string; why: string; expected: string[] };
  analysis: Analysis | null;
  mandate: { id: string; items: string[]; typed: string[]; expires_at: number; reads_left: number } | null;
  log: LogLine[];
}

async function call<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/dana/api/tasks${path}`, body === undefined ? undefined : {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = data.detail;
    throw new Error(typeof d === "string" ? d : d?.message ?? `Dana's server answered ${r.status}. Is it running (make dev)?`);
  }
  return data as T;
}

const STATUS: Record<Task["status"], { word: string; cls: string }> = {
  reading_site: { word: "Your AI is reading the site", cls: "border-mute text-ink" },
  waiting_for_dana: { word: "Waiting for you", cls: "border-flag bg-flag-soft text-flag-ink" },
  approved: { word: "Approved", cls: "border-pass bg-pass-soft text-pass-ink" },
  stopped: { word: "Stopped, nothing released", cls: "border-ink text-ink" },
  revoked: { word: "Revoked", cls: "border-stamp bg-stamp-soft text-stamp-ink" },
};
const SOURCE: Record<string, string> = { curated: "reviewed template", llm: "AI Guard proposal", default: "no template" };
const WHO: Record<string, string> = { agent: "Your AI", guard: "Guard", gateway: "Gateway", dana: "You" };

export default function Tasks() {
  const [tasks, setTasks] = useState<Task[] | null>(null);
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    let live = true;
    const load = () => call<Task[]>("").then((t) => { if (live) { setTasks(t); setOffline(false); } }).catch(() => live && setOffline(true));
    load();
    const id = window.setInterval(load, 2000);
    return () => { live = false; window.clearInterval(id); };
  }, []);
  const update = (t: Task) => setTasks((xs) => (xs ?? []).map((x) => (x.id === t.id ? t : x)));

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="ace-guilloche flex flex-col gap-3 rounded-[3px] p-5 shadow-[inset_0_0_0_1px_var(--color-line)] sm:p-7">
        <h1 className="m-0 text-[clamp(28px,4vw,40px)] font-extrabold leading-tight wide">What your AI asks to do</h1>
        <p className="m-0 max-w-3xl text-lg text-mute">
          Ask your own AI for something real, like “order me a family pizza with olives”. It never holds your details:
          it asks here, you decide field by field, and the gateway gives it only what you approved, for that site only.
        </p>
        {offline && <p role="alert" className="m-0 font-semibold text-stamp-ink">Dana’s server is not reachable. Start it with make dev.</p>}
      </div>

      {tasks && tasks.length === 0 && <Connect />}
      {tasks?.map((t) => <TaskCard key={t.id} t={t} onChange={update} />)}
      {tasks && tasks.length > 0 && <details className="rounded-[3px] bg-ground p-4"><summary className="cursor-pointer font-semibold">Connect your AI</summary><Connect bare /></details>}
    </div>
  );
}

function Connect({ bare = false }: { bare?: boolean }) {
  return (
    <section className={`flex flex-col gap-3 ${bare ? "pt-3" : "rounded-[3px] border-2 border-line bg-white p-5"}`}>
      {!bare && <h2 className="m-0 text-xl font-extrabold wide">No request yet. Connect your AI</h2>}
      <p className="m-0">Claude Code, ready to use: run <code>windows\DEMO-IA.bat</code> (or <code>claude</code> in <code>demo-agent/</code>), then ask it, for example:</p>
      <pre className="m-0 overflow-x-auto rounded-[3px] bg-band p-3 font-mono text-sm text-white" dir="auto">{`תזמין לי פיצה משפחתית עם זיתים מהאתר http://localhost:5173/pizza-shop.html
sign me up to the newsletter on http://localhost:5173/jury-trap.html`}</pre>
      <p className="m-0">Claude Desktop or Gemini CLI: add this MCP server (absolute path to the repo).</p>
      <pre className="m-0 overflow-x-auto rounded-[3px] bg-band p-3 font-mono text-sm text-white">{`{"mcpServers": {"ace": {"command": "uv",
  "args": ["run", "--directory", "<repo>/backend", "ace-agent-mcp"]}}}`}</pre>
      <p className="m-0">No AI at hand? The same chain with a scripted agent (Windows: <code>windows\DEMO-SANS-IA.bat</code>):</p>
      <pre className="m-0 overflow-x-auto rounded-[3px] bg-band p-3 font-mono text-sm text-white">{`cd backend && uv run python -m spotreality.agent_mcp demo \\
  "order me a family pizza with olives" http://localhost:5173/pizza-shop.html`}</pre>
    </section>
  );
}

function TaskCard({ t, onChange }: { t: Task; onChange: (t: Task) => void }) {
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const a = t.analysis;
  const rows = a?.fields ?? [];
  const d = (id: string, fallback: "send" | "withhold") => decisions[id] ?? { action: fallback };
  const accepted = rows.filter((r) => willSend(r, d(r.id, r.default))).length;
  const act = async (f: () => Promise<Task>) => {
    setBusy(true); setError("");
    try { onChange(await f()); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  const decide = (stop: boolean) => act(() => call<Task>(`/${t.id}/decision`, {
    stop, decisions: Object.fromEntries(rows.map((r) => [r.id, d(r.id, r.default)])),
  }));
  const s = STATUS[t.status];
  const minutes = t.mandate ? Math.max(0, Math.round((t.mandate.expires_at * 1000 - Date.now()) / 60000)) : 0;

  return (
    <article className="flex flex-col gap-4 rounded-[3px] border-2 border-ink bg-white p-4 sm:p-5">
      <header className="flex flex-wrap items-start gap-3">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <h2 className="m-0 text-2xl font-extrabold break-words">“<bdi>{t.intent}</bdi>”</h2>
          <span className="text-mute">on <b className="text-ink">{t.site}</b> · Guard: {t.guard.label} ({SOURCE[t.guard.source] ?? t.guard.source})</span>
        </div>
        <span className={`rounded-[3px] border-2 px-2 py-1 text-sm font-bold ${s.cls}`}>{s.word}</span>
      </header>

      {t.status === "waiting_for_dana" && a && (
        <>
          <div className={`flex flex-col gap-1 rounded-[3px] border-2 p-4 ${RISK[a.risk].cls}`}>
            <b className="text-lg">{RISK[a.risk].title}</b>
            <ul className="m-0 list-disc pl-5 text-ink">{a.reasons.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
          <ol className="m-0 flex list-none flex-col gap-3 p-0">
            {rows.map((r) => <FieldRow key={r.id} row={r} d={d(r.id, r.default)} set={(x) => setDecisions({ ...decisions, [r.id]: x })} />)}
          </ol>
          {error && <p role="alert" className="m-0 rounded-[3px] border-2 border-stamp bg-stamp-soft p-3 font-semibold text-stamp-ink">{error}</p>}
          <div className="flex flex-wrap items-center gap-3">
            <span className="mr-auto font-semibold">{accepted} of {rows.length} fields for {t.site}, valid 15 minutes.</span>
            <Button kind="danger" disabled={busy} onClick={() => decide(true)}><Icon name="x" size={18} />Stop: release nothing</Button>
            <Button disabled={busy || accepted === 0} onClick={() => decide(false)}><Icon name="lock" size={18} />Sign for these {accepted}</Button>
          </div>
        </>
      )}

      {t.mandate && (
        <div className="certificate flex flex-wrap items-center gap-3 rounded-[3px] p-4">
          <div className="flex min-w-0 flex-1 flex-col gap-1">
            <div className="field-label">Signed mandate {t.mandate.id}</div>
            <span>Items: <b>{t.mandate.items.join(", ") || "none"}</b>{t.mandate.typed.length > 0 && <> + {t.mandate.typed.length} answer(s) you typed</>}</span>
            <span className="text-sm text-mute">For {t.site} only · {t.status === "approved" ? `${minutes} min left · ${t.mandate.reads_left} read(s) left` : "no longer valid"}</span>
          </div>
          {t.status === "approved" && <Button kind="line" disabled={busy} onClick={() => act(() => call<Task>(`/${t.id}/revoke`, {}))}>Revoke</Button>}
        </div>
      )}

      <details>
        <summary className="cursor-pointer font-semibold">What happened ({t.log.length})</summary>
        <ol className="m-0 mt-2 flex list-none flex-col gap-1 p-0 text-sm">
          {t.log.map((l, i) => (
            <li key={i} className="flex gap-2"><b className="w-20 shrink-0">{WHO[l.who] ?? l.who}</b><span dir="auto">{l.text}</span></li>
          ))}
        </ol>
      </details>
    </article>
  );
}
