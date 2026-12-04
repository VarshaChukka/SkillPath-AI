import {Ring,Slider} from "../components/UI";
import {Link} from "react-router-dom";
import { useEffect, useState } from "react";
import { api } from "../services/api";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function SkillGap() {
  const [roles, setRoles] = useState([]);
  const [role, setRole] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [proficiency, setProficiency] = useState({});
  useEffect(() => {
    api.jobs().then(setRoles).catch((err) => setError(err.message));
    api.learnerProfile().then((profile) => {
      if (profile.target_role) setRole(profile.target_role);
    }).catch(() => {});
    api.learnerSkills().then((skills) => {
      setProficiency(Object.fromEntries(skills.map((item) => [item.skill_id, item.proficiency])));
    }).catch(() => {});
  }, []);
  async function analyze(event) {
    event.preventDefault();
    setError("");
    try {
      await api.learnerProfile({ target_role: role });
      setResult(await api.gap({ target_role: role, proficiency }));
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <section>
      <header className="page-header"><div><p className="eyebrow">Readiness analysis</p><h1>Skill Gap</h1></div></header>
      <form className="card" onSubmit={analyze}>
        <label>Target role<select value={role} onChange={(e) => setRole(e.target.value)} required><option value="">Select a role</option>{roles.map((item) => <option key={item.role_name}>{item.role_name}</option>)}</select></label>
        <p>Analysis uses your saved skill portfolio. <Link to="/skills">Edit skills</Link></p>
        <button type="submit">Analyze</button>
      </form>
      {error && <p className="error">{error}</p>}
      {result && <>
        <div className="card"><h2>Career readiness</h2><div className="readiness"><Ring value={result.readiness} label="Readiness"/><Link className="primary-button" to="/roadmap">Build learning roadmap →</Link></div><p>Weighted gap: {result.weighted_gap.toFixed(3)}</p><p>Compatibility: {result.compatibility.toFixed(1)}%</p></div>
        <div className="card" style={{ height: 320 }}>
          <h2>Priority skills</h2>
          <ResponsiveContainer width="100%" height="85%">
            <BarChart data={result.priorities.slice(0, 10)}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="skill" interval={0} angle={-25} textAnchor="end" height={80} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="deficit" fill="#89664d" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </>}
    </section>
  );
}
