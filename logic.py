from datetime import datetime

# 1. Data Awal Tugas (Realistic Tasks untuk Siswa)
def get_initial_tasks():
    return [
        {
            "id": 1,
            "judul": "PR Matematika Bab Turunan",
            "kategori": "Belajar",
            "prioritas": "Tinggi",
            "durasi": 45,
            "selesai": True,
            "added_at": "08:30"
        },
        {
            "id": 2,
            "judul": "Rangkuman Sejarah Kemerdekaan",
            "kategori": "Belajar",
            "prioritas": "Sedang",
            "durasi": 30,
            "selesai": False,
            "added_at": "10:15"
        },
        {
            "id": 3,
            "judul": "Latihan Soal Fisika Ujian",
            "kategori": "Belajar",
            "prioritas": "Tinggi",
            "durasi": 60,
            "selesai": False,
            "added_at": "13:00"
        },
        {
            "id": 4,
            "judul": "Proposal Ekskul Bisnis",
            "kategori": "Ekskul Bisnis",
            "prioritas": "Tinggi",
            "durasi": 90,
            "selesai": False,
            "added_at": "15:00"
        },
        {
            "id": 5,
            "judul": "Coding Python Streamlit Project",
            "kategori": "Coding",
            "prioritas": "Tinggi",
            "durasi": 120,
            "selesai": True,
            "added_at": "16:30"
        }
    ]

# 2. Memuat Riwayat Awal (History)
def load_history():
    return [
        {"aktivitas": "Selesai: PR Matematika Bab Turunan", "kategori": "Belajar", "xp": 25, "waktu": "09:15"},
        {"aktivitas": "Selesai: Coding Python Streamlit Project", "kategori": "Coding", "xp": 25, "waktu": "18:00"},
        {"aktivitas": "Pet egg hatched! Keep your pet healthy unlocked", "kategori": "Pet Hatch", "xp": 10, "waktu": "08:00"}
    ]

# 3. Menambah Tugas Baru
def add_task(tasks, judul, kategori, prioritas, durasi, added_date):
    new_id = max([t["id"] for t in tasks], default=0) + 1
    current_time = datetime.now().strftime("%H:%M")
    new_task = {
        "id": new_id,
        "judul": judul.strip(),
        "kategori": kategori,
        "prioritas": prioritas,
        "durasi": int(durasi),
        "selesai": False,
        "added_at": current_time
    }
    tasks.append(new_task)
    return tasks

# 4. Mengubah Status Tugas (Selesai / Belum)
def toggle_task_status(tasks, task_id):
    changed_item = None
    for t in tasks:
        if t["id"] == task_id:
            t["selesai"] = not t["selesai"]
            changed_item = t
            break
    return tasks, changed_item

# 5. Menghapus Tugas
def delete_task(tasks, task_id):
    return [t for t in tasks if t["id"] != task_id]

# 6. Filter Tugas Berdasarkan Kategori dan Status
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

# 7. Menambah Catatan ke History
def load_history():
    return [
        {"aktivitas": "Selesai: PR Matematika Bab Turunan", "kategori": "Belajar", "xp": 25, "waktu": "09:15"},
        {"aktivitas": "Selesai: Coding Python Streamlit Project", "kategori": "Coding", "xp": 25, "waktu": "18:00"}
    ]

def append_history(history, aktivitas, kategori, xp):
    current_time = datetime.now().strftime("%d/%m/%Y %H:%M")
    new_entry = {
        "aktivitas": aktivitas,
        "kategori": kategori,
        "xp": int(xp),
        "waktu": current_time
    }
    history.insert(0, new_entry)
    return history

def clear_history():
    return []

# 8. Menghitung Statistik Disiplin, Level, dan Badge Pengguna
def calculate_discipline_stats(tasks, bonus_xp=0):
    total = len(tasks)
    completed = sum(1 for t in tasks if t["selesai"])
    completed_minutes = sum(t["durasi"] for t in tasks if t["selesai"])
    
    score = int((completed / total) * 100) if total > 0 else 0
    
    # Perhitungan XP Dasar dari tugas selesai + Bonus XP (pet care, timer, dll)
    base_xp = completed * 25
    total_points = base_xp + bonus_xp
    
    # Penentuan Level berdasarkan total XP
    level = (total_points // 50) + 1
    
    # Penentuan Badge Berdasarkan Level/Poin
    if level >= 5:
        badge = "🌱 Master Gardener"
    elif level >= 3:
        badge = "🌿 Steady Sprout"
    elif level >= 2:
        badge = "⭐ Fokus Pemula"
    else:
        badge = "🥚 New Seedling"
        
    return {
        "total": total,
        "completed": completed,
        "completed_minutes": completed_minutes,
        "score": score,
        "points": total_points,
        "level": level,
        "badge": badge
    }