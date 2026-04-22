import { useState } from 'react';
import { Plus, Bot, Trash2, ChevronRight, Sparkles } from 'lucide-react';

export default function Sidebar({
  assistants,
  selectedId,
  onSelect,
  onCreateNew,
  onDelete,
  loading,
}) {
  const [hoveredId, setHoveredId] = useState(null);

  return (
    <aside className="w-80 h-screen flex flex-col bg-surface-900 border-r border-surface-800/60">
      {/* Header */}
      <div className="p-5 border-b border-surface-800/60">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-500 to-accent flex items-center justify-center shadow-lg shadow-primary-500/20">
            <Sparkles size={18} className="text-white" />
          </div>
          <div>
            <h1 className="text-base font-semibold text-surface-50 tracking-tight">
              RAG Assistants
            </h1>
            <p className="text-xs text-surface-700 font-medium">
              Multi-Agente IA
            </p>
          </div>
        </div>
      </div>

      {/* New Assistant Button */}
      <div className="px-3 pt-4 pb-2">
        <button
          onClick={onCreateNew}
          className="w-full flex items-center gap-2.5 px-4 py-2.5 rounded-xl
                     bg-primary-600 hover:bg-primary-500 text-white text-sm font-medium
                     transition-all duration-200 shadow-md shadow-primary-600/20
                     hover:shadow-lg hover:shadow-primary-500/30 active:scale-[0.98]
                     cursor-pointer"
        >
          <Plus size={18} strokeWidth={2.5} />
          Nuevo Asistente
        </button>
      </div>

      {/* Assistants List */}
      <div className="flex-1 overflow-y-auto px-3 py-2 space-y-1">
        {loading ? (
          <div className="space-y-2 pt-2">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-14 rounded-xl bg-surface-850 animate-pulse"
              />
            ))}
          </div>
        ) : assistants.length === 0 ? (
          <div className="text-center py-12 px-4">
            <Bot size={40} className="mx-auto text-surface-700 mb-3" />
            <p className="text-sm text-surface-700 font-medium">
              Sin asistentes
            </p>
            <p className="text-xs text-surface-700/60 mt-1">
              Crea tu primer asistente RAG
            </p>
          </div>
        ) : (
          assistants.map((a, idx) => (
            <div
              key={a.id}
              onClick={() => onSelect(a.id)}
              onMouseEnter={() => setHoveredId(a.id)}
              onMouseLeave={() => setHoveredId(null)}
              className={`
                group flex items-center gap-3 px-3 py-3 rounded-xl cursor-pointer
                transition-all duration-200 animate-slide-in
                ${
                  selectedId === a.id
                    ? 'bg-primary-600/15 border border-primary-500/30 shadow-sm'
                    : 'hover:bg-surface-850 border border-transparent'
                }
              `}
              style={{ animationDelay: `${idx * 40}ms` }}
            >
              <div
                className={`
                  w-9 h-9 rounded-lg flex items-center justify-center shrink-0
                  transition-colors duration-200
                  ${
                    selectedId === a.id
                      ? 'bg-primary-500/20 text-primary-400'
                      : 'bg-surface-800 text-surface-700 group-hover:text-surface-200'
                  }
                `}
              >
                <Bot size={18} />
              </div>

              <div className="flex-1 min-w-0">
                <p
                  className={`text-sm font-medium truncate transition-colors ${
                    selectedId === a.id ? 'text-primary-300' : 'text-surface-200'
                  }`}
                >
                  {a.name}
                </p>
                {a.description && (
                  <p className="text-xs text-surface-700 truncate mt-0.5">
                    {a.description}
                  </p>
                )}
              </div>

              {hoveredId === a.id && selectedId !== a.id && (
                <ChevronRight size={14} className="text-surface-700 shrink-0" />
              )}

              {hoveredId === a.id && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(a.id);
                  }}
                  className="p-1.5 rounded-lg hover:bg-danger/15 text-surface-700
                             hover:text-danger transition-all duration-150 shrink-0 cursor-pointer"
                  title="Eliminar asistente"
                >
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          ))
        )}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-surface-800/60">
        <p className="text-[11px] text-surface-700/50 text-center">
          Powered by GPT-4o-mini + ChromaDB
        </p>
      </div>
    </aside>
  );
}
