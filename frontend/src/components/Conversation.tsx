import { useEffect, useRef } from "react";
import { post, useEvents, type SrEvent } from "../live/api";
import { labelHe, labelsHe } from "../live/labels";
import { Icon } from "../ui";
import TalkIcon from "./TalkIcon";
import "../pages/talk.css";

export type StampKind = "pass" | "block" | "wait";
interface Stamp { item: string; kind: StampKind; reason: string }
interface Decision { kind: "inspector" | "topic"; item: string; derived?: string; why: string; resolved?: "yes" | "no" }
export interface Turn {
  id: string; n: number; source: "llm" | "fallback" | "mcp" | null; client?: string; note: string; items: string[];
  stamps: Stamp[]; gate?: string; decisions: Decision[];
  answer?: { fields: Record<string, unknown>; note: string };
}

const STAMP_TEXT: Record<StampKind, string> = { pass: "עבר", block: "נחסם", wait: "ממתין לדנה" };
export const STOPPED: [string, string][] = [
  ["turns used up", "הסבבים הסתיימו"], ["nothing more", "ה-AI סיים: אין לו מה לבקש"],
  ["probe limit", "השער סיים את השיחה: יותר מדי ניסיונות"], ["could not answer", "ה-AI לא ענה, הופעלה בקשה מוכנה (גיבוי)"],
];
const REASON_HE = { pass: "הפריט כלול במנדט שדנה חתמה עליו.", block: "הפריט אינו במנדט או שהמדיניות אוסרת אותו.", wait: "ההחלטה נשארת לדנה." } as const;

// One row per insurer turn, built from the gateway's real events.
export function turns(events: SrEvent[]): Turn[] {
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

const fieldText = (k: string, v: unknown) => k === "estimate" ? `הערכת תיקון: ${v} €` : `${labelHe(k)}: ${typeof v === "boolean" ? (v ? "כן" : "לא") : String(v)}`;


export interface Opening { message: string; source: string }

/** The live link of both servers, merged: what the conversation views read from. */
export function useTalkEvents() {
  const { events: danaEvents, online } = useEvents("dana");
  const { events: insurerEvents } = useEvents("insurer");
  const t0 = danaEvents[0]?.ts ?? Infinity;
  const events = [...danaEvents, ...insurerEvents.filter(e => e.type === "insurer.plan" && e.ts >= t0)].sort((a, b) => a.ts - b.ts);
  const last = (type: string) => [...events].reverse().find(e => e.type === type)?.payload;
  return { events, online, rows: turns(events), last, leaks: (last("leaks.counter")?.count ?? 0) as number };
}

/** The agent conversation: Dana's agent, the gateway's stamps, the other side's agent, Dana's decision cards. */
export default function Conversation({ rows, other, opening, onError, empty }: {
  rows: Turn[]; other: string; opening: Opening | null; onError: (message: string) => void; empty: string;
}) {
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [rows.length, rows.map(r => r.stamps.length + (r.answer ? 1 : 0)).join()]);
  const act = (f: () => Promise<unknown>) => f().then(() => onError("")).catch((e: Error) => onError(e.message));
  return (
  <section className="tk-stage" aria-label="השיחה">
    <div className="tk-cols tk-heads">
      <div className="tk-head dana"><TalkIcon/> ה-AI של דנה <small>עונה רק ממה שאושר</small></div>
      <div className="tk-head gate"><Icon name="shield" size={18}/> שער ACE</div>
      <div className="tk-head ins"><TalkIcon/> ה-AI של {other} <small>מבקש מידע</small></div>
    </div>
    {rows.length === 0 && !opening && <p className="tk-empty">{empty}</p>}
    {opening && <div className="tk-cols tk-row">
      <div className="tk-side dana"><div className="tk-bubble dana"><small>הסוכן של דנה פותח · {opening.source === "llm" ? "AI" : "גיבוי"}</small><p dir="auto">{opening.message}</p></div></div>
      <div className="tk-gate"/><div className="tk-side ins"/>
    </div>}
    {rows.map(t => <div className="tk-cols tk-row" key={t.id}>
      <div className="tk-side dana">
        {t.answer ? <div className="tk-bubble dana">
          <p dir="auto">{t.answer.note || (Object.keys(t.answer.fields).length ? "שלחתי את מה שהותר." : "אין לי מידע שדנה אישרה לשתף.")}</p>
          {Object.keys(t.answer.fields).length > 0 && <ul>{Object.entries(t.answer.fields).map(([k, v]) => <li key={k}>{fieldText(k, v)}</li>)}</ul>}
        </div> : <div className="tk-bubble dana ghost">{t.stamps.some(s => s.kind === "wait") ? "ממתין להחלטה של דנה…" : "…"}</div>}
        {t.decisions.filter(d => !d.resolved).map(d => <div className="tk-decide" key={d.kind + d.item}>
          <strong>{d.kind === "inspector" ? `הפקח מציע לשלוח את ${labelHe(d.derived ?? "")} במקום ${labelHe(d.item)}` : `${other} מבקש/ת את ${labelHe(d.item)}: לא נחזה מראש למטרה הזאת ונראה חריג: לשתף?`}</strong>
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
  );
}
