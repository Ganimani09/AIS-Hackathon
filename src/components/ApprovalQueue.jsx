import { ShieldAlert, Check, X, Clock } from 'lucide-react';
import { useApproval } from '../hooks/useApproval';

export default function ApprovalQueue() {
  const { pending } = useApproval();

  const handleAction = (id, action) => {
    // We would PATCH to /api/approval/:id/approve here
    console.log(`Action ${action} on item ${id}`);
  };

  return (
    <div className="glass-panel border-amber-500/20 bg-amber-500/5">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3 text-amber-500">
          <ShieldAlert className="w-5 h-5" />
          <h3 className="text-lg font-bold">Очередь L2 (Завуч)</h3>
        </div>
        {pending.length > 0 && (
          <span className="flex h-2 w-2 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-amber-500"></span>
          </span>
        )}
      </div>

      <div className="space-y-4">
        {pending.length === 0 ? (
          <div className="py-6 text-center">
            <p className="text-sm text-slate-500 italic">Все системы автономны. Запросов на одобрение нет.</p>
          </div>
        ) : (
          pending.map(item => {
            const payload = JSON.parse(item.payload || '{}');
            return (
              <div key={item.id} className="p-4 rounded-xl bg-black/40 border border-amber-500/10 transition-all hover:bg-black/60">
                <div className="flex items-center justify-between mb-3">
                  <span className="px-2 py-0.5 rounded-md bg-amber-500/20 text-amber-500 text-[10px] font-black uppercase tracking-widest">
                    {item.action_type || 'SYSTEM ACTION'}
                  </span>
                  <div className="flex items-center gap-1.5 text-slate-500 text-[10px] font-bold">
                    <Clock className="w-3 h-3" />
                    {new Date(item.created_at).toLocaleTimeString()}
                  </div>
                </div>
                
                <p className="text-sm text-slate-300 mb-4 leading-relaxed">
                  Агент предлагает: <span className="text-white font-semibold">{payload.reason || JSON.stringify(payload)}</span>
                </p>
                
                <div className="flex gap-2">
                  <button 
                    onClick={() => handleAction(item.id, 'approve')}
                    className="flex-1 flex items-center justify-center gap-2 py-2 rounded-lg bg-emerald-600 text-white text-xs font-bold transition-all hover:bg-emerald-500 hover:shadow-lg hover:shadow-emerald-900/20 active:scale-95"
                  >
                    <Check className="w-3.5 h-3.5" /> Одобрить
                  </button>
                  <button 
                    onClick={() => handleAction(item.id, 'reject')}
                    className="flex-1 flex items-center justify-center gap-2 py-2 rounded-lg bg-white/5 border border-white/10 text-slate-300 text-xs font-bold transition-all hover:bg-rose-600 hover:text-white hover:border-rose-600 active:scale-95"
                  >
                    <X className="w-3.5 h-3.5" /> Отклонить
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
