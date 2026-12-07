// Settings: security switches and the default mandate length.
import { useStore } from "../store";
import { Button, Switch } from "../ui";

const TOGGLES: [string, string, string][] = [
  ["confirm", "Ask me before sharing anything sensitive", "Health, bank and identity always go through you."],
  ["offTopic", "Refuse off-topic questions", "Anything outside the mandate’s purpose is refused."],
  ["sandbox", "Run received code in the sandbox", "No network, no files, a time limit."],
  ["signature", "Only obey messages signed on this phone", "“It’s me, Dana” without a signature is ignored."],
  ["alerts", "Alert me on every blocked attempt", "One notification per trap, with the reason."],
];

export default function Settings() {
  const st = useStore();
  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6">
      <h1 className="m-0 text-4xl font-extrabold wide">Settings</h1>
      <section className="rounded-3xl bg-white shadow-[0_0_0_1px_var(--color-line)]">
        {TOGGLES.map(([k, label, desc], i) => (
          <div key={k} className={`flex items-center gap-4 px-5 py-4 ${i ? "border-t border-line-soft" : ""}`}>
            <div className="flex-1"><div className="font-bold">{label}</div><div className="text-sm text-mute">{desc}</div></div>
            <Switch on={!!st.settings[k]} onChange={() => st.toggleSetting(k)} label={label} />
          </div>
        ))}
      </section>
      <section className="flex flex-col gap-3 rounded-3xl bg-white p-5 shadow-[0_0_0_1px_var(--color-line)]">
        <h2 className="m-0 font-bold">Mandates last</h2>
        <div className="flex flex-wrap gap-2">
          {["24 h", "48 h", "7 days", "30 days"].map((d) => (
            <button key={d} onClick={() => st.setDuration(d)} aria-pressed={st.duration === d} className={`min-h-11 rounded-xl px-4 font-semibold ${st.duration === d ? "bg-ink text-white" : "border-2 border-line"}`}>{d}</button>
          ))}
        </div>
      </section>
      <section className="flex flex-wrap gap-2">
        <Button kind="line" onClick={() => st.flash("Audit log exported: 214 signed lines")}>Export the audit log</Button>
        <Button kind="danger" onClick={() => { ["shalev", "garage", "david"].forEach((id) => { if (!st.revoked[id]) st.toggleRevoke(id); }); st.flash("All mandates revoked"); }}>Revoke all mandates</Button>
      </section>
    </div>
  );
}
