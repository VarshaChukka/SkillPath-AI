import { Brand } from "../components/UI";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";

export default function Login() {
  const [busy,setBusy]=useState(false);
  const [visible,setVisible]=useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");

  return (
    <div className="auth-shell"><aside className="auth-side"><p className="eyebrow">SkillPath AI / Personal workspace</p><h2>Small steps.<br/>Meaningful progress.</h2><p>Build a clearer picture of your skills and the path ahead.</p><div className="mini-steps"><span>01 Discover</span><span>02 Analyze</span><span>03 Grow</span></div></aside><section className="auth-card"><Brand/>
      <h1>{mode === "login" ? "Sign in" : "Create account"}</h1>
      {error && <p className="error">{error}</p>}
      <form onSubmit={(event) => {
        event.preventDefault();
        setError(""); setBusy(true);
        const action = mode === "login"
          ? api.login({ email, password })
          : api.register({ email, password, full_name: fullName });
        action.then((result) => {
          localStorage.setItem("skillpath_token", result.access_token);
          navigate("/dashboard");
        }).catch((err) => setError(err.message)).finally(()=>setBusy(false));
      }}>
        {mode === "register" && <label>Full name<input value={fullName} onChange={(e) => setFullName(e.target.value)} required /></label>}
        <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label>Password<span className="password-row"><input type={visible?"text":"password"} minLength="8" value={password} onChange={(e) => setPassword(e.target.value)} required /><button type="button" onClick={()=>setVisible(!visible)}>{visible?"Hide":"Show"}</button></span></label>
        <button type="submit" disabled={busy}>{mode === "login" ? "Sign in" : "Create account"}</button>
      </form>
      <button type="button" className="secondary-button" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Need an account? Register" : "Already registered? Sign in"}
      </button>
    </section></div>
  );
}
