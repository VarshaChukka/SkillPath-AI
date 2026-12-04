import { Link } from 'react-router-dom';
export const pct = v => `${Math.round(Number(v)*100)}%`;
export function Brand(){return <Link className="brand" to="/"><span className="brand-mark">✳</span> SkillPath<span className="brand-ai">AI</span></Link>}
export function Header({tag,title,description,children}){return <header className="page-header"><div><p className="eyebrow">{tag}</p><h1>{title}</h1>{description&&<p className="muted">{description}</p>}</div>{children}</header>}
export function Meter({value=0,label}){return <div className="meter-row"><span>{label}</span><strong>{pct(value)}</strong><div className="meter"><i style={{width:`${Math.max(0,Math.min(100,value*100))}%`}}/></div></div>}
export function Ring({value,label}){return <div className="ring" style={{'--amount':`${Math.max(0,Math.min(100,value))}%`}}><div><strong>{Math.round(value)}%</strong><small>{label}</small></div></div>}
export function Empty({children,to,label}){return <div className="empty"><span className="empty-mark">✳</span><p>{children}</p>{to&&<Link className="primary-button" to={to}>{label} →</Link>}</div>}
export function Slider({value,onChange,label}){return <label className="slider-label"><span>{label} <strong>{pct(value)}</strong></span><input type="range" min="0" max="1" step="0.05" value={value} onChange={e=>onChange(Number(e.target.value))}/><small>Beginner <span>Advanced</span></small></label>}
