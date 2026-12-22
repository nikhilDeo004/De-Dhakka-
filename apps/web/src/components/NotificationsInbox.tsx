import { useCallback, useEffect, useState } from "react";
import { Bell, Check, CheckCheck, RefreshCw } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
type Notification = { id: string; event_type: string; title: string; body: string; payload: Record<string, unknown>; read_at: string | null; created_at: string };
type Inbox = { items: Notification[]; unread_count: number };

export default function NotificationsInbox({ accessToken }: { accessToken: string }) {
  const [items, setItems] = useState<Notification[]>([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    const response = await fetch(`${API}/notifications?limit=30`, { headers: { Authorization: `Bearer ${accessToken}` } });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || "Could not load notifications");
    const data = body.data as Inbox;
    setItems(data.items); setUnread(data.unread_count);
  }, [accessToken]);

  useEffect(() => {
    void load().catch(e => setError(e instanceof Error ? e.message : "Could not load notifications"));
    const timer = window.setInterval(() => { void load().catch(() => undefined); }, 15000);
    return () => window.clearInterval(timer);
  }, [load]);

  async function markRead(ids: string[]) {
    setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/notifications/read`, {
        method: "PATCH",
        headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
        body: JSON.stringify({ notification_ids: ids })
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not update notifications");
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not update notifications"); }
    finally { setBusy(false); }
  }

  return <div className="notification-inbox">
    <button type="button" className="notification-toggle" aria-expanded={open} aria-label={`Notifications, ${unread} unread`} onClick={() => { setOpen(value => !value); if (!open) void load().catch(() => undefined); }}>
      <Bell size={17}/><span>Notifications</span>{unread > 0 && <b>{unread > 99 ? "99+" : unread}</b>}
    </button>
    {open && <div className="notification-popover">
      <div className="notification-head"><strong>YOUR UPDATES</strong><div><button type="button" onClick={() => void load()} disabled={busy} aria-label="Refresh notifications"><RefreshCw size={14}/></button><button type="button" onClick={() => void markRead([])} disabled={busy || unread === 0}><CheckCheck size={14}/> Read all</button></div></div>
      {error && <p className="notification-error" role="alert">{error}</p>}
      {items.length ? items.map(item => <article className={`notification-item ${item.read_at ? "is-read" : "is-unread"}`} key={item.id}>
        <div><strong>{item.title}</strong><p>{item.body}</p><time>{new Date(item.created_at).toLocaleString()}</time></div>
        {!item.read_at && <button type="button" aria-label="Mark notification as read" onClick={() => void markRead([item.id])} disabled={busy}><Check size={15}/></button>}
      </article>) : <p className="notification-empty">No notifications yet. Updates about your help requests will appear here.</p>}
      <p className="notification-foot">Updates refresh about every 15 seconds while you're signed in.</p>
    </div>}
  </div>;
}
