import AuthPanel from "./components/AuthPanel";
import { ArrowDownRight, ArrowRight, Bike, CircleHelp, MapPin, ShieldCheck, Wrench } from "lucide-react";

const features = [
  {
    number: "01",
    icon: Bike,
    title: "Push Help",
    description: "Gadi band padli? A nearby bhidu can help you push it to a safer spot or garage.",
    action: "Get a dhakka",
  },
  {
    number: "02",
    icon: Wrench,
    title: "Garage Help",
    description: "Find a verified nearby garage, share the issue and approve the quote before work starts.",
    action: "Find a garage",
  },
];

function App() {
  return (
    <main>
      <nav className="nav wrap" aria-label="Main navigation">
        <a className="wordmark" href="/" aria-label="De Dhakka home">De Dhakka<span>!</span></a>
        <div className="nav-links">
          <a href="#how">How it works</a>
          <a href="#community">Our scene</a>
          <a href="#safety">Safety</a>
        </div>
        <a className="nav-cta" href="#join">Join the crew <ArrowRight size={16} /></a>
      </nav>

      <section className="hero wrap" id="help">
        <div className="hero-orbit orbit-one" />
        <div className="hero-orbit orbit-two" />
        <div className="hero-copy">
          <p className="eyebrow"><span className="live-dot" /> APLYA AREA CHI MADAT</p>
          <h1>GADI BAND<br />PADLI? <span>DE</span><br /><span className="dhakka-word">DHAKKA!</span></h1>
          <p className="hero-description">Breakdown zala? Don't stress, dost. Your nearby community is ready to lend a leg — and a little dhakka.</p>
          <div className="hero-actions">
            <a className="button button-dark" href="#how">See how it works <ArrowRight size={17} /></a>
            <a className="text-link" href="#community">Meet the community <ArrowDownRight size={17} /></a>
          </div>
        </div>
        <div className="hero-art" aria-label="Illustration of a scooter receiving a push from a neighbour">
          <div className="sticker sticker-top">NO ONE<br />PUSHES<br />ALONE.</div>
          <div className="sun-disc" />
          <div className="scooter-scene">
            <div className="speed-line speed-a" />
            <div className="speed-line speed-b" />
            <div className="person person-back"><span className="head" /><span className="body" /><span className="leg leg-one" /><span className="leg leg-two" /></div>
            <div className="person person-front"><span className="head" /><span className="body" /><span className="leg leg-one" /><span className="leg leg-two" /></div>
            <div className="scooter scooter-back"><span className="wheel wheel-left" /><span className="wheel wheel-right" /><span className="scooter-body" /><span className="handle" /></div>
            <div className="scooter scooter-front"><span className="wheel wheel-left" /><span className="wheel wheel-right" /><span className="scooter-body" /><span className="handle" /></div>
            <div className="push-arrow">DHakka →</div>
          </div>
          <div className="sticker sticker-bottom">BHIDU<br />ON DUTY ✳</div>
        </div>
        <div className="hero-bottom"><span>01 / COMMUNITY FIRST</span><span>MADE FOR THE STREETS, BUILT ON TRUST ↗</span></div>
      </section>

      <AuthPanel />

      <section className="intro wrap" id="how">
        <div className="section-kicker">THE IDEA IS SIMPLE <span>✳</span></div>
        <div className="intro-grid">
          <h2>Thoda problem.<br /><span>Full-on madat.</span></h2>
          <p>De Dhakka! brings people nearby together when a two-wheeler gives up. Ask the community for a push, or connect with a verified garage when you need a mechanic. Simple scene.</p>
        </div>
      </section>

      <section className="services wrap" id="community">
        <div className="services-heading"><p className="eyebrow">PICK YOUR KIND OF HELP</p><h2>Two ways to<br />get moving<span>.</span></h2></div>
        <div className="service-grid">
          {features.map(({ number, icon: Icon, title, description, action }) => (
            <article className="service-card" key={number}>
              <div className="card-top"><span>{number} / DE DHAKKA</span><Icon size={27} strokeWidth={1.8} /></div>
              <h3>{title}</h3>
              <p>{description}</p>
              <a href="#safety">{action} <ArrowRight size={16} /></a>
            </article>
          ))}
        </div>
      </section>

      <section className="safety wrap" id="safety">
        <div className="safety-icon"><ShieldCheck size={28} /></div>
        <div><p className="eyebrow">MADAT, BUT MAKE IT SAFE</p><h2>Good people.<br />Clear boundaries.</h2><p>We help neighbours connect, but cannot guarantee anyone's behaviour. Meet in public, use your judgement, and in an emergency call <strong>112 first.</strong></p></div>
        <a className="safety-link" href="#help"><CircleHelp size={18} /> Community guidelines</a>
      </section>

      <footer className="footer wrap">
        <a className="wordmark" href="/">De Dhakka<span>!</span></a>
        <p>Ek dhakka, anek dost. Made with ♥ in India.</p>
        <span className="footer-note">A COMMUNITY PROJECT · 2026</span>
      </footer>
    </main>
  );
}

export default App;
