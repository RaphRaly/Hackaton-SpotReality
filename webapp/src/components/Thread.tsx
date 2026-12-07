import { useState } from "react";
import type { Step } from "../data";
import { Icon, VERDICT_DOT, VERDICT_ICON } from "../ui";

/** One exchange between Dana's AI and another AI, with the gateway's decisions in between. */
export function Thread({ steps, them, openLast = false, onChoice }: { steps: Step[]; them: string; openLast?: boolean; onChoice?: (i: number) => void }) {
  return (
    <ol className="flex flex-col gap-3">
      {steps.map((s, i) => (
        <li key={i} className="flex flex-col animate-rise">
          <Message step={s} them={them} open={openLast && i === steps.length - 1} onChoice={i === steps.length - 1 ? onChoice : undefined} />
        </li>
      ))}
    </ol>
  );
}

function Message({ step, them, open, onChoice }: { step: Step; them: string; open: boolean; onChoice?: (i: number) => void }) {
  if (step.who === "gate") return <Decision step={step} open={open} onChoice={onChoice} />;
  const mine = step.who !== "them";
  const label = step.who === "them" ? `${them}’s AI` : step.who === "mine" ? "Your AI" : "You";
  const bubble =
    step.who === "them" ? "bg-white border border-line rounded-[18px_18px_18px_6px]"
    : step.who === "mine" ? "bg-pen text-white rounded-[18px_18px_6px_18px]"
    : "bg-pen-soft rounded-[18px_18px_6px_18px]";
  return (
    <div className={`flex max-w-[80%] flex-col gap-1 ${mine ? "items-end self-end" : "items-start self-start"}`}>
      <span className={`text-xs font-semibold ${step.who === "mine" ? "text-pen" : "text-mute"}`}>{label}</span>
      <p className={`m-0 px-4 py-2.5 text-[15px] leading-snug ${bubble}`}>{step.text}</p>
    </div>
  );
}

function Decision({ step, open, onChoice }: { step: Step; open: boolean; onChoice?: (i: number) => void }) {
  const [show, setShow] = useState(open);
  const v = step.verdict ?? "ok";
  const expanded = show || open || v === "choice";
  return (
    <div className="mx-auto w-full max-w-xl">
      <button
        onClick={() => setShow(!show)}
        className="flex w-full items-center gap-3 rounded-2xl bg-white px-3 py-2.5 text-left shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_1px_var(--color-ink)]"
        aria-expanded={expanded}
      >
        <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-white ${VERDICT_DOT[v]}`}>
          <Icon name={VERDICT_ICON[v]} size={16} stroke={2.6} />
        </span>
        <span className="flex-1 text-[15px] font-semibold">{step.title}</span>
        {!expanded && <span className="text-sm text-mute">Why?</span>}
      </button>
      {expanded && step.why && <p className="m-0 px-4 pt-2 text-sm leading-relaxed text-mute">{step.why}</p>}
      {v === "choice" && onChoice && step.choices && (
        <div className="flex flex-wrap justify-center gap-2 pt-3">
          {step.choices.map((c, i) => (
            <button key={c.label} onClick={() => onChoice(i)} className={`min-h-11 rounded-xl px-4 font-semibold ${i === 0 ? "bg-ink text-white" : "border-2 border-ink bg-white"}`}>
              {c.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
