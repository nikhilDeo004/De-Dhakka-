import { FormEvent, useCallback, useEffect, useState } from "react";
import { AlertTriangle, MapPin, PhoneCall, Plus, ShieldAlert, Trash2 } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
type Contact = { id: string; name: string; phone: string; relationship: string | null };
type Incident = { id: string; incident_type: string; description: string; status: string; created_at: string };

export default function SafetyPanel({ accessToken }: { accessToken: string }) {
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [relationship, setRelationship] = useState("");
  const [report, setReport] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const headers = { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" };
  const load = useCallback(async () => {
    const [contactResponse, incidentResponse] = await Promise.all([
      fetch(`${API}/safety/emergency-contacts`, { headers }),
      fetch(`${API}/safety/incidents/mine`, { headers })
    ]);
    const contactBody = await contactResponse.json();
    const incidentBody = await incidentResponse.json();
    if (!contactResponse.ok || !incidentResponse.ok) throw new Error("Could not load safety information");
    setContacts(contactBody.data); setIncidents(incidentBody.data);
  }, [accessToken]);

  useEffect(() => { void load().catch(e => setError(e.message)); }, [load]);

  async function addContact(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(`${API}/safety/emergency-contacts`, {
        method: "POST", headers, body: JSON.stringify({ name, phone, relationship: relationship || null })
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not save contact");
      setName(""); setPhone(""); setRelationship(""); setMessage("Emergency contact saved."); await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save contact"); }
    finally { setBusy(false); }
  }

  async function removeContact(id: string) {
    setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/safety/emergency-contacts/${id}`, { method: "DELETE", headers });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not remove contact");
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not remove contact"); }
    finally { setBusy(false); }
  }

  async function sendSOS() {
    if (!window.confirm("Send an SOS alert to De Dhakka admins and any saved contacts who have an account? This does not call emergency services.")) return;
    setBusy(true); setError(""); setMessage("");
    const submit = async (position?: GeolocationPosition) => {
      const response = await fetch(`${API}/safety/sos`, {
        method: "POST", headers,
        body: JSON.stringify({
          description: "Member-triggered SOS",
          latitude: position?.coords.latitude ?? null,
          longitude: position?.coords.longitude ?? null
        })
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not submit SOS");
      setMessage(body.message); await load();
    };
    try {
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          position => { void submit(position).catch(e => setError(e.message)).finally(() => setBusy(false)); },
          () => { void submit().catch(e => setError(e.message)).finally(() => setBusy(false)); },
          { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
        );
      } else { await submit(); setBusy(false); }
    } catch (e) { setError(e instanceof Error ? e.message : "Could not submit SOS"); setBusy(false); }
  }

  async function submitReport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(`${API}/safety/reports`, { method: "POST", headers, body: JSON.stringify({ description: report }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not submit report");
      setReport(""); setMessage(body.message); await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not submit report"); }
    finally { setBusy(false); }
  }

  return <section className="safety-panel">
    <div className="safety-panel-heading"><div><p className="eyebrow">LOOK OUT FOR EACH OTHER ✳</p><h2>SAFETY <span>FIRST.</span></h2><p>Save trusted contacts, raise an SOS, or report unsafe behaviour.</p></div><div className="safety-stamp"><ShieldAlert size={22}/> CREW<br/>SAFETY</div></div>
    <div className="safety-alert"><AlertTriangle size={18}/><p><strong>Immediate danger?</strong> Call India's emergency number <a href="tel:112">112</a> first. De Dhakka SOS is not an emergency-service dispatch and cannot guarantee a response.</p></div>
    <div className="safety-grid">
      <div className="safety-card">
        <h3><PhoneCall size={18}/> Emergency contacts</h3>
        <p className="safety-help">Add up to 5 people you trust. Keep their numbers current and tell them you have listed them.</p>
        <form className="safety-form" onSubmit={addContact}>
          <label>NAME<input required minLength={2} value={name} onChange={e => setName(e.target.value)} placeholder="Contact name"/></label>
          <label>PHONE<input required minLength={10} maxLength={20} type="tel" value={phone} onChange={e => setPhone(e.target.value)} placeholder="+91 98765 43210"/></label>
          <label>RELATIONSHIP (OPTIONAL)<input value={relationship} onChange={e => setRelationship(e.target.value)} placeholder="Friend, family…"/></label>
          <button className="safety-button" disabled={busy || contacts.length >= 5}><Plus size={15}/> Add contact</button>
        </form>
        <div className="safety-contact-list">{contacts.map(contact => <div className="safety-contact" key={contact.id}><span><strong>{contact.name}</strong><small>{contact.phone}{contact.relationship ? ` · ${contact.relationship}` : ""}</small></span><button type="button" disabled={busy} onClick={() => void removeContact(contact.id)} aria-label={`Remove ${contact.name}`}><Trash2 size={15}/></button></div>)}</div>
        {!contacts.length && <p className="safety-help">No emergency contacts saved yet.</p>}
      </div>
      <div className="safety-card safety-sos-card">
        <h3><AlertTriangle size={18}/> SOS alert</h3>
        <p>Creates a safety incident, alerts active De Dhakka admins in-app, and alerts saved contacts who also have a De Dhakka account.</p>
        <button type="button" className="safety-sos-button" disabled={busy} onClick={() => void sendSOS()}><AlertTriangle size={20}/> SEND SOS</button>
        <p className="safety-help"><MapPin size={13}/> If you allow location access, your current coordinates are attached. SMS and phone calls are not sent by this version.</p>
      </div>
      <div className="safety-card">
        <h3><ShieldAlert size={18}/> Report a safety concern</h3>
        <form className="safety-form" onSubmit={submitReport}>
          <label>WHAT HAPPENED?<textarea required minLength={10} maxLength={2000} value={report} onChange={e => setReport(e.target.value)} placeholder="Describe the incident, without sharing unnecessary private information."/></label>
          <button className="safety-button" disabled={busy}>Submit report</button>
        </form>
      </div>
      <div className="safety-card">
        <h3>YOUR SAFETY HISTORY</h3>
        {incidents.length ? incidents.map(item => <div className="safety-history" key={item.id}><strong>{item.incident_type === "sos" ? "SOS alert" : "Safety report"}</strong><span>{item.status} · {new Date(item.created_at).toLocaleString()}</span><p>{item.description || "Member-triggered SOS"}</p></div>) : <p className="safety-help">No safety incidents submitted.</p>}
      </div>
    </div>
    {message && <p className="safety-feedback" role="status">{message}</p>}
    {error && <p className="safety-error" role="alert">{error}</p>}
  </section>;
}
