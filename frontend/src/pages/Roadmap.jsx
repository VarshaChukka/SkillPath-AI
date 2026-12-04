import {Empty} from "../components/UI";
import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Roadmap() {
  
  const [done,setDone]=useState([]);
  const [busy,setBusy]=useState(false);
  const [roles, setRoles] = useState([]);
  const [role, setRole] = useState("");
  const [roadmap, setRoadmap] = useState([]);
  const [error, setError] = useState("");
  const [proficiency, setProficiency] = useState({});
  useEffect(() => {
    api.progress().then(p=>setDone(p.completed||[])).catch(e=>setError(e.message));
    api.roadmaps().then(r=>{if(r.length)setRoadmap(r[0].activities.filter(a=>a.course_id>=1001))}).catch(e=>setError(e.message));
    api.jobs().then(setRoles).catch((err) => setError(err.message));
    api.learnerProfile().then((profile) => {
      if (profile.target_role) setRole(profile.target_role);
    }).catch(() => {});
    api.learnerSkills().then((skills) => {
      setProficiency(Object.fromEntries(skills.map((item) => [item.skill_id, item.proficiency])));
    }).catch(() => {});
  }, []);
  async function generate(event) {
    event.preventDefault();
    setError("");
    try {
      setBusy(true);
      const result = await api.createRoadmap({ target_role: role, proficiency });
      setRoadmap(result.roadmap);
    } catch (err) {
      setError(err.message);
    } finally {setBusy(false);}
  }
  return (
    <section>
      <header className="page-header"><div><p className="eyebrow">Personalized path</p><h1>Learning Roadmap</h1></div></header>
      <form className="card" onSubmit={generate}>
        <label>Target role<select value={role} onChange={(e) => setRole(e.target.value)} required><option value="">Select a role</option>{roles.map((item) => <option key={item.role_name}>{item.role_name}</option>)}</select></label>
        <button type="submit" disabled={busy}>{busy?"Generating…":"Generate roadmap"}</button>
      </form>
      {error && <p className="error">{error}</p>}
      {!roadmap.length&&<Empty>Choose a role to generate your learning sequence.</Empty>}{roadmap.length>0&&<div className="card"><p className="eyebrow">Learning plan</p><h2>{roadmap.length} steps · {roadmap.reduce((n,c)=>n+Number(c.duration_hours||0),0).toFixed(1)} hours</h2></div>}<div className="timeline">{roadmap.map((item, index) => <article className="card" key={`${item.course_id}-${index}`}><span>{index + 1}</span><h2>{item.course_name}</h2><p>{item.why_selected}</p><small>{item.duration_hours} hours</small><p>Suggested study module, not a hosted course. Study the topic independently.</p><button disabled={done.includes(item.course_id)} onClick={async()=>{try{await api.completeCourse(item.course_id);setDone(d=>[...d,item.course_id])}catch(e){setError(e.message)}}}>{done.includes(item.course_id)?"Completed":"Mark studied"}</button></article>)}</div>
    </section>
  );
}
