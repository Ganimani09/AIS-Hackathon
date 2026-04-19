import { useState } from 'react';
import AttendanceCard from './components/AttendanceCard';
import ScheduleGrid from './components/ScheduleGrid';
import ApprovalQueue from './components/ApprovalQueue';
import RagChat from './components/RagChat';
import TaskKanban from './components/TaskKanban';
import VoiceTaskInput from './components/VoiceTaskInput';
import SubstitutionModal from './components/SubstitutionModal';
import { LayoutDashboard, Settings, User, Users, Calendar, ClipboardCheck, MessageSquare } from 'lucide-react';

function App() {
  const [showSubModal, setShowSubModal] = useState(false);

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-50 font-sans">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900/80 backdrop-blur-xl border-r border-white/10 p-6 flex flex-col gap-8">
        <div className="flex items-center gap-3 text-blue-500">
          <LayoutDashboard className="w-8 h-8" />
          <h1 className="text-xl font-bold tracking-tight">AI-Завуч</h1>
        </div>
        
        <nav className="flex flex-col gap-2">
          <button className="flex items-center gap-3 px-4 py-2 rounded-lg bg-blue-600 text-white shadow-lg shadow-blue-900/20 transition-all hover:bg-blue-500">
            <LayoutDashboard className="w-5 h-5" />
            <span>Главная</span>
          </button>
          <button 
            onClick={() => setShowSubModal(true)}
            className="flex items-center gap-3 px-4 py-2 rounded-lg text-slate-400 hover:bg-white/5 hover:text-white transition-all text-left"
          >
            <Users className="w-5 h-5" />
            <span>Замены (L2)</span>
          </button>
          <button className="flex items-center gap-3 px-4 py-2 rounded-lg text-slate-400 hover:bg-white/5 hover:text-white transition-all text-left">
            <ClipboardCheck className="w-5 h-5" />
            <span>Инциденты</span>
          </button>
        </nav>

        <div className="mt-auto pt-6 border-t border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-slate-800 flex items-center justify-center text-slate-400">
              <User className="w-6 h-6" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold leading-none">Директор школы</p>
              <p className="text-xs text-slate-500 mt-1">Groq / Llama 3.3</p>
            </div>
            <Settings className="w-4 h-4 text-slate-500 cursor-pointer hover:text-white transition-colors" />
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-8 overflow-y-auto max-h-screen">
        <header className="flex justify-between items-center mb-10 animate-fade-in">
          <div>
            <h2 className="text-3xl font-extrabold tracking-tight">Панель управления</h2>
            <p className="text-slate-400 mt-1">Оптимизация на базе Groq & Whisper API</p>
          </div>
          <div className="flex items-center gap-4">
            <VoiceTaskInput />
            <div className="px-4 py-2 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-sm font-medium flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
              AgentGuard Active
            </div>
          </div>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <div className="lg:col-span-2">
            <ScheduleGrid />
          </div>
          <div className="space-y-6">
            <AttendanceCard />
            <ApprovalQueue />
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <TaskKanban />
          </div>
          <div>
            <RagChat />
          </div>
        </div>
      </main>

      {showSubModal && <SubstitutionModal onClose={() => setShowSubModal(false)} />}
    </div>
  );
}

export default App;
