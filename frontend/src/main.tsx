import { StrictMode, type ComponentType } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import { useEvents } from "./api";
import DanaPanel from "./components/DanaPanel";
import GatewayPanel from "./components/GatewayPanel";
import InsurerPanel from "./components/InsurerPanel";
import Demo from "./screens/Demo";
import Control from "./screens/Control";

// "/" is the whole demo on one screen. The other routes split it across devices on stage:
// /stage (projector), /dana (phone 1), /insurer (phone 2), /control (laptop).
const Stage = () => <main className="min-h-screen p-6"><GatewayPanel events={useEvents()} /></main>;
const Dana = () => <main className="p-4 max-w-md mx-auto"><DanaPanel events={useEvents(["dana"])} /></main>;
const Insurer = () => <main className="p-4 max-w-md mx-auto"><InsurerPanel events={useEvents(["insurer"])} /></main>;

const routes: Record<string, ComponentType> = { "/": Demo, "/stage": Stage, "/dana": Dana, "/insurer": Insurer, "/control": Control };

const Screen = routes[window.location.pathname] ?? Demo;
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Screen />
  </StrictMode>,
);
