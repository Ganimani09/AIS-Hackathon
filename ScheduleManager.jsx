/**
 * ScheduleManager.jsx
 * Full-featured schedule generator and viewer for AI-завуч dashboard.
 * Features: generate, view by class/teacher, heatmap, substitution modal.
 */
import { useState, useEffect, useCallback } from "react";

const API = "/api/schedule-gen";

const DAYS = ["Дүйсенбі", "Сейсенбі", "Сәрсенбі", "Бейсенбі", "Жұма"];
const DAY_SHORT = ["Дс", "Сс", "Ср", "Бс", "Жм"];
const PERIODS = [1,2,3,4,5,6,7,8,9];

const BELL = [
  "08:00–08:45","09:05–09:50","10:10–10:55","11:00–11:45","11:50–12:35",
  "13:05–13:50","14:20–15:00","15:05–15:45","16:00–16:45"
];

// ─── Color helpers ───────────────────────────────────────────────
const SUBJECT_COLORS = {
  "алгебра": "#E6F1FB", "геометрия": "#E6F1FB", "математика": "#E6F1FB",
  "физика": "#FAECE7", "химия": "#FEF9E7",
  "биология": "#EAF3DE", "география": "#EAF3DE",
  "орыс тілі": "#EEEDFE", "қазақ тілі": "#FBEAF0",
  "ағылшын тілі": "#E1F5EE", "IELTS": "#E1F5EE",
  "тарих": "#FAF0DC", "информатика": "#F0F4FF",
  "дене шынықтыру": "#F4F4F4",
};

function subjectColor(subj = "") {
  const s = subj.toLowerCase();
  for (const [k, v] of Object.entries(SUBJECT_COLORS)) {
    if (s.includes(k)) return v;
  }
  return "#F8F8F8";
}

// ─── Fetch helpers ───────────────────────────────────────────────
async function apiFetch(path, opts) {
  const r = await fetch(API + path, opts);
  return r.json();
}

// ─── Sub-components ──────────────────────────────────────────────
function LessonCell({ slot }) {
  if (!slot) return (
    <td style={{
      background: "var(--color-background-primary)",
      border: "0.5px solid var(--color-border-tertiary)",
      minWidth: 110, height: 54, padding: "2px 4px",
      verticalAlign: "top", fontSize: 11,
    }}></td>
  );

  const bg = slot.is_substitution ? "#FFF3CD"
           : slot.is_ribbon ? "#E1F5EE"
           : subjectColor(slot.subject);

  return (
    <td style={{
      background: bg,
      border: slot.is_substitution
        ? "1.5px solid #F59E0B"
        : "0.5px solid var(--color-border-tertiary)",
      minWidth: 110, maxWidth: 140, height: 54, padding: "3px 5px",
      verticalAlign: "top", fontSize: 11, cursor: "pointer",
      position: "relative",
    }}>
      <div style={{fontWeight: 500, fontSize: 11, color: "var(--color-text-primary)",
                   whiteSpace:"nowrap", overflow:"hidden", textOverflow:"ellipsis"}}>
        {slot.is_ribbon && <span style={{fontSize:9, background:"#10B981", color:"#fff",
          borderRadius:3, padding:"1px 3px", marginRight:3}}>ЛЕНТА</span>}
        {slot.subject}
      </div>
      <div style={{color: "var(--color-text-secondary)", fontSize: 10,
                   whiteSpace:"nowrap", overflow:"hidden", textOverflow:"ellipsis"}}>
        {slot.teacher?.split("/")[0].trim()}
      </div>
      <div style={{color: "var(--color-text-tertiary)", fontSize: 10}}>
        каб. {slot.room?.split("/")[0].trim()}
        {slot.is_substitution && <span style={{color:"#F59E0B", marginLeft:4}}>⚑ замена</span>}
      </div>
    </td>
  );
}

function ScheduleGrid({ slots, classes, mode = "class" }) {
  // Build grid: grid[day][period][class|teacher] = slot
  const grid = {};
  for (let d = 0; d < 5; d++) {
    grid[d] = {};
    for (let p = 0; p < 9; p++) grid[d][p] = {};
  }
  for (const s of slots) {
    const key = mode === "class" ? s.class : s.teacher;
    if (grid[s.day]?.[s.period] !== undefined) {
      grid[s.day][s.period][key] = s;
    }
  }

  const keys = [...new Set(slots.map(s => mode === "class" ? s.class : s.teacher))].sort();

  return (
    <div style={{overflowX:"auto"}}>
      <table style={{borderCollapse:"collapse", fontSize:11, minWidth:600}}>
        <thead>
          <tr>
            <th style={{...thStyle, width:36}}>№</th>
            <th style={{...thStyle, width:90}}>Уақыт</th>
            {keys.map(k => (
              <th key={k} style={{...thStyle, minWidth:110}}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {DAYS.map((day, di) => (
            <>
              <tr key={`day-${di}`}>
                <td colSpan={2 + keys.length} style={{
                  background: "var(--color-background-secondary)",
                  padding: "4px 8px", fontWeight: 500, fontSize: 12,
                  color: "var(--color-text-primary)",
                  borderBottom: "0.5px solid var(--color-border-secondary)",
                }}>
                  {day}
                </td>
              </tr>
              {PERIODS.map((pn, pi) => (
                <tr key={`${di}-${pi}`}>
                  <td style={{...tdStyle, textAlign:"center", fontWeight:500,
                              color:"var(--color-text-secondary)", fontSize:11}}>
                    {pn}
                  </td>
                  <td style={{...tdStyle, fontSize:10, color:"var(--color-text-tertiary)",
                              whiteSpace:"nowrap"}}>
                    {BELL[pi]}
                  </td>
                  {keys.map(k => (
                    <LessonCell key={k} slot={grid[di]?.[pi]?.[k]} />
                  ))}
                </tr>
              ))}
            </>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const thStyle = {
  background: "var(--color-background-secondary)",
  border: "0.5px solid var(--color-border-secondary)",
  padding: "6px 8px", textAlign: "left", fontWeight: 500, fontSize: 12,
  position: "sticky", top: 0, zIndex: 2,
  color: "var(--color-text-primary)",
};
const tdStyle = {
  border: "0.5px solid var(--color-border-tertiary)",
  padding: "3px 5px", verticalAlign: "top", fontSize: 11,
  background: "var(--color-background-primary)",
};

function HeatmapView({ heatmap }) {
  const maxVal = Math.max(...heatmap.map(r => r.max_day), 1);
  return (
    <div style={{overflowX:"auto"}}>
      <div style={{fontSize:12, color:"var(--color-text-secondary)", marginBottom:8}}>
        Тепловая карта нагрузки учителей по дням. Красный = перегрузка (>7 уроков/день).
      </div>
      <table style={{borderCollapse:"collapse", fontSize:11}}>
        <thead>
          <tr>
            <th style={{...thStyle, minWidth:160}}>Учитель</th>
            {DAY_SHORT.map(d => <th key={d} style={{...thStyle, width:54, textAlign:"center"}}>{d}</th>)}
            <th style={{...thStyle, width:54, textAlign:"center"}}>Всего</th>
          </tr>
        </thead>
        <tbody>
          {heatmap.map(row => (
            <tr key={row.teacher}>
              <td style={{...tdStyle, fontWeight: row.overloaded ? 500 : 400,
                          color: row.overloaded ? "#DC2626" : "var(--color-text-primary)"}}>
                {row.teacher}
              </td>
              {row.days.map((cnt, di) => {
                const intensity = cnt / 9;
                const bg = cnt === 0 ? "var(--color-background-primary)"
                         : cnt > 7 ? `rgba(220,38,38,${Math.min(0.7, intensity)})`
                         : `rgba(16,185,129,${Math.min(0.6, intensity)})`;
                return (
                  <td key={di} style={{...tdStyle, textAlign:"center", background: bg,
                    fontWeight: cnt > 6 ? 500 : 400,
                    color: cnt > 7 ? "#7F1D1D" : cnt > 0 ? "#064E3B" : "var(--color-text-tertiary)"}}>
                    {cnt || "–"}
                  </td>
                );
              })}
              <td style={{...tdStyle, textAlign:"center", fontWeight:500,
                color: row.overloaded ? "#DC2626" : "var(--color-text-primary)"}}>
                {row.total}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SubstitutionModal({ teachers, onClose, onApply }) {
  const [absentTeacher, setAbsentTeacher] = useState("");
  const [day, setDay] = useState(0);
  const [proposals, setProposals] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState({});

  const findSubs = async () => {
    setLoading(true);
    const res = await apiFetch("/substitution/find", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({absent_teacher: absentTeacher, day}),
    });
    setProposals(res.data?.proposals || []);
    setLoading(false);
  };

  const applyAll = async () => {
    for (const p of proposals) {
      const sub = selected[p.lesson_id] || p.proposed_substitute;
      if (!sub) continue;
      await apiFetch("/substitution/apply", {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({lesson_id: p.lesson_id, substitute_teacher: sub}),
      });
    }
    onApply();
    onClose();
  };

  return (
    <div style={{position:"fixed",inset:0,background:"rgba(0,0,0,0.5)",
      display:"flex",alignItems:"center",justifyContent:"center",zIndex:1000}}>
      <div style={{background:"var(--color-background-primary)",
        borderRadius:12,padding:20,width:600,maxHeight:"80vh",overflowY:"auto",
        border:"0.5px solid var(--color-border-secondary)"}}>
        <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:16}}>
          <span style={{fontWeight:500,fontSize:15}}>Поиск замены</span>
          <button onClick={onClose} style={{background:"none",border:"none",cursor:"pointer",fontSize:18}}>×</button>
        </div>

        <div style={{display:"flex",gap:10,marginBottom:14}}>
          <select value={absentTeacher} onChange={e=>setAbsentTeacher(e.target.value)}
            style={{flex:1,padding:"6px 10px",borderRadius:8,
              border:"0.5px solid var(--color-border-secondary)",
              background:"var(--color-background-primary)",fontSize:13}}>
            <option value="">— Выберите учителя —</option>
            {teachers.map(t => <option key={t.name} value={t.name}>{t.name}</option>)}
          </select>
          <select value={day} onChange={e=>setDay(Number(e.target.value))}
            style={{width:120,padding:"6px 10px",borderRadius:8,
              border:"0.5px solid var(--color-border-secondary)",
              background:"var(--color-background-primary)",fontSize:13}}>
            {DAYS.map((d,i) => <option key={i} value={i}>{d}</option>)}
          </select>
          <button onClick={findSubs} disabled={!absentTeacher || loading}
            style={{padding:"6px 14px",borderRadius:8,cursor:"pointer",
              background:"var(--color-background-info)",color:"var(--color-text-info)",
              border:"0.5px solid var(--color-border-info)",fontSize:13}}>
            {loading ? "..." : "Найти"}
          </button>
        </div>

        {proposals.length > 0 && (
          <>
            <div style={{fontSize:12,color:"var(--color-text-secondary)",marginBottom:8}}>
              Найдено {proposals.length} уроков. Выберите замену для каждого:
            </div>
            {proposals.map(p => (
              <div key={p.lesson_id} style={{
                background:"var(--color-background-secondary)",
                borderRadius:8,padding:10,marginBottom:8,
                border: p.needs_manual ? "1px solid #FCA5A5" : "0.5px solid var(--color-border-tertiary)",
              }}>
                <div style={{display:"flex",justifyContent:"space-between",marginBottom:6}}>
                  <span style={{fontWeight:500,fontSize:12}}>
                    Урок {p.period_num} ({p.time_start}) — {p.class} — {p.subject}
                  </span>
                  {p.needs_manual && (
                    <span style={{fontSize:11,color:"#DC2626"}}>⚑ нет кандидатов</span>
                  )}
                  {!p.needs_manual && (
                    <span style={{fontSize:11,color:"#10B981"}}>
                      ✓ {Math.round(p.confidence)}% совпадение
                    </span>
                  )}
                </div>
                <select
                  value={selected[p.lesson_id] || p.proposed_substitute || ""}
                  onChange={e => setSelected(s => ({...s, [p.lesson_id]: e.target.value}))}
                  style={{width:"100%",padding:"4px 8px",borderRadius:6,fontSize:12,
                    border:"0.5px solid var(--color-border-secondary)",
                    background:"var(--color-background-primary)"}}>
                  <option value="">— Выбрать вручную —</option>
                  {p.candidates.map(c => (
                    <option key={c} value={c}>
                      {c}{c === p.proposed_substitute ? " ✓ рекомендовано" : ""}
                    </option>
                  ))}
                </select>
              </div>
            ))}
            <button onClick={applyAll} style={{
              width:"100%",padding:"8px",borderRadius:8,cursor:"pointer",
              background:"#10B981",color:"#fff",border:"none",fontWeight:500,fontSize:13,
              marginTop:8}}>
              Применить все замены
            </button>
          </>
        )}
      </div>
    </div>
  );
}

// ─── Main component ───────────────────────────────────────────────
export default function ScheduleManager() {
  const [tab, setTab] = useState("grid");        // grid | teacher | heatmap | generate
  const [slots, setSlots] = useState([]);
  const [heatmap, setHeatmap] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [classes, setClasses] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [filterClass, setFilterClass] = useState("7A");
  const [filterTeacher, setFilterTeacher] = useState("");
  const [showSubs, setShowSubs] = useState(false);
  const [genSeed, setGenSeed] = useState(42);
  const [genResult, setGenResult] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [sc, hm, tc, cl, st] = await Promise.all([
        apiFetch("/schedule"),
        apiFetch("/heatmap"),
        apiFetch("/teachers"),
        apiFetch("/classes"),
        apiFetch("/stats"),
      ]);
      if (sc.ok) setSlots(sc.data.slots || []);
      if (hm.ok) setHeatmap(hm.data || []);
      if (tc.ok) setTeachers(tc.data || []);
      if (cl.ok) setClasses(cl.data || []);
      if (st.ok) setStats(st.data);
    } catch {}
    setLoading(false);
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  const generate = async () => {
    setGenerating(true);
    const res = await apiFetch("/generate", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({seed: genSeed, force: true}),
    });
    setGenResult(res.data);
    await loadData();
    setGenerating(false);
    setTab("grid");
  };

  const filteredSlots = slots.filter(s =>
    tab === "teacher"
      ? filterTeacher && s.teacher?.toLowerCase().includes(filterTeacher.toLowerCase())
      : s.class === filterClass
  );

  const tabBtn = (id, label) => (
    <button key={id} onClick={() => setTab(id)} style={{
      padding:"6px 14px", borderRadius:20, cursor:"pointer", fontSize:13,
      background: tab === id ? "var(--color-background-info)" : "transparent",
      color: tab === id ? "var(--color-text-info)" : "var(--color-text-secondary)",
      border: tab === id ? "1px solid var(--color-border-info)" : "0.5px solid var(--color-border-tertiary)",
      fontWeight: tab === id ? 500 : 400,
    }}>{label}</button>
  );

  return (
    <div style={{padding:"0 0 24px"}}>
      {/* Header */}
      <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",
        marginBottom:14,flexWrap:"wrap",gap:8}}>
        <div>
          <div style={{fontSize:16,fontWeight:500,color:"var(--color-text-primary)"}}>
            Генератор расписания
          </div>
          {stats && (
            <div style={{fontSize:12,color:"var(--color-text-secondary)",marginTop:2}}>
              {stats.total_lessons} уроков · {stats.teachers_used} учителей ·{" "}
              <span style={{color: stats.conflicts_count > 0 ? "#DC2626" : "#10B981"}}>
                {stats.conflicts_count} конфликтов
              </span>
            </div>
          )}
        </div>
        <div style={{display:"flex",gap:6}}>
          <button onClick={() => setShowSubs(true)} style={{
            padding:"6px 12px",borderRadius:8,cursor:"pointer",fontSize:12,
            background:"#FEF3C7",color:"#92400E",border:"0.5px solid #FCD34D"}}>
            Замена учителя
          </button>
          <button onClick={() => setTab("generate")} style={{
            padding:"6px 12px",borderRadius:8,cursor:"pointer",fontSize:12,
            background:"var(--color-background-success)",color:"var(--color-text-success)",
            border:"0.5px solid var(--color-border-success)",fontWeight:500}}>
            ⚡ Сгенерировать
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div style={{display:"flex",gap:6,marginBottom:14,flexWrap:"wrap"}}>
        {tabBtn("grid","По классам")}
        {tabBtn("teacher","По учителям")}
        {tabBtn("heatmap","Нагрузка")}
        {tabBtn("generate","Настройки")}
      </div>

      {/* Filters */}
      {tab === "grid" && (
        <div style={{display:"flex",gap:8,marginBottom:12,flexWrap:"wrap"}}>
          {classes.map(cls => (
            <button key={cls} onClick={() => setFilterClass(cls)} style={{
              padding:"4px 10px",borderRadius:16,cursor:"pointer",fontSize:12,
              background: filterClass===cls ? "#3B82F6" : "var(--color-background-secondary)",
              color: filterClass===cls ? "#fff" : "var(--color-text-secondary)",
              border: "0.5px solid var(--color-border-tertiary)",
              fontWeight: filterClass===cls ? 500 : 400,
            }}>{cls}</button>
          ))}
        </div>
      )}

      {tab === "teacher" && (
        <div style={{marginBottom:12}}>
          <select value={filterTeacher} onChange={e => setFilterTeacher(e.target.value)}
            style={{padding:"6px 10px",borderRadius:8,fontSize:13,
              border:"0.5px solid var(--color-border-secondary)",
              background:"var(--color-background-primary)",width:280}}>
            <option value="">— Выберите учителя —</option>
            {teachers.map(t => (
              <option key={t.name} value={t.name}>{t.name} ({t.weekly_hours} ч/нед)</option>
            ))}
          </select>
        </div>
      )}

      {/* Content */}
      {loading ? (
        <div style={{textAlign:"center",padding:40,color:"var(--color-text-secondary)"}}>
          Загрузка...
        </div>
      ) : tab === "heatmap" ? (
        <HeatmapView heatmap={heatmap} />
      ) : tab === "generate" ? (
        <div style={{maxWidth:480}}>
          <div style={{marginBottom:14}}>
            <label style={{fontSize:13,color:"var(--color-text-secondary)",
              display:"block",marginBottom:4}}>Seed (для воспроизводимости)</label>
            <input type="number" value={genSeed}
              onChange={e => setGenSeed(Number(e.target.value))}
              style={{padding:"6px 10px",borderRadius:8,fontSize:13,width:120,
                border:"0.5px solid var(--color-border-secondary)",
                background:"var(--color-background-primary)"}} />
          </div>
          {genResult && (
            <div style={{background:"var(--color-background-secondary)",
              borderRadius:8,padding:12,marginBottom:14,fontSize:13}}>
              <div style={{fontWeight:500,marginBottom:6}}>Последняя генерация:</div>
              <div>Уроков размещено: <b>{genResult.total_lessons}</b></div>
              <div style={{color: genResult.conflicts > 0 ? "#DC2626" : "#10B981"}}>
                Конфликтов: <b>{genResult.conflicts}</b>
              </div>
            </div>
          )}
          {stats?.conflicts_list?.length > 0 && (
            <div style={{marginBottom:14}}>
              <div style={{fontSize:12,fontWeight:500,color:"#DC2626",marginBottom:4}}>
                Нерешённые конфликты:
              </div>
              {stats.conflicts_list.map((c, i) => (
                <div key={i} style={{fontSize:11,color:"var(--color-text-secondary)",
                  padding:"2px 0",borderBottom:"0.5px solid var(--color-border-tertiary)"}}>
                  {c}
                </div>
              ))}
            </div>
          )}
          <button onClick={generate} disabled={generating} style={{
            padding:"10px 20px",borderRadius:8,cursor:generating?"not-allowed":"pointer",
            background: generating ? "var(--color-background-secondary)" : "#10B981",
            color: generating ? "var(--color-text-secondary)" : "#fff",
            border:"none",fontWeight:500,fontSize:14,width:"100%"}}>
            {generating ? "Генерирую расписание..." : "⚡ Генерировать расписание"}
          </button>
          <div style={{fontSize:11,color:"var(--color-text-tertiary)",marginTop:8,textAlign:"center"}}>
            Алгоритм проверяет: конфликты кабинетов, двойную нагрузку учителей,<br/>
            нормы Приказа МОН РК №130, лента-уроки для параллелей
          </div>
        </div>
      ) : slots.length === 0 ? (
        <div style={{textAlign:"center",padding:40}}>
          <div style={{fontSize:14,color:"var(--color-text-secondary)",marginBottom:12}}>
            Расписание ещё не сгенерировано
          </div>
          <button onClick={generate} disabled={generating}
            style={{padding:"10px 20px",borderRadius:8,cursor:"pointer",
              background:"#10B981",color:"#fff",border:"none",fontWeight:500,fontSize:14}}>
            {generating ? "..." : "⚡ Сгенерировать"}
          </button>
        </div>
      ) : (
        <ScheduleGrid
          slots={filteredSlots}
          classes={tab === "teacher" ? null : [filterClass]}
          mode={tab === "teacher" ? "teacher" : "class"}
        />
      )}

      {/* Substitution modal */}
      {showSubs && (
        <SubstitutionModal
          teachers={teachers}
          onClose={() => setShowSubs(false)}
          onApply={loadData}
        />
      )}
    </div>
  );
}
