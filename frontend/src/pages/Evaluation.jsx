import { useEffect, useState } from "react";
import { api } from "../services/api";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function Evaluation() {
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.evaluations().then(setResults).catch((err) => setError(err.message));
  }, []);

  return (
    <section>
      <header className="page-header"><p className="eyebrow">Measured experiments</p><h1>Model Evaluation</h1></header>
      {error && <p className="error">{error}</p>}
      {results && <>
        <p>{results.notes}</p><p className="muted">Held-out simulation results; not measured employment or learning outcomes. Each row represents an algorithm and seed.</p>
        <div className="card" style={{ height: 340 }}>
          <h2>Held-out gap reduction</h2>
          <ResponsiveContainer width="100%" height="85%">
            <BarChart data={results.summaries}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="algorithm" tick={{fontSize:10}} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="percentage_reduction_mean" fill="#89664d" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="role-grid">
          {results.summaries.map((row) => <article className="card" key={`${row.algorithm}-${row.seed}`}>
            <p className="eyebrow">Seed {row.seed}</p><h2>{row.algorithm}</h2>
            <p>Final gap: {row.final_gap_mean.toFixed(3)} ± {row.final_gap_std.toFixed(3)}</p>
            <p>Gap reduction: {row.percentage_reduction_mean.toFixed(1)}%</p>
          </article>)}
        </div>
      </>}
    </section>
  );
}
