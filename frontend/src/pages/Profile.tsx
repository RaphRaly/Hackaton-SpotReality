import { useState } from "react";
import { CATEGORIES, LEVELS, type Level } from "../data";
import { useStore } from "../store";
import { Avatar, Button, Icon } from "../ui";

const CAT_ICON: Record<string, string> = { identity: "id", vehicle: "car", health: "heart", bank: "bank", home: "house", mail: "mail" };
const LEVEL_COLOR: Record<Level, string> = { mandate: "bg-pass", ask: "bg-flag", never: "bg-stamp" };

/** Everything Dana's AI knows, as six tiles. Open one to see and change its items. */
export default function Profile() {
  const st = useStore();
  const [open, setOpen] = useState<string>("vehicle");
  const never = st.profile.filter((p) => p.level === "never").length;

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-8">
      <section className="flex flex-wrap items-center gap-5">
        <Avatar c={{ initials: "DL", color: "#16213B" }} size={88} />
        <div className="flex flex-col gap-1">
          <h1 className="m-0 text-4xl font-extrabold wide">Dana Levi</h1>
          <p className="m-0 text-lg text-mute">Your AI knows {st.profile.length} things about you. {never} never leave.</p>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-3 md:grid-cols-3">
        {CATEGORIES.map((c) => {
          const items = st.profile.filter((p) => p.cat === c.id);
          const on = open === c.id;
          return (
            <button key={c.id} onClick={() => setOpen(on ? "" : c.id)} aria-expanded={on} className={`flex flex-col gap-3 rounded-3xl p-4 text-left sm:p-5 ${on ? "bg-ink text-white" : "bg-white shadow-[0_0_0_1px_var(--color-line)] hover:shadow-[0_0_0_1px_var(--color-ink)]"}`}>
              <span className="flex items-center justify-between">
                <Icon name={CAT_ICON[c.id]} size={26} />
                <span className={`text-sm ${on ? "text-[#C9D3EA]" : "text-mute"}`}>{items.length} items</span>
              </span>
              <span className="text-lg font-bold">{c.label}</span>
              <span className="flex h-2 gap-0.5 overflow-hidden rounded-full" aria-hidden="true">
                {items.map((i) => <span key={i.id} className={`flex-1 ${LEVEL_COLOR[i.level]}`} />)}
              </span>
            </button>
          );
        })}
      </section>

      <div className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-mute">
        {LEVELS.map((l) => <span key={l.id} className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-full ${LEVEL_COLOR[l.id]}`} /><b className="text-ink">{l.label}</b> {l.hint.charAt(0).toLowerCase() + l.hint.slice(1)}</span>)}
      </div>

      {open && <Items cat={open} />}
    </div>
  );
}

function Items({ cat }: { cat: string }) {
  const st = useStore();
  const [editing, setEditing] = useState<string | null>(null);
  const [val, setVal] = useState("");
  const label = CATEGORIES.find((c) => c.id === cat)!.label;
  return (
    <section className="flex flex-col rounded-3xl bg-white shadow-[0_0_0_1px_var(--color-line)]">
      <h2 className="m-0 px-5 pt-5 pb-2 text-xl font-extrabold">{label}</h2>
      {st.profile.filter((p) => p.cat === cat).map((p) => (
        <div key={p.id} className="flex flex-col gap-3 border-t border-line-soft px-5 py-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex min-w-[200px] flex-1 items-center gap-2">
              <div className="flex min-w-0 flex-1 flex-col">
                <span className="text-sm text-mute">{p.label}</span>
                <span className="font-mono text-[17px] font-semibold">{p.hidden ? "Hidden" : p.value}</span>
              </div>
              <button onClick={() => { setEditing(editing === p.id ? null : p.id); setVal(p.value); }} aria-label={`Edit ${p.label}`} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-mute hover:bg-line-soft hover:text-ink"><Icon name="pencil" size={20} /></button>
            </div>
            <div role="radiogroup" aria-label={`Who can receive ${p.label}`} className="flex rounded-xl bg-line-soft p-1">
              {LEVELS.map((l) => {
                const on = p.level === l.id;
                return (
                  <button key={l.id} role="radio" aria-checked={on} onClick={() => st.setLevel(p.id, l.id)} className={`min-h-9 rounded-lg px-3 text-sm font-semibold ${on ? `${LEVEL_COLOR[l.id]} text-white` : "text-mute hover:text-ink"}`}>
                    {l.label}
                  </button>
                );
              })}
            </div>
          </div>
          {editing === p.id && (
            <form onSubmit={(e) => { e.preventDefault(); st.setValue(p.id, val); setEditing(null); st.flash("Saved. Your AI uses it right away."); }} className="flex flex-wrap gap-2">
              <label htmlFor={`v-${p.id}`} className="sr-only">{p.label}</label>
              <input id={`v-${p.id}`} value={val} onChange={(e) => setVal(e.target.value)} className="min-h-11 min-w-0 flex-1 rounded-xl border-2 border-mute px-3 text-base" />
              <Button type="submit">Save</Button>
              <Button kind="ghost" onClick={() => setEditing(null)}>Cancel</Button>
            </form>
          )}
        </div>
      ))}
    </section>
  );
}
