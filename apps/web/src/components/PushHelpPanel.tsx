import { type FormEvent, useCallback, useEffect, useState } from "react";
import { Bike, CheckCircle2, LoaderCircle, MapPin, RefreshCw, ShieldCheck, Users, XCircle } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
type HelpRequest = {
  id: string; issue_description: string; location_label: string; destination_label?: string | null;
  offered_fare_inr: number; status: string; latitude?: number; longitude?: number; helper_location?: { latitude: number; longitude: number; updated_at: string } | null; distance_m?: number; matching_radius_m?: number; effective_matching_radius_m?: number; created_at?: string;
};
type Props = { accessToken: string; role: string };
const statusCopy: Record<string, string> = {
  open: "Shodhtoy nearby helper…", accepted: "A helper has accepted!", arrived: "Helper has arrived",
  in_progress: "Push help is underway", completed: "Help completed", cancelled: "Request cancelled", expired: "Request expired"
};
async function api<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init, headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", ...(init.headers || {}) }
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || body.message || "Request failed");
  return body.data as T;
}
function locate(): Promise<{ latitude: number; longitude: number }> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error("Location is not available in this browser."));
    navigator.geolocation.getCurrentPosition(
      position => resolve({ latitude: position.coords.latitude, longitude: position.coords.longitude }),
      () => reject(new Error("Location permission needed. Allow location access and try again.")),
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 }
    );
  });
}
export default function PushHelpPanel({ accessToken, role }: Props) {
  const [issue, setIssue] = useState("");
  const [locationLabel, setLocationLabel] = useState("");
  const [destination, setDestination] = useState("");
  const [fare, setFare] = useState("50");
  const [request, setRequest] = useState<HelpRequest | null>(null);
  const [helperTask, setHelperTask] = useState<HelpRequest | null>(null);
  const [nearby, setNearby] = useState<HelpRequest[]>([]);
  const [helperEnabled, setHelperEnabled] = useState(false);
  const [sharingLiveLocation, setSharingLiveLocation] = useState(false);
  const [licence, setLicence] = useState("");
  const [vehicleType, setVehicleType] = useState("scooter");
  const [vehicleNumber, setVehicleNumber] = useState("");
  const [upi, setUpi] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadProfile = useCallback(async () => {
    try {
      const profile = await api<{ helper: { enabled: boolean; licence_number?: string; vehicle_type?: string; vehicle_number?: string } }>(accessToken, "/members/me");
      setHelperEnabled(profile.helper.enabled);
      setLicence(profile.helper.licence_number || "");
      setVehicleType(profile.helper.vehicle_type || "scooter");
      setVehicleNumber(profile.helper.vehicle_number || "");
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load profile"); }
  }, [accessToken]);

  const loadNearby = useCallback(async () => {
    setError("");
    try { setNearby(await api<HelpRequest[]>(accessToken, "/push-help/nearby")); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not load nearby requests"); }
  }, [accessToken]);

  useEffect(() => { void loadProfile(); }, [loadProfile]);
  // Authenticated WebSocket updates replace the previous 10-second status polling.
  useEffect(() => {
    if (!request || !["open", "accepted", "arrived", "in_progress"].includes(request.status)) return;
    let socket: WebSocket | null = null;
    let retry: number | undefined;
    let stopped = false;
    const connect = () => {
      const wsBase = API.replace(/^http/, "ws").replace(/\/api\/v1\/?$/, "");
      socket = new WebSocket(`${wsBase}/ws/push-help/requests/${request.id}`);
      socket.onopen = () => socket?.send(JSON.stringify({ access_token: accessToken }));
      socket.onmessage = event => {
        try { const payload = JSON.parse(event.data); if (payload.type === "request.updated") setRequest(payload.data as HelpRequest); } catch { /* ignore malformed frames */ }
      };
      socket.onclose = event => { if (!stopped && ![1000, 4401, 4403, 4404].includes(event.code)) retry = window.setTimeout(connect, 3000); };
    };
    connect();
    return () => { stopped = true; if (retry) window.clearTimeout(retry); socket?.close(); };
  }, [accessToken, request?.id, request?.status]);

  useEffect(() => {
    if (!helperTask || !["accepted", "arrived", "in_progress"].includes(helperTask.status)) return;
    let socket: WebSocket | null = null;
    let retry: number | undefined;
    let stopped = false;
    const connect = () => {
      const wsBase = API.replace(/^http/, "ws").replace(/\/api\/v1\/?$/, "");
      socket = new WebSocket(`${wsBase}/ws/push-help/requests/${helperTask.id}`);
      socket.onopen = () => socket?.send(JSON.stringify({ access_token: accessToken }));
      socket.onmessage = event => {
        try { const payload = JSON.parse(event.data); if (payload.type === "request.updated") setHelperTask(payload.data as HelpRequest); } catch { /* ignore malformed frames */ }
      };
      socket.onclose = () => { if (!stopped) retry = window.setTimeout(connect, 3000); };
    };
    connect();
    return () => { stopped = true; if (retry) window.clearTimeout(retry); socket?.close(); };
  }, [accessToken, helperTask?.id, helperTask?.status]);

  // Foreground-only helper location sharing, enabled explicitly for an accepted request.
  useEffect(() => {
    if (!sharingLiveLocation || !helperTask || !["accepted", "arrived"].includes(helperTask.status)) return;
    if (!navigator.geolocation) { setError("Location is not available in this browser."); setSharingLiveLocation(false); return; }
    let lastSentAt = 0;
    const watchId = navigator.geolocation.watchPosition(position => {
      const now = Date.now();
      if (now - lastSentAt < 10000) return;
      lastSentAt = now;
      void api(accessToken, "/push-help/requests/" + helperTask.id + "/location", {
        method: "PUT",
        body: JSON.stringify({ latitude: position.coords.latitude, longitude: position.coords.longitude })
      }).catch(e => setError(e instanceof Error ? e.message : "Could not share live location"));
    }, () => setError("Live location permission is unavailable. You can still contact the rider."), {
      enableHighAccuracy: true, maximumAge: 5000, timeout: 15000
    });
    return () => navigator.geolocation.clearWatch(watchId);
  }, [accessToken, helperTask?.id, helperTask?.status, sharingLiveLocation]);
  // Refresh the helper's nearby list while the dashboard is open. The backend
  // continues to enforce the freshness window on the last explicitly shared location.
  useEffect(() => {
    if (!helperEnabled) return;
    const timer = window.setInterval(() => {
      void api<HelpRequest[]>(accessToken, "/push-help/nearby")
        .then(setNearby)
        .catch(() => undefined);
    }, 15000);
    return () => window.clearInterval(timer);
  }, [accessToken, helperEnabled]);


  async function run(action: () => Promise<void>) {
    setBusy(true); setError(""); setMessage("");
    try { await action(); } catch (e) { setError(e instanceof Error ? e.message : "Something went wrong"); }
    finally { setBusy(false); }
  }
  async function createRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await run(async () => {
      const coords = await locate();
      const created = await api<HelpRequest>(accessToken, "/push-help/requests", {
        method: "POST", body: JSON.stringify({ ...coords, issue_description: issue, location_label: locationLabel, destination_label: destination || null, offered_fare_inr: Number(fare) })
      });
      setRequest(created); setMessage("Request live. Nearby helpers can now respond.");
    });
  }
  async function enableHelper(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await run(async () => {
      await api(accessToken, "/members/helper-settings", { method: "PUT", body: JSON.stringify({ enabled: true, licence_number: licence, vehicle_type: vehicleType, vehicle_number: vehicleNumber, upi_id: upi || null, radius_m: 1000, method: "hand_push" }) });
      setHelperEnabled(true); setMessage("Helper mode enabled. Share location to find requests.");
    });
  }
  async function refreshHelper() {
    await run(async () => {
      const coords = await locate();
      await api(accessToken, "/push-help/location", { method: "PUT", body: JSON.stringify(coords) });
      setNearby(await api<HelpRequest[]>(accessToken, "/push-help/nearby"));
      setMessage("Nearby requests refreshed. Location shared for matching.");
    });
  }
  async function accept(id: string) {
    await run(async () => {
      const accepted = await api<HelpRequest>(accessToken, `/push-help/requests/${id}/accept`, { method: "POST" });
      setHelperTask(accepted); await loadNearby(); setMessage("Request accepted. Contact and meet safely.");
    });
  }
  async function advance(id: string, status: string) {
    await run(async () => {
      const updated = await api<HelpRequest>(accessToken, `/push-help/requests/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
      setHelperTask(updated); setMessage(`Request marked ${status.replace("_", " ")}.`);
    });
  }
  async function refreshMyRequest() {
    if (!request) return;
    await run(async () => setRequest(await api<HelpRequest>(accessToken, `/push-help/requests/${request.id}`)));
  }
  async function cancelRequest() {
    if (!request) return;
    await run(async () => {
      const updated = await api<HelpRequest>(accessToken, `/push-help/requests/${request.id}/cancel`, { method: "POST", body: JSON.stringify({ reason: "Rider cancelled from app" }) });
      setRequest(updated);
    });
  }

  return <section className="push-section wrap" id="push-help">
    <div className="push-heading"><div><p className="eyebrow">01 / COMMUNITY PUSH HELP</p><h2>Madat <span>nearby</span> aahe.</h2><p>Ask for a push, or show up for someone nearby. Location is shared only when you choose an action.</p></div><div className="push-mark"><Bike size={28}/><span>BHIDU<br/>ON DUTY</span></div></div>
    <div className="push-grid">
      <article className="push-card">
        <div className="push-card-title"><MapPin size={19}/><h3>Madat pahije?</h3></div>
        {request && ["open", "accepted", "arrived", "in_progress"].includes(request.status) ? <div className="request-state">
          <span className="push-status">{statusCopy[request.status] || request.status}</span><strong>{request.location_label}</strong><p>{request.issue_description}</p><p>Offer: ₹{request.offered_fare_inr}</p>
          {request.helper_location ? <div className="live-location-card"><strong>Helper location · Live</strong><span>Last update: {new Date(request.helper_location.updated_at).toLocaleTimeString()}</span><a href={"https://www.google.com/maps/dir/?api=1&origin=" + request.helper_location.latitude + "," + request.helper_location.longitude + "&destination=" + request.latitude + "," + request.longitude} target="_blank" rel="noreferrer">Open route in Google Maps ↗</a></div> : request.status === "accepted" || request.status === "arrived" ? <p className="push-note">Waiting for your helper to share live location. Call them to coordinate if needed.</p> : null}<p>Search radius: {request.matching_radius_m ? (request.matching_radius_m / 1000).toFixed(0) : "1"} km</p>
          <button className="push-button push-button-light" type="button" onClick={refreshMyRequest} disabled={busy}><RefreshCw size={15}/> Refresh status</button>
          {request.status === "open" || request.status === "accepted" || request.status === "arrived" ? <button className="push-link" type="button" onClick={cancelRequest} disabled={busy}>Cancel request</button> : null}
        </div> : <form className="push-form" onSubmit={createRequest}>
          <label>WHAT HAPPENED?<textarea required minLength={5} maxLength={500} value={issue} onChange={e => setIssue(e.target.value)} placeholder="Puncture, battery, engine stopped…" /></label>
          <label>WHERE ARE YOU?<input required minLength={3} value={locationLabel} onChange={e => setLocationLabel(e.target.value)} placeholder="Landmark, road or area" /></label>
          <label>WHERE DO YOU WANT TO GO? <small>Optional</small><input value={destination} onChange={e => setDestination(e.target.value)} placeholder="Nearby petrol pump / garage" /></label>
          <label>OFFER FOR HELPER (₹)<input type="number" min="50" max="10000" step="1" required value={fare} onChange={e => setFare(e.target.value)} /></label>
          <button className="push-button" disabled={busy}>{busy ? <LoaderCircle className="spin" size={16}/> : "Find a nearby bhidu →"}</button>
          <small className="push-note">Minimum offer ₹50. Payment is arranged directly with the helper; the app does not collect it.</small>
        </form>}
        {request?.status === "completed" || request?.status === "cancelled" || request?.status === "expired" ? <button className="push-button" type="button" onClick={() => setRequest(null)}>Create another request</button> : null}
      </article>
      <article className="push-card helper-card">
        <div className="push-card-title"><Users size={19}/><h3>Me free aahe, madat karto.</h3></div>
        {!helperEnabled ? <form className="push-form" onSubmit={enableHelper}>
          <p className="push-note">Turn on helper mode to see nearby requests. Licence and vehicle details are collected; they are not independently verified yet.</p>
          <label>DRIVING LICENCE NUMBER<input required minLength={5} value={licence} onChange={e => setLicence(e.target.value)} /></label>
          <label>VEHICLE TYPE<select value={vehicleType} onChange={e => setVehicleType(e.target.value)}><option value="scooter">Scooter</option><option value="motorbike">Motorbike</option><option value="moped">Moped</option></select></label>
          <label>VEHICLE NUMBER<input required minLength={4} value={vehicleNumber} onChange={e => setVehicleNumber(e.target.value)} placeholder="MH 12 AB 1234" /></label>
          <label>UPI ID<input value={upi} onChange={e => setUpi(e.target.value)} placeholder="name@upi (if not already saved)" /></label>
          <button className="push-button" disabled={busy}>Enable helper mode</button>
        </form> : <>
          <p className="push-note"><ShieldCheck size={14}/> Helper mode is on. Refresh to share your current location and find requests within your service radius.</p>
          <button className="push-button" type="button" onClick={refreshHelper} disabled={busy}>{busy ? <LoaderCircle className="spin" size={16}/> : <><RefreshCw size={15}/> Share location & find requests</>}</button>
          {helperTask && ["accepted", "arrived", "in_progress"].includes(helperTask.status) ? <div className="request-state helper-task"><span className="push-status">{statusCopy[helperTask.status]}</span><strong>{helperTask.issue_description}</strong><p>{helperTask.location_label} · ₹{helperTask.offered_fare_inr}</p>
            {helperTask.status === "accepted" || helperTask.status === "arrived" ? <button className="push-button push-button-light" type="button" onClick={() => setSharingLiveLocation(value => !value)}>{sharingLiveLocation ? "Stop sharing live location" : "Share live location with rider"}</button> : null}{helperTask.status === "accepted" ? <button className="push-button" type="button" disabled={busy} onClick={() => advance(helperTask.id, "arrived")}>Mark arrived</button> : null}{helperTask.status === "arrived" ? <button className="push-button" type="button" disabled={busy} onClick={() => advance(helperTask.id, "in_progress")}>Start helping</button> : null}{helperTask.status === "in_progress" ? <button className="push-button" type="button" disabled={busy} onClick={() => advance(helperTask.id, "completed")}>Mark completed</button> : null}</div> : null}
          <div className="nearby-list">{nearby.length ? nearby.map(item => <div className="nearby-item" key={item.id}><div><strong>{item.issue_description}</strong><span>{item.location_label} · {item.distance_m ?? "—"} m away · {((item.effective_matching_radius_m || item.matching_radius_m || 1000) / 1000).toFixed(0)} km search</span><b>₹{item.offered_fare_inr} offer</b></div><button type="button" onClick={() => accept(item.id)} disabled={busy}>Accept</button></div>) : <p className="push-empty">No requests loaded yet. Share your location to check nearby.</p>}</div>
        </>}
      </article>
    </div>
    {message && <p className="push-feedback" role="status"><CheckCircle2 size={16}/>{message}</p>}
    {error && <p className="push-error" role="alert"><XCircle size={16}/>{error}</p>}
    <p className="push-disclaimer">Request status and opted-in helper location use a live WebSocket while connected. Helper location sharing runs only in the open page after explicit opt-in and stops when sharing is turned off or the task leaves accepted/arrived. No background location tracking. In an emergency, call 112 first.</p>
  </section>;
}
