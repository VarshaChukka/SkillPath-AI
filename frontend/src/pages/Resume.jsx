import { useState } from "react";
import { api } from "../services/api";

export default function Resume() {
  const [file,setFile]=useState(null);
  const [busy,setBusy]=useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [confirmed, setConfirmed] = useState([]);
  const [proficiency, setProficiency] = useState({});

  async function upload(event) {
    event.preventDefault();
    setError("");
    
    if (!file) return;
    try {
      setBusy(true); setResult(null); setConfirmed([]); setProficiency({}); setResult(await api.analyzeResume(file));
    } catch (err) {
      setError(err.message);
    } finally {setBusy(false);}
  }

  return (
    <section>
      <header className="page-header"><p className="eyebrow">Document intelligence</p><h1>Resume Analysis</h1></header>
      <form className="card" onSubmit={upload}>
        <div className="dropzone" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();setFile(e.dataTransfer.files[0]||null)}}><strong>Drop your resume here</strong><p>PDF or DOCX · confirm extracted skills before saving.</p><input aria-label="Choose resume" name="file" type="file" accept=".pdf,.docx" onChange={e=>setFile(e.target.files[0]||null)}/>{file&&<p>{file.name}</p>}</div>
        <button type="submit" disabled={!file||busy}>{busy?"Analyzing…":"Analyze resume"}</button>
      </form>
      {error && <p className="error">{error}</p>}
      {result && <div className="card">
        <h2>Detected evidence</h2>
        <p>{result.text_length} text characters extracted</p>
        <h3>Skills requiring confirmation</h3>
        {result.skill_matches.map((match) => (
          <div className="card" key={match.skill_id}>
            <strong>{match.skill}</strong>
            <p>{(match.confidence * 100).toFixed(0)}% extraction confidence</p>
            <label>Confirmed proficiency (0–1)
              <input type="number" min="0" max="1" step="0.05"
                value={proficiency[match.skill_id] ?? ""}
                onChange={(event) => setProficiency((current) => ({
                  ...current,
                  [match.skill_id]: Number(event.target.value),
                }))} />
            </label>
            <button type="button" onClick={async () => {
              setError("");
              const value = proficiency[match.skill_id];
              if (value === undefined) {
                setError(`Enter confirmed proficiency for ${match.skill}`);
                return;
              }
              try {
                const saved = await api.confirmResumeSkill({
                  skill_id: match.skill_id,
                  proficiency: value,
                  confidence: match.confidence,
                });
                setConfirmed((current) => [...current, saved.skill_id]);
              } catch (err) {
                setError(err.message);
              }
            }}>{confirmed.includes(match.skill_id) ? "Confirmed" : "Confirm skill"}</button>
          </div>
        ))}
        {result.skill_matches.length === 0 && <p>No exact taxonomy matches found.</p>}
        <p className="muted">{result.note}</p>
      </div>}
    </section>
  );
}
