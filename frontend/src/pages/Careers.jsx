import {useNavigate} from "react-router-dom";
import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Careers() {
  const navigate=useNavigate();
  const [search, setSearch] = useState("");
  const [roles, setRoles] = useState([]);
  const [error, setError] = useState("");
  const [courses, setCourses] = useState([]);
  useEffect(() => {
    api.jobs(search).then(setRoles).catch((err) => setError(err.message));
    api.courses(search).then(setCourses).catch((err) => setError(err.message));
  }, [search]);
  return (
    <section>
      <header className="page-header"><div><p className="eyebrow">Offline catalog</p><h1>Career Explorer</h1></div></header>
      <input className="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search 250 validated job roles" />
      {error && <p className="error">{error}</p>}
      <div className="role-grid">{roles.map((role) => <article className="card" key={role.role_name}><p className="eyebrow">Career role</p><h2>{role.role_name}</h2><button onClick={async()=>{try{await api.learnerProfile({target_role:role.role_name});navigate("/skill-gap")}catch(e){setError(e.message)}}}>Analyze role →</button></article>)}</div>
      <h2>Matching courses</h2>
      <div className="role-grid">{courses.map((course) => <article className="card" key={course.course_id}><h3>{course.course_name}</h3><p>{course.duration_hours} hours</p></article>)}</div>
    </section>
  );
}
