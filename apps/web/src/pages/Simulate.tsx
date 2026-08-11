import { useState } from 'react';
import { api, type SimulationResponse } from '../api';

export default function Simulate() {
  const [title, setTitle] = useState('');
  const [deadlineDays, setDeadlineDays] = useState('7');
  const [tasks, setTasks] = useState([{ title: '', estimated_duration: 2, deadline_days_from_now: 7 }]);
  const [result, setResult] = useState<SimulationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const addTask = () => setTasks(prev => [...prev, { title: '', estimated_duration: 2, deadline_days_from_now: 7 }]);
  const removeTask = (i: number) => setTasks(prev => prev.filter((_, idx) => idx !== i));
  const updateTask = (i: number, key: string, val: string | number) =>
    setTasks(prev => prev.map((t, idx) => idx === i ? { ...t, [key]: val } : t));

  const runSim = async () => {
    if (!title) return;
    setLoading(true); setError(''); setResult(null);
    try {
      const res = await api.runSimulation({
        title,
        tasks: tasks.filter(t => t.title),
        target_deadline_days_from_now: parseInt(deadlineDays),
      });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Simulation failed');
    } finally {
      setLoading(false);
    }
  };

  const hasHighRisk = result &&
    Object.values(result.impact_diff?.deadline_impacts as unknown[] || []).some((imp: any) => imp.change > 0.1);

  return (
    <div className="main-content">
      <div className="section-header">
        <div>
          <h1 className="section-title">What-If Simulation</h1>
          <p className="section-subtitle">Model a proposed project against your current twin state — before committing</p>
        </div>
        <div className="badge badge-purple" style={{ fontSize: 12, padding: '6px 14px' }}>🔬 Simulation Mode</div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
        {/* Input */}
        <div className="card">
          <div className="card-header"><span className="card-title">Proposed Project</span></div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div className="form-group">
              <label className="form-label">Project Title *</label>
              <input className="form-input" value={title} onChange={e => setTitle(e.target.value)} placeholder="e.g. Client consulting contract" />
            </div>
            <div className="form-group">
              <label className="form-label">Target Deadline (days from now)</label>
              <input className="form-input" type="number" min="1" value={deadlineDays} onChange={e => setDeadlineDays(e.target.value)} />
            </div>

            <div className="card-header" style={{ marginTop: 8 }}>
              <span className="card-title" style={{ fontSize: 11 }}>Tasks to simulate</span>
              <button className="btn btn-ghost" style={{ fontSize: 11, padding: '4px 10px' }} onClick={addTask}>+ Add Task</button>
            </div>

            {tasks.map((task, i) => (
              <div key={i} style={{ display: 'grid', gridTemplateColumns: '1fr auto auto', gap: 8, alignItems: 'end' }}>
                <div className="form-group" style={{ gap: 4 }}>
                  <label className="form-label" style={{ fontSize: 10 }}>Task {i + 1} Title</label>
                  <input className="form-input" style={{ padding: '8px 10px' }} value={task.title}
                    onChange={e => updateTask(i, 'title', e.target.value)} placeholder="Task name" />
                </div>
                <div className="form-group" style={{ gap: 4, width: 70 }}>
                  <label className="form-label" style={{ fontSize: 10 }}>Hrs</label>
                  <input className="form-input" style={{ padding: '8px 10px' }} type="number" min="0.5" step="0.5"
                    value={task.estimated_duration} onChange={e => updateTask(i, 'estimated_duration', parseFloat(e.target.value))} />
                </div>
                {tasks.length > 1 && (
                  <button className="btn btn-danger" style={{ padding: '8px 10px', fontSize: 12, alignSelf: 'end', height: 38 }}
                    onClick={() => removeTask(i)}>×</button>
                )}
              </div>
            ))}

            <div style={{ marginTop: 8, padding: '12px 14px', background: 'rgba(167,139,250,0.06)', borderRadius: 'var(--radius-sm)', border: '1px solid rgba(167,139,250,0.2)', fontSize: 12, color: 'var(--text-secondary)' }}>
              ⚠ This simulation runs on a copy of your twin state and will <strong style={{ color: 'var(--text-primary)' }}>NOT</strong> modify any real data.
            </div>

            <button className="btn btn-primary" onClick={runSim} disabled={loading || !title}>
              {loading ? <><div className="spinner" style={{ width: 14, height: 14, borderTopColor: '#fff' }} /> Running Simulation…</> : '🔬 Run Simulation'}
            </button>
            {error && <div style={{ color: 'var(--red)', fontSize: 13 }}>{error}</div>}
          </div>
        </div>

        {/* Results */}
        <div>
          {!result && !loading && (
            <div className="card" style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <div className="empty-state">
                <div className="empty-state-icon">🔬</div>
                Configure a proposed project and run the simulation to see its projected impact on your current commitments.
              </div>
            </div>
          )}

          {loading && (
            <div className="card" style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <div style={{ textAlign: 'center' }}>
                <div className="spinner" style={{ width: 32, height: 32, margin: '0 auto 12px' }} />
                <div style={{ fontSize: 14, color: 'var(--text-secondary)' }}>Cloning twin state and running predictions…</div>
              </div>
            </div>
          )}

          {result && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {/* Recommendation */}
              <div className="card" style={{
                borderColor: hasHighRisk ? 'rgba(248,113,113,0.3)' : 'rgba(52,211,153,0.3)',
                background: hasHighRisk ? 'var(--red-dim)' : 'var(--green-dim)'
              }}>
                <div style={{ fontSize: 13, fontWeight: 600, color: hasHighRisk ? 'var(--red)' : 'var(--green)', marginBottom: 8 }}>
                  {hasHighRisk ? '⚡ High Impact Warning' : '✓ Low Impact Estimated'}
                </div>
                <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{result.recommendation}</div>
              </div>

              {/* Scenario Comparison */}
              <div className="sim-grid">
                <div className="sim-scenario status-quo">
                  <div className="sim-scenario-label">Scenario A: Status Quo</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 8 }}>
                    Scheduled: {(result.scenario_a_status_quo.scheduled_hours as number)?.toFixed(1) || '—'}h
                  </div>
                  {Object.entries(result.scenario_a_status_quo.deadline_risks as Record<string, number> || {}).slice(0, 4).map(([id, risk]) => (
                    <div key={id} style={{ marginBottom: 8 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, marginBottom: 3 }}>
                        <span style={{ color: 'var(--text-muted)' }}>Project risk</span>
                        <span style={{ color: risk > 0.6 ? 'var(--red)' : risk > 0.35 ? 'var(--yellow)' : 'var(--green)' }}>
                          {(risk * 100).toFixed(0)}%
                        </span>
                      </div>
                      <div className="risk-bar">
                        <div className="risk-fill" style={{ width: `${risk * 100}%`, background: risk > 0.6 ? 'var(--red)' : risk > 0.35 ? 'var(--yellow)' : 'var(--green)' }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="sim-scenario projected">
                  <div className="sim-scenario-label" style={{ color: 'var(--accent)' }}>Scenario B: + Proposed Project</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 8 }}>
                    Scheduled: {(result.scenario_b_projected.scheduled_hours as number)?.toFixed(1) || '—'}h
                    {' '}(+{(result.impact_diff.total_hours_added as number)?.toFixed(1) || 0}h)
                  </div>
                  {Object.entries(result.scenario_b_projected.deadline_risks as Record<string, number> || {}).slice(0, 4).map(([id, risk]) => {
                    const aRisk = (result.scenario_a_status_quo.deadline_risks as Record<string, number>)?.[id] || 0;
                    const increased = risk > aRisk + 0.05;
                    return (
                      <div key={id} style={{ marginBottom: 8 }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, marginBottom: 3 }}>
                          <span style={{ color: 'var(--text-muted)' }}>Project risk</span>
                          <span style={{ color: risk > 0.6 ? 'var(--red)' : risk > 0.35 ? 'var(--yellow)' : 'var(--green)' }}>
                            {(risk * 100).toFixed(0)}%
                            {increased && <span style={{ color: 'var(--red)', marginLeft: 4 }}>▲ +{((risk - aRisk) * 100).toFixed(0)}%</span>}
                          </span>
                        </div>
                        <div className="risk-bar">
                          <div className="risk-fill" style={{ width: `${risk * 100}%`, background: risk > 0.6 ? 'var(--red)' : risk > 0.35 ? 'var(--yellow)' : 'var(--green)' }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Impact Details */}
              {(result.impact_diff.deadline_impacts as unknown[])?.length > 0 && (
                <div className="card">
                  <div className="card-header"><span className="card-title">Affected Projects</span></div>
                  {(result.impact_diff.deadline_impacts as any[]).map((impact, i) => (
                    <div key={i} className="list-item">
                      <div className="list-item-icon" style={{ background: impact.change > 0.1 ? 'var(--red-dim)' : 'var(--yellow-dim)' }}>
                        {impact.change > 0.1 ? '⚡' : '⚠️'}
                      </div>
                      <div className="list-item-body">
                        <div className="list-item-title">{impact.title}</div>
                        <div className="list-item-meta">
                          Risk: {(impact.before_risk * 100).toFixed(0)}% → {(impact.after_risk * 100).toFixed(0)}%
                          <span style={{ color: impact.change > 0 ? 'var(--red)' : 'var(--green)', marginLeft: 6 }}>
                            ({impact.change > 0 ? '+' : ''}{(impact.change * 100).toFixed(0)}%)
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
