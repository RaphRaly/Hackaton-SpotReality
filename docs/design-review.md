# Design review: Gateway web app (frontend/)

Read from two seats: a jury member seeing it on a projector for the first time, and the person driving the 1:30 live demo. Ranked by impact. Each point says what was done on branch `design/bureaucratic-restyle`, or what is recommended.

## Direction

The product's claim is that code and cryptography enforce a signed mandate. The old look (rounded cards, soft shadows, pill badges, round chat bubbles, Archivo Wide) read as a consumer chat app: friendly, but it said "another AI startup", which is the opposite of the pitch. The restyle makes it read as a filled-in official form at a registry office:

- **Type:** Public Sans (the US government design system face) for everything, weights 450 to 850. IBM Plex Mono only for what is "typed into the form": counters (0 leaks, 8 of 16) and the values in the profile record (plate, VIN).
- **Palette:** slate paper ground `#E9EEF1`, white sheets, navy-black ink `#111C33`, slate-blue "form print" for labels and rules `#43566B` / `#A3B2C0`, registry blue `#1D3F8C` for Dana's side and actions, stamp red `#B42318`, approval green `#1E6B3C`, amber `#9A5B00`. All text pairs AA or better (mute on white 7.6:1, on ground 6.5:1).
- **The one memorable element:** every gateway decision is a rubber stamp (CLEARED, REFUSED, FLAGGED, CLOSED, PENDING), double-ruled and tilted 3 degrees, landing with a short stamp motion when the next message appears. It is the only uppercase text in the app, because stamps are.

## Findings

1. **The gateway's decisions did not stand out from the chat (highest impact).** Verdicts were a 28 px coloured dot inside a white rounded pill, the same shape as the messages. From the back of the room, six refused traps looked like six more messages. *Done:* stamps plus a 6 px verdict-coloured margin on each decision slip; titles 17 px bold.
2. **It looked like a generic consumer SaaS app.** Identical rounded-3xl cards, soft grey shadows, round avatars, pill badges, an iOS switch. *Done:* radius tokens shrunk to 3 to 4 px in `@theme` (every `rounded-xl/2xl/3xl` follows, no page edits); shadows replaced by rules; avatars are square file tabs; switches are form checkboxes; the header is a letterhead (6 px registry-blue top rule, 2 px ink bottom rule).
3. **Text was too small for a projector.** Speaker labels 12 px, chips 13 px, messages 15 px, weight 400 on a washed-out beamer. *Done:* `--text-xs`/`--text-sm` raised a notch in tokens (13/15 px), messages 17 px, body weight 450, form rules darkened from `#DDE3EA` to `#A3B2C0` so they survive a projector.
4. **The settings gear looked like a sun.** Its eight rays read as a light/dark toggle (the brief itself called it a sun icon). There is no dark mode. *Done:* replaced with a toothed cog in `ui.tsx`.
5. **"0 leaks" was a dark SaaS stat tile.** It pulled the eye away from the stamps in the scenario sidebar. *Done:* a white certificate with a double ruled frame, the 0 in green mono; shared/blocked as ruled columns. The home column was widened from 340 to 400 px so the labels stop wrapping.
6. **Conversation names were truncated** ("Shalev Insur...") because the status pill ate the 340 px column. *Done:* list column 420 px on desktop.
7. **Profile legend said "your ai asks you every time".** `toLowerCase()` on the whole hint. *Done:* only the first letter is lowercased.
8. **At 1280x720 the scenario sidebar's "Refused" box falls below the fold.** The certificate was tightened a little; the stamps in the thread carry the message anyway. *Recommend:* if the projector is 720p, zoom the browser to 90% or drop the "Never leaves" box on short screens.
9. **Auto-scroll hides the scenario title.** Each "Next message" scrolls the page, so after three steps the jury no longer sees which scenario is playing. *Recommend (logic, not changed):* make the thread its own scroll area on desktop so the title and the control bar stay put. Until then, the presenter can name the scenario aloud.
10. **The control bar overlaps the last message** on short screens (sticky bar over the thread, existing behaviour). Restyled as a ruled form bar with the step counter in mono so the driver can read "8 of 16" at a glance; overlap left as is.

## Defaults avoided, and the one kept on purpose

No cream background, no terracotta, no acid accent, no gradient, no soft shadow cards, no "→" on buttons, no middle-dot meta strings. Uppercase appears only inside the stamps, where the register calls for it. A mono face is used, but only for counters and typed-in record values, not as decoration on labels.

## Files

Most of the change sits in `frontend/src/index.css` (tokens, `.stamp`, `.certificate`, `.decision`, `.field-label`) and `frontend/src/ui.tsx` (Stamp, Avatar, Pill, Switch, Button, gear icon). Page and component edits are className strings, plus the Stamp in `Thread.tsx` and the legend fix in `Profile.tsx`. Fonts are bundled through `@fontsource`; Archivo was removed because nothing uses it any more.
