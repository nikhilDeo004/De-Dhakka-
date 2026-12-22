import { FormEvent, useState } from "react";
import { ArrowRight, CheckCircle2, LoaderCircle, ShieldCheck } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

type AuthResult = { access_token: string; refresh_token: string; token_type: string };
type Member = { id: string; full_name: string; phone: string | null; role: string };

export default function AuthPanel() {
  const [phone, setPhone] = useState("");
  const [name, setName] = useState("");
  const [upi, setUpi] = useState("");
  const [language, setLanguage] = useState("mix");
  const [code, setCode] = useState("");
  const [stage, setStage] = useState<"details" | "verify" | "signed">("details");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [devCode, setDevCode] = useState("");
  const [member, setMember] = useState<Member | null>(null);

  async function requestCode(event: FormEvent) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/auth/otp/request`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ phone }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.message || body.detail || "Could not send OTP");
      setDevCode(body.data?.development_code || "");
      setStage("verify");
      setMessage("OTP path ready. Check your SMS.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Something went wrong"); }
    finally { setBusy(false); }
  }

  async function verifyCode(event: FormEvent) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/auth/otp/verify`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ phone, code, full_name: name, upi_id: upi || null, language }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.message || body.detail || "OTP verification failed");
      const tokens = body.data.tokens as AuthResult;
      sessionStorage.setItem("dd_access_token", tokens.access_token);
      sessionStorage.setItem("dd_refresh_token", tokens.refresh_token);
      setMember(body.data.user as Member);
      setStage("signed");
      setMessage("Zhala! You're part of the crew.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Something went wrong"); }
    finally { setBusy(false); }
  }

  return <section className="auth-section wrap" id="join">
    <div className="auth-copy"><p className="eyebrow">JOIN THE LOCAL CREW ✳</p><h2>Madat karaychi?<br/><span>Ki madat ghaychi?</span></h2><p>One account. Two ways to show up. Sign in with your phone to get started.</p><div className="auth-trust"><ShieldCheck size={19}/> Your details stay tied to your account. Meet safely and call 112 in an emergency.</div></div>
    <div className="auth-card">
      {stage === "signed" && member ? <div className="auth-success"><CheckCircle2 size={38}/><p className="eyebrow">WELCOME, BHIDU</p><h3>{member.full_name}</h3><p>You're signed in as a {member.role}. Ek dhakka, anek dost!</p></div> : <>
        <div className="auth-card-head"><span>DE DHAKKA! / MEMBER ACCESS</span><span>✳</span></div>
        <h3>{stage === "details" ? "Chal, join kar!" : "OTP tak, bhidu."}</h3>
        {stage === "details" ? <form onSubmit={requestCode} className="auth-form">
          <label>YOUR NAME<input required minLength={2} value={name} onChange={e=>setName(e.target.value)} placeholder="What should we call you?"/></label>
          <label>MOBILE NUMBER<input required type="tel" inputMode="tel" minLength={10} maxLength={20} value={phone} onChange={e=>setPhone(e.target.value)} placeholder="+91 98765 43210"/></label>
          <label>UPI ID <small>Optional — for helper payments</small><input value={upi} onChange={e=>setUpi(e.target.value)} placeholder="name@upi"/></label>
          <label>LANGUAGE<select value={language} onChange={e=>setLanguage(e.target.value)}><option value="mix">English + Marathi mix</option><option value="en">English</option></select></label>
          <button className="button button-dark auth-submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={17}/> : <>Send OTP <ArrowRight size={17}/></>}</button>
        </form> : <form onSubmit={verifyCode} className="auth-form">
          <p className="auth-hint">We sent a code to <strong>{phone}</strong>. Enter it below.</p>
          <label>6-DIGIT OTP<input required autoFocus inputMode="numeric" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value)} placeholder="••••••"/></label>
          {devCode && <p className="dev-code">Local dev OTP: <strong>{devCode}</strong></p>}
          <button className="button button-dark auth-submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={17}/> : <>Verify & join <ArrowRight size={17}/></>}</button>
          <button type="button" className="auth-back" onClick={()=>{setStage("details");setMessage("");}}>Change number</button>
        </form>}
        {message && <p className="auth-message" role="status">{message}</p>}
        <p className="auth-legal">By continuing, you agree to use De Dhakka responsibly. Account creation currently uses phone OTP.</p>
      </>}
    </div>
  </section>;
}
