import { StrictMode, type ComponentType } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import Stage from "./screens/Stage";
import Dana from "./screens/Dana";
import Insurer from "./screens/Insurer";
import Control from "./screens/Control";

// One app, four routes: /stage (projector), /dana (phone 1), /insurer (phone 2), /control (laptop).
const routes: Record<string, ComponentType> = { "/stage": Stage, "/dana": Dana, "/insurer": Insurer, "/control": Control };

function Home() {
  return (
    <main className="p-8 space-y-3">
      <h1 className="text-2xl font-bold">SpotReality screens</h1>
      {Object.keys(routes).map((r) => (
        <a key={r} href={r} className="block text-sky-400 text-xl underline">{r}</a>
      ))}
    </main>
  );
}

const Screen = routes[window.location.pathname] ?? Home;
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Screen />
  </StrictMode>,
);
