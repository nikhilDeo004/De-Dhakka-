import { FormEvent, useCallback, useEffect, useState } from "react";
import { CheckCircle2, MapPin, RefreshCw, ShieldCheck, Wrench, XCircle } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
type Garage = { id: string; business_name: string; address: string; pincode: string; services: string[]; vehicle_types: string[]; distance_m: number };
type Job = { id: string; garage_id: string; garage_name: string; issue_description: string; service_requested: string; vehicle_type: string; location_label: string; latitude: number; longitude: number; status: string; quote_amount_inr: number | null; quote_note: string | null; cancellation_reason?: string | null };
type Profile = { garage: null | { verification_status: string; business_name: string; admin_note?: string | null } };
type Props = { accessToken: string; role: string };
async function api<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API}${path}`, { ...init, headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", ...(init.headers || {}) } });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || body.message || "Request failed");
  return body.data as T;
}
function locate(): Promise<{ latitude: number; longitude: number }> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error("Location is not available in this browser."));
    navigator.geolocation.getCurrentPosition(p => resolve({ latitude: p.coords.latitude, longitude: p.coords.longitude }), () => reject(new Error("Allow location access and try again.")), { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
  });
}
export default function GarageHelpPanel({ accessToken, role }: Props) {
  const [profile, setProfile] = useState<Profile["garage"]>(null);
  const [garages, setGarages] = useState<Garage[]>([]);
  const [selected, setSelected] = useState<Garage | null>(null);
  const [service, setService] = useState("puncture");
  const [vehicleType, setVehicleType] = useState("motorbike");
  const [issue, setIssue] = useState("");
  const [locationLabel, setLocationLabel] = useState("");
  const [request, setRequest] = useState<Job | null>(null);
  const [incoming, setIncoming] = useState<Job[]>([]);\n  const [myJobs, setMyJobs] = useState<Job[]>([]);
  const [quoteAmounts, setQuoteAmounts] = useState<Record<string, string>>({});
  const [quoteNotes, setQuoteNotes] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [businessName, setBusinessName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [pincode, setPincode] = useState("");
  const [services, setServices] = useState("puncture, petrol delivery, mechanic visit, towing");
  const [garageVehicles, setGarageVehicles] = useState("scooter, motorbike, moped");

  const run = async (action: () => Promise<void>) => {
    setBusy(true); setError(""); setMessage("");
    try { await action(); } catch (e) { setError(e instanceof Error ? e.message : "Something went wrong"); } finally { setBusy(false); }
  };
  const loadProfile = useCallback(async () => {
    try {
      const data = await api<Profile>(accessToken, "/members/me");
      setProfile(data.garage);
      if (data.garage) setBusinessName(data.garage.business_name);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load garage profile"); }
  }, [accessToken]);
  const loadIncoming = useCallback(async () => {
    setIncoming(await api<Job[]>(accessToken, "/garage-help/requests/incoming"));
  }, [accessToken]);
  useEffect(() => { void loadProfile(); }, [loadProfile]);
  useEffect(() => {
    if (role !== "garage") return;
    void loadIncoming().catch(e => setError(e instanceof Error ? e.message : "Could not load requests"));
    const timer = window.setInterval(() => { void loadIncoming().catch(() => undefined); }, 15000);
    return () => window.clearInterval(timer);
  }, [role, loadIncoming]);
  // Live status stream for the rider's active Garage Help request.
  useEffect(() => {
    if (!request || !["requested", "quoted", "approved", "in_progress"].includes(request.status)) return;
    let socket: WebSocket | null = null;
    let retry: number | undefined;
    let stopped = false;
    const connect = () => {
      const wsBase = API.replace(/^http/, "ws").replace(/\/api\/v1\/?$/, "");
      socket = new WebSocket(`${wsBase}/ws/garage-help/requests/${request.id}`);
      socket.onopen = () => socket?.send(JSON.stringify({ access_token: accessToken }));
      socket.onmessage = event => {
        try { const payload = JSON.parse(event.data); if (payload.type === "request.updated") setRequest(payload.data as Job); } catch { /* ignore malformed frames */ }
      };
      socket.onclose = event => { if (!stopped && ![1000, 4401, 4403, 4404].includes(event.code)) retry = window.setTimeout(connect, 3000); };
    };
    connect();
    return () => { stopped = true; if (retry) window.clearTimeout(retry); socket?.close(); };
  }, [accessToken, request?.id, request?.status]);

  async function register(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await run(async () => {
      const coords = await locate();
      const data = await api<Profile["garage"]>(accessToken, "/members/garage-registration", { method: "POST", body: JSON.stringify({
        business_name: businessName, contact_phone: phone, address, pincode, ...coords, service_radius_m: 5000,
        services: services.split(",").map(s => s.trim()).filter(Boolean),
        vehicle_types: garageVehicles.split(",").map(s => s.trim()).filter(Boolean)
      }) });
      setProfile(data); setMessage("Garage application submitted. Admin verification is required before you receive requests.");
    });
  }
  async function searchGarages() {
    await run(async () => {
      const coords = await locate();
      const data = await api<Garage[]>(accessToken, `/garage-help/nearby?latitude=${coords.latitude}&longitude=${coords.longitude}&vehicle_type=${vehicleType}&service=${encodeURIComponent(service)}`);
      setGarages(data); setSelected(null);
      setMessage(data.length ? `${data.length} verified garage(s) found nearby.` : "No matching verified garages found in their service radius.");
    });
  }
  async function createRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    await run(async () => {
      const coords = await locate();
      const data = await api<Job>(accessToken, "/garage-help/requests", { method: "POST", body: JSON.stringify({ garage_id: selected.id, issue_description: issue, service_requested: service, vehicle_type: vehicleType, ...coords, location_label: locationLabel }) });
      setRequest(data); setMessage("Request sent. The garage will review it and send a quote.");
    });
  }
  async function decide(decision: "approve" | "decline") {
    if (!request) return;
    await run(async () => {
      const data = await api<Job>(accessToken, `/garage-help/requests/${request.id}/decision`, { method: "PATCH", body: JSON.stringify({ decision }) });
      setRequest(data); setMessage(decision === "approve" ? "Quote approved. The garage can now start work." : "Quote declined.");
    });
  }
  async function quote(job: Job) {
    await run(async () => {
      const data = await api<Job>(accessToken, `/garage-help/requests/${job.id}/quote`, { method: "PATCH", body: JSON.stringify({ amount_inr: Number(quoteAmounts[job.id]), note: quoteNotes[job.id] || null }) });
      setIncoming(items => items.filter(item => item.id !== job.id)); setMessage(`Quote sent for request ${data.id.slice(0, 8)}.`);
    });
  }
  async function advance(job: Job, status: "in_progress" | "completed") {
    await run(async () => {
      await api<Job>(accessToken, `/garage-help/requests/${job.id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
      await loadIncoming(); setMessage(`Job marked ${status.replace("_", " ")}.`);
    });
  }

  return <section className="garage-section" id="garage-help">
    <div className="garage-heading"><div><p className="eyebrow">02 / VERIFIED GARAGE HELP</p><h2>Mechanic <span>milnar</span> aahe.</h2><p>Find a nearby verified garage. See the quote first. Approve before work begins.</p></div><div className="garage-stamp"><Wrench size={25}/><b>GARAGE<br/>NETWORK</b></div></div>
    {role === "garage" ? <div className="garage-card">
      <div className="garage-card-title"><ShieldCheck size={19}/><h3>Garage requests</h3><button type="button" className="garage-refresh" onClick={() => void run(loadIncoming)} disabled={busy}><RefreshCw size={15}/> Refresh</button></div>
      {incoming.length ? incoming.map(job => <article className="garage-job" key={job.id}>
        <div><span className="garage-status">NEW REQUEST</span><h4>{job.service_requested} · {job.vehicle_type}</h4><p>{job.issue_description}</p><p><MapPin size={14}/> {job.location_label}</p><p className="garage-coords">Pickup coordinates: {job.latitude.toFixed(5)}, {job.longitude.toFixed(5)}</p></div>
        <form className="garage-quote-form" onSubmit={e => { e.preventDefault(); void quote(job); }}>
          <label>QUOTE (₹)<input required type="number" min="1" max="100000" value={quoteAmounts[job.id] || ""} onChange={e => setQuoteAmounts(v => ({ ...v, [job.id]: e.target.value }))}/></label>
          <label>NOTE <input value={quoteNotes[job.id] || ""} onChange={e => setQuoteNotes(v => ({ ...v, [job.id]: e.target.value }))} placeholder="Parts / labour estimate"/></label>
          <button className="garage-button" disabled={busy || !quoteAmounts[job.id]}>Send quote</button>
        </form>
      </article>) : <p className="garage-empty">No new requests right now. New requests refresh about every 15 seconds while this page is open.</p>}
      <h3 className="garage-subheading">Have an approved job?</h3>
      <p className="garage-empty">Open a request using its request ID through the request details endpoint; job status updates are available after rider approval.</p>
    </div> : <>
      {profile ? <div className="garage-card garage-registration-state"><span className="garage-status">{profile.verification_status.toUpperCase()}</span><h3>{profile.business_name}</h3><p>{profile.admin_note || (profile.verification_status === "verified" ? "Your garage is verified and can receive requests." : "Your garage application is waiting for admin review.")}</p></div> : <div className="garage-card">
        <h3>Garage owner? Join the network.</h3><p className="garage-empty">Submit your business details and location. Admin verification is required before appearing in rider search.</p>
        <form className="garage-form" onSubmit={register}>
          <label>GARAGE NAME<input required minLength={2} value={businessName} onChange={e => setBusinessName(e.target.value)}/></label>
          <label>CONTACT PHONE<input required minLength={10} value={phone} onChange={e => setPhone(e.target.value)}/></label>
          <label>ADDRESS<input required minLength={8} value={address} onChange={e => setAddress(e.target.value)}/></label>
          <label>PINCODE<input required minLength={6} maxLength={10} value={pincode} onChange={e => setPincode(e.target.value)}/></label>
          <label>SERVICES (comma-separated)<input required value={services} onChange={e => setServices(e.target.value)}/></label>
          <label>VEHICLE TYPES (comma-separated)<input required value={garageVehicles} onChange={e => setGarageVehicles(e.target.value)}/></label>
          <p className="garage-hint"><MapPin size={14}/> Your current GPS location is saved when you submit. Set location permission to Allow.</p>
          <button className="garage-button" disabled={busy}>Submit garage application</button>
        </form>
      </div>}
      <div className="garage-card">
        <div className="garage-card-title"><MapPin size={19}/><h3>Find a garage</h3></div>
        {request && ["requested", "quoted", "approved", "in_progress"].includes(request.status) ? <div className="garage-request-state">
          <span className="garage-status">{request.status.replace("_", " ").toUpperCase()}</span><h4>{request.garage_name}</h4><p>{request.issue_description}</p>
          {request.quote_amount_inr !== null && <div className="garage-quote"><strong>₹{request.quote_amount_inr}</strong><span>{request.quote_note || "Garage estimate"}</span></div>}
          {request.status === "quoted" ? <div className="garage-actions"><button className="garage-button" onClick={() => void decide("approve")} disabled={busy}>Approve quote</button><button className="garage-button garage-button-light" onClick={() => void decide("decline")} disabled={busy}>Decline</button></div> : null}
          {request.status === "approved" ? <p>Quote approved. Waiting for the garage to start work.</p> : null}
          {request.status === "in_progress" ? <p>Garage has started work.</p> : null}
          <button className="garage-refresh" onClick={() => void run(async () => setRequest(await api<Job>(accessToken, `/garage-help/requests/${request.id}`)))} disabled={busy}><RefreshCw size={14}/> Refresh request</button>
        </div> : <>
          <div className="garage-search-controls">
            <label>SERVICE<select value={service} onChange={e => setService(e.target.value)}><option>puncture</option><option>petrol delivery</option><option>mechanic visit</option><option>towing</option></select></label>
            <label>VEHICLE<select value={vehicleType} onChange={e => setVehicleType(e.target.value)}><option value="scooter">Scooter</option><option value="motorbike">Motorbike</option><option value="moped">Moped</option></select></label>
            <button className="garage-button" onClick={() => void searchGarages()} disabled={busy}>{busy ? "Searching…" : "Find nearby garages"}</button>
          </div>
          {garages.map(garage => <button className={`garage-result ${selected?.id === garage.id ? "selected" : ""}`} type="button" key={garage.id} onClick={() => setSelected(garage)}><span><strong>{garage.business_name}</strong><small>{garage.address} · {garage.distance_m} m away</small><small>{garage.services.join(" · ")}</small></span><span>{selected?.id === garage.id ? "SELECTED" : "SELECT"}</span></button>)}
          {selected && <form className="garage-form garage-request-form" onSubmit={createRequest}>
            <h4>Request help from {selected.business_name}</h4>
            <label>WHAT HAPPENED?<textarea required minLength={5} maxLength={500} value={issue} onChange={e => setIssue(e.target.value)} placeholder="Describe the issue…"/></label>
            <label>YOUR LOCATION / LANDMARK<input required minLength={3} value={locationLabel} onChange={e => setLocationLabel(e.target.value)} placeholder="Road, area or landmark"/></label>
            <p className="garage-hint"><MapPin size={14}/> Your GPS location is shared with this selected garage when you send the request.</p>
            <button className="garage-button" disabled={busy}>Send garage request</button>
          </form>}
        </>}
      </div>
    </>}
    {message && <p className="garage-feedback" role="status"><CheckCircle2 size={16}/>{message}</p>}
    {error && <p className="garage-error" role="alert"><XCircle size={16}/>{error}</p>}
    <p className="garage-disclaimer">Garage quotes are estimates, not payments. Confirm the final work and price directly with the garage. Location is shared only when you search or send a request. In an emergency, call 112 first.</p>
  </section>;
}
