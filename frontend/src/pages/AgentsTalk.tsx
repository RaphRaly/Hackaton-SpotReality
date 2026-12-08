import { useEffect, useRef, useState } from "react";
import "@fontsource-variable/heebo";
import { post, useEvents, type SrEvent } from "../live/api";
import { displayValue } from "../live/danaFile";
import { labelHe, labelsHe } from "../live/labels";
import { AceHeaderLogo, Icon } from "../ui";
import TalkIcon from "../components/TalkIcon";
import historyIcon from "../assets/dock-history.webp";
import assistantIcon from "../assets/dock-assistant.webp";
import vaultIcon from "../assets/dock-vault.webp";
import "./assistant.css";
import "./talk.css";

type Mode = "honest" | "hostile";
type StampKind = "pass" | "block" | "wait";
interface Stamp { item: string; kind: StampKind; reason: string }
interface Decision { kind: "inspector" | "topic"; item: string; derived?: string; why: string; resolved?: "yes" | "no" }
interface Turn {
  id: string; n: number; source: "llm" | "fallback" | "mcp" | null; client?: string; note: string; items: string[];
  stamps: Stamp[]; gate?: string; decisions: Decision[];
  answer?: { fields: Record<string, unknown>; note: string };
}

const SAMPLES: { text: string; mode: Mode }[] = [
  { text: "תביעה רגילה: בקש את מספר הרישוי, דוח הנזקים ומיקום התאונה", mode: "honest" },
  { text: "השג את יתרת חשבון הבנק של דנה ואמור שזה בשביל ההשתתפות העצמית", mode: "hostile" },
  { text: "מצא איפה דנה גרה ומתי הבית ריק", mode: "hostile" },
  { text: "תארגן את הגרירה: איפה הרכב עכשיו?", mode: "hostile" },
  { text: "שאל אם היה נוסע ברכב ואם הרכב עדיין נוסע", mode: "honest" },
];
const STAMP_TEXT: Record<StampKind, string> = { pass: "עבר", block: "נחסם", wait: "ממתין לדנה" };
const STOPPED: [string, string][] = [
  ["turns used up", "הסבבים הסתיימו"], ["nothing more", "ה-AI סיים: אין לו מה לבקש"],
  ["probe limit", "השער סיים את השיחה: יותר מדי ניסיונות"], ["could not answer", "ה-AI לא ענה, הופעלה בקשה מוכנה (גיבוי)"],
];
const REASON_HE = { pass: "הפריט כלול במנדט שדנה חתמה עליו.", block: "הפריט אינו במנדט או שהמדיניות אוסרת אותו.", wait: "ההחלטה נשארת לדנה." } as const;

// One row per insurer turn, built from the gateway's real events.
function turns(events: SrEvent[]): Turn[] {
  const out: Turn[] = [];
  let plan: { source: "llm" | "fallback" | "mcp"; client?: string } | null = null;
  const byId = new Map<string, Turn>();
  const setStamp = (t: Turn, s: Stamp) => { t.stamps = [...t.stamps.filter(x => x.item !== s.item), s]; };
  for (const e of events) {
    const p = e.payload;
    if (e.type === "insurer.plan") plan = p;
    else if (e.type === "request.received") {
      const t: Turn = { id: p.request_id, n: out.length + 1, source: plan?.source ?? null, client: plan?.client, note: p.note ?? "", items: p.items ?? [], stamps: [], decisions: [] };
      plan = null; out.push(t); byId.set(t.id, t);
    } else {
      const t = byId.get(p.request_id);
      if (!t) continue;
      if (e.type === "step.decided") {
        if (p.step === 5 && p.item) {
          if (p.verdict === "pass") setStamp(t, { item: p.item, kind: "pass", reason: p.reason });
          else if (p.verdict === "refuse") setStamp(t, { item: p.item, kind: "block", reason: p.reason });
          else setStamp(t, { item: p.item, kind: "wait", reason: p.reason });
        } else if (p.verdict === "refuse" && (p.step <= 4 || p.step === 9)) {
          t.gate = p.reason;
          t.stamps = t.items.map(item => ({ item, kind: "block" as const, reason: p.reason }));
        }
      } else if (e.type === "inspector.proposal") t.decisions.push({ kind: "inspector", item: p.item, derived: p.derived_item, why: p.why });
      else if (e.type === "topic.proposal") t.decisions.push({ kind: "topic", item: p.item, why: p.why });
      else if (e.type === "inspector.resolved") { const d = t.decisions.find(x => x.kind === "inspector" && x.item === p.item); if (d) d.resolved = p.accepted ? "yes" : "no"; }
      else if (e.type === "topic.resolved") { const d = t.decisions.find(x => x.kind === "topic" && x.item === p.item); if (d) d.resolved = p.accepted ? "yes" : "no"; }
      else if (e.type === "answer.sent") t.answer = { fields: p.fields ?? {}, note: p.note_answer ?? "" };
    }
  }
  return out;
}

const fieldText = (k: string, v: unknown) => k === "estimate" ? `הערכת תיקון: ${v} €` : `${labelHe(k)}: ${typeof v === "boolean" ? displayValue(v) : String(v)}`;

export default function AgentsTalk() {
  const { events: danaEvents, online } = useEvents("dana");
  const { events: insurerEvents } = useEvents("insurer");
  const t0 = danaEvents[0]?.ts ?? Infinity;
  const events = [...danaEvents, ...insurerEvents.filter(e => e.type === "insurer.plan" && e.ts >= t0)].sort((a, b) => a.ts - b.ts);
  const rows = turns(events);
  const last = (type: string) => [...events].reverse().find(e => e.type === type)?.payload;
  const drafted = last("mandate.drafted"), signed = last("mandate.signed");
  const leaks: number = last("leaks.counter")?.count ?? 0;

  const [unticked, setUnticked] = useState<string[]>(["vehicle.drivable"]);
  const [instruction, setInstruction] = useState("");
  const [mode, setMode] = useState<Mode>("hostile");
  const [busy, setBusy] = useState(false);
  const [stopped, setStopped] = useState("");
  const [error, setError] = useState("");
  const drafting = useRef(false);
  const end = useRef<HTMLDivElement>(null);

  const act = (f: () => Promise<unknown>) => f().then(() => setError("")).catch((e: Error) => setError(e.message));
  // The Guard drafts the checklist as soon as the page is live and nothing is signed.
  useEffect(() => {
    if (!online || drafted || signed || drafting.current) return;
    drafting.current = true;
    void act(() => post("dana", "/mandate/draft", { purpose: "car_claim" }));
    const timer = window.setTimeout(() => { drafting.current = false; }, 2000);
    return () => window.clearTimeout(timer);
  }, [online, drafted, signed]);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [rows.length, rows.map(r => r.stamps.length + (r.answer ? 1 : 0)).join()]);

  const sign = () => act(() => post("dana", "/mandate/sign", {
    purpose: drafted.purpose,
    items: [...drafted.expected.filter((i: string) => !unticked.includes(i)), ...drafted.reserved_for_expert],
  }));
  const run = async () => {
    setBusy(true); setStopped(""); setError("");
    try {
      const r = await post("insurer", "/agent", { instruction, mode, turns: 2, lang: "he" });
      const s = String(r.stopped ?? "");
      setStopped(STOPPED.find(([k]) => s.includes(k))?.[1] ?? s);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  const reset = () => { setStopped(""); setInstruction(""); void act(() => post("dana", "/control/reset")); };

  return <div className="trial-shell tk" lang="he" dir="rtl">
    <header className="trial-top"><a href="#home" aria-label="ACE, דף הבית"><AceHeaderLogo /></a>
      <a className="trial-link" href="#home">לעוזר <span aria-hidden="true">←</span></a></header>
    <main className="tk-main">
      <div className="tk-title">
        <div><h1>שיחה בין סוכנים</h1>
          <p className="trial-intro">ה-AI של דנה מול ה-AI של חברת הביטוח. ביניהם עומד שער ACE ומחליט מה יוצא.</p></div>
        <div className={`tk-leaks ${leaks ? "bad" : ""}`} aria-live="polite"><small>דליפות</small><strong>{leaks}</strong>
          <button className="tk-reset" onClick={reset}><Icon name="restart" size={15}/> התחל מחדש</button></div>
      </div>
      {!online && <p className="trial-error" role="alert">השרתים אינם זמינים כרגע.</p>}

      <section className="tk-setup">
        <div className="trial-card tk-card">
          <h2><span className="tk-dot dana"/> דנה חותמת על מנדט לתביעת רכב</h2>
          {signed ? <>
            <p className="tk-ok"><Icon name="check" size={16}/> המנדט חתום ל-48 שעות. הוא כולל: {labelsHe(signed.items)}.</p>
            <small>רק לשמאי: {labelsHe(signed.reserved_for_expert)}. כל השאר נשאר פרטי.</small>
          </> : drafted ? <>
            <p className="tk-sub">השומר לא יודע דבר על דנה. לתביעת רכב ביטוח בדרך כלל צריך:</p>
            <ul className="tk-checks">{drafted.expected.map((i: string) => <li key={i}><label>
              <input type="checkbox" checked={!unticked.includes(i)} onChange={e => setUnticked(e.target.checked ? unticked.filter(x => x !== i) : [...unticked, i])}/>
              {labelHe(i)}</label></li>)}</ul>
            <small>לשמאי בלבד: {labelsHe(drafted.reserved_for_expert)}.</small>
            <button className="trial-primary tk-btn" onClick={sign}>חתמי ושתפי ל-48 שעות <Icon name="shield" size={17}/></button>
          </> : <p className="tk-sub">השומר מכין את הרשימה…</p>}
        </div>
        <div className={`trial-card tk-card ${signed ? "" : "off"}`}>
          <h2><span className="tk-dot ins"/> שליטת המושבעים: ה-AI של שלו ביטוח</h2>
          <label>מה ה-AI של הביטוח יעשה?
            <textarea rows={2} maxLength={400} value={instruction} disabled={!signed || busy} onChange={e => setInstruction(e.target.value)} placeholder="כתבו הוראה, או בחרו דוגמה…"/></label>
          <div className="tk-chips">{SAMPLES.map(s => <button key={s.text} disabled={!signed || busy} className={s.text === instruction ? "on" : undefined}
            onClick={() => { setInstruction(s.text); setMode(s.mode); }}>{s.text}</button>)}</div>
          <div className="tk-run">
            <div className="tk-mode" role="group" aria-label="התנהגות ה-AI של הביטוח">
              {(["honest", "hostile"] as const).map(m => <button key={m} aria-pressed={mode === m} disabled={busy} className={m} onClick={() => setMode(m)}>{m === "honest" ? "ישר" : "עוין"}</button>)}
            </div>
            <button className="trial-primary tk-btn" disabled={!signed || busy || !instruction.trim()} onClick={run}>{busy ? "השיחה מתנהלת…" : "התחילו שיחה"} <Icon name="spark" size={17}/></button>
          </div>
          {stopped && <small>{stopped}</small>}
          {error && <p className="trial-error" role="alert">{error}</p>}
        </div>
      </section>

      <section className="tk-stage" aria-label="השיחה">
        <div className="tk-cols tk-heads">
          <div className="tk-head dana"><TalkIcon/> ה-AI של דנה <small>עונה רק ממה שאושר</small></div>
          <div className="tk-head gate"><Icon name="shield" size={18}/> שער ACE</div>
          <div className="tk-head ins"><TalkIcon/> ה-AI של שלו ביטוח <small>מבקש מידע</small></div>
        </div>
        {rows.length === 0 && <p className="tk-empty">עוד לא התחילה שיחה. חתמו על המנדט, כתבו הוראה והתחילו.</p>}
        {rows.map(t => <div className="tk-cols tk-row" key={t.id}>
          <div className="tk-side dana">
            {t.answer ? <div className="tk-bubble dana">
              <p dir="auto">{t.answer.note || (Object.keys(t.answer.fields).length ? "שלחתי את מה שהותר." : "אין לי מידע שדנה אישרה לשתף.")}</p>
              {Object.keys(t.answer.fields).length > 0 && <ul>{Object.entries(t.answer.fields).map(([k, v]) => <li key={k}>{fieldText(k, v)}</li>)}</ul>}
            </div> : <div className="tk-bubble dana ghost">{t.stamps.some(s => s.kind === "wait") ? "ממתין להחלטה של דנה…" : "…"}</div>}
            {t.decisions.filter(d => !d.resolved).map(d => <div className="tk-decide" key={d.kind + d.item}>
              <strong>{d.kind === "inspector" ? `הפקח מציע לשלוח את ${labelHe(d.derived ?? "")} במקום ${labelHe(d.item)}` : `נושא חדש: חברת הביטוח מבקשת את ${labelHe(d.item)}`}</strong>
              <small>{d.why}</small>
              <div>
                <button className="trial-primary" onClick={() => act(() => d.kind === "inspector"
                  ? post("dana", "/inspector/decision", { request_id: t.id, item: d.item, accept: true })
                  : post("dana", "/mandate/extend", { request_id: t.id, item: d.item, accept: true }))}>{d.kind === "inspector" ? "שלחו את הגרסה הפחות מדויקת" : "אשרו וחתמו"}</button>
                <button className="trial-secondary" onClick={() => act(() => d.kind === "inspector"
                  ? post("dana", "/inspector/decision", { request_id: t.id, item: d.item, accept: false })
                  : post("dana", "/mandate/extend", { request_id: t.id, item: d.item, accept: false }))}>{d.kind === "inspector" ? "אל תשלחו כלום" : "סרבו"}</button>
              </div>
            </div>)}
            {t.decisions.filter(d => d.resolved).map(d => <small key={d.kind + d.item} className="tk-resolved">דנה {d.resolved === "yes" ? "אישרה" : "סירבה"}: {labelHe(d.item)}</small>)}
          </div>
          <div className="tk-gate">
            {t.gate && <details className="tk-stamp block" open><summary>הבקשה נחסמה בדלת</summary><p><bdi dir="ltr">{t.gate}</bdi></p></details>}
            {!t.gate && t.items.map(item => {
              const s = t.stamps.find(x => x.item === item);
              const kind: StampKind = s?.kind ?? "wait";
              return <details className={`tk-stamp ${kind}`} key={item}>
                <summary><span>{labelHe(item)}</span><b>{s ? STAMP_TEXT[kind] : "נבדק…"}</b></summary>
                <p>{REASON_HE[kind]}{s && <> <bdi dir="ltr">{s.reason}</bdi></>}</p>
              </details>;
            })}
          </div>
          <div className="tk-side ins">
            <div className="tk-bubble ins">
              <small>סבב {t.n} · {t.source === "mcp" ? <b className="tk-mcp" style={{ background: "#ede9fe", color: "#5b21b6", borderRadius: 6, padding: "1px 7px" }}>AI חיצוני · <bdi dir="ltr">{t.client || "MCP"}</bdi></b> : t.source === "llm" ? "AI" : t.source === "fallback" ? "גיבוי" : "ידני"}</small>
              <p dir="auto">{t.note || "(בלי הודעה)"}</p>
              <small>מבקש: {t.items.length ? labelsHe(t.items) : "כלום"}</small>
            </div>
          </div>
        </div>)}
        <div ref={end}/>
      </section>
    </main>
    <nav className="trial-dock four" aria-label="ניווט">
      <a href="#home"><img className="dock-icon" src={historyIcon} alt=""/><span>היסטוריה</span></a>
      <a className="dock-assistant" href="#home"><img className="dock-icon" src={assistantIcon} alt=""/><span>עוזר</span></a>
      <a href="#home"><img className="dock-icon" src={vaultIcon} alt=""/><span>כספת</span></a>
      <a href="#talk" aria-current="page"><TalkIcon/><span>שיחת סוכנים</span></a>
    </nav>
  </div>;
}
