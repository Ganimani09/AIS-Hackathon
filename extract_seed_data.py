"""
Extract real teacher, room, and schedule data from the Excel files.
Outputs: data/teachers.json, data/rooms.json, data/schedule_seed.json
"""
import json, re, openpyxl
from pathlib import Path

DATA_DIR = Path(r"c:\Users\ganib\Downloads\ganigani\data")
DATA_DIR.mkdir(exist_ok=True)

UPLOAD = Path(r"c:\Users\ganib\Downloads\ganigani")

# ─── Bell schedule ──────────────────────────────────────────────
BELL = [
    {"num": 1, "start": "08:00", "end": "08:45"},
    {"num": 2, "start": "09:05", "end": "09:50"},
    {"num": 3, "start": "10:10", "end": "10:55"},
    {"num": 4, "start": "11:00", "end": "11:45"},
    {"num": 5, "start": "11:50", "end": "12:35"},
    {"num": 6, "start": "13:05", "end": "13:50"},
    {"num": 7, "start": "14:20", "end": "15:00"},
    {"num": 8, "start": "15:05", "end": "15:45"},
    {"num": 9, "start": "16:00", "end": "16:45"},
]

# ─── Rooms from Кабинеттер тізімі ───────────────────────────────
wb_load = openpyxl.load_workbook(UPLOAD / "нагрузка учителей для хакатона 2025-2026.xlsx")
ws_rooms = wb_load["Кабинеттер тізімі"]
rooms = []
for row in ws_rooms.iter_rows(min_row=2, values_only=True):
    if row[1] is None:
        continue
    rooms.append({
        "number": str(row[1]),
        "floor": row[2],
        "capacity": row[3] or 30,
        "home_class": row[4],
        "owner": row[5],
        "type": row[6] or "general",
    })
rooms += [
    {"number": "спортзал", "floor": 0, "capacity": 100, "home_class": None, "owner": None, "type": "gym"},
    {"number": "технопарк", "floor": 0, "capacity": 30, "home_class": None, "owner": None, "type": "tech"},
    {"number": "123 АЙС", "floor": 1, "capacity": 20, "home_class": None, "owner": None, "type": "art"},
]
print(f"Rooms: {len(rooms)}")

# ─── Teachers from Жүктеме 2025-2026 ─────────────────────────────
ws_load = wb_load["Жүктеме 2025-2026"]
CLASSES_7_9  = ["7A","7B","7C","8A","8B","8C","8D","9A","9B"]
CLASSES_10_11= ["10A","10B","11A","11B"]
ALL_CLASSES  = CLASSES_7_9 + CLASSES_10_11

# Header row index=1 has class names starting col E(4) onward
teachers_raw = {}
current_teacher = None
current_id = None

for row in ws_load.iter_rows(min_row=2, values_only=True):
    teacher_num = row[0]
    teacher_name = row[1]
    subject = row[3]

    if teacher_num is not None and isinstance(teacher_num, int) and teacher_name:
        name_clean = str(teacher_name).strip()
        current_id = teacher_num
        current_teacher = name_clean
        teachers_raw[name_clean] = {
            "id": teacher_num,
            "name": name_clean,
            "subjects": [],
            "class_hours": {},
            "weekly_hours": 0,
        }

    if current_teacher and subject and isinstance(subject, str) and subject.strip():
        subj = subject.strip()
        # columns: E=7A, F=7B, G=7C, H=8A, I=8B, J=8C, K=8D, L=9A, M=9B, N=sum, O=10A, P=10B, Q=11A, R=11B, S=sum, T=weekly
        col_map = {4:"7A",5:"7B",6:"7C",7:"8A",8:"8B",9:"8C",10:"8D",11:"9A",12:"9B",14:"10A",15:"10B",16:"11A",17:"11B"}
        for col_idx, cls in col_map.items():
            val = row[col_idx]
            if val and isinstance(val, (int, float)) and val > 0:
                key = f"{cls}_{subj}"
                teachers_raw[current_teacher]["class_hours"][key] = int(val)
        if subj not in teachers_raw[current_teacher]["subjects"]:
            teachers_raw[current_teacher]["subjects"].append(subj)
        # weekly total (col T = index 19)
        if row[19] and isinstance(row[19], (int,float)):
            teachers_raw[current_teacher]["weekly_hours"] = int(row[19])

# Add staff not in workload sheet
EXTRA_STAFF = [
    {"id":100,"name":"Қойшан Ырысжан","subjects":["көркем еңбек"],"class_hours":{},"weekly_hours":10,"role":"teacher"},
    {"id":101,"name":"Балтабай Жанболат","subjects":["ДЖТ","тарих"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":102,"name":"Курмангалиев Е.К","subjects":["информатика"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":103,"name":"Қарабай А.Н","subjects":["дене шынықтыру"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":104,"name":"Аділов Т","subjects":["дене шынықтыру"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":105,"name":"Иван О.А","subjects":["қазақстан тарихы","дүние жүзі тарихы"],"class_hours":{},"weekly_hours":22,"role":"teacher"},
    {"id":106,"name":"Гореева А.М","subjects":["орыс тілі"],"class_hours":{},"weekly_hours":20,"role":"teacher"},
    {"id":107,"name":"Матигулова Г.Б","subjects":["орыс тілі"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":108,"name":"Утенова К.К","subjects":["қазақ тілі"],"class_hours":{},"weekly_hours":20,"role":"teacher"},
    {"id":109,"name":"Жомартова А.К","subjects":["қазақ тілі"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":110,"name":"Бактыгулов А.И","subjects":["қазақ тілі","абайтану"],"class_hours":{},"weekly_hours":20,"role":"teacher"},
    {"id":111,"name":"Таукенова Г.З","subjects":["қазақ тілі"],"class_hours":{},"weekly_hours":16,"role":"teacher"},
    {"id":112,"name":"Қайыржанова А","subjects":["ағылшын тілі"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":113,"name":"Ақырап А","subjects":["ағылшын тілі","IELTS"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":114,"name":"Таңатар М.М","subjects":["ағылшын тілі","IELTS"],"class_hours":{},"weekly_hours":20,"role":"teacher"},
    {"id":115,"name":"Алимбекова У.С","subjects":["ағылшын тілі"],"class_hours":{},"weekly_hours":16,"role":"teacher"},
    {"id":116,"name":"Касимов Е.К","subjects":["география"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":117,"name":"Жадырасын Е.М","subjects":["география"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":118,"name":"Назаров Д.С","subjects":["химия"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":119,"name":"Халелова А.Е","subjects":["жаһандық құзыреттілік","дінтану"],"class_hours":{},"weekly_hours":14,"role":"teacher"},
    {"id":120,"name":"Ахметова И.Е","subjects":["информатика","робототехника"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":121,"name":"Байдирахманова Б.С","subjects":["алгебра","математика"],"class_hours":{},"weekly_hours":6,"role":"director"},
    {"id":122,"name":"Сарқытбаев Н","subjects":["АӘД"],"class_hours":{},"weekly_hours":10,"role":"teacher"},
    {"id":123,"name":"Шарафадинова А.М","subjects":["биология"],"class_hours":{},"weekly_hours":14,"role":"teacher"},
    {"id":124,"name":"Душманова А.К","subjects":["психология"],"class_hours":{},"weekly_hours":8,"role":"psychologist"},
    {"id":125,"name":"Саламатұлы А","subjects":["тәрбие сағаты"],"class_hours":{},"weekly_hours":10,"role":"teacher"},
    {"id":126,"name":"Қангерей Қ","subjects":["дүние жүзі тарихы","құқық","қаржы сауат"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":127,"name":"Сарин Еркін","subjects":["информатика"],"class_hours":{},"weekly_hours":18,"role":"teacher"},
    {"id":128,"name":"Косов М","subjects":["робототехника"],"class_hours":{},"weekly_hours":10,"role":"teacher"},
    {"id":129,"name":"Завхоз","subjects":[],"class_hours":{},"weekly_hours":40,"role":"zavhoz"},
    {"id":130,"name":"Слесарь","subjects":[],"class_hours":{},"weekly_hours":40,"role":"worker"},
]

teachers_list = []
for t in teachers_raw.values():
    t.setdefault("role","teacher")
    teachers_list.append(t)
for ex in EXTRA_STAFF:
    if ex["name"] not in teachers_raw:
        teachers_list.append(ex)

print(f"Teachers: {len(teachers_list)}")

# ─── Class curriculum (hours per week per subject) ───────────────
# Extracted from the load matrix
curriculum = {}
for t in teachers_list:
    for key, hrs in t["class_hours"].items():
        cls, subj = key.split("_", 1)
        if cls not in curriculum:
            curriculum[cls] = {}
        curriculum[cls][subj] = curriculum[cls].get(subj, 0) + hrs

# Build class list
CLASSES = ["7A","7B","7C","8A","8B","8C","8D","9A","9B","10A","10B","11A","11B"]

# ─── Ribbon (лента) definitions ─────────────────────────────────
# 10A and 10B share a time slot with multiple teachers (лента)
RIBBONS = [
    {
        "id": "ribbon_10_math",
        "name": "Математика-лента 10 кл",
        "classes": ["10A","10B"],
        "groups": [
            {"teacher": "Жоламан Мейрамбек", "room": "109", "subject": "алгебра"},
            {"teacher": "Даулетбаева Сая",   "room": "204", "subject": "алгебра"},
        ],
        "hours_per_week": 3,
    },
    {
        "id": "ribbon_10_eng",
        "name": "Ағылшын-лента 10 кл",
        "classes": ["10A","10B"],
        "groups": [
            {"teacher": "Таңатар М.М",   "room": "305", "subject": "ағылшын тілі"},
        ],
        "hours_per_week": 2,
    },
    {
        "id": "ribbon_11_geo",
        "name": "Жаратылыс-лента 11 кл",
        "classes": ["11A","11B"],
        "groups": [
            {"teacher": "Жадырасын Е.М",  "room": "309", "subject": "география"},
            {"teacher": "Балтабай Жанболат","room":"306","subject": "ДЖТ"},
            {"teacher": "Сулейманов Бегдулла","room":"209","subject":"физика"},
            {"teacher": "Ахметова И.Е",   "room": "104", "subject": "информатика"},
            {"teacher": "Шарафадинова А.М","room":"203","subject":"биология"},
        ],
        "hours_per_week": 2,
    },
]

# ─── Save ────────────────────────────────────────────────────────
(DATA_DIR/"teachers.json").write_text(json.dumps(teachers_list, ensure_ascii=False, indent=2), encoding="utf-8")
(DATA_DIR/"rooms.json").write_text(json.dumps(rooms, ensure_ascii=False, indent=2), encoding="utf-8")
(DATA_DIR/"bell_schedule.json").write_text(json.dumps(BELL, ensure_ascii=False, indent=2), encoding="utf-8")
(DATA_DIR/"curriculum.json").write_text(json.dumps(curriculum, ensure_ascii=False, indent=2), encoding="utf-8")
(DATA_DIR/"ribbons.json").write_text(json.dumps(RIBBONS, ensure_ascii=False, indent=2), encoding="utf-8")
(DATA_DIR/"classes.json").write_text(json.dumps(CLASSES, ensure_ascii=False, indent=2), encoding="utf-8")

print("✅ Seed data written to data/")
print("Classes:", CLASSES)
print("Sample curriculum 10A:", dict(list(curriculum.get("10A",{}).items())[:5]))
