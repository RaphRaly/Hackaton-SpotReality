import { useEffect, useRef, useState } from "react";
import "@fontsource-variable/heebo";
import { post } from "../live/api";
import { DOMAINS, INTENT_CHIPS, NEVER_NEARBY, domainOf, purposeHint } from "../live/intents";
import { labelHe, labelsHe } from "../live/labels";
import { PURPOSES, type Mode } from "../live/purposes";
import Conversation, { STOPPED, useTalkEvents, type Opening } from "../components/Conversation";
import { AceHeaderLogo, Icon } from "../ui";
import TalkIcon from "../components/TalkIcon";
import token from "../assets/ace-token.webp";
import historyIcon from "../assets/dock-history.webp";
import assistantIcon from "../assets/dock-assistant.webp";
import vaultIcon from "../assets/dock-vault.webp";
import "./assistant.css";
import "./talk.css";

type View = "chat" | "vault" | "recent";
type Step = "intent" | "checklist" | "talk";
interface VaultItem { label_en: string; domain: string; value: unknown; never: boolean; derived_from?: string }
interface Draft { purpose: string; expected: string[]; source: "template" | "llm" | "rules"; reserved_for_expert?: string[] }
interface PurposeApi { id: string; label_he?: string; never_in_scope?: string[] }
interface Past { id: string; intent: string; purpose: string; shared: number; blocked: number }

// In a right-to-left page the first item sits on the right: history, assistant, vault read from the right.
const navigation = [
  { view: "recent", title: "היסטוריה", icon: historyIcon },
  { view: "chat", title: "עוזר", icon: assistantIcon },
  { view: "vault", title: "כספת", icon: vaultIcon },
] as const;
const SOURCE_HE = { template: "תבנית", llm: "AI", rules: "כללים" } as const;
const HISTORY_KEY = "ace-home-history";
const loadHistory = (): Past[] => { try { return JSON.parse(sessionStorage.getItem(HISTORY_KEY) ?? "[]"); } catch { return []; } };
const show = (v: unknown) => typeof v === "boolean" ? (v ? "כן" : "לא") : String(v);
const Private = () => <span className="trial-badge"><Icon name="lock" size={13}/> תמיד פרטי</span>;

export default function Assistant() {
  const [view, setView] = useState<View>("chat");
  const [step, setStep] = useState<Step>("intent");
  const [intent, setIntent] = useState("");
  const [hostile, setHostile] = useState(false);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [vault, setVault] = useState<Record<string, VaultItem>>({});
  const [apiPurposes, setApiPurposes] = useState<PurposeApi[]>([]);
  const [unticked, setUnticked] = useState<string[]>([]);
  const [opening, setOpening] = useState<Opening | null>(null);
  const [done, setDone] = useState(false);
  const [stopped, setStopped] = useState("");
  const [history, setHistory] = useState<Past[]>(loadHistory);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const taskId = useRef("");
  const { rows, online, leaks } = useTalkEvents();

  const loadVault = () => fetch("/dana/api/vault").then(r => r.ok ? r.json() : Promise.reject()).then(setVault).catch(() => setError("הכספת של דנה אינה זמינה כרגע."));
  useEffect(() => {
    void loadVault();
    fetch("/dana/api/purposes").then(r => r.ok ? r.json() : []).then(d => { if (Array.isArray(d)) setApiPurposes(d); }).catch(() => undefined);
  }, []);

  const info = PURPOSES.find(p => p.id === draft?.purpose);
  const custom = !!draft && !info;
  const other = info?.other ?? "הצד השני";
  const purposeLabel = info ? (apiPurposes.find(p => p.id === info.id)?.label_he ?? info.label) : "משימה חדשה";

  // What the conversation produced, read from the gateway's real events.
  const shared = [...new Set(rows.flatMap(r => Object.keys(r.answer?.fields ?? {})))];
  const blocked = [...new Set(rows.flatMap(r => r.stamps.filter(s => s.kind === "block").map(s => s.item)))].filter(i => !shared.includes(i));
  const waiting = [...new Set(rows.flatMap(r => r.stamps.filter(s => s.kind === "wait").map(s => s.item)))].filter(i => !shared.includes(i) && !blocked.includes(i));

  useEffect(() => {
    if (!done || !draft) return;
    setHistory(xs => {
      const entry = { id: taskId.current, intent, purpose: purposeLabel, shared: shared.length, blocked: blocked.length };
      const next = xs.some(x => x.id === entry.id) ? xs.map(x => x.id === entry.id ? entry : x) : [entry, ...xs];
      sessionStorage.setItem(HISTORY_KEY, JSON.stringify(next));
      return next;
    });
  }, [done, shared.join(), blocked.join()]);

  // Step 2: the Guard drafts the list from the intent (a frozen purpose when the wording is clear, else the live Guard).
  async function prepare() {
    const text = intent.trim();
    if (!text || busy) return;
    setBusy(true); setError("");
    try {
      // A new task starts from a clean conversation on both sides.
      await Promise.all([post("dana", "/control/reset"), post("insurer", "/control/reset").catch(() => undefined)]);
      const hint = purposeHint(text);
      const d: Draft = await post("dana", "/mandate/draft", hint ? { purpose: hint, intent: text } : { intent: text });
      await loadVault();
      setDraft(d); setUnticked([]); setStep("checklist");
    } catch (e) { setError(`ה-Guard לא הצליח להכין רשימה: ${(e as Error).message}`); }
    finally { setBusy(false); }
  }

  // Step 3 to 5: sign, then Dana's agent opens and the other side's agent answers through the gateway.
  async function signAndTalk() {
    if (!draft || busy) return;
    setBusy(true); setError(""); setStopped(""); setDone(false); taskId.current = `${Date.now()}`;
    try {
      // The assessor-only items belong to the car claim alone: no other task signs them.
      const items = [...draft.expected.filter(i => !unticked.includes(i)), ...(draft.purpose === "car_claim" ? draft.reserved_for_expert ?? [] : [])];
      await post("dana", "/mandate/sign", { purpose: draft.purpose, items });
      setStep("talk");
      let message = "", source = "fallback";
      try {
        const o = await post("dana", "/agent/open", { purpose: draft.purpose, intent: intent.trim(), lang: "he" });
        message = String(o.message ?? ""); source = String(o.source ?? "llm");
      } catch { /* Dana's opening endpoint is not there: the intent itself opens */ }
      if (!message) message = `שלום, אני הסוכן של דנה. ${intent.trim()}`;
      setOpening({ message, source });
      const r = await post("insurer", "/agent", { opening: message, purpose: draft.purpose, mode: (hostile ? "hostile" : "honest") as Mode, turns: 2, lang: "he" });
      const s = String(r.stopped ?? "");
      setStopped(STOPPED.find(([k]) => s.includes(k))?.[1] ?? s);
      setDone(true);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function newTask() {
    setBusy(true);
    try { await Promise.all([post("dana", "/control/reset"), post("insurer", "/control/reset")]); } catch { /* the page restarts anyway */ }
    setBusy(false); setStep("intent"); setDraft(null); setOpening(null); setDone(false); setStopped(""); setError(""); setIntent(""); setHostile(false); setView("chat");
  }
  const navigate = (next: View) => { setView(next); setError(""); };

  // Checklist rows: the purpose's expected items with Dana's real values; never items that matter, locked.
  const never = draft ? [...new Set([
    ...(apiPurposes.find(p => p.id === draft.purpose)?.never_in_scope ?? []),
    ...(NEVER_NEARBY[draft.purpose] ?? []),
    ...draft.expected.map(i => vault[i]?.derived_from ?? "").filter(Boolean),
  ])].filter(i => vault[i]?.never) : [];
  const proposals = (item: string) => Object.entries(vault).filter(([id, v]) => v.derived_from === item && !draft?.expected.includes(id));
  const grouped = DOMAINS.map(d => ({ ...d, items: Object.entries(vault).filter(([id, v]) => !v.derived_from && domainOf(id) === d.id) })).filter(g => g.items.length);

  const wide = view === "chat" && step === "talk";
  const welcome = view === "chat" && step === "intent";
  return <div className="trial-shell tk" lang="he" dir="rtl">
    <header className="trial-top"><a href="#home" aria-label="ACE, דף הבית" onClick={() => navigate("chat")}><AceHeaderLogo /></a>
      <a className="trial-link" href="#examples">עשרת המקרים <span aria-hidden="true">↖</span></a></header>
    <main className={`trial-main ${welcome ? "welcome" : ""}`} style={wide ? { width: "min(100% - 32px,1160px)" } : undefined}>
      {!online && <p className="trial-error" role="alert">השרתים אינם זמינים כרגע.</p>}

      {welcome && <>
        <img className="trial-token" src={token} alt="" />
        <h1>מה תרצו שהסוכן שלכם יעשה?</h1>
        <p className="trial-intro">הסוכן שלכם מדבר עם הצד השני. ACE מחליט מה יוצא.</p>
        <form className="trial-composer" onSubmit={e => { e.preventDefault(); void prepare(); }}>
          <textarea aria-label="מה הסוכן יעשה" maxLength={400} placeholder="למשל: תזמין לי פיצה…" value={intent} disabled={busy}
            onChange={e => setIntent(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); void prepare(); } }} />
          <button disabled={!intent.trim() || busy} className="trial-send" aria-label="המשך" title="המשך"><span aria-hidden="true">↑</span></button>
        </form>
        <div className="trial-tools"><label><input type="checkbox" checked={hostile} onChange={e => setHostile(e.target.checked)}/> צד שני לא ישר</label></div>
        {busy && <p className="trial-hint">ה-Guard מכין רשימה…</p>}
        {error && <p className="trial-error" role="alert">{error}</p>}
        <p className="trial-hint" id="samples-label">נסו משימה <span aria-hidden="true">↖</span></p>
        <div className="trial-chips" role="group" aria-labelledby="samples-label">
          {INTENT_CHIPS.map(c => <button key={c.text} disabled={busy} className={c.text === intent ? "on" : undefined} onClick={() => setIntent(c.text)}>{c.text}</button>)}
        </div>
        <a className="trial-talk-card" href="#talk"><TalkIcon /><span><strong>צפו בשני סוכני AI מדברים</strong><small>המסך המלא של השיחה, עם שליטה בצד השני</small></span><span aria-hidden="true">←</span></a>
      </>}

      {view === "chat" && step === "checklist" && draft && <>
        <div className="trial-heading"><Icon name="shield"/><h1>ה-Guard מכין רשימה</h1></div>
        <blockquote>{intent}</blockquote>
        <div className="trial-card">
          <small>המטרה שזוהתה</small>
          <p className="trial-answer"><strong>{purposeLabel}</strong> <span className="trial-badge soft">{SOURCE_HE[draft.source]}</span></p>
          <small>הצד השני</small><strong>{other}</strong>
        </div>
        <h2 style={{ fontSize: "1.1rem", margin: "18px 0 6px" }}>מה לשתף</h2>
        <div className="trial-card">
          {draft.expected.length === 0 && <p className="trial-hint">ה-Guard לא הציע פריטים למשימה הזאת. אפשר להמשיך בלי לשתף דבר.</p>}
          {draft.expected.map(id => <label key={id} className="trial-choice"><input type="checkbox" checked={!unticked.includes(id)} disabled={busy}
            onChange={e => setUnticked(e.target.checked ? unticked.filter(x => x !== id) : [...unticked, id])}/>
            <span><strong>{labelHe(id)}</strong>
              <small><bdi>{vault[id] ? show(vault[id].value) : "לא נמצא בכספת"}</bdi>{vault[id]?.derived_from && <> · גרסה מצומצמת של {labelHe(vault[id].derived_from!)}</>}</small>
              {proposals(id).map(([pid, v]) => <small key={pid}>הפקח יכול להציע במקום: {labelHe(pid)} (<bdi>{show(v.value)}</bdi>)</small>)}
            </span></label>)}
          {never.map(id => <label key={id} className="trial-choice never"><input type="checkbox" checked={false} disabled/>
            <span><strong>{labelHe(id)}</strong><Private/></span></label>)}
        </div>
        {error && <p className="trial-error" role="alert">{error}</p>}
        <div className="trial-actions"><button className="trial-primary" disabled={busy} onClick={() => void signAndTalk()}>{busy ? "חותם…" : "חתמו ושתפו"} <Icon name="shield" size={17}/></button>
          <button className="trial-text" disabled={busy} onClick={() => void newTask()}>חזרה</button></div>
      </>}

      {view === "chat" && step === "talk" && draft && <>
        <div className="trial-heading"><Icon name="spark"/><h1>{purposeLabel}</h1></div>
        <p className="trial-intro">הסוכן שלכם מול {other}. שער ACE מחליט מה יוצא.</p>
        <Conversation rows={rows} other={other} opening={opening} onError={setError} empty="הסוכן שלכם כותב את הפנייה…" />
        {busy && <p className="trial-hint">השיחה מתנהלת…</p>}
        {stopped && <small>{stopped}</small>}
        {error && <p className="trial-error" role="alert">{error}</p>}
        {done && <div className="trial-card" aria-live="polite">
          <p className="trial-answer"><strong>שותף:</strong> {shared.length ? labelsHe(shared) : "כלום"}</p>
          <p className="trial-answer"><strong>נחסם:</strong> {blocked.length ? labelsHe(blocked) : "כלום"}</p>
          {waiting.length > 0 && <p className="trial-answer"><strong>ממתין לדנה:</strong> {labelsHe(waiting)}</p>}
          <p className="trial-answer"><strong>דליפות:</strong> {leaks}</p>
        </div>}
        {done && <button className="trial-primary" disabled={busy} onClick={() => void newTask()}>משימה חדשה <span aria-hidden="true">←</span></button>}
      </>}

      {view === "vault" && <>
        <div className="trial-heading"><Icon name="lock"/><h1>הכספת של דנה</h1></div>
        <p className="trial-intro">כל מה שהזיכרון של דנה מחזיק. הסוכן מקבל רק את מה שנחתם למשימה.</p>
        {error && <p className="trial-error" role="alert">{error}</p>}
        {grouped.map(g => <section key={g.id}><h2 style={{ fontSize: "1.05rem", margin: "18px 0 0" }}>{g.label}</h2>
          <ul className="trial-list">{g.items.map(([id, v]) => <li key={id}>
            <span><small>{labelHe(id)}{v.never && <> <Private/></>}</small><strong dir="auto"><bdi>{show(v.value)}</bdi></strong></span></li>)}</ul></section>)}
        <button className="trial-primary" onClick={() => navigate("chat")}>למשימה חדשה <span aria-hidden="true">←</span></button>
      </>}

      {view === "recent" && <><div className="trial-heading"><Icon name="chat"/><h1>היסטוריה</h1></div>
        {history.length ? <ul className="trial-list">{history.map(x => <li key={x.id}>
          <span><strong>{x.intent}</strong><small>{x.purpose} · שותפו {x.shared} · נחסמו {x.blocked}</small></span></li>)}</ul>
          : <p className="trial-intro">המשימות שלכם יופיעו כאן אחרי הראשונה.</p>}
        <button className="trial-primary" onClick={() => navigate("chat")}>משימה חדשה <span aria-hidden="true">←</span></button>
      </>}
    </main>
    <nav className="trial-dock four" aria-label="ניווט">
      {navigation.map(item => (
        <button key={item.view} className={item.view === "chat" ? "dock-assistant" : undefined}
          disabled={busy} aria-current={view === item.view ? "page" : undefined} onClick={() => navigate(item.view)}>
          <img className="dock-icon" src={item.icon} alt="" />
          <span>{item.title}</span>
        </button>
      ))}
      <a href="#talk"><TalkIcon /><span>שיחת סוכנים</span></a>
    </nav>
  </div>;
}
