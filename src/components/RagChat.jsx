import { useState } from 'react';
import axios from 'axios';
import { MessageSquare, Send, BookOpen, Search, Info } from 'lucide-react';

export default function RagChat() {
  const [messages, setMessages] = useState([
    { role: 'assistant', text: 'Задайте вопрос по нормативным актам (МОН РК). Я сверюсь с ChromaDB через LangChain.' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [clarification, setClarification] = useState(null); // { questions: [], originalQuestion: '', answers: {} }

  const sendMessage = async () => {
    if (!input.trim() && !clarification) return;
    
    const userMsg = input.trim();
    if (!clarification) {
      setMessages(prev => [...prev, { role: 'user', text: userMsg }]);
      setInput('');
    }
    setLoading(true);

    try {
      const payload = clarification 
        ? { question: clarification.originalQuestion, answers: clarification.answers }
        : { question: userMsg };

      const res = await axios.post('/api/rag/ask', payload);
      
      if (res.data.needs_clarification) {
        setClarification({
          questions: res.data.questions,
          originalQuestion: userMsg,
          answers: {}
        });
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          text: res.data.answer 
        }]);
      } else {
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          text: res.data.answer,
          source: res.data.source
        }]);
        setClarification(null);
      }
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', text: 'Ошибка RAG: Сервис временно недоступен.' }]);
    }
    setLoading(false);
  };

  const handleClarificationChange = (q, val) => {
    setClarification(prev => ({
      ...prev,
      answers: { ...prev.answers, [q]: val }
    }));
  };

  return (
    <div className="glass-panel flex flex-col h-[500px]">
      <div className="flex items-center justify-between pb-4 border-b border-white/10 mb-4">
        <div className="flex items-center gap-3 text-blue-500">
          <BookOpen className="w-6 h-6" />
          <h3 className="text-xl font-bold">RAG Эксперт</h3>
        </div>
        <div className="px-3 py-1 bg-blue-500/10 text-blue-500 rounded-full text-[10px] font-black uppercase tracking-widest flex items-center gap-1.5">
          <Search className="w-3 h-3" /> Секретарь
        </div>
      </div>

      <div className="flex-1 overflow-y-auto space-y-4 pr-2 custom-scrollbar">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] rounded-2xl p-4 shadow-lg ${
              m.role === 'user' 
                ? 'bg-blue-600 text-white rounded-tr-none' 
                : 'bg-slate-800/80 border border-white/5 text-slate-200 rounded-tl-none'
            }`}>
              <p className="text-sm leading-relaxed font-medium whitespace-pre-wrap">{m.text}</p>
              {m.source && (
                <div className="mt-3 pt-2 border-t border-white/10 flex items-center gap-1.5 text-[10px] text-slate-500 font-bold uppercase tracking-wider">
                  <Info className="w-3 h-3" />
                  Источник: {m.source}
                </div>
              )}
            </div>
          </div>
        ))}
        
        {clarification && (
          <div className="flex justify-start animate-fade-in">
            <div className="bg-slate-800 border border-blue-500/30 p-5 rounded-2xl rounded-tl-none space-y-4 w-full">
               <p className="text-xs font-black text-blue-400 uppercase tracking-widest">Уточнение данных</p>
               {clarification.questions.map((q, idx) => (
                 <div key={idx}>
                   <label className="text-[11px] text-slate-400 mb-1.5 block font-bold">{q}</label>
                   <input 
                     type="text"
                     onChange={(e) => handleClarificationChange(q, e.target.value)}
                     className="w-full bg-black/40 border border-white/10 rounded-lg px-3 py-2 text-xs text-white focus:ring-1 focus:ring-blue-500/50 outline-none"
                   />
                 </div>
               ))}
               <button 
                onClick={sendMessage}
                disabled={loading || Object.keys(clarification.answers).length < clarification.questions.length}
                className="w-full py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-lg transition-all"
               >
                 Сформировать приказ
               </button>
            </div>
          </div>
        )}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-slate-800/40 border border-white/5 p-4 rounded-2xl rounded-tl-none flex items-center gap-3">
               <div className="flex gap-1">
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce"></div>
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce [animation-delay:0.2s]"></div>
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce [animation-delay:0.4s]"></div>
               </div>
               <span className="text-xs font-bold text-slate-500 uppercase tracking-widest">Анализ Groq / Llama 3...</span>
            </div>
          </div>
        )}
      </div>

      <div className="mt-6 flex gap-2">
        <input 
          type="text" 
          disabled={!!clarification}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && sendMessage()}
          placeholder={clarification ? "Ответьте на вопросы выше..." : "Спросите про замену уроков..."}
          className="flex-1 bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-all font-medium disabled:opacity-50"
        />
        {!clarification && (
          <button 
            onClick={sendMessage}
            disabled={loading}
            className="p-3 bg-blue-600 text-white rounded-xl hover:bg-blue-500 transition-all hover:scale-105 active:scale-95 disabled:opacity-50 disabled:hover:scale-100"
          >
            <Send className="w-5 h-5" />
          </button>
        )}
      </div>
    </div>
  );
}
