from datetime import datetime


def get_initial_tasks():
    return [
        {
            "id": 1,
            "judul": "PR Matematika Bab Turunan",
            "kategori": "Belajar",
            "prioritas": "Tinggi",
            "durasi": 45,
            "selesai": True,
            "added_at": "08:30",
        },
        {
            "id": 2,
            "judul": "Rangkuman Sejarah Kemerdekaan",
            "kategori": "Belajar",
            "prioritas": "Sedang",
            "durasi": 30,
            "selesai": False,
            "added_at": "10:15",
        },
        {
            "id": 3,
            "judul": "Latihan Soal Fisika Ujian",
            "kategori": "Belajar",
            "prioritas": "Tinggi",
            "durasi": 60,
            "selesai": False,
            "added_at": "13:00",
        },
        {
            "id": 4,
            "judul": "Proposal Ekskul Bisnis",
            "kategori": "Ekskul Bisnis",
            "prioritas": "Tinggi",
            "durasi": 90,
            "selesai": False,
            "added_at": "15:00",
        },
        {
            "id": 5,
            "judul": "Coding Python Streamlit Project",
            "kategori": "Coding",
            "prioritas": "Tinggi",
            "durasi": 120,
            "selesai": True,
            "added_at": "16:30",
        },
    ]


def load_history():
    return [
        {
            "aktivitas": "Selesai: PR Matematika Bab Turunan",
            "kategori": "Belajar",
            "xp": 25,
            "waktu": "09:15",
        },
        {
            "aktivitas": "Selesai: Coding Python Streamlit Project",
            "kategori": "Coding",
            "xp": 25,
            "waktu": "18:00",
        },
        {
            "aktivitas": "Pet egg hatched! Keep your pet healthy unlocked",
            "kategori": "Pet Hatch",
            "xp": -10,
            "waktu": "08:00",
        },
    ]


def add_task(tasks, judul, kategori, prioritas, durasi, added_date=None):
    new_id = max([t["id"] for t in tasks], default=0) + 1
    current_time = datetime.now().strftime("%H:%M")
    new_task = {
        "id": new_id,
        "judul": judul.strip(),
        "kategori": kategori,
        "prioritas": prioritas,
        "durasi": int(durasi),
        "selesai": False,
        "added_at": current_time,
    }
    tasks.append(new_task)
    return tasks


def toggle_task_status(tasks, task_id):
    changed_item = None
    for t in tasks:
        if t["id"] == task_id:
            t["selesai"] = not t["selesai"]
            changed_item = t
            break
    return tasks, changed_item


def delete_task(tasks, task_id):
    return [t for t in tasks if t["id"] != task_id]


def filter_tasks(tasks, kategori_filter, status_filter, search_query=""):
    filtered = []
    for t in tasks:
        match_kat = (kategori_filter == "Semua") or (t["kategori"] == kategori_filter)
        match_stat = True
        if status_filter == "Selesai":
            match_stat = t["selesai"] is True
        elif status_filter == "Belum Selesai":
            match_stat = t["selesai"] is False
        match_query = search_query.lower() in t["judul"].lower()
        if match_kat and match_stat and match_query:
            filtered.append(t)
    return filtered


def append_history(history, aktivitas, kategori, xp):
    current_time = datetime.now().strftime("%d/%m/%Y %H:%M")
    new_entry = {
        "aktivitas": aktivitas,
        "kategori": kategori,
        "xp": int(xp),
        "waktu": current_time,
    }
    history.insert(0, new_entry)
    return history


def clear_history():
    return []


def classify_smart_priority(durasi_menit: int) -> str:
    durasi = int(durasi_menit)
    if durasi <= 15:
        return "⚡ Quick Win"
    if durasi >= 45:
        return "🔥 Deep Focus"
    return "🌿 Balanced"


def analyze_workload_and_coach(tasks_df, streak_days=0, care_actions=0, focus_sessions=0):
    if tasks_df is None or tasks_df.empty:
        return {
            "total_minutes": 0,
            "remaining_minutes": 0,
            "completed_count": 0,
            "total_count": 0,
            "top_category": "Belum ada",
            "burnout_level": "Santai",
            "burnout_msg": "Belum ada jadwal tugas hari ini. Tambah 1 tugas ringan untuk memulai ritme!",
            "coach_tip": "Mulai dengan tugas berdurasi singkat (Quick Win) agar otak lebih mudah masuk mode fokus.",
        }

    total_minutes = int(tasks_df["Durasi (mnt)"].sum())
    completed_count = int(tasks_df["Selesai"].sum())
    total_count = len(tasks_df)
    rem_df = tasks_df[~tasks_df["Selesai"]]
    remaining_minutes = int(rem_df["Durasi (mnt)"].sum()) if not rem_df.empty else 0

    cat_series = tasks_df.groupby("Kategori")["Durasi (mnt)"].sum().sort_values(ascending=False)
    top_category = str(cat_series.index[0]) if not cat_series.empty else "Umum"

    if total_minutes >= 240:
        burnout_level = "Overloaded ⚠️"
        burnout_msg = f"Total durasi tugas hari ini {total_minutes} menit ({total_minutes/60:.1f} jam). Waspada burnout, pecah atau pindahkan sebagian tugas!"
    elif total_minutes >= 150:
        burnout_level = "Padat Terukur"
        burnout_msg = f"Beban hari ini {total_minutes} menit. Pastikan ambil jeda singkat tiap sesi fokus."
    else:
        burnout_level = "Aman & Terkendali"
        burnout_msg = f"Beban hari ini {total_minutes} menit. Pas untuk menjaga konsistensi harian."

    if remaining_minutes > 90:
        coach_tip = f"Masih ada {remaining_minutes} menit tugas tersisa. Fokuskan pada kategori {top_category} dulu."
    elif completed_count == total_count and total_count > 0:
        coach_tip = "Semua task hari ini sudah beres! Waktunya rawat pet atau istirahat dengan tenang."
    else:
        coach_tip = f"Sisa tugas tinggal {remaining_minutes} menit. Sedikit lagi tuntas!"

    return {
        "total_minutes": total_minutes,
        "remaining_minutes": remaining_minutes,
        "completed_count": completed_count,
        "total_count": total_count,
        "top_category": top_category,
        "burnout_level": burnout_level,
        "burnout_msg": burnout_msg,
        "coach_tip": coach_tip,
    }


def compute_dynamic_badge(current_xp, streak_days, completed_tasks, care_actions, focus_sessions):
    if current_xp >= 150 and streak_days >= 3:
        return "👑 Arcade Garden Legend", "Menguasai XP tinggi dan menjaga streak konsisten!"
    if focus_sessions >= 2:
        return "⏱️ Focus Sprinter", "Rajin menuntaskan sesi Focus Timer Arcade!"
    if care_actions >= 5:
        return "🐰 Pet Caregiver", "Aktif merawat dan menumbuhkan pet di kebun!"
    if completed_tasks >= 3:
        return "✅ Task Slayer", "Banyak tugas harian yang berhasil diselesaikan!"
    if streak_days >= 1:
        return "🔥 Streak Keeper", "Streak harian aktif dan terjaga!"
    return "🌱 Little Sprout", "Langkah awal yang keren di DayBloom Pixel!"