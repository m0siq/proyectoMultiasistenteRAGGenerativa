import { useState, useRef } from 'react';
import { Upload, FileText, CheckCircle2, Loader2, AlertCircle } from 'lucide-react';
import { uploadDocuments } from '../api';

export default function FileUpload({ assistantId, onUploadComplete }) {
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  const handleFiles = async (files) => {
    if (!files.length) return;
    setUploading(true); setError(null); setResult(null);
    try {
      const res = await uploadDocuments(assistantId, files);
      setResult(res);
      onUploadComplete?.();
    } catch (err) { setError(err.message); }
    finally { setUploading(false); }
  };

  const onDrop = (e) => { e.preventDefault(); setDragOver(false); handleFiles(e.dataTransfer.files); };
  const onDragOver = (e) => { e.preventDefault(); setDragOver(true); };
  const onDragLeave = () => setDragOver(false);

  return (
    <div className="space-y-3">
      <div
        onClick={() => inputRef.current?.click()}
        onDrop={onDrop} onDragOver={onDragOver} onDragLeave={onDragLeave}
        className={`relative border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all duration-200 ${
          dragOver ? 'border-primary-400 bg-primary-500/10' : 'border-surface-800 hover:border-surface-700 hover:bg-surface-850'
        }`}
      >
        <input ref={inputRef} type="file" accept=".pdf,.txt" multiple onChange={(e) => handleFiles(e.target.files)} className="hidden" />
        {uploading ? (
          <div className="flex flex-col items-center gap-2">
            <Loader2 size={28} className="text-primary-400 animate-spin" />
            <p className="text-sm text-surface-200">Procesando documentos...</p>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2">
            <Upload size={28} className="text-surface-700" />
            <p className="text-sm text-surface-200">Arrastra archivos aquí o haz clic</p>
            <p className="text-xs text-surface-700">PDF, TXT • Se vectorizarán automáticamente</p>
          </div>
        )}
      </div>

      {result && (
        <div className="flex items-start gap-2 p-3 rounded-xl bg-accent/10 border border-accent/20 animate-fade-in">
          <CheckCircle2 size={16} className="text-accent mt-0.5 shrink-0" />
          <div className="text-xs">
            <p className="text-accent font-medium">{result.message}</p>
            <p className="text-surface-200 mt-1">{result.total_chunks} chunks creados de: {result.files_processed.join(', ')}</p>
          </div>
        </div>
      )}

      {error && (
        <div className="flex items-start gap-2 p-3 rounded-xl bg-danger/10 border border-danger/20 animate-fade-in">
          <AlertCircle size={16} className="text-danger mt-0.5 shrink-0" />
          <p className="text-xs text-danger">{error}</p>
        </div>
      )}
    </div>
  );
}
