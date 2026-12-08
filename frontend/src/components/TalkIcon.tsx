// The dock icon of "שיחה בין סוכנים": two speech bubbles, glossy teal, in the spirit of the Blender dock icons.
export default function TalkIcon() {
  return <svg className="dock-icon" viewBox="0 0 48 48" aria-hidden="true">
    <defs>
      <linearGradient id="tk-a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7fd0c8"/><stop offset="1" stopColor="#1b7f80"/></linearGradient>
      <linearGradient id="tk-b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#f3fbfa"/><stop offset="1" stopColor="#b6dad6"/></linearGradient>
    </defs>
    <path d="M4 8a5 5 0 0 1 5-5h20a5 5 0 0 1 5 5v13a5 5 0 0 1-5 5H17l-7 6v-6H9a5 5 0 0 1-5-5z" fill="url(#tk-a)"/>
    <path d="M20 22a5 5 0 0 1 5-5h14a5 5 0 0 1 5 5v11a5 5 0 0 1-5 5h-1v6l-7-6h-6a5 5 0 0 1-5-5z" fill="url(#tk-b)" stroke="#5aa6a2" strokeWidth="1"/>
    <path d="M9 10h20M9 15h13" stroke="#e8fbf8" strokeWidth="2.4" strokeLinecap="round" opacity=".85"/>
  </svg>;
}
