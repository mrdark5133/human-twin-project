import { useEffect, useState } from 'react';
import { api, type TwinState, type Recommendation } from '../api';

const trajectoryBadge = (traj: string) => {
  const map: Record<string, string> = {
    ahead: 'badge badge-green', on_track: 'badge badge-blue',
    at_risk: 'badge badge-yellow', severely_at_risk: 'badge badge-red',
  };
  const label: Record<string, string> = {
    ahead: '▲ Ahead', on_track: '✓ On Track',
    at_risk: '⚠ At Risk', severely_at_risk: '⚡ Severely At Risk',
  };
  return <span className={map[traj] || 'badge badge-muted'}>{label[traj] || traj}</span>;
};

const riskColor = (score: number) => {
  if (score < 0.35) return 'fill-green';
  if (score < 0.65) return 'fill-yellow';
  return 'fill-red';
};

const loadColor = (ratio: number) => {
  if (ratio < 0.8) return 'fill-green';
  if (ratio < 1.0) return 'fill-yellow';
  return 'fill-red';
};

export default function Dashboard() {
  const [state, setState] = useState<TwinState | null>(null);
  const [recs, setRecs] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingRec, setUpdatingRec] = useState<string | null>(null);

  const load = async () => {
    try {
      setLoading(true);
      const [twinState, recommendations] = await Promise.all([
        api.getTwinState(),
        api.getRecommendations(),
      ]);
      setState(twinState);
      setRecs(recommendations.filter(r => r.status === 'pending').slice(0, 5));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load twin state');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleRecAction = async (recId: string, action: 'accepted' | 'dismissed') => {
    setUpdatingRec(recId);
    await api.updateRecommendation(recId, action);
    setRecs(prev => prev.filter(r => r.id !== recId));
    setUpdatingRec(null);
  };

  const handleSnapshot = async () => {
    await api.createSnapshot();
    alert('Twin snapshot saved!');
  };

  if (loading) return (
    <div className="main-content" style={{ alignItems: 'center', justifyContent: 'center', height: '80vh' }}>
      <div className="spinner" style={{ width: 36, height: 36 }} />
    </div>
  );

  if (error) return (
    <div className="main-content">
      <div className="card" style={{ color: 'var(--red)' }}>
        <strong>Connection Error:</strong> {error}
        <p style={{ marginTop: 8, color: 'var(--text-secondary)', fontSize: 13 }}>
          Make sure the API server is running: <code style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12, background: 'rgba(255,255,255,0.06)', padding: '2px 6px', borderRadius: 4 }}>
            cd apps/api && ./venv/Scripts/uvicorn main:app --reload
          </code>
        </p>
      </div>
    </div>
  );

  if (!state) return null;

  const { user, data_quality, workload_analysis, goal_stats, predictions, pending_recommendations } = state;
  const dq = data_quality;

  // Derive deadline risks from predictions
  const deadlineRisks = predictions
    .filter(p => p.prediction_type === 'deadline_risk')
    .sort((a, b) => (b.predicted_value.deadline_risk_score as number) - (a.predicted_value.deadline_risk_score as number));

  const goalTrajectories = predictions
    .filter(p => p.prediction_type === 'goal_trajectory');

  const rolloverPreds = predictions
    .filter(p => p.prediction_type === 'task_rollover')
    .sort((a, b) => (b.predicted_value.rollover_probability as number) - (a.predicted_value.rollover_probability as number))
    .slice(0, 4);

  return (
    <div className="main-content">
      {/* Section Header */}
      <div className="section-header">
        <div>
          <h1 className="section-title">Digital Twin</h1>
          <p className="section-subtitle">Real-time model of {user.name}'s life and commitments</p>
        </div>
        <button className="btn btn-ghost" onClick={handleSnapshot} style={{ fontSize: 12 }}>
          📸 Save Snapshot
        </button>
      </div>

      {/* Top Stat Row */}
      <div className="dashboard-grid">
        {/* Workload */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Today's Workload</span>
            <span className={`badge ${workload_analysis.load_ratio > 1.0 ? 'badge-red' : workload_analysis.load_ratio > 0.8 ? 'badge-yellow' : 'badge-green'}`}>
              {(workload_analysis.load_ratio * 100).toFixed(0)}% Load
            </span>
          </div>
          <div className="stat-value" style={{ color: workload_analysis.load_ratio > 1 ? 'var(--red)' : 'var(--text-primary)' }}>
            {workload_analysis.total_load_hours.toFixed(1)}h
          </div>
          <div className="stat-label">of {workload_analysis.capacity_hours}h capacity</div>
          <div className="progress-bar-wrap">
            <div className={`progress-bar-fill ${loadColor(workload_analysis.load_ratio)}`}
              style={{ width: `${Math.min(workload_analysis.load_ratio * 100, 100)}%` }} />
          </div>
          <div style={{ marginTop: 12, display: 'flex', gap: 16, fontSize: 12, color: 'var(--text-secondary)' }}>
            <span>🎯 {workload_analysis.scheduled_task_hours.toFixed(1)}h tasks</span>
            <span>📅 {workload_analysis.meeting_hours.toFixed(1)}h meetings</span>
          </div>
        </div>

        {/* Tasks */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Tasks</span>
            <span className="badge badge-muted">{workload_analysis.total_tasks} total</span>
          </div>
          <div className="stat-value">{workload_analysis.completed_tasks}</div>
          <div className="stat-label">completed today</div>
          <div className="progress-bar-wrap" style={{ marginTop: 8 }}>
            <div className="progress-bar-fill fill-blue"
              style={{ width: workload_analysis.total_tasks > 0 ? `${(workload_analysis.completed_tasks / workload_analysis.total_tasks) * 100}%` : '0%' }} />
          </div>
          <div style={{ marginTop: 12, fontSize: 12, color: 'var(--text-secondary)' }}>
            {workload_analysis.total_tasks - workload_analysis.completed_tasks} remaining today
          </div>
        </div>

        {/* Data Quality */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Data Quality</span>
            <span className={`badge ${dq.overall_quality_score > 0.7 ? 'badge-green' : dq.overall_quality_score > 0.4 ? 'badge-yellow' : 'badge-red'}`}>
              {(dq.overall_quality_score * 100).toFixed(0)}% overall
            </span>
          </div>
          <div className="dq-grid">
            {[
              { label: 'Completeness', val: dq.completeness },
              { label: 'Freshness', val: dq.freshness },
              { label: 'Consistency', val: dq.consistency },
              { label: 'Coverage', val: dq.coverage },
            ].map(({ label, val }) => (
              <div className="dq-item" key={label}>
                <div className="dq-score" style={{ color: val > 0.7 ? 'var(--green)' : val > 0.4 ? 'var(--yellow)' : 'var(--red)' }}>
                  {(val * 100).toFixed(0)}%
                </div>
                <div className="dq-label">{label}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Goals + Predictions Row */}
      <div className="dashboard-grid-wide">
        {/* Goals */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Active Goals</span>
            <span className="badge badge-muted">{goal_stats.filter(g => g.status === 'active').length} active</span>
          </div>
          {goal_stats.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">🎯</div>
              No goals yet. Add your first goal to begin modeling your twin.
            </div>
          ) : (
            goal_stats.map(g => {
              const trajPred = goalTrajectories.find(p => p.target_entity_id === g.goal_id);
              const traj = trajPred ? (trajPred.predicted_value.trajectory as string) : 'on_track';
              return (
                <div className="list-item" key={g.goal_id}>
                  <div className="list-item-icon" style={{ background: 'var(--accent-dim)' }}>🎯</div>
                  <div className="list-item-body">
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
                      <div className="list-item-title">{g.title}</div>
                      {trajectoryBadge(traj)}
                    </div>
                    <div className="progress-bar-wrap">
                      <div className="progress-bar-fill fill-blue" style={{ width: `${g.progress * 100}%` }} />
                    </div>
                    <div className="list-item-meta" style={{ marginTop: 4 }}>
                      {(g.progress * 100).toFixed(0)}% · {g.completed_tasks}/{g.total_tasks} tasks
                      {g.deadline && ` · Due ${new Date(g.deadline).toLocaleDateString()}`}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Deadline Risks */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Deadline Risk</span>
            {deadlineRisks.length > 0 && (
              <span className={`badge ${deadlineRisks[0].predicted_value.deadline_risk_score as number > 0.6 ? 'badge-red' : 'badge-yellow'}`}>
                {deadlineRisks.filter(r => (r.predicted_value.deadline_risk_score as number) > 0.5).length} high risk
              </span>
            )}
          </div>
          {deadlineRisks.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">✅</div>
              No deadline risks detected. Add projects with deadlines to enable risk forecasting.
            </div>
          ) : (
            deadlineRisks.slice(0, 5).map(pred => {
              const risk = pred.predicted_value.deadline_risk_score as number;
              const proj = state.projects.find(p => p.id === pred.target_entity_id);
              if (!proj) return null;
              return (
                <div key={pred.id} style={{ marginBottom: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 6 }}>
                    <span style={{ fontWeight: 500 }}>{proj.title}</span>
                    <span style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12, color: risk > 0.6 ? 'var(--red)' : risk > 0.35 ? 'var(--yellow)' : 'var(--green)' }}>
                      {(risk * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="risk-bar">
                    <div className={`risk-fill ${riskColor(risk)}`} style={{ width: `${risk * 100}%` }} />
                  </div>
                  {pred.evidence && (
                    <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
                      {(pred.evidence.remaining_effort_hours as number)?.toFixed(1)}h remaining · {(pred.evidence.days_remaining as number)} days left
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Rollover Predictions + Recommendations */}
      <div className="dashboard-grid-wide">
        {/* Task Rollover */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Rollover Risk</span>
            <span className="badge badge-muted">Today's tasks</span>
          </div>
          {rolloverPreds.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">📋</div>
              Schedule tasks for today to see rollover predictions.
            </div>
          ) : (
            rolloverPreds.map(pred => {
              const prob = pred.predicted_value.rollover_probability as number;
              const task = state.tasks.find(t => t.id === pred.target_entity_id);
              if (!task) return null;
              return (
                <div className="list-item" key={pred.id}>
                  <div className="list-item-icon" style={{
                    background: prob > 0.6 ? 'var(--red-dim)' : prob > 0.35 ? 'var(--yellow-dim)' : 'var(--green-dim)'
                  }}>
                    {prob > 0.6 ? '⚡' : prob > 0.35 ? '⚠️' : '✓'}
                  </div>
                  <div className="list-item-body">
                    <div className="list-item-title">{task.title}</div>
                    <div className="list-item-meta">
                      {task.estimated_duration}h est · Priority {task.priority === 3 ? 'High' : task.priority === 2 ? 'Medium' : 'Low'}
                    </div>
                    <div className="risk-bar" style={{ marginTop: 6 }}>
                      <div className={`risk-fill ${riskColor(prob)}`} style={{ width: `${prob * 100}%` }} />
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 3 }}>
                      {(prob * 100).toFixed(0)}% rollover probability · Confidence {(pred.confidence * 100).toFixed(0)}%
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* AI Recommendations */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">AI Insights</span>
            {recs.length > 0 && <span className="badge badge-yellow">{recs.length} pending</span>}
          </div>
          {recs.length === 0 && pending_recommendations.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">💡</div>
              No active recommendations. Log more activities to enable intelligent suggestions.
            </div>
          ) : (
            (recs.length > 0 ? recs : pending_recommendations.map((r, i) => ({ ...r, id: `pr-${i}`, status: 'pending', provenance: {}, confidence: 0.8, created_at: '', updated_at: '' }))).map((rec) => (
              <div key={rec.id} className="list-item">
                <div className="list-item-icon" style={{
                  background: rec.priority === 'high' ? 'var(--red-dim)' : rec.priority === 'medium' ? 'var(--yellow-dim)' : 'var(--accent-dim)'
                }}>
                  {rec.priority === 'high' ? '🔴' : rec.priority === 'medium' ? '🟡' : '🔵'}
                </div>
                <div className="list-item-body">
                  <div className="list-item-title" style={{ whiteSpace: 'normal', fontSize: 13 }}>{rec.text}</div>
                  <div className="list-item-meta" style={{ marginTop: 6 }}>
                    <span className="badge badge-muted" style={{ marginRight: 6 }}>{rec.category}</span>
                    {'confidence' in rec && <span style={{ color: 'var(--text-muted)' }}>Confidence: {((rec.confidence || 0.8) * 100).toFixed(0)}%</span>}
                  </div>
                  {'id' in rec && !rec.id.startsWith('pr-') && (
                    <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                      <button className="btn btn-ghost" style={{ padding: '4px 10px', fontSize: 12 }}
                        disabled={updatingRec === rec.id}
                        onClick={() => handleRecAction(rec.id, 'accepted')}>
                        ✓ Accept
                      </button>
                      <button className="btn btn-ghost" style={{ padding: '4px 10px', fontSize: 12 }}
                        disabled={updatingRec === rec.id}
                        onClick={() => handleRecAction(rec.id, 'dismissed')}>
                        × Dismiss
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Diagnostic Issues */}
      {workload_analysis.diagnostic_issues.length > 0 && (
        <div className="card" style={{ borderColor: 'rgba(251,191,36,0.25)', background: 'rgba(251,191,36,0.04)' }}>
          <div className="card-header">
            <span className="card-title" style={{ color: 'var(--yellow)' }}>⚠ Diagnostic Alerts</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {workload_analysis.diagnostic_issues.map((issue, i) => (
              <div key={i} style={{ fontSize: 13, color: 'var(--text-secondary)', display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                <span style={{ color: 'var(--yellow)', marginTop: 1 }}>›</span>
                <span>{issue}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
