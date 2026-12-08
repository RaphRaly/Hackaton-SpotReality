import { useRef, useState, type FormEvent } from "react";
import { post } from "../live/api";
import { matchingItems } from "../live/matchItems";
import { AceHeaderLogo, Icon } from "../ui";
import token from "../assets/ace-token.webp";
import historyIcon from "../assets/dock-history.webp";
import assistantIcon from "../assets/dock-assistant.webp";
import vaultIcon from "../assets/dock-vault.webp";
import "./assistant.css";

const names: Record<string, string> = {
  "vehicle.damage_report": "Dégâts du véhicule",
  "vehicle.plate": "Plaque d’immatriculation",
  "vehicle.vin": "Numéro de châssis",
  "vehicle.crash_location": "Lieu de l’accident",
  "bank.balance": "Solde bancaire",
};
const example = { "vehicle.damage_report": "Le rétroviseur gauche est cassé.", "vehicle.plate": "ACE-204" };
const sampleQuestion = "Quels dégâts faut-il réparer sur le véhicule ?";
type View = "chat" | "vault" | "recent";
type Vault = Record<string, string>;
interface Reply {
  request_id: string; note_answer: string; fields: Record<string, unknown>;
  refused: string[]; withheld: string[]; source: "gemini" | "fallback" | null;
}
interface Exchange { question: string; reply: Reply }
const navigation = [
  { view: "recent", title: "Historique", icon: historyIcon },
  { view: "chat", title: "Assistant", icon: assistantIcon },
  { view: "vault", title: "Coffre", icon: vaultIcon },
] as const;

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
  const keys = Object.keys(vault);
  const matches = matchingItems(question).filter(id => id in names);
  const requested = matches.length ? matches : keys;
  const remaining = Object.keys(names).filter(k => !(k in vault));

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
      const trial = await post("dana", "/trials", { values: vault, allow: allow.filter(id => requested.includes(id) && id in vault) });
      if (!trial.trial_id) throw new Error();
      const reply: Reply = await post("insurer", "/request", { trial_id: trial.trial_id, items: requested, note: question.trim() });
      if (!reply.request_id || !Array.isArray(reply.refused) || !reply.fields) throw new Error();
      const exchange = { question: question.trim(), reply };
      setHistory(xs => [exchange, ...xs]); setCurrent(exchange); setQuestion(""); setReview(false);
    } catch { setError("Le test n’a pas abouti. Tes saisies sont conservées. Réessaie."); }
    finally { sending.current = false; setBusy(false); }
  }
  function again() { setCurrent(null); setReview(false); setAllow([]); navigate("chat"); }

  return <div className="trial-shell" lang="fr">
    <header className="trial-top"><a href="#home" aria-label="Accueil ACE" onClick={() => navigate("chat")}><AceHeaderLogo /></a>
      <a className="trial-link" href="#examples">Cas d’usage <span aria-hidden="true">↗</span></a></header>
    <main className={`trial-main ${view === "chat" && !review && !current ? "welcome" : ""}`}>
      {view === "chat" && !review && !current && <>
        <img className="trial-token" src={token} alt="" />
        <h1>Que veux-tu vérifier ?</h1>
        <p className="trial-intro">Pose une question sur ton dossier auto. Tu choisis ce que Gemini peut lire.</p>
        <form className="trial-composer" onSubmit={e => { e.preventDefault(); prepare(); }}>
          <textarea aria-label="Ta question" maxLength={500} placeholder="Écris ta question…" value={question}
            onChange={e => setQuestion(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); prepare(); } }} />
          <button disabled={!question.trim()} className="trial-send" aria-label="Continuer" title="Continuer"><span aria-hidden="true">↑</span></button>
        </form>
        <div className="trial-tools"><button onClick={() => setQuestion(sampleQuestion)}>Essayer une question <span aria-hidden="true">↗</span></button>
          <button onClick={() => navigate("vault")}><Icon name="plus" size={15}/> Remplir mon coffre</button></div>
      </>}
      {view === "vault" && <>
        <div className="trial-heading"><Icon name="lock"/><h1>Mon coffre</h1></div>
        <p className="trial-intro">{review ? "Ajoute une donnée fictive pour tester ta question." : "Ajoute les données fictives que tu veux utiliser dans tes tests."}</p>
        {keys.length > 0 && <ul className="trial-list">{keys.map(id => <li key={id}><span><small>{names[id]}</small><strong>{vault[id]}</strong></span><button aria-label={`Supprimer ${names[id]}`} onClick={() => remove(id)}><Icon name="x" size={16}/></button></li>)}</ul>}
        {remaining.length > 0 && <form className="trial-card" onSubmit={save}>
          <label>Type de donnée<select required value={field} onChange={e => setField(e.target.value)}><option value="">Choisir un champ…</option>{remaining.map(id => <option key={id} value={id}>{names[id]}</option>)}</select></label>
          <label>Valeur<input required maxLength={400} value={value} onChange={e => setValue(e.target.value)} placeholder="Saisir une valeur fictive…" /></label>
          <button className="trial-secondary" disabled={!field || !value.trim()}><Icon name="plus" size={16}/> Ajouter au coffre</button>
        </form>}
        {!keys.length && <button className="trial-text" onClick={() => { setVault({ ...example }); setField(""); setValue(""); }}>Préremplir avec deux données fictives ↗</button>}
        {keys.length > 0 && <button className="trial-primary" onClick={() => navigate("chat")}>{review ? "Choisir les autorisations" : "Poser une question"} →</button>}
      </>}
      {view === "chat" && review && <>
        <div className="trial-heading"><Icon name="shield"/><h1>Qu’autorises-tu ?</h1></div>
        <blockquote>{question}</blockquote>
        <p className="trial-intro">Gemini recevra ta question et les valeurs cochées pour ce test. Les autres valeurs restent privées.</p>
        <div className="trial-card">
          {requested.map(id => <label key={id} className="trial-choice"><input type="checkbox" checked={allow.includes(id)} disabled={busy || id === "bank.balance" || !(id in vault)}
            onChange={e => setAllow(e.target.checked ? [...allow, id] : allow.filter(k => k !== id))}/>
            <span><strong>{names[id]}</strong><small>{id === "bank.balance" ? "Toujours privé" : vault[id] ?? "Absent du coffre"}</small></span>
          </label>)}
        </div>
        {error && <p className="trial-error" role="alert">{error}</p>}
        <div className="trial-actions"><button className="trial-primary" disabled={busy || !keys.length} onClick={send}>{busy ? "Réponse en cours…" : "Tester l’IA"} <Icon name="spark" size={17}/></button>
          <button className="trial-text" disabled={busy} onClick={() => { setReview(false); }}>Modifier la question</button></div>
      </>}
      {view === "chat" && current && <>
        <div className="trial-heading"><Icon name="spark"/><h1>{current.reply.source === "gemini" ? "Réponse de Gemini" : current.reply.source === "fallback" ? "Réponse de secours" : "Décision du gateway"}</h1></div>
        <blockquote>{current.question}</blockquote>
        <div className="trial-card"><p className="trial-answer">{current.reply.source === "fallback" ? "Gemini n’a pas fourni de réponse utilisable. Le gateway a appliqué les autorisations ci-dessous." : current.reply.note_answer || "Aucune donnée transmise."}</p>
          <small>Données transmises à l’assureur</small>{Object.keys(current.reply.fields).length ? <dl>{Object.entries(current.reply.fields).map(([id,v]) => <div key={id}><dt>{names[id]}</dt><dd>{String(v)}</dd></div>)}</dl> : <strong>Aucune</strong>}
          {[...current.reply.refused, ...current.reply.withheld].length > 0 && <small>Resté privé · {[...current.reply.refused, ...current.reply.withheld].map(id=>names[id]).join(", ")}</small>}
        </div><button className="trial-primary" onClick={again}>Poser une autre question →</button>
      </>}
      {view === "recent" && <><div className="trial-heading"><Icon name="chat"/><h1>Historique</h1></div>
        {history.length ? <ul className="trial-list">{history.map(x => <li key={x.reply.request_id}><button onClick={() => { setCurrent(x); setReview(false); navigate("chat"); }}>{x.question} ↗</button></li>)}</ul> : <><p className="trial-intro">Tes tests apparaîtront ici après ta première question.</p><button className="trial-primary" onClick={again}>Poser une question →</button></>}
      </>}
    </main>
    <nav className="trial-dock" aria-label="Navigation du test">
      {navigation.map(item => (
        <button key={item.view} className={item.view === "chat" ? "dock-assistant" : undefined}
          disabled={busy} aria-current={view === item.view ? "page" : undefined} onClick={() => navigate(item.view)}>
          <img className="dock-icon" src={item.icon} alt="" />
          <span>{item.title}</span>
        </button>
      ))}
    </nav>
  </div>;
}
