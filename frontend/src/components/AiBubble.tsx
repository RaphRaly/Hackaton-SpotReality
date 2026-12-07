import { useEffect, useRef, useState } from "react";
import { aiReply } from "../data";
import { Icon } from "../ui";

const KEY = "gateway-ai-bubble";
const SIZE = 60;

/** A small floating chat head for "My AI". Drag it anywhere; tap it to talk. */
export default function AiBubble() {
  const [pos, setPos] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
      if (saved && typeof saved.x === "number") return clamp(saved);
    } catch { /* storage unavailable */ }
    return clamp({ x: window.innerWidth - SIZE - 20, y: window.innerHeight - SIZE - 96 });
  });
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState([{ ai: true, text: "These are sample conversations. Open New request to send a question through the gateway." }]);
  const [draft, setDraft] = useState("");
  const drag = useRef<{ dx: number; dy: number; sx: number; sy: number; moved: boolean } | null>(null);
  const list = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const on = () => setPos((p) => clamp(p));
    window.addEventListener("resize", on);
    return () => window.removeEventListener("resize", on);
  }, []);
  useEffect(() => { list.current?.scrollTo({ top: 1e6 }); }, [msgs, open]);

  const down = (e: React.PointerEvent) => {
    (e.target as Element).setPointerCapture(e.pointerId);
    drag.current = { dx: e.clientX - pos.x, dy: e.clientY - pos.y, sx: e.clientX, sy: e.clientY, moved: false };
  };
  const move = (e: React.PointerEvent) => {
    const d = drag.current;
    if (!d) return;
    if (Math.abs(e.clientX - d.sx) + Math.abs(e.clientY - d.sy) > 6) d.moved = true;
    if (d.moved) setPos(clamp({ x: e.clientX - d.dx, y: e.clientY - d.dy }));
  };
  const up = () => {
    const d = drag.current;
    drag.current = null;
    if (!d) return;
    if (!d.moved) setOpen((o) => !o);
    else {
      // snap to the nearest side, like a chat head
      setPos((p) => {
        const snapped = clamp({ x: p.x + SIZE / 2 < window.innerWidth / 2 ? 16 : window.innerWidth - SIZE - 16, y: p.y });
        try { localStorage.setItem(KEY, JSON.stringify(snapped)); } catch { /* ignore */ }
        return snapped;
      });
    }
  };

  const ask = (t: string) => {
    const q = t.trim();
    if (!q) return;
    setMsgs((m) => [...m, { ai: false, text: q }, { ai: true, text: aiReply(q) }]);
    setDraft("");
  };

  const left = pos.x + SIZE / 2 < window.innerWidth / 2;
  const panelW = Math.min(360, window.innerWidth - 24);
  const panelH = Math.min(480, window.innerHeight - 120);
  const panelX = left ? Math.max(12, pos.x) : Math.min(window.innerWidth - panelW - 12, pos.x + SIZE - panelW);
  const above = pos.y > panelH + 24;
  const panelY = above ? pos.y - panelH - 12 : Math.min(window.innerHeight - panelH - 12, pos.y + SIZE + 12);

  return (
    <>
      {open && (
        <section role="dialog" aria-label="My AI" className="fixed z-40 flex flex-col overflow-hidden rounded-[3px] border-2 border-ink bg-white shadow-[0_16px_40px_-18px_rgba(17,28,51,.6)] animate-rise" style={{ left: panelX, top: panelY, width: panelW, height: panelH }}>
          <header className="flex items-center gap-3 bg-pen px-4 py-3 text-white">
            <Icon name="spark" size={22} />
            <span className="flex-1 font-bold">Example assistant</span>
            <button onClick={() => setOpen(false)} aria-label="Close" className="flex h-9 w-9 items-center justify-center rounded-full hover:bg-white/15"><Icon name="x" size={18} /></button>
          </header>
          <div ref={list} className="flex flex-1 flex-col gap-2 overflow-y-auto p-3">
            {msgs.map((m, i) => (
              <p key={i} className={`m-0 max-w-[85%] px-3.5 py-2 text-[15px] leading-snug ${m.ai ? "self-start rounded-[3px] bg-line-soft" : "self-end rounded-[3px] bg-pen text-white"}`}>{m.text}</p>
            ))}
          </div>
          <div className="flex gap-1.5 overflow-x-auto px-3 pb-2">
            {["Who has access?", "Blocked attempts", "Revoke the garage"].map((q) => (
              <button key={q} onClick={() => ask(q)} className="shrink-0 rounded-[3px] border border-mute px-3 py-1.5 text-sm font-semibold hover:border-ink">{q}</button>
            ))}
          </div>
          <form onSubmit={(e) => { e.preventDefault(); ask(draft); }} className="flex gap-2 border-t border-line-soft p-3">
            <label htmlFor="ai-input" className="sr-only">Ask your AI</label>
            <input id="ai-input" value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Ask your AI" className="min-h-11 min-w-0 flex-1 rounded-[3px] border-2 border-mute bg-white px-4 text-base" />
            <button type="submit" aria-label="Send" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-pen text-white"><Icon name="send" size={18} /></button>
          </form>
        </section>
      )}
      <button
        aria-label={open ? "Close My AI" : "Open My AI. Drag to move."}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setOpen((o) => !o); } }}
        className="fixed z-50 flex touch-none select-none items-center justify-center rounded-full bg-pen text-white shadow-[0_0_0_3px_#fff,0_0_0_5px_var(--color-pen)] transition-[left,top] duration-200 active:scale-95"
        style={{ left: pos.x, top: pos.y, width: SIZE, height: SIZE }}
      >
        <Icon name={open ? "x" : "spark"} size={28} />
        {!open && <span className="absolute -top-0.5 -right-0.5 h-4 w-4 rounded-full border-2 border-white bg-stamp" />}
      </button>
    </>
  );
}

function clamp(p: { x: number; y: number }) {
  return {
    x: Math.min(Math.max(8, p.x), window.innerWidth - SIZE - 8),
    y: Math.min(Math.max(72, p.y), window.innerHeight - SIZE - 8),
  };
}
