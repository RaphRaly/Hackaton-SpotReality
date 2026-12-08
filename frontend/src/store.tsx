import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { PROFILE, type Level, type ProfileItem, type Step } from "./data";

// ---------- hash router: #home, #live, #inbox, #inbox-noa, #scenario-trap, #case-6, #profile, #settings ----------

export type Route = { page: "examples" | "lab" | "home" | "talk" | "live" | "inbox" | "scenario" | "case" | "profile" | "settings" | "forms" | "tasks"; id?: string };

function parse(hash: string): Route {
  const h = hash.replace(/^#\/?/, "");
  if (h === "inbox-new") return { page: "live" };
  if (h.startsWith("inbox-")) return { page: "inbox", id: h.slice(6) };
  if (h.startsWith("case-")) return { page: "case", id: h.slice(5) };
  if (h.startsWith("scenario-")) return { page: "scenario", id: h.slice(9) };
  if (h === "examples" || h === "lab" || h === "talk" || h === "live" || h === "inbox" || h === "profile" || h === "settings" || h === "forms" || h === "tasks") return { page: h };
  return { page: "home" };
}

export function useRoute(): Route {
  const [r, setR] = useState(() => parse(window.location.hash));
  useEffect(() => {
    const on = () => { setR(parse(window.location.hash)); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return r;
}

export const go = (hash: string) => { window.location.hash = hash; };

// ---------- app state ----------

interface State {
  profile: ProfileItem[];
  revoked: Record<string, boolean>;
  extra: Record<string, Step[]>; // messages added to a thread during the session
  noa: "pending" | "shared" | "declined";
  settings: Record<string, boolean>;
  duration: string;
  toast: string;
}

interface Store extends State {
  setLevel: (id: string, level: Level) => void;
  setValue: (id: string, value: string) => void;
  toggleRevoke: (id: string) => void;
  addMessages: (contact: string, steps: Step[]) => void;
  decideNoa: (d: "shared" | "declined") => void;
  toggleSetting: (k: string) => void;
  setDuration: (d: string) => void;
  flash: (msg: string) => void;
}

const Ctx = createContext<Store | null>(null);

export function StoreProvider({ children }: { children: ReactNode }) {
  const [s, set] = useState<State>({
    profile: PROFILE.map((p) => ({ ...p })),
    revoked: {},
    extra: {},
    noa: "pending",
    settings: { confirm: true, offTopic: true, sandbox: true, signature: true, alerts: true },
    duration: "48 h",
    toast: "",
  });
  const [timer, setTimer] = useState<number | undefined>();

  const flash = (msg: string) => {
    set((x) => ({ ...x, toast: msg }));
    if (timer) clearTimeout(timer);
    setTimer(window.setTimeout(() => set((x) => ({ ...x, toast: "" })), 2600));
  };

  const store: Store = {
    ...s,
    setLevel: (id, level) => set((x) => ({ ...x, profile: x.profile.map((p) => (p.id === id ? { ...p, level } : p)) })),
    setValue: (id, value) => set((x) => ({ ...x, profile: x.profile.map((p) => (p.id === id ? { ...p, value } : p)) })),
    toggleRevoke: (id) => set((x) => ({ ...x, revoked: { ...x.revoked, [id]: !x.revoked[id] } })),
    addMessages: (contact, steps) => set((x) => ({ ...x, extra: { ...x.extra, [contact]: [...(x.extra[contact] ?? []), ...steps] } })),
    decideNoa: (d) => set((x) => ({ ...x, noa: d })),
    toggleSetting: (k) => set((x) => ({ ...x, settings: { ...x.settings, [k]: !x.settings[k] } })),
    setDuration: (d) => set((x) => ({ ...x, duration: d })),
    flash,
  };
  return <Ctx.Provider value={store}>{children}</Ctx.Provider>;
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useStore outside provider");
  return s;
}
