import {Meter,Empty} from "../components/UI";
import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Progress() {
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.progress().then(setProgress).catch((err) => setError(err.message));
  }, []);

  return (
    <section>
      <header className="page-header"><p className="eyebrow">Learner state</p><h1>Progress Tracking</h1></header>
      {error && <p className="error">{error}</p>}
      {!progress && !error && <p>Loading progress…</p>}
      {progress?.learner && <div className="card"><h2>{progress.learner.target_role || "Target role not set"}</h2><p>Time budget: {progress.learner.time_budget} hours</p></div>}
      {progress?.skills.length>0 && <article className="card"><h2>Current proficiency</h2>{progress.skills.map(skill=><Meter key={skill.skill_id} label={skill.skill_id.replaceAll("_"," ")} value={skill.proficiency}/>)}</article>}
      {progress&&<div className="bento"><article className="card span-5"><h2>Completed study modules</h2><strong className="big-number">{progress.completed?.length||0}</strong><p>Completion is self-reported, not proof of mastery.</p></article><article className="card span-7"><h2>Recorded skill activity</h2>{progress.history?.map((h,i)=><p key={i}>{h.skill_id} · {Math.round(h.proficiency*100)}% · {h.source} · {h.date?.slice(0,10)}</p>)}{!progress.history?.length&&<p>No recorded activity yet.</p>}</article></div>}{progress && progress.skills.length === 0 && <Empty to="/skills" label="Add skills">No measured or confirmed skills yet.</Empty>}
    </section>
  );
}
