import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, ClipboardList, RefreshCw, ShieldCheck, Users, Wrench } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
type Overview = { members_total: number; members_active: number; garages_pending: number; garages_verified: number; incidents_open: number; incidents_in_review: number; incidents_resolved: number };
type Garage = { id: string; business_name: string; contact_phone: string; address: string; verification_status: string };
type Incident = { id: string; incident_type: string; description: string; status: string; location_label: string | null; created_at: string };
type Member = { id: string; full_name: string; phone: string | null; role: string; is_active: boolean; created_at: string };
type AuditAction = { id: string; action_type: string; target_type: string; target_id: string; reason: string; created_at: string };

export default function AdminOperationsPanel({ accessToken }: { accessToken: string }) {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [garages, setGarages] = useState<Garage[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [actions, setActions] = useState<AuditAction[]>([]);
  const [note, setNote] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const headers = { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" };

  const load = useCallback(async () => {
    const paths = ["/admin/overview", "/members/admin/garages", "/safety/admin/incidents", "/admin/members", "/admin/actions"];
    const responses = await Promise.all(paths.map(path => fetch(API + path, { headers })));
    const bodies = await Promise.all(responses.map(response => response.json()));
    const failed = responses.findIndex(response => !response.ok);
    if (failed >= 0) throw new Error(bodies[failed].detail || bodies[failed].message || "Could not load admin data");
    setOverview(bodies[0].data); setGarages(bodies[1].data); setIncidents(bodies[2].data); setMembers(bodies[3].data); setActions(bodies[4].data);
  }, [accessToken]);

  useEffect(() => { void load().catch(e => setError(e.message)); }, [load]);

  async function action(path: string, body: unknown, success: string) {
    setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(API + path, { method: "PATCH", headers, body: JSON.stringify(body) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || result.message || "Action failed");
      setMessage(success); await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Action failed"); }
    finally { setBusy(false); }
  }

  return <section className="admin-ops">
    <div className="admin-ops-heading"><div><p className="eyebrow">CONTROL ROOM / INTERNAL</p><h2>CREW <span>CONTROL.</span></h2><p>Review garage applications, respond to safety reports, and manage member access.</p></div><button type="button" className="admin-refresh" disabled={busy} onClick={() => { setError(""); void load().catch(e => setError(e.message)); }}><RefreshCw size={15}/> Refresh</button></div>
    {overview && <div className="admin-metrics">
      <div><Users size={17}/><strong>{overview.members_active}/{overview.members_total}</strong><small>ACTIVE MEMBERS</small></div>
      <div><Wrench size={17}/><strong>{overview.garages_pending}</strong><small>GARAGES PENDING</small></div>
      <div><ShieldCheck size={17}/><strong>{overview.incidents_open + overview.incidents_in_review}</strong><small>SAFETY TO REVIEW</small></div>
      <div><CheckCircle2 size={17}/><strong>{overview.garages_verified}</strong><small>VERIFIED GARAGES</small></div>
    </div>}
    <div className="admin-ops-grid">
      <div className="admin-ops-card"><h3><Wrench size={18}/> Garage verification</h3>
        {garages.length ? garages.map(garage => <article className="admin-entry" key={garage.id}><strong>{garage.business_name}</strong><small>{garage.contact_phone} · {garage.address}</small><input aria-label="Garage review note" placeholder="Review note (optional)" value={note[garage.id] || ""} onChange={e => setNote(v => ({...v,[garage.id]:e.target.value}))}/><div className="admin-actions"><button disabled={busy} onClick={() => void action(`/members/admin/garages/${garage.id}`,{decision:"verified",note:note[garage.id] || "Verified by admin"},"Garage verified.")}>Verify</button><button className="admin-reject" disabled={busy} onClick={() => void action(`/members/admin/garages/${garage.id}`,{decision:"rejected",note:note[garage.id] || "Application rejected"},"Garage application rejected.")}>Reject</button></div></article>) : <p className="admin-empty">No pending garage applications.</p>}
      </div>
      <div className="admin-ops-card"><h3><ClipboardList size={18}/> Safety review queue</h3>
        {incidents.length ? incidents.map(item => <article className="admin-entry" key={item.id}><div className="admin-entry-line"><strong>{item.incident_type.toUpperCase()}</strong><span>{item.status}</span></div><small>{new Date(item.created_at).toLocaleString()} {item.location_label ? `· ${item.location_label}` : ""}</small><p>{item.description || "Member-triggered SOS"}</p><input aria-label="Incident review note" placeholder="What action was taken?" value={note[item.id] || ""} onChange={e => setNote(v => ({...v,[item.id]:e.target.value}))}/><div className="admin-actions"><button disabled={busy} onClick={() => void action(`/admin/incidents/${item.id}`,{status:"in_review",review_note:note[item.id] || "Review started"},"Incident marked in review.")}>In review</button><button disabled={busy} onClick={() => void action(`/admin/incidents/${item.id}`,{status:"resolved",review_note:note[item.id] || "Resolved by admin"},"Incident marked resolved.")}>Resolve</button><button className="admin-reject" disabled={busy} onClick={() => void action(`/admin/incidents/${item.id}`,{status:"dismissed",review_note:note[item.id] || "Dismissed by admin"},"Incident dismissed.")}>Dismiss</button></div></article>) : <p className="admin-empty">No safety incidents reported.</p>}
      </div>
      <div className="admin-ops-card admin-members-card"><h3><Users size={18}/> Member access</h3>
        {members.map(item => <article className="admin-entry admin-member-entry" key={item.id}><span><strong>{item.full_name}</strong><small>{item.phone || "No phone"} · {item.role}</small></span><button disabled={busy || item.role === "admin"} onClick={() => void action(`/admin/members/${item.id}/status`,{is_active:!item.is_active,reason:item.is_active ? "Admin moderation action" : "Admin reinstated member"},item.is_active ? "Member suspended." : "Member reactivated.")}>{item.role === "admin" ? "Admin" : item.is_active ? "Suspend" : "Reactivate"}</button></article>)}
        <p className="admin-disclaimer">Admin accounts cannot be suspended here. Member suspensions block access but do not delete account data.</p>
      </div>
    </div>
    <div className="admin-ops-card admin-audit-card"><h3><ClipboardList size={18}/> Recent admin actions</h3>{actions.length ? actions.slice(0,20).map(item => <article className="admin-entry" key={item.id}><strong>{item.action_type.replace(/_/g, " ")}</strong><small>{item.target_type} · {new Date(item.created_at).toLocaleString()}</small><p>{item.reason}</p></article>) : <p className="admin-empty">No admin actions recorded yet.</p>}</div>
    {message && <p className="admin-feedback" role="status">{message}</p>}{error && <p className="admin-error" role="alert">{error}</p>}
  </section>;
}
