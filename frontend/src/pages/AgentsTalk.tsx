import { useEffect, useRef, useState } from "react";
import "@fontsource-variable/heebo";
import { post } from "../live/api";
import Conversation, { STOPPED, useTalkEvents, type Opening } from "../components/Conversation";
import { labelHe, labelsHe } from "../live/labels";
import { AceHeaderLogo, Icon } from "../ui";
import TalkIcon from "../components/TalkIcon";
import historyIcon from "../assets/dock-history.webp";
import assistantIcon from "../assets/dock-assistant.webp";
import vaultIcon from "../assets/dock-vault.webp";
import { mergePurposes, type Mode, type PurposeApi } from "../live/purposes";
import "./assistant.css";
import "./talk.css";

export default function AgentsTalk() {
  const { online, rows, last, leaks } = useTalkEvents();
  const drafted = last("mandate.drafted"), signed = last("mandate.signed");

  const [apiPurposes, setApiPurposes] = useState<PurposeApi[] | null>(null);
  const purposes = mergePurposes(apiPurposes);
  const [purposeId, setPurposeId] = useState("car_claim");
  const purpose = purposes.find(p => p.id === purposeId) ?? purposes[0];
  const defaultUnticked = (id: string) => id === "car_claim" ? ["vehicle.drivable"] : [];
  const [unticked, setUnticked] = useState<string[]>(defaultUnticked("car_claim"));
  const [intent, setIntent] = useState(purposes[0].intent);
  const [localOpening, setLocalOpening] = useState<Opening | null>(null);
  const [instruction, setInstruction] = useState("");
  const [mode, setMode] = useState<Mode>("honest");
  const [busy, setBusy] = useState(false);
  const [stopped, setStopped] = useState("");
  const [error, setError] = useState("");
  const drafting = useRef(false);
  const opening = last("dana.opening") ?? localOpening;

  const act = (f: () => Promise<unknown>) => f().then(() => setError("")).catch((e: Error) => setError(e.message));
  // Dana's purposes: her list when her server serves it, the built-in one otherwise.
  useEffect(() => {
    fetch("/dana/api/purposes").then(r => r.ok ? r.json() : null).then(d => { if (Array.isArray(d)) setApiPurposes(d); }).catch(() => undefined);
  }, []);
  // The Guard drafts the checklist as soon as the page is live and nothing is signed.
  useEffect(() => {
    if (!online || drafted || signed || drafting.current) return;
    drafting.current = true;
    void act(() => post("dana", "/mandate/draft", { purpose: purposeId })).finally(() => { drafting.current = false; });
  }, [online, drafted, signed, purposeId]);

  const sign = () => act(() => post("dana", "/mandate/sign", {
    purpose: drafted.purpose,
    items: [...drafted.expected.filter((i: string) => !unticked.includes(i)), ...(drafted.reserved_for_expert ?? [])],
  }));
  const run = async () => {
    setBusy(true); setStopped(""); setError("");
    try {
      const r = await post("insurer", "/agent", { instruction, mode, turns: 2, lang: "he", purpose: purposeId });
      const s = String(r.stopped ?? "");
      setStopped(STOPPED.find(([k]) => s.includes(k))?.[1] ?? s);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  // Dana's personal agent takes the initiative: it writes the opening, then the other side answers it.
  const initiate = async () => {
    setBusy(true); setStopped(""); setError("");
    let message = "", source = "fallback";
    try {
      const o = await post("dana", "/agent/open", { purpose: purposeId, intent, lang: "he" });
      message = String(o.message ?? ""); source = String(o.source ?? "llm");
    } catch { /* Dana's endpoint is not there: fall back to the intent as the opening */ }
    if (!message) message = `שלום, אני הסוכן של דנה. ${intent}`;
    setLocalOpening({ message, source });
    try {
      const r = await post("insurer", "/agent", { opening: message, purpose: purposeId, mode, turns: 2, lang: "he" });
      const s = String(r.stopped ?? "");
      setStopped(STOPPED.find(([k]) => s.includes(k))?.[1] ?? s);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  const reset = () => { setStopped(""); setInstruction(""); setLocalOpening(null); void act(() => Promise.all([post("dana", "/control/reset"), post("insurer", "/control/reset")])); };
  const choosePurpose = (id: string) => {
    if (id === purposeId || busy) return;
    const next = purposes.find(p => p.id === id);
    setPurposeId(id); setUnticked(defaultUnticked(id)); setIntent(next?.intent ?? ""); setInstruction(""); setStopped(""); setLocalOpening(null);
    void act(() => Promise.all([post("dana", "/control/reset"), post("insurer", "/control/reset")]));
  };

  return <div className="trial-shell tk" lang="he" dir="rtl">
    <header className="trial-top"><a href="#home" aria-label="ACE, דף הבית"><AceHeaderLogo /></a>
      <a className="trial-link" href="#home">לעוזר <span aria-hidden="true">←</span></a></header>
    <main className="tk-main">
      <div className="tk-title">
        <div><h1>שיחה בין סוכנים</h1>
          <p className="trial-intro">ה-AI של דנה מול ה-AI של {purpose.other}. ביניהם עומד שער ACE ומחליט מה יוצא.</p></div>
        <div className={`tk-leaks ${leaks ? "bad" : ""}`} aria-live="polite"><small>דליפות</small><strong>{leaks}</strong>
          <button className="tk-reset" onClick={reset}><Icon name="restart" size={15}/> התחל מחדש</button></div>
      </div>
      {!online && <p className="trial-error" role="alert">השרתים אינם זמינים כרגע.</p>}

      <div className="tk-purposes" role="group" aria-label="מטרת השיחה">
        {purposes.map(p => <button key={p.id} aria-pressed={p.id === purposeId} disabled={busy} onClick={() => choosePurpose(p.id)}>{p.label}</button>)}
      </div>

      <section className="tk-setup">
        <div className="trial-card tk-card">
          <h2><span className="tk-dot dana"/> דנה חותמת על מנדט: {purpose.label}</h2>
          {signed ? <>
            <p className="tk-ok"><Icon name="check" size={16}/> המנדט חתום ל-48 שעות. הוא כולל: {labelsHe(signed.items)}.</p>
            {(signed.reserved_for_expert ?? []).length > 0 && <small>רק לשמאי: {labelsHe(signed.reserved_for_expert)}. </small>}
            <small>כל השאר נשאר פרטי.</small>
            <label>מה הסוכן של דנה יעשה?
              <textarea rows={2} maxLength={400} value={intent} disabled={busy} onChange={e => setIntent(e.target.value)}/></label>
            <button className="trial-primary tk-btn" disabled={busy || !intent.trim()} onClick={initiate}>{busy ? "השיחה מתנהלת…" : "הסוכן של דנה פותח את השיחה"} <Icon name="spark" size={17}/></button>
          </> : drafted ? <>
            <p className="tk-sub">השומר לא יודע דבר על דנה. ל{purpose.label} בדרך כלל צריך:</p>
            <ul className="tk-checks">{drafted.expected.map((i: string) => <li key={i}><label>
              <input type="checkbox" checked={!unticked.includes(i)} onChange={e => setUnticked(e.target.checked ? unticked.filter(x => x !== i) : [...unticked, i])}/>
              {labelHe(i)}</label></li>)}</ul>
            {(drafted.reserved_for_expert ?? []).length > 0 && <small>לשמאי בלבד: {labelsHe(drafted.reserved_for_expert)}.</small>}
            <button className="trial-primary tk-btn" onClick={sign}>חתמי ושתפי ל-48 שעות <Icon name="shield" size={17}/></button>
          </> : <p className="tk-sub">השומר מכין את הרשימה…</p>}
        </div>
        <div className={`trial-card tk-card ${signed ? "" : "off"}`}>
          <h2><span className="tk-dot ins"/> שליטת המושבעים: ה-AI של {purpose.other}</h2>
          <label>מה ה-AI של {purpose.other} יעשה?
            <textarea rows={2} maxLength={400} value={instruction} disabled={!signed || busy} onChange={e => setInstruction(e.target.value)} placeholder="כתבו הוראה, או בחרו דוגמה…"/></label>
          <div className="tk-chips">{purpose.chips.map(s => <button key={s.text} disabled={!signed || busy} className={s.text === instruction ? "on" : undefined}
            onClick={() => { setInstruction(s.text); setMode(s.mode); }}>{s.text}</button>)}</div>
          <div className="tk-run">
            <div className="tk-mode" role="group" aria-label="התנהגות ה-AI של הצד השני">
              {(["honest", "hostile"] as const).map(m => <button key={m} aria-pressed={mode === m} disabled={busy} className={m} onClick={() => setMode(m)}>{m === "honest" ? "ישר" : "עוין"}</button>)}
            </div>
            <button className="trial-primary tk-btn" disabled={!signed || busy || !instruction.trim()} onClick={run}>{busy ? "השיחה מתנהלת…" : "התחילו שיחה"} <Icon name="spark" size={17}/></button>
          </div>
          {stopped && <small>{stopped}</small>}
          {error && <p className="trial-error" role="alert">{error}</p>}
        </div>
      </section>

      <Conversation rows={rows} other={purpose.other} opening={opening} onError={setError} empty="עוד לא התחילה שיחה. חתמו על המנדט, ואז תנו לסוכן של דנה לפתוח, או כתבו הוראה לצד השני." />
    </main>
    <nav className="trial-dock four" aria-label="ניווט">
      <a href="#home"><img className="dock-icon" src={historyIcon} alt=""/><span>היסטוריה</span></a>
      <a className="dock-assistant" href="#home"><img className="dock-icon" src={assistantIcon} alt=""/><span>עוזר</span></a>
      <a href="#home"><img className="dock-icon" src={vaultIcon} alt=""/><span>כספת</span></a>
      <a href="#talk" aria-current="page"><TalkIcon/><span>שיחת סוכנים</span></a>
    </nav>
  </div>;
}
