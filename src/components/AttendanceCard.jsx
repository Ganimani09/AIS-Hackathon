import { useState, useEffect } from 'react';
import axios from 'axios';
import { Users, CheckCircle2, XCircle } from 'lucide-react';

export default function AttendanceCard() {
  const [data, setData] = useState([]);

  useEffect(() => {
    axios.get('/api/attendance/today')
      .then(res => setData(res.data.data))
      .catch(console.error);
  }, []);

  return (
    <div className="glass-panel hover:ring-1 hover:ring-blue-500/50 transition-all">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-blue-500/10 text-blue-500">
            <Users className="w-5 h-5" />
          </div>
          <h3 className="text-lg font-bold">Явка за сегодня</h3>
        </div>
        <div className="px-2.5 py-1 rounded-full bg-slate-800 text-xs font-semibold text-slate-400">
          LIVE
        </div>
      </div>

      <div className="space-y-3">
        {data.length === 0 ? (
          <div className="py-8 text-center text-slate-500 italic text-sm">
            Ожидание утренних отчетов от учителей...
          </div>
        ) : (
          data.map(item => (
            <div key={item.id} className="p-4 rounded-xl bg-slate-900/40 border border-white/5 flex items-center justify-between group hover:bg-slate-900/60 transition-colors">
              <div>
                <span className="text-sm font-bold text-slate-200">{item.class_name}</span>
                <p className="text-xs text-slate-500 mt-0.5 line-clamp-1">{item.notes || 'Без пометок'}</p>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-right">
                  <div className="text-xs text-slate-500 uppercase font-medium">Присутствует</div>
                  <div className="text-sm font-mono font-bold text-emerald-400">{item.present_students}</div>
                </div>
                <div className="text-right border-l border-white/10 pl-4">
                  <div className="text-xs text-slate-500 uppercase font-medium">Болеют</div>
                  <div className={`text-sm font-mono font-bold ${item.absent_students > 0 ? 'text-rose-400' : 'text-slate-500'}`}>
                    {item.absent_students}
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
