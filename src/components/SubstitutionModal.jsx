import { useState } from 'react';
import axios from 'axios';
import { UserPlus, X, Send, Cpu, CheckCircle } from 'lucide-react';

export default function SubstitutionModal({ onClose }) {
  const [teacherName, setTeacherName] = useState('');
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(false);

  const submitAbsence = async () => {
    if (!teacherName.trim()) return;
    setLoading(true);
    setStatus('Запуск Google OR-Tools Solver...');
    try {
      await axios.post('/api/substitution/teacher-absent', { teacher_name: teacherName });
      setStatus('Оптимальное решение найдено и отправлено на утверждение (L2).');
      setTimeout(onClose, 2000);
    } catch (err) {
      setStatus('Ошибка при вызове движка оптимизации OR-Tools.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center z-[100] p-4">
      <div className="glass-panel w-full max-w-md bg-slate-900 border-white/10 shadow-2xl animate-fade-in">
        <div className="flex items-center justify-between mb-8 pb-4 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-orange-500/10 text-orange-500">
               <UserPlus className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-xl font-bold font-sans">Регистрация отсутствия</h2>
              <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Advanced L2 Checkpoint</p>
            </div>
          </div>
          <button 
            className="p-1.5 rounded-lg hover:bg-white/5 text-slate-500 hover:text-white transition-all" 
            onClick={onClose}
          > 
            <X className="w-6 h-6" /> 
          </button>
        </div>

        <div className="space-y-6">
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-400 uppercase tracking-wider">ФИО Преподавателя</label>
            <input 
              type="text" 
              value={teacherName}
              onChange={(e) => setTeacherName(e.target.value)}
              placeholder="Укажите фамилию и инициалы..."
              className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm text-white placeholder:text-slate-700 focus:outline-none focus:ring-2 focus:ring-orange-500/50 transition-all font-medium"
            />
          </div>

          <div className="p-4 rounded-xl bg-blue-500/5 border border-blue-500/10 flex items-start gap-3">
             <Cpu className="w-4 h-4 text-blue-500 mt-0.5 shrink-0" />
             <p className="text-[11px] leading-relaxed text-slate-400">
               Система использует <b className="text-blue-400">Google OR-Tools</b> для подбора оптимальной замены с учетом нагрузки, квалификации и текущего расписания.
             </p>
          </div>

          <button 
            disabled={loading || !teacherName.trim()}
            className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-orange-600 text-white font-bold transition-all hover:bg-orange-500 hover:shadow-lg hover:shadow-orange-900/20 active:scale-95 disabled:opacity-50 disabled:hover:scale-100 disabled:hover:bg-orange-600 disabled:active:scale-100" 
            onClick={submitAbsence}
          >
            {loading ? <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div> : <Send className="w-4 h-4" />}
            Отправить Агенту (L2)
          </button>
          
          {status && (
            <div className="flex items-center justify-center gap-2 animate-fade-in">
              <CheckCircle className="w-4 h-4 text-emerald-500" />
              <p className="text-sm font-bold text-emerald-500 text-center">{status}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
