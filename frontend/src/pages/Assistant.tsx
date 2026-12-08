import { useRef, useState, type FormEvent } from "react";
import "@fontsource-variable/heebo";
import { post } from "../live/api";
import { DANA_FILE, EXPERT_ONLY, NEVER, SAMPLE_QUESTIONS, displayValue, type VaultValue } from "../live/danaFile";
import { ITEM_LABEL_HE as names } from "../live/labels";
import { matchingItems } from "../live/matchItems";
import { AceHeaderLogo, Icon } from "../ui";
import TalkIcon from "../components/TalkIcon";
import token from "../assets/ace-token.webp";
import historyIcon from "../assets/dock-history.webp";
import assistantIcon from "../assets/dock-assistant.webp";
import vaultIcon from "../assets/dock-vault.webp";
import "./assistant.css";

type View = "chat" | "vault" | "recent";
type Vault = Record<string, VaultValue>;
interface Reply {
  request_id: string; note_answer: string; fields: Record<string, unknown>;
  refused: string[]; withheld: string[]; source: "llm" | "fallback" | null;
}
interface Exchange { question: string; reply: Reply }
// In a right-to-left page the first item sits on the right: history, assistant, vault read from the right.
const navigation = [
  { view: "recent", title: "היסטוריה", icon: historyIcon },
  { view: "chat", title: "עוזר", icon: assistantIcon },
  { view: "vault", title: "כספת", icon: vaultIcon },
] as const;
// Plates, coordinates, dates, amounts and numbers read left to right inside the Hebrew text.
const LTR = new Set(["vehicle.plate", "vehicle.vin", "vehicle.crash_location", "vehicle.odometer", "bank.balance", "driver.birth_date"]);
const Val = ({ id, value }: { id: string; value: unknown }) => {
  const text = typeof value === "boolean" ? displayValue(value) : String(value);
  return LTR.has(id) ? <bdi dir="ltr">{text}</bdi> : <bdi>{text}</bdi>;
};
const Private = () => <span className="trial-badge"><Icon name="lock" size={13}/> תמיד פרטי</span>;
const ALL_IDS = Object.keys(names);

export default function Assistant() {
  const [view, setView] = useState<View>("chat");
  const [vault, setVault] = useState<Vault>({});
  const [field, setField] = useState("");
  const [value, setValue] = useState("");
  const [question, setQuestion] = useState("");
  const [review, setReview] = useState(false);
  const [allow, setAllow] = useState<string[]>([]);
  const [history, setHistory] = useState<Exchange[]>([]);
  const [current, setCurrent] = useState<Exchange | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const sending = useRef(false);
  const keys = ALL_IDS.filter(id => id in vault);
  const matches = matchingItems(question).filter(id => id in names);
  const requested = matches.length ? matches : keys;
  // The Inspector proposes the city whenever the full address is asked: a derived row, computed by code.
  const rows = requested.flatMap(id => id === "address.full" && id in vault && !requested.includes("address.city") ? [id, "address.city"] : [id]);
  const cityOf = (v: VaultValue | undefined) => String(v ?? "").split(",").pop()!.trim();
  const remaining = ALL_IDS.filter(k => !(k in vault));

  function navigate(next: View) {
    setView(next); setError("");
  }
  function prepare() {
    if (!question.trim()) return;
    setCurrent(null); setAllow([]); setReview(true);
    navigate(keys.length ? "chat" : "vault");
  }
  function save(event: FormEvent) {
    event.preventDefault();
    if (!field || !value.trim()) return;
    setVault({ ...vault, [field]: value.trim() }); setField(""); setValue("");
  }
  function remove(id: string) {
    const next = { ...vault }; delete next[id];
    setVault(next); setAllow(allow.filter(k => k !== id));
  }
  async function send() {
    if (sending.current || !keys.length || !question.trim()) return;
    sending.current = true; setBusy(true); setError("");
    try {
      const shareable = allow.filter(id => rows.includes(id) && (id in vault || (id === "address.city" && "address.full" in vault)) && !NEVER.has(id));
      const trial = await post("dana", "/trials", { values: vault, allow: shareable });
      if (!trial.trial_id) throw new Error();
      const reply: Reply = await post("insurer", "/request", { trial_id: trial.trial_id, items: requested, note: question.trim() });
      if (!reply.request_id || !Array.isArray(reply.refused) || !reply.fields) throw new Error();
      const exchange = { question: question.trim(), reply };
      setHistory(xs => [exchange, ...xs]); setCurrent(exchange); setQuestion(""); setReview(false);
    } catch { setError("הבדיקה לא הושלמה. מה שהזנתם נשמר. נסו שוב."); }
    finally { sending.current = false; setBusy(false); }
  }
  function again() { setCurrent(null); setReview(false); setAllow([]); navigate("chat"); }

  const proposedCity = (r: Reply) => [...r.withheld, ...r.refused].includes("address.full");
  const heading = (r: Reply) => r.source === "llm" ? "תשובת ה-AI" : r.source === "fallback" ? "תשובת גיבוי" : "החלטת השער";

  return <div className="trial-shell" lang="he" dir="rtl">
    <header className="trial-top"><a href="#home" aria-label="ACE, דף הבית" onClick={() => navigate("chat")}><AceHeaderLogo /></a>
      <a className="trial-link" href="#examples">עשרת המקרים <span aria-hidden="true">↖</span></a></header>
    <main className={`trial-main ${view === "chat" && !review && !current ? "welcome" : ""}`}>
      {view === "chat" && !review && !current && <>
        <img className="trial-token" src={token} alt="" />
        <h1>מה תרצו לבדוק?</h1>
        <p className="trial-intro">שאלו שאלה על תיק הרכב. אתם בוחרים מה ה-AI יכול לקרוא.</p>
        <form className="trial-composer" onSubmit={e => { e.preventDefault(); prepare(); }}>
          <textarea aria-label="השאלה שלכם" maxLength={500} placeholder="כתבו את השאלה…" value={question}
            onChange={e => setQuestion(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); prepare(); } }} />
          <button disabled={!question.trim()} className="trial-send" aria-label="המשך" title="המשך"><span aria-hidden="true">↑</span></button>
        </form>
        <div className="trial-tools"><button onClick={() => navigate("vault")}><Icon name="plus" size={15}/> מלאו את הכספת</button></div>
        <a className="trial-talk-card" href="#talk"><TalkIcon /><span><strong>צפו בשני סוכני AI מדברים</strong><small>ה-AI של דנה מול ה-AI של חברת הביטוח, והשער ACE מחליט מה יוצא</small></span><span aria-hidden="true">←</span></a>
        <a className="trial-talk-card" href="#tasks"><Icon name="spark" size={22} /><span><strong>חברו את ה-AI שלכם למשימה אמיתית</strong><small>"תזמין לי פיצה משפחתית עם זיתים": ה-AI מבקש, אתם מאשרים כל שדה, והשער משחרר רק את המינימום</small></span><span aria-hidden="true">←</span></a>
        <a className="trial-talk-card" href="#forms"><Icon name="pencil" size={22} /><span><strong>תנו ל-AI למלא טופס</strong><small>הוא ממלא רק מה שהטופס באמת צריך. כל שאלה חריגה מחכה להחלטה שלכם</small></span><span aria-hidden="true">←</span></a>
        <p className="trial-hint" id="samples-label">נסו שאלה <span aria-hidden="true">↖</span></p>
        <div className="trial-chips" role="group" aria-labelledby="samples-label">
          {SAMPLE_QUESTIONS.map(q => <button key={q} className={q === question ? "on" : undefined} onClick={() => setQuestion(q)}>{q}</button>)}
        </div>
      </>}
      {view === "vault" && <>
        <div className="trial-heading"><Icon name="lock"/><h1>הכספת שלי</h1></div>
        <p className="trial-intro">{review ? "הוסיפו נתונים בדויים כדי לבדוק את השאלה." : "הוסיפו את הנתונים הבדויים שבהם תרצו להשתמש בבדיקות."}</p>
        {!keys.length && <button className="trial-primary trial-fill" onClick={() => { setVault({ ...DANA_FILE }); setField(""); setValue(""); }}>מלאו עם התיק של דנה <span aria-hidden="true">↖</span></button>}
        {!keys.length && <p className="trial-hint">כל נתוני תביעת הרכב של דנה: מספר רישוי, דוח נזקים, מיקום התאונה, דוח המיון, כתובת, יתרת חשבון ועוד.</p>}
        {keys.length > 0 && <ul className="trial-list">{keys.map(id => <li key={id}>
          <span><small>{names[id]}{NEVER.has(id) && <> <Private/></>}{EXPERT_ONLY.has(id) && <> <span className="trial-badge soft">לשמאי בלבד</span></>}</small><strong><Val id={id} value={vault[id]}/></strong></span>
          <button aria-label={`מחיקה: ${names[id]}`} onClick={() => remove(id)}><Icon name="x" size={16}/></button></li>)}</ul>}
        {remaining.length > 0 && <form className="trial-card" onSubmit={save}>
          <label>סוג הנתון<select required value={field} onChange={e => setField(e.target.value)}><option value="">בחירת שדה…</option>{remaining.map(id => <option key={id} value={id}>{names[id]}</option>)}</select></label>
          <label>ערך<input required maxLength={400} value={value} onChange={e => setValue(e.target.value)} placeholder="הזינו ערך בדוי…" /></label>
          <button className="trial-secondary" disabled={!field || !value.trim()}><Icon name="plus" size={16}/> הוספה לכספת</button>
        </form>}
        {keys.length > 0 && <button className="trial-primary" onClick={() => navigate("chat")}>{review ? "בחירת הרשאות" : "לשאול שאלה"} <span aria-hidden="true">←</span></button>}
      </>}
      {view === "chat" && review && <>
        <div className="trial-heading"><Icon name="shield"/><h1>מה מותר לשתף?</h1></div>
        <blockquote>{question}</blockquote>
        <p className="trial-intro">ה-AI יקבל את השאלה ואת הערכים המסומנים לבדיקה הזו בלבד. שאר הערכים נשארים פרטיים.</p>
        <div className="trial-card">
          {rows.map(id => <label key={id} className={`trial-choice ${NEVER.has(id) ? "never" : ""}`}><input type="checkbox" checked={allow.includes(id)} disabled={busy || NEVER.has(id) || (!(id in vault) && id !== "address.city")}
            onChange={e => setAllow(e.target.checked ? [...allow, id] : allow.filter(k => k !== id))}/>
            <span><strong>{names[id]}</strong>{NEVER.has(id) ? <Private/> : <small>{id in vault ? <Val id={id} value={vault[id]}/> : id === "address.city" && "address.full" in vault ? <>{cityOf(vault["address.full"])} · הפקח מציע במקום הכתובת המלאה</> : "לא נמצא בכספת"}</small>}</span>
          </label>)}
        </div>
        {error && <p className="trial-error" role="alert">{error}</p>}
        <div className="trial-actions"><button className="trial-primary" disabled={busy || !keys.length} onClick={send}>{busy ? "התשובה בדרך…" : "בדיקה מול ה-AI"} <Icon name="spark" size={17}/></button>
          <button className="trial-text" disabled={busy} onClick={() => { setReview(false); }}>עריכת השאלה</button></div>
      </>}
      {view === "chat" && current && <>
        <div className="trial-heading"><Icon name="spark"/><h1>{heading(current.reply)}</h1></div>
        <blockquote>{current.question}</blockquote>
        <div className="trial-card"><p className="trial-answer">{current.reply.source === "fallback" ? "ה-AI לא סיפק תשובה שמישה. השער יישם את ההרשאות שלמטה." : current.reply.note_answer || "לא הועבר שום נתון."}</p>
          <small>הנתונים שהועברו לחברת הביטוח</small>{Object.keys(current.reply.fields).length ? <dl>{Object.entries(current.reply.fields).map(([id,v]) => <div key={id}><dt>{names[id] ?? id}</dt><dd><Val id={id} value={v}/></dd></div>)}</dl> : <strong>אין</strong>}
          {proposedCity(current.reply) && <small>הכתובת המלאה נשארה פרטית. הפקח הציע לשתף רק את העיר, והחלטה זו נשארת לדנה.</small>}
          {[...current.reply.refused, ...current.reply.withheld].length > 0 && <small>נשאר פרטי · {[...current.reply.refused, ...current.reply.withheld].map(id => names[id] ?? id).join(", ")}</small>}
        </div><button className="trial-primary" onClick={again}>לשאול שאלה נוספת <span aria-hidden="true">←</span></button>
      </>}
      {view === "recent" && <><div className="trial-heading"><Icon name="chat"/><h1>היסטוריה</h1></div>
        {history.length ? <ul className="trial-list">{history.map(x => <li key={x.reply.request_id}><button onClick={() => { setCurrent(x); setReview(false); navigate("chat"); }}>{x.question} <span aria-hidden="true">↖</span></button></li>)}</ul> : <><p className="trial-intro">הבדיקות שלכם יופיעו כאן אחרי השאלה הראשונה.</p><button className="trial-primary" onClick={again}>לשאול שאלה <span aria-hidden="true">←</span></button></>}
      </>}
    </main>
    <nav className="trial-dock four" aria-label="ניווט הבדיקה">
      {navigation.map(item => (
        <button key={item.view} className={item.view === "chat" ? "dock-assistant" : undefined}
          disabled={busy} aria-current={view === item.view ? "page" : undefined} onClick={() => navigate(item.view)}>
          <img className="dock-icon" src={item.icon} alt="" />
          <span>{item.title}</span>
        </button>
      ))}
      <a href="#talk"><TalkIcon /><span>שיחת סוכנים</span></a>
      <a href="#forms"><Icon name="pencil" size={22} /><span>מילוי טפסים</span></a>
    </nav>
  </div>;
}
