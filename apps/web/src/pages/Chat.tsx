import { useState, useRef, useEffect } from 'react';
import { api, type ChatResponse } from '../api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  structured?: ChatResponse;
  timestamp: Date;
}

const SUGGESTED_QUESTIONS = [
  "How am I doing?",
  "What's likely to go wrong this week?",
  "Why am I falling behind?",
  "What should I change?",
  "What are my highest priority actions?",
];

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: '',
      structured: {
        response: "Hello. I'm your Digital Twin intelligence layer. I have full access to your goals, projects, tasks, workload data, and predictive models. Ask me anything about your current situation.",
        fact: "Your twin state has been loaded with all goals, projects, tasks, and recent activities.",
        inference: "N/A",
        prediction: "N/A",
        recommendation: "Try asking 'How am I doing?' for a comprehensive current-state briefing.",
        simulation: "N/A",
      },
      timestamp: new Date(),
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [energyLevel, setEnergyLevel] = useState<number | undefined>(undefined);
  const [showBriefLoading, setShowBriefLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async (text?: string) => {
    const msg = (text || input).trim();
    if (!msg || loading) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: msg,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const response = await api.chat(msg, energyLevel);
      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.response,
        structured: response,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (e) {
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Error: ${e instanceof Error ? e.message : 'Failed to contact the twin intelligence layer.'}`,
        timestamp: new Date(),
      }]);
    } finally {
      setLoading(false);
    }
  };

  const getLifeBrief = async () => {
    setShowBriefLoading(true);
    try {
      const brief = await api.getLifeBrief();
      const briefMsg: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: brief.response,
        structured: brief,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, {
        id: (Date.now() - 1).toString(),
        role: 'user',
        content: '📋 Generate Life Brief',
        timestamp: new Date(),
      }, briefMsg]);
    } finally {
      setShowBriefLoading(false);
    }
  };

  return (
    <div className="main-content" style={{ height: 'calc(100vh - 60px)', paddingBottom: 0 }}>
      <div className="section-header" style={{ paddingBottom: 16, borderBottom: '1px solid var(--border)' }}>
        <div>
          <h1 className="section-title">Ask Your Twin</h1>
          <p className="section-subtitle">Grounded in your real goals, tasks, and predictive models — not guesswork</p>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Energy:</span>
            {[1, 2, 3, 4, 5].map(n => (
              <button key={n} onClick={() => setEnergyLevel(prev => prev === n ? undefined : n)}
                style={{
                  width: 26, height: 26, borderRadius: '50%', border: 'none', cursor: 'pointer',
                  background: energyLevel === n ? 'var(--accent)' : 'rgba(255,255,255,0.06)',
                  color: energyLevel === n ? '#fff' : 'var(--text-muted)', fontSize: 12, fontWeight: 600,
                }}>{n}</button>
            ))}
          </div>
          <button className="btn btn-ghost" style={{ fontSize: 12 }} onClick={getLifeBrief} disabled={showBriefLoading}>
            {showBriefLoading ? <div className="spinner" /> : '📋 Life Brief'}
          </button>
        </div>
      </div>

      {/* Suggested Questions */}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', padding: '12px 0', borderBottom: '1px solid var(--border)' }}>
        {SUGGESTED_QUESTIONS.map(q => (
          <button key={q} className="btn btn-ghost" style={{ fontSize: 12, padding: '5px 12px' }}
            onClick={() => sendMessage(q)} disabled={loading}>
            {q}
          </button>
        ))}
      </div>

      {/* Messages */}
      <div className="chat-messages" style={{ flex: 1, padding: '16px 0' }}>
        {messages.map(msg => (
          <div key={msg.id} className={`chat-bubble ${msg.role}`}>
            {msg.role === 'assistant' && (
              <div className="twin-response-label">🔮 Digital Twin</div>
            )}

            <div style={{ lineHeight: 1.7 }}>{msg.content || msg.structured?.response}</div>

            {/* Structured breakdown */}
            {msg.structured && msg.role === 'assistant' && (
              <>
                {msg.structured.fact && msg.structured.fact !== 'N/A' && msg.structured.fact !== 'No state data analyzed.' && (
                  <div className="response-section">
                    <div className="response-section-label label-fact">▸ FACT</div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{msg.structured.fact}</div>
                  </div>
                )}
                {msg.structured.inference && msg.structured.inference !== 'N/A' && msg.structured.inference !== 'No inference made.' && (
                  <div className="response-section">
                    <div className="response-section-label label-inference">▸ INFERENCE</div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{msg.structured.inference}</div>
                  </div>
                )}
                {msg.structured.prediction && msg.structured.prediction !== 'N/A' && msg.structured.prediction !== 'No risk scores found.' && (
                  <div className="response-section">
                    <div className="response-section-label label-prediction">▸ PREDICTION</div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{msg.structured.prediction}</div>
                  </div>
                )}
                {msg.structured.recommendation && msg.structured.recommendation !== 'N/A' && msg.structured.recommendation !== 'No recommendations generated.' && (
                  <div className="response-section">
                    <div className="response-section-label label-recommendation">▸ RECOMMENDATION</div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{msg.structured.recommendation}</div>
                  </div>
                )}
                {msg.structured.simulation && msg.structured.simulation !== 'N/A' && (
                  <div className="response-section">
                    <div className="response-section-label label-simulation">▸ SIMULATION</div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{msg.structured.simulation}</div>
                  </div>
                )}
              </>
            )}

            <div style={{ marginTop: 8, fontSize: 11, color: 'var(--text-muted)', opacity: 0.6 }}>
              {msg.timestamp.toLocaleTimeString()}
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-bubble assistant">
            <div className="twin-response-label">🔮 Digital Twin</div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, color: 'var(--text-secondary)', fontSize: 13 }}>
              <div className="spinner" />
              Querying twin state and running models…
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="chat-input-row">
        <input
          className="chat-input"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
          placeholder="Ask your digital twin anything…"
          disabled={loading}
          autoFocus
        />
        <button className="btn btn-primary" onClick={() => sendMessage()} disabled={loading || !input.trim()}>
          {loading ? <div className="spinner" style={{ width: 16, height: 16, borderTopColor: '#fff' }} /> : 'Ask'}
        </button>
      </div>
    </div>
  );
}
