import { useState, useRef, useEffect } from 'react';
import { Send, Trash2, Bot, User, FileText, Upload as UploadIcon } from 'lucide-react';
import { sendMessage, getChatHistory, clearChatHistory } from '../api';
import FileUpload from './FileUpload';

export default function ChatWindow({ assistant }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    if (assistant?.id) loadHistory();
  }, [assistant?.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const loadHistory = async () => {
    setHistoryLoading(true);
    try {
      const history = await getChatHistory(assistant.id);
      setMessages(history.map((m) => ({
        role: m.role, content: m.content,
        sources: m.sources ? (() => { try { return JSON.parse(m.sources); } catch { return []; } })() : [],
        timestamp: m.timestamp,
      })));
    } catch (err) { console.error('Error loading history:', err); }
    finally { setHistoryLoading(false); }
  };

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMsg, sources: [] }]);
    setLoading(true);
    try {
      const res = await sendMessage(assistant.id, userMsg);
      setMessages((prev) => [...prev, { role: 'bot', content: res.answer, sources: res.sources || [] }]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'bot', content: `Error: ${err.message}`, sources: [] }]);
    } finally { setLoading(false); }
  };

  const handleClear = async () => {
    if (!confirm('¿Eliminar todo el historial de este chat?')) return;
    try { await clearChatHistory(assistant.id); setMessages([]); }
    catch (err) { alert(err.message); }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  };

  if (!assistant) {
    return (
      <div className="flex-1 flex items-center justify-center bg-surface-950">
        <div className="text-center animate-fade-in">
          <div className="w-20 h-20 rounded-2xl bg-surface-900 flex items-center justify-center mx-auto mb-4">
            <Bot size={36} className="text-surface-700" />
          </div>
          <h2 className="text-xl font-semibold text-surface-200 mb-2">Selecciona un Asistente</h2>
          <p className="text-sm text-surface-700 max-w-sm">Elige un asistente del panel lateral o crea uno nuevo para comenzar.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col bg-surface-950 h-screen">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-surface-800/60 glass">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center">
            <Bot size={20} className="text-white" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-surface-50">{assistant.name}</h2>
            {assistant.description && <p className="text-xs text-surface-700">{assistant.description}</p>}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setShowUpload(!showUpload)} className={`p-2.5 rounded-xl transition-all cursor-pointer ${showUpload ? 'bg-primary-600/20 text-primary-400' : 'hover:bg-surface-800 text-surface-700 hover:text-surface-200'}`} title="Subir documentos">
            <UploadIcon size={18} />
          </button>
          <button onClick={handleClear} className="p-2.5 rounded-xl hover:bg-surface-800 text-surface-700 hover:text-danger transition-all cursor-pointer" title="Limpiar historial">
            <Trash2 size={18} />
          </button>
        </div>
      </div>

      {/* Upload Panel */}
      {showUpload && (
        <div className="px-6 py-4 border-b border-surface-800/60 animate-fade-in">
          <FileUpload assistantId={assistant.id} onUploadComplete={() => {
            setTimeout(() => setShowUpload(false), 3000);
          }} />
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {historyLoading ? (
          <div className="space-y-4 pt-8">{[1,2,3].map((i) => (<div key={i} className="h-16 rounded-xl bg-surface-900 animate-pulse" />))}</div>
        ) : messages.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center animate-fade-in">
              <p className="text-surface-700 text-sm">Sube documentos y comienza a preguntar.</p>
            </div>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div key={idx} className={`flex gap-3 animate-fade-in ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {msg.role === 'bot' && (
                <div className="w-8 h-8 rounded-lg bg-primary-600/20 flex items-center justify-center shrink-0 mt-1">
                  <Bot size={16} className="text-primary-400" />
                </div>
              )}
              <div className={`max-w-[70%] ${msg.role === 'user' ? 'order-1' : ''}`}>
                <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${
                  msg.role === 'user'
                    ? 'bg-primary-600 text-white rounded-br-md'
                    : 'bg-surface-900 text-surface-100 border border-surface-800/60 rounded-bl-md'
                }`}>
                  {msg.content}
                </div>
                {msg.role === 'bot' && msg.sources?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {msg.sources.map((src, i) => (
                      <span key={i} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-surface-850 text-[11px] text-surface-700 border border-surface-800/50">
                        <FileText size={10} /> {src}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-lg bg-accent/20 flex items-center justify-center shrink-0 mt-1">
                  <User size={16} className="text-accent" />
                </div>
              )}
            </div>
          ))
        )}

        {loading && (
          <div className="flex gap-3 animate-fade-in">
            <div className="w-8 h-8 rounded-lg bg-primary-600/20 flex items-center justify-center shrink-0">
              <Bot size={16} className="text-primary-400" />
            </div>
            <div className="px-4 py-3 rounded-2xl rounded-bl-md bg-surface-900 border border-surface-800/60">
              <div className="flex gap-1.5"><span className="typing-dot" /><span className="typing-dot" /><span className="typing-dot" /></div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="px-6 py-4 border-t border-surface-800/60">
        <div className="flex items-end gap-3">
          <textarea
            value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={handleKeyDown}
            placeholder="Escribe tu pregunta..." rows={1}
            className="flex-1 px-4 py-3 rounded-xl bg-surface-900 border border-surface-800 text-surface-50 placeholder-surface-700 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary-500/50 focus:border-primary-500 transition-all"
            style={{ maxHeight: '120px', minHeight: '44px' }}
          />
          <button onClick={handleSend} disabled={!input.trim() || loading}
            className="p-3 rounded-xl bg-primary-600 hover:bg-primary-500 text-white transition-all shadow-md shadow-primary-600/20 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer active:scale-95">
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
