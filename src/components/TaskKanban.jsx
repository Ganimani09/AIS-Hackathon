import { useState, useEffect } from 'react';
import axios from 'axios';
import { Kanban, GripVertical, Plus } from 'lucide-react';

export default function TaskKanban() {
  const [tasks, setTasks] = useState([]);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    try {
      const res = await axios.get('/api/tasks');
      setTasks(res.data.tasks || []);
    } catch (err) {
      console.error(err);
    }
  };

  const roleColors = {
    worker: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
    zavhoz: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
    teacher: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    psychologist: 'bg-pink-500/20 text-pink-400 border-pink-500/30'
  };

  const columns = ['new', 'in_progress', 'done'];
  const columnConfig = { 
    new: { label: 'Новые', color: 'bg-blue-500/10 text-blue-500 border-blue-500/20' },
    in_progress: { label: 'В работе', color: 'bg-amber-500/10 text-amber-500 border-amber-500/20' },
    done: { label: 'Готово', color: 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20' }
  };

  return (
    <div className="glass-panel min-h-[500px] flex flex-col h-full">
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-blue-500/10 text-blue-500">
            <Kanban className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-xl font-bold">Органайзер задач</h3>
            <p className="text-xs text-slate-500 font-medium tracking-wide">Канбан-доска планирования</p>
          </div>
        </div>
        <button className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-blue-600 hover:text-white transition-all">
          <Plus className="w-5 h-5" />
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 flex-1 h-full">
        {columns.map(col => (
          <div key={col} className="flex flex-col h-full min-h-[400px]">
            <div className={`flex items-center justify-between px-3 py-2 rounded-t-xl border-t border-x ${columnConfig[col].color}`}>
              <span className="text-xs font-black uppercase tracking-widest">{columnConfig[col].label}</span>
              <span className="text-xs font-bold opacity-60">
                {tasks.filter(t => t.status === col).length}
              </span>
            </div>
            
            <div className="flex-1 p-3 bg-black/20 border-x border-b border-white/5 rounded-b-xl space-y-3 overflow-y-auto max-h-[500px]">
              {tasks.filter(t => t.status === col).length === 0 ? (
                <div className="py-12 flex flex-col items-center justify-center opacity-20">
                   <Kanban className="w-12 h-12 mb-2" />
                   <span className="text-xs font-bold">Задач нет</span>
                </div>
              ) : (
                tasks.filter(t => t.status === col).map(task => (
                  <div key={task.id} className="group p-4 rounded-xl bg-slate-900/60 border border-white/5 hover:border-blue-500/30 hover:bg-slate-900 transition-all cursor-grab active:cursor-grabbing shadow-lg shadow-black/20">
                    <div className="flex items-start gap-3">
                      <GripVertical className="w-4 h-4 text-slate-700 mt-0.5 group-hover:text-blue-500 transition-colors shrink-0" />
                      <div className="flex-1">
                        <div className="flex items-center justify-between gap-2 mb-2">
                           <span className="text-[9px] font-black text-blue-400 uppercase tracking-tighter">{task.title}</span>
                           <span className={`px-2 py-0.5 rounded text-[8px] font-black uppercase border ${roleColors[task.role_required] || 'bg-slate-800 text-slate-400'}`}>
                             {task.role_required || 'all'}
                           </span>
                        </div>
                        <h4 className="text-sm font-bold text-slate-200 group-hover:text-white transition-colors leading-tight">
                          {task.description}
                        </h4>
                        <div className="mt-4 flex items-center justify-between">
                           <div className="flex items-center gap-2">
                              <div className="w-5 h-5 rounded-full bg-slate-800 border border-slate-950 flex items-center justify-center text-[8px] font-bold text-slate-500">
                                {task.assigned_to ? 'ID' : '?'}
                              </div>
                              <span className="text-[9px] text-slate-500 font-bold">
                                {task.assigned_to ? `Назначен: #${task.assigned_to}` : 'Ожидает назначения'}
                              </span>
                           </div>
                           <span className="text-[10px] font-bold text-slate-600">ID: #{task.id}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
