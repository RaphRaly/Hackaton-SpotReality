import type { ReactNode } from "react";
import token from "./assets/ace-token.webp";
import type { Contact, Verdict } from "./data";

const PATHS: Record<string, ReactNode> = {
  shield: <><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" /><path d="M9 12l2 2 4-4" /></>,
  home: <path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />,
  chat: <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />,
  user: <><circle cx="12" cy="8" r="4" /><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" /></>,
  // a toothed cog: the old rays read as a sun (a theme toggle) on the projector
  gear: <><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z" /><circle cx="12" cy="12" r="3" /></>,
  spark: <><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" /><path d="M19 16l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z" /></>,
  check: <path d="M5 12l5 5L20 7" />,
  x: <path d="M6 6l12 12M18 6L6 18" />,
  alert: <><path d="M12 3l10 18H2z" /><path d="M12 10v4M12 17.5v.5" /></>,
  lock: <><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></>,
  send: <path d="M4 12l16-8-6 16-2-7z" />,
  back: <path d="M15 5l-7 7 7 7" />,
  play: <path d="M7 4l13 8-13 8z" />,
  plus: <path d="M12 5v14M5 12h14" />,
  car: <><path d="M5 17h14M3 13l2-6h14l2 6v4H3z" /><circle cx="7.5" cy="17" r="1.5" /><circle cx="16.5" cy="17" r="1.5" /></>,
  heart: <path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" />,
  bank: <><path d="M3 10l9-6 9 6" /><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18" /></>,
  house: <><path d="M4 11l8-7 8 7" /><path d="M6 10v10h12V10" /></>,
  mail: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 7l9 6 9-6" /></>,
  id: <><rect x="3" y="5" width="18" height="14" rx="2" /><circle cx="9" cy="12" r="2.5" /><path d="M14 10h4M14 14h4" /></>,
  pencil: <path d="M4 20h4L19 9l-4-4L4 16z" />,
  restart: <><path d="M4 4v6h6" /><path d="M5.5 15a7 7 0 1 0 1.6-7.4L4 10" /></>,
};

/* The ACE logo: a hexagon split in two (the two agents, deep and light teal), the gap between them (the gateway),
   an ace of spades in the middle. Paths from the team's logo0/logo1.svg; the spade is cut out of the halves,
   so it shows the background. tone "light" = ink strokes for light backgrounds, "dark" = white strokes. */
const SPADE = "M30 19.5C26.5 23.5 20.5 26.8 20.5 31.2C20.5 34.4 23.2 36.2 26 35.4C27.1 35.1 27.7 34.3 28 33.6L26.5 40.3Q26.3 41.5 27.5 41.5H32.5Q33.7 41.5 33.5 40.3L32 33.6C32.3 34.3 32.9 35.1 34 35.4C36.8 36.2 39.5 34.4 39.5 31.2C39.5 26.8 33.5 23.5 30 19.5Z";
const HALF_L = "M29 10.4L9.8 20.1Q8 21 8 23V41Q8 43 9.8 43.9L29 53.6V41.5H27.5Q26.3 41.5 26.5 40.3L28 33.6C27.7 34.3 27.1 35.1 26 35.4C23.2 36.2 20.5 34.4 20.5 31.2C20.5 26.8 26.5 23.5 29 20.5V10.4Z";
const HALF_R = "M31 10.4L50.2 20.1Q52 21 52 23V41Q52 43 50.2 43.9L31 53.6V41.5H32.5Q33.7 41.5 33.5 40.3L32 33.6C32.3 34.3 32.9 35.1 34 35.4C36.8 36.2 39.5 34.4 39.5 31.2C39.5 26.8 33.5 23.5 31 20.5V10.4Z";
const WORD = [
  "M64 46L74.2 19.2Q74.8 18 76.2 18H77.8Q79.2 18 79.8 19.2L90 46H83.6L81.6 40.2H72.4L70.4 46H64ZM77 24.4L74.1 34.8H79.9L77 24.4Z",
  "M120 23.6C117.6 20.1 113.6 18 109 18C101.3 18 95 24.3 95 32C95 39.7 101.3 46 109 46C113.6 46 117.6 43.9 120 40.4L115.2 37C113.7 39.1 111.5 40.2 109 40.2C104.5 40.2 100.8 36.5 100.8 32C100.8 27.5 104.5 23.8 109 23.8C111.5 23.8 113.7 24.9 115.2 27L120 23.6Z",
  "M128 18H148V23.4H132V29.2H145.5V34.4H132V40.6H148V46H128Q126 46 126 44V20Q126 18 128 18Z",
];

export function AceHeaderLogo() {
  return (
    <svg viewBox="0 0 150 52" width="120" height="42" aria-hidden="true" className="block shrink-0">
      <image href={token} width="52" height="52" />
      <g transform="translate(-2 -6)" fill="#14161A" fillRule="evenodd">
        {WORD.map((path, index) => <path key={index} d={path} />)}
      </g>
    </svg>
  );
}

export function AceLogo({ tone = "light", mark = false, height = 36, className = "" }: { tone?: "light" | "dark"; mark?: boolean; height?: number; className?: string }) {
  const ink = tone === "dark" ? "#FFFFFF" : "#14161A";
  const box = mark ? [8, 10, 44, 44] : [8, 10, 141, 44];
  return (
    <svg viewBox={box.join(" ")} height={height} width={(height * box[2]) / box[3]} role="img" aria-label="ACE" className={`shrink-0 ${className}`}>
      <path d={HALF_L} fill="#0B5D63" />
      <path d={HALF_R} fill="#5FC1C8" />
      <path d={SPADE} fill="none" stroke={ink} strokeWidth={mark ? 1.6 : 1.4} strokeLinejoin="round" />
      {!mark && WORD.map((d, i) => <path key={i} d={d} fill={ink} fillRule="evenodd" />)}
    </svg>
  );
}

export function Icon({ name, size = 22, stroke = 1.9, className = "" }: { name: string; size?: number; stroke?: number; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={className}>
      {PATHS[name]}
    </svg>
  );
}

/** A party's initials as a square file tab in its colour, like a registry index. */
export function Avatar({ c, size = 44 }: { c: Pick<Contact, "initials" | "color">; size?: number }) {
  return (
    <span className="inline-flex shrink-0 items-center justify-center rounded-[3px] font-bold tracking-wide text-white" style={{ width: size, height: size, background: c.color, fontSize: Math.round(size * 0.36) }}>
      {c.initials}
    </span>
  );
}

const TONE: Record<string, string> = {
  ok: "bg-pass-soft text-pass-ink",
  block: "bg-stamp-soft text-stamp-ink",
  flag: "bg-flag-soft text-flag-ink",
  ask: "bg-flag-soft text-flag-ink",
  choice: "bg-flag-soft text-flag-ink",
  done: "bg-pen-soft text-pen-ink",
  ink: "bg-line-soft text-ink",
};

export function Pill({ tone = "ink", children }: { tone?: string; children: ReactNode }) {
  return <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-[3px] border border-current/30 px-2.5 py-1 text-sm font-semibold ${TONE[tone]}`}>{children}</span>;
}

export function Switch({ on, onChange, label }: { on: boolean; onChange: () => void; label: string }) {
  return (
    <button role="switch" aria-checked={on} aria-label={label} onClick={onChange} className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-[3px] border-2 transition-colors ${on ? "border-pass bg-pass text-white" : "border-mute bg-white text-transparent"}`}>
      <Icon name="check" size={22} stroke={3} />
    </button>
  );
}

export const VERDICT_ICON: Record<Verdict, string> = { ok: "check", block: "x", flag: "alert", done: "shield", choice: "alert" };
export const VERDICT_DOT: Record<Verdict, string> = { ok: "bg-pass", block: "bg-stamp", flag: "bg-flag", done: "bg-pen", choice: "bg-flag" };
export const VERDICT_STAMP: Record<Verdict, string> = { ok: "Cleared", block: "Refused", flag: "Flagged", done: "Closed", choice: "Pending" };

/** The gateway's decision as a rubber stamp (styles in index.css). */
export function Stamp({ verdict, className = "" }: { verdict: Verdict; className?: string }) {
  return <span className={`stamp stamp-${verdict} ${className}`}>{VERDICT_STAMP[verdict]}</span>;
}

export function Button({ children, onClick, kind = "primary", type = "button", className = "", disabled }: { children: ReactNode; onClick?: () => void; kind?: "primary" | "ghost" | "danger" | "line" | "bright" | "ondark"; type?: "button" | "submit"; className?: string; disabled?: boolean }) {
  const k = {
    primary: "bg-pen text-white hover:bg-pen-ink",
    ghost: "bg-transparent text-ink hover:bg-line-soft",
    danger: "bg-stamp text-white",
    line: "border-2 border-mute bg-white text-ink hover:border-ink",
    // on the dark .ace-band
    bright: "bg-teal text-ink hover:bg-white",
    ondark: "border-2 border-band-mute bg-transparent text-white hover:border-white hover:bg-white/10",
  }[kind];
  return (
    <button type={type} onClick={onClick} disabled={disabled} className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 font-semibold transition-colors disabled:opacity-40 ${k} ${className}`}>
      {children}
    </button>
  );
}
