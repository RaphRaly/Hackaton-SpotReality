import AiBubble from "./components/AiBubble";
import AgentsTalk from "./pages/AgentsTalk";
import Assistant from "./pages/Assistant";
import Home from "./pages/Home";
import Inbox from "./pages/Inbox";
import Case from "./pages/Case";
import Forms from "./pages/Forms";
import Tasks from "./pages/Tasks";
import Live from "./pages/Live";
import Profile from "./pages/Profile";
import Scenario from "./pages/Scenario";
import Settings from "./pages/Settings";
import { StoreProvider, useRoute, useStore } from "./store";
import { AceHeaderLogo, AceLogo, Icon } from "./ui";

const NAV = [
  { page: "home", href: "#home", label: "Home", icon: "home" },
  { page: "live", href: "#live", label: "Live", icon: "shield" },
  { page: "tasks", href: "#tasks", label: "Tasks", icon: "spark" },
  { page: "forms", href: "#forms", label: "Forms", icon: "pencil" },
  { page: "inbox", href: "#inbox", label: "Conversations", icon: "chat" },
  { page: "profile", href: "#profile", label: "Profile", icon: "user" },
] as const;

export default function App() {
  return (
    <StoreProvider>
      <Shell />
    </StoreProvider>
  );
}

function Shell() {
  const route = useRoute();
  const st = useStore();
  const active = route.page === "scenario" || route.page === "case" ? "home" : route.page;

  if (route.page === "talk") return <AgentsTalk />;
  if (route.page === "home" || route.page === "live") return <Assistant />;
  if (route.page === "examples" || route.page === "case") return (
    <div lang="he" dir="rtl" className="he-shell min-h-dvh pb-16">
      <header className="sticky top-0 z-30 border-b-2 border-b-ink bg-white">
        <div className="ace-rule" />
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <a href="#home" aria-label="ACE, חזרה לעוזר" className="flex items-center"><AceHeaderLogo /></a>
          <a href="#home" className="font-semibold text-pen hover:underline">לעוזר <span aria-hidden="true">←</span></a>
        </div>
      </header>
      <main className="px-4 pt-6 sm:px-6 md:pt-10">
        {route.page === "examples" ? <Home /> : <Case n={Number(route.id) || 1} />}
      </main>
    </div>
  );

  return (
    <div className="min-h-dvh pb-24 md:pb-10">
      <header className="sticky top-0 z-30 border-b-2 border-b-ink bg-white">
        <div className="ace-rule" />
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4 sm:px-6">
          <a href="#home" aria-label="ACE, home" className="flex items-center">
            <AceHeaderLogo />
          </a>
          <nav aria-label="Main" className="ml-4 hidden gap-1 md:flex">
            {NAV.map((n) => (
              <a key={n.page} href={n.href} aria-current={active === n.page ? "page" : undefined} className={`flex min-h-11 items-center gap-2 rounded-xl px-3 font-semibold ${active === n.page ? "bg-pen-soft text-pen-ink" : "text-mute hover:text-ink"}`}>
                <Icon name={n.icon} size={20} />{n.label}
              </a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <a href="#settings" aria-label="Settings" className={`flex h-11 w-11 items-center justify-center rounded-full ${route.page === "settings" ? "bg-pen-soft text-pen-ink" : "hover:bg-line-soft"}`}><Icon name="gear" /></a>
            <a href="#profile" aria-label="Your profile" className="hidden h-10 w-10 items-center justify-center rounded-[3px] bg-ink text-sm font-bold text-white sm:flex">DL</a>
          </div>
        </div>
      </header>

      {st.toast && (
        <div role="status" className="fixed top-20 left-1/2 z-50 flex -translate-x-1/2 items-center gap-2 rounded-[3px] border-2 border-white bg-ink px-5 py-3 font-semibold text-white shadow-[0_0_0_2px_var(--color-ink)] animate-rise">
          <span className="text-teal"><Icon name="check" size={18} stroke={2.6} /></span>{st.toast}
        </div>
      )}

      <main className="px-4 pt-6 sm:px-6 md:pt-10">
        {route.page === "lab" && <Live />}
        {route.page === "forms" && <Forms />}
        {route.page === "tasks" && <Tasks />}
        {route.page === "inbox" && <Inbox id={route.id} />}
        {route.page === "scenario" && <Scenario id={route.id ?? "accident"} />}
        {route.page === "profile" && <Profile />}
        {route.page === "settings" && <Settings />}
      </main>

      <footer className="mx-auto mt-16 flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 border-t-2 border-ink px-4 pt-5 text-mute sm:px-6">
        <AceLogo mark height={28} />
        <span className="font-semibold text-ink">AI advises. Code and cryptography enforce. Dana decides.</span>
        <span className="text-sm sm:ml-auto">Demo data. All names and values are fictional.</span>
      </footer>

      <nav aria-label="Main" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-6 border-t border-line bg-white pb-[env(safe-area-inset-bottom)] md:hidden">
        {NAV.map((n) => (
          <a key={n.page} href={n.href} aria-current={active === n.page ? "page" : undefined} className={`flex min-h-16 flex-col items-center justify-center gap-0.5 text-xs font-semibold ${active === n.page ? "text-pen" : "text-mute"}`}>
            <Icon name={n.icon} size={24} /><span className="max-w-full truncate px-0.5">{n.label}</span>
          </a>
        ))}
      </nav>

      <AiBubble />
    </div>
  );
}
