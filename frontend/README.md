# Frontend: the Gateway web app

A consumer-facing web app for the SpotReality challenge: Dana's personal AI deals with insurers, landlords and buyers, and the gateway keeps everything outside the signed mandate at home. The four scenarios run in the browser on demo data, to tell the story. `#live` is wired to the backend through the dev proxy (`vite.config.ts`), which adds Dana's owner token to her calls: run `make dev` from the repo root.

## What is in it

| Route | Screen |
|---|---|
| `#live` | **The real thing.** The same exchange played by the running servers (`make dev`): Dana prepares and signs the mandate, the insurer's controls (for the jury) send the ordinary claim or an attack, and each requested item gets the gateway's real stamp. Leaks counter from the server |
| `#home` | One sentence, the week's protection status, the one decision waiting for Dana, and four playable real-life scenarios |
| `#scenario-accident`, `#scenario-trap`, `#scenario-rental`, `#scenario-sale` | Step-by-step situations: an honest claim, an insurer that tries six traps, a landlord asking for an ID (Dana chooses), a buyer asking for her address |
| `#inbox`, `#inbox-<contact>` | Requests and messages in one place: businesses and people, what each can access, the full conversation. Insurers show what people usually ask them for |
| `#inbox-new` | New request: pick a situation, review what the AI may share, sign and send |
| `#profile` | What the AI knows, as six category tiles; each item can be edited and set to Under mandate, Ask me or Never |
| `#settings` | Security toggles and default mandate length |

"My AI" is a floating chat bubble: drag it anywhere (it snaps to the nearest side), tap it to talk.

## Run

```bash
cd frontend
npm install
npm run dev            # http://localhost:5173
npm run build          # dist/
npm run build:single   # one self-contained dist/index.html
```

Stack: React 19, Vite, TypeScript, Tailwind v4, Public Sans + IBM Plex Mono (bundled, no network needed on stage). Design tokens and the stamp/certificate classes live in `src/index.css`.

## Where things live

```
src/data.ts                  all demo content: contacts, scenarios, request types, profile
src/store.tsx                hash router and in-memory app state
src/ui.tsx                   icons, avatar, pill, switch, button
src/components/Thread.tsx    a conversation with the gateway's decisions (tap one for the reason)
src/components/AiBubble.tsx  the draggable My AI chat head
src/pages/                   Home, Scenario, Inbox, Profile, Settings
```

All names, companies and values are fictional.
