import { useState, useEffect } from 'react';
import axios from 'axios';
import { Calendar, UserPlus, Clock, Sparkles, LayoutGrid, List } from 'lucide-react';

export default function ScheduleGrid() {
  const [view, setView] = useState('today'); // 'today' or 'weekly'
  const [schedule, setSchedule] = useState([]);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState('');

  const days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
  const slots = [1, 2, 3, 4, 5, 6];

  useEffect(() => {
    fetchSchedule();
  }, [view]);

  const [draggingItem, setDraggingItem] = useState(null);

  const fetchSchedule = () => {
    const endpoint = view === 'today' ? '/api/schedule/today' : '/api/schedule/weekly';
    axios.get(endpoint)
      .then(res => setSchedule(res.data.data))
      .catch(console.error);
  };

  const handleDragStart = (e, item) => {
    setDraggingItem(item);
    e.dataTransfer.setData('text/plain', item.id);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
  };

  const handleDrop = async (e, day, period) => {
    e.preventDefault();
    if (!draggingItem) return;

    try {
      const res = await axios.post('/api/schedule/move', {
        id: draggingItem.id,
        day,
        period
      });
      if (res.data.success) {
        setStatus(`Перенос успешен: ${draggingItem.class_name} на ${day}, слот ${period}`);
        fetchSchedule();
      }
    } catch (err) {
      const msg = err.response?.data?.detail || 'Ошибка при переносе';
      setStatus(`❌ ${msg}`);
    } finally {
      setDraggingItem(null);
      setTimeout(() => setStatus(''), 4000);
    }
  };

  const exportToCSV = () => {
    if (schedule.length === 0) return;
    const headers = ["ID", "Day", "Slot", "Class", "Subject", "Teacher"];
    const rows = schedule.map(r => [r.id, r.day_of_week, r.lesson_number, r.class_name, r.subject, r.teacher_name]);
    let csvContent = "data:text/csv;charset=utf-8," 
      + headers.join(",") + "\n"
      + rows.map(e => e.join(",")).join("\n");
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "schedule_export.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const generateSchedule = async () => {
    setLoading(true);
    setStatus('ИИ-гент OR-Tools оптимизирует нагрузку...');
    try {
      const res = await axios.post('/api/schedule/generate');
      if (res.data.success) {
        setStatus('Расписание сгенерировано!');
        fetchSchedule();
      } else {
        setStatus('Ошибка: Не удалось найти решение.');
      }
    } catch (err) {
      setStatus('Ошибка сервера.');
    } finally {
      setTimeout(() => setStatus(''), 3000);
      setLoading(false);
    }
  };

  return (
    <div className="glass-panel overflow-hidden flex flex-col h-full">
      <div className="flex flex-col md:flex-row items-center justify-between mb-8 gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-blue-500/10 text-blue-500">
            <Calendar className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-xl font-bold">Расписание занятий</h3>
            <p className="text-xs text-slate-500 font-medium">Управление учебным процессом через ИИ</p>
          </div>
        </div>

        <div className="flex items-center gap-3 bg-black/40 p-1 rounded-xl border border-white/5">
          <button 
            onClick={() => setView('today')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${view === 'today' ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/40' : 'text-slate-400 hover:text-white'}`}
          >
            <List className="w-4 h-4" /> На сегодня
          </button>
          <button 
            onClick={() => setView('weekly')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${view === 'weekly' ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/40' : 'text-slate-400 hover:text-white'}`}
          >
            <LayoutGrid className="w-4 h-4" /> Вся неделя
          </button>
        </div>

        <div className="flex items-center gap-2">
           <button 
             onClick={generateSchedule}
             disabled={loading}
             className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-500 transition-all shadow-lg shadow-emerald-900/20 disabled:opacity-50"
           >
             <Sparkles className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} /> 
             {loading ? 'Генерация...' : 'Сгенерировать'}
           </button>
        </div>
      </div>

      {status && (
        <div className="mb-4 text-center text-xs font-bold text-emerald-400 animate-pulse bg-emerald-500/5 py-2 rounded-lg">
          {status}
        </div>
      )}

      <div className="flex-1 overflow-auto rounded-xl border border-white/5 bg-black/20 custom-scrollbar">
        {view === 'today' ? (
          <table className="w-full text-left border-collapse">
            <thead className="sticky top-0 bg-slate-900 z-10 shadow-md">
              <tr className="bg-white/5">
                <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase">Класс</th>
                <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase">Урок</th>
                <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase">Предмет</th>
                <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase">Учитель</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {schedule.length === 0 ? (
                <tr><td colSpan="4" className="text-center py-20 text-slate-500 italic">Нажмите "Сгенерировать", чтобы создать план</td></tr>
              ) : (
                schedule.map(row => (
                  <tr key={row.id} className="hover:bg-white/[0.02] transition-colors">
                    <td className="px-6 py-4"><span className="px-2 py-0.5 rounded-full bg-slate-800 text-[10px] font-black border border-white/10 uppercase">{row.class_name}</span></td>
                    <td className="px-6 py-4 text-xs font-medium text-slate-400">Слот {row.lesson_number}</td>
                    <td className="px-6 py-4 text-sm font-bold text-slate-200">{row.subject}</td>
                    <td className="px-6 py-4 text-sm text-slate-400 font-medium">{row.teacher_name}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        ) : (
          <div className="min-w-[800px]">
            <div className="grid grid-cols-6 border-b border-white/10 bg-white/5 sticky top-0 z-10">
              <div className="p-4 text-xs font-black text-slate-500 uppercase text-center border-r border-white/5 bg-slate-900">Слот</div>
              {days.map(d => (
                <div key={d} className="p-4 text-xs font-black text-slate-200 uppercase text-center border-r border-white/5 bg-slate-800">
                  {d === 'Mon' ? 'Пон' : d === 'Tue' ? 'Втор' : d === 'Wed' ? 'Сред' : d === 'Thu' ? 'Четв' : 'Пятн'}
                </div>
              ))}
            </div>
            {slots.map(s => (
              <div key={s} className="grid grid-cols-6 border-b border-white/5">
                <div className="p-6 text-xs font-bold text-slate-500 flex items-center justify-center border-r border-white/5 bg-black/40">
                  {s}
                </div>
                {days.map(d => {
                  const items = schedule.filter(row => row.day_of_week === d && row.lesson_number === s);
                  return (
                    <div 
                      key={`${d}-${s}`} 
                      onDragOver={handleDragOver}
                      onDrop={(e) => handleDrop(e, d, s)}
                      className={`p-3 border-r border-white/5 min-h-[100px] flex flex-col gap-2 transition-colors overflow-hidden ${draggingItem ? 'bg-blue-500/5 ring-1 ring-inset ring-blue-500/20' : 'bg-slate-900/20 hover:bg-white/[0.02]'}`}
                    >
                      {items.map(item => (
                        <div 
                          key={item.id} 
                          draggable
                          onDragStart={(e) => handleDragStart(e, item)}
                          className="p-2 rounded-lg bg-blue-600/10 border border-blue-500/20 leading-tight cursor-grab active:cursor-grabbing hover:bg-blue-600/20 transition-all shadow-sm"
                        >
                          <div className="flex justify-between items-center mb-1">
                            <span className="text-[9px] font-black text-blue-400 uppercase tracking-tighter">{item.class_name}</span>
                            <span className="text-[8px] text-slate-600 font-bold">#{item.id}</span>
                          </div>
                          <div className="text-[11px] font-bold text-slate-200 line-clamp-1">{item.subject}</div>
                          <div className="text-[9px] text-slate-500 line-clamp-1 mt-0.5">{item.teacher_name}</div>
                        </div>
                      ))}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
