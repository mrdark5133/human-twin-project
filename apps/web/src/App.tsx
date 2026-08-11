import { useState } from 'react';
import Dashboard from './pages/Dashboard';
import DataEntry from './pages/DataEntry';
import Simulate from './pages/Simulate';
import Chat from './pages/Chat';
import './index.css';

export default function App() {
  const [activeTab, setActiveTab] = useState<'dashboard' | 'entry' | 'simulate' | 'chat'>('dashboard');

  return (
    <div className="app-container">
      {/* Header / Navigation Bar */}
      <header className="app-header">
        <div className="header-brand" onClick={() => setActiveTab('dashboard')} style={{ cursor: 'pointer' }}>
          <div className="brand-logo">🔮</div>
          <div>
            <div className="brand-title">DIGITAL TWIN</div>
            <div className="brand-subtitle">Predictive Life & Commitment Engine</div>
          </div>
        </div>

        <nav className="nav-tabs">
          <button
            className={`nav-tab ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            📊 Dashboard
          </button>
          <button
            className={`nav-tab ${activeTab === 'entry' ? 'active' : ''}`}
            onClick={() => setActiveTab('entry')}
          >
            📝 Data Entry
          </button>
          <button
            className={`nav-tab ${activeTab === 'simulate' ? 'active' : ''}`}
            onClick={() => setActiveTab('simulate')}
          >
            🔬 What-If Simulation
          </button>
          <button
            className={`nav-tab ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
          >
            💬 Ask Your Twin
          </button>
        </nav>
      </header>

      {/* Main Content Area */}
      <main className="content-container">
        {activeTab === 'dashboard' && <Dashboard />}
        {activeTab === 'entry' && <DataEntry />}
        {activeTab === 'simulate' && <Simulate />}
        {activeTab === 'chat' && <Chat />}
      </main>
    </div>
  );
}
