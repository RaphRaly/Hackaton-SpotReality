import { useState } from "react";
import type { Step } from "../data";
import { Stamp } from "../ui";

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
    step.who === "them" ? "bg-white border border-line rounded-[3px]"
    : step.who === "mine" ? "bg-pen text-white rounded-[3px]"
    : "bg-pen-soft border border-pen/30 rounded-[3px]";
  return (
    <div className={`flex max-w-[80%] flex-col gap-1 ${mine ? "items-end self-end" : "items-start self-start"}`}>
      <span className={`text-sm font-semibold ${step.who === "mine" ? "text-pen" : "text-mute"}`}>
        {label}{step.meta && <span className="font-normal"> · {step.meta}</span>}
      </span>
      <p className={`m-0 px-4 py-2.5 text-[17px] leading-snug ${bubble}`}>{step.text}</p>
    </div>
  );
}

function Decision({ step, open, onChoice }: { step: Step; open: boolean; onChoice?: (i: number) => void }) {
  const [show, setShow] = useState(open);
  const v = step.verdict ?? "ok";
  const expanded = show || open || v === "choice";
  return (
    <div className="mx-auto w-full max-w-2xl">
      <button
        onClick={() => setShow(!show)}
        className={`decision decision-${v} flex w-full items-center gap-4 rounded-[3px] px-3 py-3 text-left`}
        aria-expanded={expanded}
      >
        <Stamp verdict={v} />
        <span className="flex-1 text-[17px] font-bold">{step.title}</span>
        {!expanded && <span className="text-sm font-semibold text-mute underline underline-offset-2">Why?</span>}
      </button>
      {expanded && step.why && <p className="m-0 px-4 pt-2 text-[15px] leading-relaxed text-mute">{step.why}</p>}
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
