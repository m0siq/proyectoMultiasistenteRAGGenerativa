import { useState } from 'react';
import { X, Sparkles } from 'lucide-react';

export default function CreateAssistantModal({ open, onClose, onCreate }) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [systemPrompt, setSystemPrompt] = useState('');
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    setLoading(true);
    try {
      await onCreate({ name: name.trim(), description: description.trim(), system_prompt: systemPrompt.trim() });
      setName(''); setDescription(''); setSystemPrompt('');
      onClose();
    } catch (err) { alert(err.message); }
    finally { setLoading(false); }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center animate-fade-in">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className="relative w-full max-w-lg mx-4 glass rounded-2xl shadow-2xl animate-fade-in">
        <div className="flex items-center justify-between p-6 pb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-accent flex items-center justify-center">
              <Sparkles size={20} className="text-white" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-surface-50">Nuevo Asistente</h2>
              <p className="text-xs text-surface-700">Configura tu asistente RAG personalizado</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-surface-800 text-surface-700 hover:text-surface-200 transition-colors cursor-pointer">
            <X size={18} />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="px-6 pb-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-surface-200 mb-1.5">Nombre *</label>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="Ej: Asistente de RRHH" required
              className="w-full px-4 py-2.5 rounded-xl bg-surface-900 border border-surface-800 text-surface-50 placeholder-surface-700 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/50 focus:border-primary-500 transition-all" />
          </div>
          <div>
            <label className="block text-sm font-medium text-surface-200 mb-1.5">Descripción</label>
            <input type="text" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Ej: Responde preguntas sobre políticas internas"
              className="w-full px-4 py-2.5 rounded-xl bg-surface-900 border border-surface-800 text-surface-50 placeholder-surface-700 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/50 focus:border-primary-500 transition-all" />
          </div>
          <div>
            <label className="block text-sm font-medium text-surface-200 mb-1.5">System Prompt</label>
            <textarea value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} placeholder="Ej: Eres un experto en recursos humanos..." rows={4}
              className="w-full px-4 py-2.5 rounded-xl bg-surface-900 border border-surface-800 text-surface-50 placeholder-surface-700 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary-500/50 focus:border-primary-500 transition-all" />
            <p className="text-xs text-surface-700 mt-1.5">Instrucciones personalizadas para el comportamiento del asistente.</p>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2.5 rounded-xl text-sm font-medium text-surface-200 hover:bg-surface-800 transition-colors cursor-pointer">Cancelar</button>
            <button type="submit" disabled={loading || !name.trim()}
              className="px-5 py-2.5 rounded-xl text-sm font-medium text-white bg-primary-600 hover:bg-primary-500 transition-all shadow-md shadow-primary-600/20 hover:shadow-lg disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer">
              {loading ? 'Creando...' : 'Crear Asistente'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
