import { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatWindow from './components/ChatWindow';
import CreateAssistantModal from './components/CreateAssistantModal';
import { listAssistants, createAssistant, deleteAssistant } from './api';

export default function App() {
  const [assistants, setAssistants] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => { fetchAssistants(); }, []);

  const fetchAssistants = async () => {
    setLoading(true);
    try {
      const data = await listAssistants();
      setAssistants(data);
    } catch (err) { console.error('Error fetching assistants:', err); }
    finally { setLoading(false); }
  };

  const handleCreate = async (data) => {
    const created = await createAssistant(data);
    setAssistants((prev) => [created, ...prev]);
    setSelectedId(created.id);
  };

  const handleDelete = async (id) => {
    if (!confirm('¿Eliminar este asistente y todos sus documentos?')) return;
    try {
      await deleteAssistant(id);
      setAssistants((prev) => prev.filter((a) => a.id !== id));
      if (selectedId === id) setSelectedId(null);
    } catch (err) { alert(err.message); }
  };

  const selectedAssistant = assistants.find((a) => a.id === selectedId) || null;

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar
        assistants={assistants}
        selectedId={selectedId}
        onSelect={setSelectedId}
        onCreateNew={() => setShowModal(true)}
        onDelete={handleDelete}
        loading={loading}
      />
      <ChatWindow assistant={selectedAssistant} />
      <CreateAssistantModal
        open={showModal}
        onClose={() => setShowModal(false)}
        onCreate={handleCreate}
      />
    </div>
  );
}
