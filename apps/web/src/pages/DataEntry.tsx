import { useState, useEffect } from 'react';
import { api, type Goal, type Project, type Task, type Activity } from '../api';

interface FormState {
  goalTitle: string; goalDesc: string; goalImportance: string; goalDeadline: string;
  projectTitle: string; projectDesc: string; projectDeadline: string; projectPriority: string; selectedGoalId: string;
  taskTitle: string; taskDesc: string; taskEstimate: string; taskPriority: string; taskDeadline: string; taskScheduled: string; selectedProjectId: string;
  actDuration: string; actCategory: string; actOutcome: string; actEnergy: string;
}

export default function DataEntry() {
  const [goals, setGoals] = useState<Goal[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [activities, setActivities] = useState<Activity[]>([]);
  const [activeTab, setActiveTab] = useState<'goals' | 'projects' | 'tasks' | 'activities'>('goals');
  const [saving, setSaving] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');

  const [form, setForm] = useState<FormState>({
    goalTitle: '', goalDesc: '', goalImportance: 'high', goalDeadline: '',
    projectTitle: '', projectDesc: '', projectDeadline: '', projectPriority: 'high', selectedGoalId: '',
    taskTitle: '', taskDesc: '', taskEstimate: '', taskPriority: '3', taskDeadline: '', taskScheduled: '', selectedProjectId: '',
    actDuration: '', actCategory: 'deep_work', actOutcome: '', actEnergy: '3',
  });

  const setF = (key: keyof FormState, val: string) => setForm(p => ({ ...p, [key]: val }));

  const showSuccess = (msg: string) => {
    setSuccessMsg(msg);
    setTimeout(() => setSuccessMsg(''), 3000);
  };

  const load = async () => {
    const [g, p, t, a] = await Promise.all([
      api.getGoals(), api.getProjects(), api.getTasks(), api.getActivities()
    ]);
    setGoals(g); setProjects(p); setTasks(t); setActivities(a.slice(0, 10));
  };

  useEffect(() => { load(); }, []);

  const saveGoal = async () => {
    if (!form.goalTitle) return;
    setSaving(true);
    await api.createGoal({ title: form.goalTitle, description: form.goalDesc, importance: form.goalImportance, deadline: form.goalDeadline || undefined });
    await load();
    setF('goalTitle', ''); setF('goalDesc', ''); setF('goalDeadline', '');
    showSuccess('Goal created ✓');
    setSaving(false);
  };

  const saveProject = async () => {
    if (!form.projectTitle || !form.selectedGoalId) return;
    setSaving(true);
    await api.createProject(form.selectedGoalId, { title: form.projectTitle, description: form.projectDesc, priority: form.projectPriority, deadline: form.projectDeadline || undefined });
    await load();
    setF('projectTitle', ''); setF('projectDesc', ''); setF('projectDeadline', '');
    showSuccess('Project created ✓');
    setSaving(false);
  };

  const saveTask = async () => {
    if (!form.taskTitle || !form.selectedProjectId) return;
    setSaving(true);
    await api.createTask(form.selectedProjectId, {
      title: form.taskTitle, description: form.taskDesc,
      estimated_duration: parseFloat(form.taskEstimate) || 1,
      priority: parseInt(form.taskPriority), deadline: form.taskDeadline || undefined,
      scheduled_date: form.taskScheduled || undefined,
    });
    await load();
    setF('taskTitle', ''); setF('taskDesc', ''); setF('taskEstimate', ''); setF('taskDeadline', ''); setF('taskScheduled', '');
    showSuccess('Task created ✓');
    setSaving(false);
  };

  const saveActivity = async () => {
    if (!form.actDuration) return;
    setSaving(true);
    await api.createActivity({ duration: parseFloat(form.actDuration), category: form.actCategory, outcome: form.actOutcome || undefined, energy_level: parseInt(form.actEnergy) });
    await load();
    setF('actDuration', ''); setF('actOutcome', '');
    showSuccess('Activity logged ✓');
    setSaving(false);
  };

  const completeTask = async (taskId: string) => {
    await api.updateTask(taskId, { status: 'completed', actual_duration: tasks.find(t => t.id === taskId)?.estimated_duration || 1 });
    await load();
  };

  const tabs = [
    { key: 'goals', label: '🎯 Goals', count: goals.filter(g => g.status === 'active').length },
    { key: 'projects', label: '📁 Projects', count: projects.filter(p => p.status === 'active').length },
    { key: 'tasks', label: '✅ Tasks', count: tasks.filter(t => t.status !== 'completed').length },
    { key: 'activities', label: '⚡ Activities', count: activities.length },
  ] as const;

  return (
    <div className="main-content">
      <div className="section-header">
        <div>
          <h1 className="section-title">Data Entry</h1>
          <p className="section-subtitle">Feed your Digital Twin — every entry improves prediction accuracy</p>
        </div>
        {successMsg && (
          <div className="badge badge-green" style={{ fontSize: 13, padding: '6px 14px' }}>{successMsg}</div>
        )}
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: 4, borderBottom: '1px solid var(--border)', paddingBottom: 0 }}>
        {tabs.map(tab => (
          <button key={tab.key}
            className={`nav-item ${activeTab === tab.key ? 'active' : ''}`}
            style={{ borderRadius: 'var(--radius-sm) var(--radius-sm) 0 0', paddingBottom: 10 }}
            onClick={() => setActiveTab(tab.key)}>
            {tab.label}
            {tab.count > 0 && <span className="badge badge-muted" style={{ marginLeft: 6, fontSize: 10 }}>{tab.count}</span>}
          </button>
        ))}
      </div>

      {/* Goals Tab */}
      {activeTab === 'goals' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div className="card">
            <div className="card-header"><span className="card-title">New Goal</span></div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div className="form-group">
                <label className="form-label">Title *</label>
                <input className="form-input" value={form.goalTitle} onChange={e => setF('goalTitle', e.target.value)} placeholder="e.g. Launch product beta" />
              </div>
              <div className="form-group">
                <label className="form-label">Description</label>
                <textarea className="form-textarea" value={form.goalDesc} onChange={e => setF('goalDesc', e.target.value)} placeholder="What does success look like?" />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div className="form-group">
                  <label className="form-label">Importance</label>
                  <select className="form-select" value={form.goalImportance} onChange={e => setF('goalImportance', e.target.value)}>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Deadline</label>
                  <input className="form-input" type="date" value={form.goalDeadline} onChange={e => setF('goalDeadline', e.target.value)} />
                </div>
              </div>
              <button className="btn btn-primary" onClick={saveGoal} disabled={saving || !form.goalTitle}>
                {saving ? <div className="spinner" style={{ width: 14, height: 14, borderTopColor: '#fff' }} /> : '+ Create Goal'}
              </button>
            </div>
          </div>

          <div className="card">
            <div className="card-header"><span className="card-title">Active Goals</span></div>
            {goals.filter(g => g.status === 'active').length === 0 ? (
              <div className="empty-state"><div className="empty-state-icon">🎯</div>No goals yet.</div>
            ) : (
              goals.filter(g => g.status === 'active').map(g => (
                <div className="list-item" key={g.id}>
                  <div className="list-item-icon" style={{ background: 'var(--accent-dim)' }}>🎯</div>
                  <div className="list-item-body">
                    <div className="list-item-title">{g.title}</div>
                    <div className="list-item-meta">{g.importance} importance · {(g.progress * 100).toFixed(0)}% progress</div>
                    <div className="progress-bar-wrap"><div className="progress-bar-fill fill-blue" style={{ width: `${g.progress * 100}%` }} /></div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Projects Tab */}
      {activeTab === 'projects' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div className="card">
            <div className="card-header"><span className="card-title">New Project</span></div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div className="form-group">
                <label className="form-label">Goal *</label>
                <select className="form-select" value={form.selectedGoalId} onChange={e => setF('selectedGoalId', e.target.value)}>
                  <option value="">Select a goal…</option>
                  {goals.filter(g => g.status === 'active').map(g => <option key={g.id} value={g.id}>{g.title}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Title *</label>
                <input className="form-input" value={form.projectTitle} onChange={e => setF('projectTitle', e.target.value)} placeholder="e.g. Backend API development" />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div className="form-group">
                  <label className="form-label">Priority</label>
                  <select className="form-select" value={form.projectPriority} onChange={e => setF('projectPriority', e.target.value)}>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Deadline</label>
                  <input className="form-input" type="date" value={form.projectDeadline} onChange={e => setF('projectDeadline', e.target.value)} />
                </div>
              </div>
              <button className="btn btn-primary" onClick={saveProject} disabled={saving || !form.projectTitle || !form.selectedGoalId}>
                {saving ? <div className="spinner" style={{ width: 14, height: 14, borderTopColor: '#fff' }} /> : '+ Create Project'}
              </button>
            </div>
          </div>

          <div className="card">
            <div className="card-header"><span className="card-title">Active Projects</span></div>
            {projects.filter(p => p.status === 'active').length === 0 ? (
              <div className="empty-state"><div className="empty-state-icon">📁</div>No projects yet.</div>
            ) : (
              projects.filter(p => p.status === 'active').map(p => (
                <div className="list-item" key={p.id}>
                  <div className="list-item-icon" style={{ background: 'var(--purple-dim)' }}>📁</div>
                  <div className="list-item-body">
                    <div className="list-item-title">{p.title}</div>
                    <div className="list-item-meta">{p.priority} priority{p.deadline ? ` · Due ${new Date(p.deadline).toLocaleDateString()}` : ''}</div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Tasks Tab */}
      {activeTab === 'tasks' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div className="card">
            <div className="card-header"><span className="card-title">New Task</span></div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div className="form-group">
                <label className="form-label">Project *</label>
                <select className="form-select" value={form.selectedProjectId} onChange={e => setF('selectedProjectId', e.target.value)}>
                  <option value="">Select a project…</option>
                  {projects.filter(p => p.status === 'active').map(p => <option key={p.id} value={p.id}>{p.title}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Title *</label>
                <input className="form-input" value={form.taskTitle} onChange={e => setF('taskTitle', e.target.value)} placeholder="e.g. Write unit tests" />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
                <div className="form-group">
                  <label className="form-label">Estimate (hrs)</label>
                  <input className="form-input" type="number" min="0.5" step="0.5" value={form.taskEstimate} onChange={e => setF('taskEstimate', e.target.value)} placeholder="2.0" />
                </div>
                <div className="form-group">
                  <label className="form-label">Priority</label>
                  <select className="form-select" value={form.taskPriority} onChange={e => setF('taskPriority', e.target.value)}>
                    <option value="3">High</option>
                    <option value="2">Medium</option>
                    <option value="1">Low</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Schedule Date</label>
                  <input className="form-input" type="date" value={form.taskScheduled} onChange={e => setF('taskScheduled', e.target.value)} />
                </div>
              </div>
              <button className="btn btn-primary" onClick={saveTask} disabled={saving || !form.taskTitle || !form.selectedProjectId}>
                {saving ? <div className="spinner" style={{ width: 14, height: 14, borderTopColor: '#fff' }} /> : '+ Create Task'}
              </button>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <span className="card-title">Active Tasks</span>
              <span className="badge badge-muted">{tasks.filter(t => t.status !== 'completed').length}</span>
            </div>
            {tasks.filter(t => t.status !== 'completed').length === 0 ? (
              <div className="empty-state"><div className="empty-state-icon">✅</div>All tasks complete!</div>
            ) : (
              tasks.filter(t => t.status !== 'completed').slice(0, 8).map(t => (
                <div className="list-item" key={t.id}>
                  <div className="list-item-icon" style={{ background: t.priority === 3 ? 'var(--red-dim)' : 'var(--accent-dim)' }}>
                    {t.priority === 3 ? '🔴' : t.priority === 2 ? '🟡' : '🟢'}
                  </div>
                  <div className="list-item-body">
                    <div className="list-item-title">{t.title}</div>
                    <div className="list-item-meta">{t.estimated_duration}h est{t.scheduled_date ? ` · Scheduled ${new Date(t.scheduled_date).toLocaleDateString()}` : ''}</div>
                  </div>
                  <button className="btn btn-ghost" style={{ fontSize: 11, padding: '4px 10px', flexShrink: 0 }}
                    onClick={() => completeTask(t.id)}>
                    ✓ Done
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Activities Tab */}
      {activeTab === 'activities' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div className="card">
            <div className="card-header"><span className="card-title">Log Activity</span></div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div className="form-group">
                  <label className="form-label">Category</label>
                  <select className="form-select" value={form.actCategory} onChange={e => setF('actCategory', e.target.value)}>
                    <option value="deep_work">Deep Work</option>
                    <option value="meeting">Meeting</option>
                    <option value="administrative">Administrative</option>
                    <option value="health">Health</option>
                    <option value="leisure">Leisure</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Duration (hrs) *</label>
                  <input className="form-input" type="number" min="0.25" step="0.25" value={form.actDuration} onChange={e => setF('actDuration', e.target.value)} placeholder="1.5" />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Energy Level (1-5)</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  {[1, 2, 3, 4, 5].map(n => (
                    <button key={n} onClick={() => setF('actEnergy', n.toString())}
                      style={{
                        flex: 1, padding: '8px', borderRadius: 'var(--radius-sm)', border: 'none', cursor: 'pointer',
                        background: form.actEnergy === n.toString() ? 'var(--accent)' : 'rgba(255,255,255,0.05)',
                        color: form.actEnergy === n.toString() ? '#fff' : 'var(--text-muted)', fontWeight: 600, fontSize: 14,
                      }}>{n}</button>
                  ))}
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Outcome / Notes</label>
                <textarea className="form-textarea" value={form.actOutcome} onChange={e => setF('actOutcome', e.target.value)} placeholder="What did you accomplish?" style={{ minHeight: 60 }} />
              </div>
              <button className="btn btn-primary" onClick={saveActivity} disabled={saving || !form.actDuration}>
                {saving ? <div className="spinner" style={{ width: 14, height: 14, borderTopColor: '#fff' }} /> : '⚡ Log Activity'}
              </button>
            </div>
          </div>

          <div className="card">
            <div className="card-header"><span className="card-title">Recent Activities</span></div>
            {activities.length === 0 ? (
              <div className="empty-state"><div className="empty-state-icon">⚡</div>No activities logged yet.</div>
            ) : (
              activities.map(a => {
                const catIcons: Record<string, string> = { deep_work: '💻', meeting: '🤝', administrative: '📋', health: '🏃', leisure: '🎮' };
                return (
                  <div className="list-item" key={a.id}>
                    <div className="list-item-icon" style={{ background: 'rgba(255,255,255,0.05)' }}>
                      {catIcons[a.category] || '⚡'}
                    </div>
                    <div className="list-item-body">
                      <div className="list-item-title">{a.category.replace('_', ' ')}</div>
                      <div className="list-item-meta">
                        {a.duration}h · {new Date(a.timestamp).toLocaleString()}
                        {a.energy_level && ` · Energy ${a.energy_level}/5`}
                      </div>
                      {a.outcome && <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>{a.outcome}</div>}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
