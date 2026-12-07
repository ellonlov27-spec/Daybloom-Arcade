import json
import os
import re
import time
from datetime import date, datetime
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from logic import (
    append_history,
    clear_history,
    load_history,
)

st.set_page_config(
    page_title="DayBloom Pixel • Arcade Garden",
    layout="wide",
)

HATCH_COST_XP = 10
USERS_DB_FILE = "users_db.json"

def load_users_db():
    if os.path.exists(USERS_DB_FILE):
        try:
            with open(USERS_DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_users_db(data):
    try:
        with open(USERS_DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

def is_valid_real_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        return False
    blocked_domains = ["example.com", "test.com", "fake.com", "mailinator.com", "tempmail.com", "asdf.com"]
    domain = email.split("@")[1].lower()
    if domain in blocked_domains:
        return False
    return True

translations = {
    "ID": {
        "title": "DayBloom Pixel • Kebun Disiplin",
        "streak": "Hari Beruntun",
        "email_acc": "Akun Email",
        "account_status": "Status Akun",
        "trial_active": "Free Trial Aktif",
        "trial_expired": "Trial Berakhir (Perlu Upgrade)",
        "logout": "Ganti Akun / Logout",
        "vinyl_player": "Pixel Vinyl Record Player",
        "music_playing": "♪ Now Playing Music",
        "music_paused": "⏸️ Vinyl Paused",
        "music_input": "🔗 Link YouTube atau Audio (.mp3)",
        "theme_label": "Preset Theme Web",
        "color_label": "Pilih Warna Utama (Aksen & Tombol)",
        "lang_label": "🌐 Pilih Bahasa / Language",
        "nav_1": "Halaman 1 • Overview",
        "nav_2": "Halaman 2 • Pet & Care",
        "nav_3": "Grafik & History",
        "add_task": "🎮 Tambah Task Arcade Baru",
        "task_name": "Nama Kegiatan",
        "category": "Kategori",
        "duration": "Durasi (menit)",
        "save_task": "Simpan & Tambah Task",
        "timer_title": "⏱️ FOCUS TIMER ARCADE",
        "timer_mode": "Pilih Mode Timer:",
        "pomodoro": "Pomodoro (25 Menit)",
        "custom": "Atur Sendiri (Custom Bebas)",
        "task_board": "✨ TODAY'S TASK BOARD (+25 XP)",
        "footer_1": "DayBloom Pixel • Pelacak Disiplin Waktu",
        "footer_2": "Created since 2026 by Elicia",
        "footer_3": "Capstone Project SMA Kristen Saint John Harapan Indah — Arcade Edition"
    },
    "EN": {
        "title": "DayBloom Pixel • Discipline Garden",
        "streak": "Day Streak",
        "email_acc": "Email Account",
        "account_status": "Account Status",
        "trial_active": "Free Trial Active",
        "trial_expired": "Trial Expired (Needs Upgrade)",
        "logout": "Switch Account / Logout",
        "vinyl_player": "Pixel Vinyl Record Player",
        "music_playing": "♪ Now Playing Music",
        "music_paused": "⏸️ Vinyl Paused",
        "music_input": "🔗 YouTube Link or Audio (.mp3)",
        "theme_label": "Web Theme Preset",
        "color_label": "Choose Primary Color (Accent & Buttons)",
        "lang_label": "🌐 Select Language / Pilih Bahasa",
        "nav_1": "Page 1 • Overview",
        "nav_2": "Page 2 • Pet & Care",
        "nav_3": "Charts & History",
        "add_task": "🎮 Add New Task Arcade",
        "task_name": "Activity Name",
        "category": "Category",
        "duration": "Duration (minutes)",
        "save_task": "Save & Add Task",
        "timer_title": "⏱️ FOCUS TIMER ARCADE",
        "timer_mode": "Select Timer Mode:",
        "pomodoro": "Pomodoro (25 Mins)",
        "custom": "Custom Duration",
        "task_board": "✨ TODAY'S TASK BOARD (+25 XP)",
        "footer_1": "DayBloom Pixel • Time Discipline Tracker",
        "footer_2": "Created since 2026 by Elicia",
        "footer_3": "Capstone Project SMA Kristen Saint John Harapan Indah — Arcade Edition"
    }
}

if "language" not in st.session_state:
    st.session_state.language = "ID"
if "is_logged_in" not in st.session_state:
    st.session_state.is_logged_in = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "streak_days" not in st.session_state:
    st.session_state.streak_days = 0  
if "last_active_date" not in st.session_state:
    st.session_state.last_active_date = str(date.today())
if "tasks_df" not in st.session_state:
    st.session_state.tasks_df = pd.DataFrame(columns=["No", "Selesai", "Kegiatan", "Kategori", "Durasi (mnt)"])
if "history" not in st.session_state:
    st.session_state.history = load_history()
if "active_page" not in st.session_state:
    st.session_state.active_page = "Halaman 1 • Overview"
if "user_name" not in st.session_state:
    st.session_state.user_name = "Elicia"
if "bonus_xp" not in st.session_state:
    st.session_state.bonus_xp = 0
if "spent_xp" not in st.session_state:
    st.session_state.spent_xp = 0
if "pet_hatched" not in st.session_state:
    st.session_state.pet_hatched = False
if "just_hatched_anim" not in st.session_state:
    st.session_state.just_hatched_anim = False
if "pet_note" not in st.session_state:
    st.session_state.pet_note = "egg is waiting to crack open (-10 XP)"
if "quote_idx" not in st.session_state:
    st.session_state.quote_idx = 0
if "timer_just_ended" not in st.session_state:
    st.session_state.timer_just_ended = False

if "food_count" not in st.session_state:
    st.session_state.food_count = 0
if "drink_count" not in st.session_state:
    st.session_state.drink_count = 0
if "sleep_count" not in st.session_state:
    st.session_state.sleep_count = 0

if "timer_mode" not in st.session_state:
    st.session_state.timer_mode = "Pomodoro (25 Menit)"
if "timer_total_seconds" not in st.session_state:
    st.session_state.timer_total_seconds = 25 * 60
if "timer_seconds" not in st.session_state:
    st.session_state.timer_seconds = 25 * 60
if "timer_running" not in st.session_state:
    st.session_state.timer_running = False

if "show_email" not in st.session_state:
    st.session_state.show_email = False
if "welcome_done" not in st.session_state:
    st.session_state.welcome_done = False
if "custom_theme" not in st.session_state:
    st.session_state.custom_theme = "Classic Mint (Hijau Pastel)"
if "custom_accent_color" not in st.session_state:
    st.session_state.custom_accent_color = "#6b8a6c"
if "bgm_enabled" not in st.session_state:
    st.session_state.bgm_enabled = False
if "custom_music_url" not in st.session_state:
    st.session_state.custom_music_url = "https://www.youtube.com/watch?v=jfKfPfyJRdk"

if "registered_users" not in st.session_state:
    st.session_state.registered_users = load_users_db()
if "notifications" not in st.session_state:
    st.session_state.notifications = []

t = translations[st.session_state.language]

today_str = str(date.today())
if st.session_state.last_active_date != today_str:
    last_date_obj = datetime.strptime(st.session_state.last_active_date, "%Y-%m-%d").date()
    delta_days = (date.today() - last_date_obj).days
    
    if delta_days == 1:
        completed_yesterday = int(st.session_state.tasks_df["Selesai"].sum()) if not st.session_state.tasks_df.empty else 0
        if completed_yesterday == 0:
            st.session_state.streak_days = 0 
    elif delta_days > 1:
        st.session_state.streak_days = 0 
        
    st.session_state.tasks_df = pd.DataFrame(columns=["No", "Selesai", "Kegiatan", "Kategori", "Durasi (mnt)"])
    st.session_state.last_active_date = today_str

theme_dict = {
    "Classic Mint (Hijau Pastel)": {
        "bg_app": "#f7f6f1",
        "card_bg": "#fffefa",
        "mint_bg": "#eff5ed",
        "peach_bg": "#fdf2ea",
        "btn_hover": "#456147",
        "border_color": "#3c453b",
        "grid_color": "rgba(107, 138, 108, 0.08)"
    },
    "Cherry Blossom (Pink Imut)": {
        "bg_app": "#fcf5f7",
        "card_bg": "#fffafc",
        "mint_bg": "#faedf2",
        "peach_bg": "#fce4ed",
        "btn_hover": "#ab4c6b",
        "border_color": "#4a353d",
        "grid_color": "rgba(214, 111, 145, 0.08)"
    },
    "Cyberpunk Neon (Gelap Keren)": {
        "bg_app": "#121216",
        "card_bg": "#1c1c24",
        "mint_bg": "#222a24",
        "peach_bg": "#2b1e26",
        "btn_hover": "#5c338f",
        "border_color": "#a275ff",
        "grid_color": "rgba(162, 117, 255, 0.08)"
    },
    "Sunset Peach (Senja Hangat)": {
        "bg_app": "#fdf8f5",
        "card_bg": "#ffffff",
        "mint_bg": "#faebe1",
        "peach_bg": "#fce0d2",
        "btn_hover": "#b8573d",
        "border_color": "#4d3830",
        "grid_color": "rgba(224, 122, 95, 0.08)"
    }
}

active_colors = theme_dict[st.session_state.custom_theme]
accent_color = st.session_state.custom_accent_color

completed_count = int(st.session_state.tasks_df["Selesai"].sum()) if not st.session_state.tasks_df.empty else 0
total_count = len(st.session_state.tasks_df)

if completed_count > 0 and st.session_state.streak_days == 0:
    st.session_state.streak_days = 1

# LOGIN PAGE
if not st.session_state.is_logged_in:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');
        .stApp {{
          background-color: {active_colors['bg_app']};
          color: {active_colors['border_color']};
          font-family: 'VT323', monospace;
          font-size: 21px;
          animation: pageFadeIn 0.5s ease-out;
        }}
        @keyframes pageFadeIn {{
          from {{ opacity: 0; transform: translateY(10px); }}
          to {{ opacity: 1; transform: translateY(0); }}
        }}
        .login-box {{
          max-width: 440px;
          margin: 50px auto;
          background: {active_colors['card_bg']};
          border: 3px solid {active_colors['border_color']};
          box-shadow: 6px 6px 0px {active_colors['border_color']};
          padding: 30px;
          text-align: center;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="login-box">
            <div style="font-family: 'Press Start 2P', monospace; font-size: 9px; margin-bottom: 15px; color: {accent_color};">DAYBLOOM ARCADE • LOGIN</div>
            <div style="font-size: 28px; font-weight: bold; margin-bottom: 8px;">Masuk dengan Email Aktif</div>
            <div style="font-size: 18px; color: #556254; margin-bottom: 10px;">Gunakan email asli kamu untuk mengaktifkan 5 Hari Free Trial & Pengingat Disiplin!</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    with st.form("login_form"):
        email_input = st.text_input("Alamat Email Asli", placeholder="contoh: nama@gmail.com")
        nama_input = st.text_input("Nama Panggilan", placeholder="contoh: Elicia")
        submitted = st.form_submit_button("Masuk ke Dunia Arcade 🚀", use_container_width=True)
        if submitted:
            clean_email = email_input.strip().lower()
            clean_name = nama_input.strip() if nama_input.strip() else "Elicia"
            
            if not is_valid_real_email(clean_email):
                st.error("⚠️ Format email tidak valid atau menggunakan domain palsu! Harap masukkan alamat email sungguhan.")
            else:
                st.session_state.is_logged_in = True
                st.session_state.user_email = clean_email
                st.session_state.user_name = clean_name
                
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                users_db = load_users_db()
                
                if clean_email not in users_db:
                    users_db[clean_email] = {
                        "name": clean_name,
                        "join_date": str(date.today()),
                        "last_login": now_str,
                        "login_count": 1,
                        "is_pro": False
                    }
                    st.session_state.notifications.append({
                        "time": now_str,
                        "msg": f"User baru mendaftar: {clean_name} ({clean_email})"
                    })
                else:
                    users_db[clean_email]["name"] = clean_name
                    users_db[clean_email]["last_login"] = now_str
                    users_db[clean_email]["login_count"] = users_db[clean_email].get("login_count", 1) + 1
                
                save_users_db(users_db)
                st.session_state.registered_users = users_db
                
                st.toast("🌱 Tanaman piksel menyambutmu!")
                st.success(f"⏰ **PENGINGAT DISIPLIN DIAKTIFKAN!** Selamat datang {clean_name}! Akun dan Trial 5 harimu resmi aktif.")
                time.sleep(2.0)
                st.rerun()
    st.stop()

ADMIN_EMAILS_RAHASIA = ["eliciamoriko1@gmail.com", "ellonlov27@gmail.com"]
is_current_user_admin = (st.session_state.user_email.strip().lower() in [e.lower() for e in ADMIN_EMAILS_RAHASIA])

st.session_state.registered_users = load_users_db()
current_user_data = st.session_state.registered_users.get(
    st.session_state.user_email,
    {"join_date": str(date.today()), "is_pro": False}
)
join_date_obj = datetime.strptime(current_user_data["join_date"], "%Y-%m-%d").date()
days_active = (date.today() - join_date_obj).days
is_trial_expired = (days_active >= 5) and (not current_user_data.get("is_pro", False)) and (not is_current_user_admin)

QUOTES = [
    "Small steps every day build a garden of big discipline.",
    "Fokus satu langkah kecil sekarang lebih baik daripada menunda semuanya.",
    "Konsistensi pelan-pelan selalu mengalahkan semangat sesaat.",
    "Istirahat cukup juga bagian dari disiplin biar tetap waras dan produktif.",
]

PLANT_LOADING_FRAMES = [
    "🌱  ~ ~ ~ 🌸🍀 ~ ~ ~  🌱",
    " 🌿   ~ ~ ~ 🦋🐛~ ~ ~   🌿",
    "🪴  ~ ~ ~ 🌸🍀~ ~ ~  🪴",
    " 🍀   ~ ~ ~  🦋🐛~ ~ ~   🍀",
    
]

EGG_PIXEL_SVG = """
<svg width="110" height="110" viewBox="0 0 16 16" style="image-rendering: pixelated;">
  <rect x="5" y="1" width="6" height="1" fill="#3c453b"/>
  <rect x="3" y="2" width="10" height="1" fill="#3c453b"/>
  <rect x="2" y="3" width="12" height="1" fill="#3c453b"/>
  <rect x="2" y="4" width="12" height="1" fill="#3c453b"/>
  <rect x="1" y="5" width="14" height="6" fill="#3c453b"/>
  <rect x="2" y="11" width="12" height="1" fill="#3c453b"/>
  <rect x="3" y="12" width="10" height="1" fill="#3c453b"/>
  <rect x="5" y="13" width="6" height="1" fill="#3c453b"/>
  <rect x="4" y="2" width="8" height="1" fill="#fffdfa"/>
  <rect x="3" y="3" width="10" height="1" fill="#fffdfa"/>
  <rect x="3" y="4" width="10" height="1" fill="#fffdfa"/>
  <rect x="2" y="5" width="12" height="5" fill="#fffdfa"/>
  <rect x="9" y="6" width="4" height="4" fill="#e5e0d5"/>
  <rect x="3" y="10" width="10" height="1" fill="#fffdfa"/>
  <rect x="4" y="11" width="8" height="1" fill="#e5e0d5"/>
</svg>
"""

BUNNY_STAGE_1 = """
<svg width="120" height="120" viewBox="0 0 20 20" style="image-rendering: pixelated;">
  <rect x="5" y="1" width="2" height="5" fill="#3c453b"/>
  <rect x="13" y="1" width="2" height="5" fill="#3c453b"/>
  <rect x="5" y="2" width="1" height="3" fill="#fca5b9"/>
  <rect x="13" y="2" width="1" height="3" fill="#fca5b9"/>
  <rect x="4" y="5" width="12" height="6" fill="#3c453b"/>
  <rect x="5" y="6" width="10" height="4" fill="#fffdfa"/>
  <rect x="6" y="7" width="2" height="2" fill="#231e1c"/>
  <rect x="7" y="7" width="1" height="1" fill="#fffdfa"/>
  <rect x="12" y="7" width="2" height="2" fill="#231e1c"/>
  <rect x="13" y="7" width="1" height="1" fill="#fffdfa"/>
  <rect x="5" y="9" width="2" height="1" fill="#fca5b9"/>
  <rect x="13" y="9" width="2" height="1" fill="#fca5b9"/>
  <rect x="9" y="8" width="2" height="1" fill="#eb6482"/>
  <rect x="9" y="9" width="2" height="1" fill="#231e1c"/>
  <rect x="5" y="11" width="10" height="5" fill="#3c453b"/>
  <rect x="6" y="12" width="8" height="3" fill="#fffdfa"/>
  <rect x="5" y="16" width="3" height="2" fill="#3c453b"/>
  <rect x="12" y="16" width="3" height="2" fill="#3c453b"/>
</svg>
"""

BUNNY_STAGE_2 = """
<svg width="120" height="120" viewBox="0 0 20 20" style="image-rendering: pixelated;">
  <rect x="4" y="0" width="2" height="6" fill="#3c453b"/>
  <rect x="14" y="0" width="2" height="6" fill="#3c453b"/>
  <rect x="4" y="1" width="1" height="4" fill="#fca5b9"/>
  <rect x="14" y="1" width="1" height="4" fill="#fca5b9"/>
  <rect x="9" y="3" width="2" height="2" fill="#6b8a6c"/>
  <rect x="3" y="5" width="14" height="6" fill="#3c453b"/>
  <rect x="4" y="6" width="12" height="4" fill="#fffdfa"/>
  <rect x="5" y="7" width="2" height="2" fill="#231e1c"/>
  <rect x="6" y="7" width="1" height="1" fill="#fffdfa"/>
  <rect x="13" y="7" width="2" height="2" fill="#231e1c"/>
  <rect x="14" y="7" width="1" height="1" fill="#fffdfa"/>
  <rect x="4" y="9" width="2" height="1" fill="#fca5b9"/>
  <rect x="14" y="9" width="2" height="1" fill="#fca5b9"/>
  <rect x="9" y="8" width="2" height="1" fill="#eb6482"/>
  <rect x="9" y="9" width="2" height="1" fill="#231e1c"/>
  <rect x="4" y="11" width="12" height="5" fill="#3c453b"/>
  <rect x="5" y="12" width="10" height="3" fill="#fffdfa"/>
  <rect x="4" y="11" width="12" height="1" fill="#f5c75d"/>
  <rect x="4" y="16" width="4" height="2" fill="#3c453b"/>
  <rect x="12" y="16" width="4" height="2" fill="#3c453b"/>
</svg>
"""

BUNNY_STAGE_3 = """
<svg width="120" height="120" viewBox="0 0 20 20" style="image-rendering: pixelated;">
  <rect x="3" y="0" width="2" height="6" fill="#3c453b"/>
  <rect x="15" y="0" width="2" height="6" fill="#3c453b"/>
  <rect x="3" y="1" width="1" height="4" fill="#fca5b9"/>
  <rect x="15" y="1" width="1" height="4" fill="#fca5b9"/>
  <rect x="7" y="1" width="6" height="2" fill="#f5c75d"/>
  <rect x="8" y="0" width="1" height="1" fill="#f5c75d"/>
  <rect x="11" y="0" width="1" height="1" fill="#f5c75d"/>
  <rect x="3" y="5" width="14" height="6" fill="#3c453b"/>
  <rect x="4" y="6" width="12" height="4" fill="#fffdfa"/>
  <rect x="5" y="7" width="2" height="2" fill="#231e1c"/>
  <rect x="6" y="7" width="1" height="1" fill="#fffdfa"/>
  <rect x="13" y="7" width="2" height="2" fill="#231e1c"/>
  <rect x="14" y="7" width="1" height="1" fill="#fffdfa"/>
  <rect x="9" y="8" width="2" height="1" fill="#eb6482"/>
  <rect x="9" y="9" width="2" height="1" fill="#231e1c"/>
  <rect x="3" y="11" width="14" height="5" fill="#f5c75d"/>
  <rect x="5" y="12" width="10" height="3" fill="#fffdfa"/>
  <rect x="3" y="16" width="4" height="2" fill="#3c453b"/>
  <rect x="13" y="16" width="4" height="2" fill="#3c453b"/>
</svg>
"""

if not st.session_state.welcome_done:
    plant_slot = st.empty()
    total_steps = len(PLANT_LOADING_FRAMES)
    for idx, frame_text in enumerate(PLANT_LOADING_FRAMES):
        with plant_slot.container():
            st.markdown(
                f"""
                <style>
                .welcome-overlay {{
                  background: {active_colors['card_bg']};
                  border: 3px solid {active_colors['border_color']};
                  box-shadow: 6px 6px 0px {active_colors['border_color']};
                  padding: 30px;
                  text-align: center;
                  font-family: 'VT323', monospace;
                  font-size: 24px;
                  color: {active_colors['border_color']};
                  margin-top: 100px;
                }}
                </style>
                <div class="welcome-overlay">
                  <div style="font-family:'Press Start 2P', monospace; font-size:10px; letter-spacing:1px; margin-bottom:12px; color:{accent_color};">DAYBLOOM PIXEL • PLANT GARDEN</div>
                  <div style="font-size:22px; font-weight:bold; margin-bottom:10px;">Halo {st.session_state.user_name}! 🔥 Streak: {st.session_state.streak_days} Hari</div>
                  <div style="font-size: 26px; animation: plantSway 1s ease-in-out infinite;">{frame_text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.progress((idx + 1) / total_steps, text="🌱 Menyiapkan kebun tanaman pixel...")
        time.sleep(0.55)
    plant_slot.empty()
    st.session_state.welcome_done = True
    st.toast("🌱 Tanaman piksel siap menyambutmu!")
    st.rerun()

with st.sidebar:
    selected_lang = st.selectbox(
        t["lang_label"],
        options=["ID", "EN"],
        format_func=lambda x: "🇮🇩 Bahasa Indonesia" if x == "ID" else "🇬🇧 English",
        key="lang_selector"
    )
    if selected_lang != st.session_state.language:
        st.session_state.language = selected_lang
        st.rerun()

    status_display_text = "Owner (Unlimited)" if is_current_user_admin else (f'{t["trial_active"]} ({max(0, 5 - days_active)} hari)')

    st.markdown(
        f"""<div class="db-card-mint" style="font-size:16px;">
            <strong>📧 {t['email_acc']}</strong><br>
            <span style="color: #556254; font-size:15px;">{st.session_state.user_email}</span><br><br>
            <strong>⏳ {t['account_status']}</strong><br>
            <span style="color: {'#b8573d' if is_trial_expired else '#456147'}; font-weight:bold;">{'Trial Berakhir' if is_trial_expired else status_display_text}</span><br><br>
            <strong>🔥 {t['streak']}</strong><br>
            <span class="db-fire-badge" style="color: #b8573d; font-size:20px; font-weight:bold;">{st.session_state.streak_days}</span>
        </div>""",
        unsafe_allow_html=True,
    )
    
    if st.button(f"🔄 {t['logout']}", use_container_width=True):
        st.session_state.is_logged_in = False
        st.session_state.welcome_done = False
        st.session_state.user_email = ""
        st.rerun()

    if is_current_user_admin:
        with st.expander("🛠️ Private Admin Panel (Rekap User)", expanded=True):
            users_list = load_users_db()
            st.markdown(f"**Total Pengunjung Terdaftar:** `{len(users_list)} Orang`")
            
            if users_list:
                df_users = pd.DataFrame([
                    {
                        "Email": k,
                        "Nama": v.get("name", "-"),
                        "Tgl Gabung": v.get("join_date", "-"),
                        "Login Terakhir": v.get("last_login", "-"),
                        "Total Login": v.get("login_count", 1),
                        "Status": "Pro" if v.get("is_pro", False) else "Trial"
                    }
                    for k, v in users_list.items()
                ])
                st.dataframe(df_users, use_container_width=True, hide_index=True)
                
                csv_users = df_users.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "📥 Unduh Rekap User (CSV)",
                    data=csv_users,
                    file_name="rekap_user_daybloom.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            else:
                st.caption("Belum ada user yang tercatat.")

    st.markdown(f"### 💿 {t['vinyl_player']}")
    
    vinyl_spin_class = "vinyl-disk vinyl-spinning" if st.session_state.bgm_enabled else "vinyl-disk"
    st.markdown(
        f"""
        <style>
        .vinyl-container {{
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          background: {active_colors['card_bg']};
          border: 2.5px solid {active_colors['border_color']};
          padding: 14px;
          margin-bottom: 12px;
          box-shadow: 3px 3px 0px {active_colors['border_color']};
          transition: transform 0.2s ease;
        }}
        .vinyl-container:hover {{
          transform: translateY(-2px);
        }}
        .vinyl-disk {{
          width: 110px;
          height: 110px;
          background: #1c1c1c;
          border-radius: 50%;
          border: 6px dashed #3c453b;
          position: relative;
          box-shadow: 0 4px 8px rgba(0,0,0,0.3);
        }}
        .vinyl-center {{
          width: 36px;
          height: 36px;
          background: {accent_color};
          border-radius: 50%;
          position: absolute;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          border: 2px solid #ffffff;
        }}
        @keyframes spinRecord {{
          0% {{ transform: rotate(0deg); }}
          100% {{ transform: rotate(360deg); }}
        }}
        .vinyl-spinning {{
          animation: spinRecord 2s linear infinite !important;
        }}
        </style>
        <div class="vinyl-container">
          <div class="{vinyl_spin_class}">
            <div class="vinyl-center"></div>
          </div>
          <div style="font-family:'Press Start 2P', monospace; font-size:7px; margin-top:10px; text-align:center;">
            {t['music_playing'] if st.session_state.bgm_enabled else t['music_paused']}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    bgm_toggle = st.checkbox("Putar Musik Piringan", value=st.session_state.bgm_enabled)
    if bgm_toggle != st.session_state.bgm_enabled:
        st.session_state.bgm_enabled = bgm_toggle
        st.rerun()

    custom_input_url = st.text_input(t["music_input"], value=st.session_state.custom_music_url)
    if custom_input_url != st.session_state.custom_music_url:
        st.session_state.custom_music_url = custom_input_url
        st.success("Link musik diperbarui!")
        st.rerun()

    if st.session_state.bgm_enabled:
        yt_url = st.session_state.custom_music_url
        if "youtube.com" in yt_url or "youtu.be" in yt_url:
            if "youtu.be/" in yt_url:
                yt_id = yt_url.split("youtu.be/")[1].split("?")[0]
            elif "v=" in yt_url:
                yt_id = yt_url.split("v=")[1].split("&")[0]
            else:
                yt_id = "jfKfPfyJRdk"
            
            st.markdown(
                f"""
                <iframe width="100%" height="80" src="https://www.youtube.com/embed/{yt_id}?autoplay=1&loop=1" 
                title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen style="margin-top:5px;">
                </iframe>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.audio(yt_url, format="audio/mp3", autoplay=True)

    st.markdown(f"### 🎨 {t['theme_label']}")
    selected_theme = st.selectbox(
        t["theme_label"],
        ["Classic Mint (Hijau Pastel)", "Cherry Blossom (Pink Imut)", "Cyberpunk Neon (Gelap Keren)", "Sunset Peach (Senja Hangat)"],
        key="theme_selector",
        label_visibility="collapsed"
    )
    if selected_theme != st.session_state.custom_theme:
        st.session_state.custom_theme = selected_theme
        st.rerun()

    chosen_color = st.color_picker(t["color_label"], accent_color)
    if chosen_color != st.session_state.custom_accent_color:
        st.session_state.custom_accent_color = chosen_color
        st.rerun()

st.markdown(
f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

.stApp {{
  background-color: {active_colors['bg_app']};
  background-image: 
    linear-gradient({active_colors['grid_color']} 1px, transparent 1px),
    linear-gradient(90deg, {active_colors['grid_color']} 1px, transparent 1px);
  background-size: 20px 20px;
  background-attachment: fixed;
  color: {active_colors['border_color']};
  font-family: 'VT323', monospace;
  font-size: 21px;
}}

@media (max-width: 768px) {{
  .stApp {{ font-size: 18px; }}
  div[data-testid="column"] {{ width: 100% !important; flex: 100% !important; min-width: 100% !important; }}
}}

@keyframes cardFloatIn {{
  0% {{ opacity: 0; transform: translateY(10px); }}
  100% {{ opacity: 1; transform: translateY(0); }}
}}

@keyframes fireGlowPulse {{
  0%, 100% {{ transform: scale(1) rotate(-3deg); filter: drop-shadow(0 0 2px rgba(224, 122, 95, 0.6)); }}
  50% {{ transform: scale(1.18) rotate(3deg); filter: drop-shadow(0 0 10px rgba(224, 122, 95, 0.95)); }}
}}

@keyframes pillPulse {{
  0%, 100% {{ box-shadow: 2px 2px 0px {active_colors['border_color']}; }}
  50% {{ box-shadow: 4px 4px 0px {accent_color}; transform: translateY(-1px); }}
}}

.db-fire-badge {{
  display: inline-block;
  animation: fireGlowPulse 1.6s ease-in-out infinite;
}}

.db-hero {{
  background: {active_colors['card_bg']};
  border: 3px solid {active_colors['border_color']};
  box-shadow: 6px 6px 0px {active_colors['border_color']};
  padding: 20px 24px;
  margin-bottom: 14px;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}}
.db-hero:hover {{
  transform: translate(-2px, -2px);
  box-shadow: 8px 8px 0px {active_colors['border_color']};
}}
.db-title {{
  font-family: 'Press Start 2P', monospace;
  font-size: 16px;
  line-height: 1.5;
  color: {active_colors['border_color']};
  margin: 4px 0 6px 0;
}}
.db-eyebrow {{
  font-family: 'Press Start 2P', monospace;
  font-size: 8px;
  letter-spacing: 1px;
  color: {accent_color};
}}
.db-card, .db-card-mint, .db-card-peach {{
  border: 3px solid {active_colors['border_color']};
  box-shadow: 4px 4px 0px {active_colors['border_color']};
  padding: 16px 20px;
  margin-bottom: 14px;
  animation: cardFloatIn 0.5s ease-out;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}}
.db-card {{ background: {active_colors['card_bg']}; }}
.db-card-mint {{ background: {active_colors['mint_bg']}; }}
.db-card-peach {{ background: {active_colors['peach_bg']}; }}

.db-card:hover, .db-card-mint:hover, .db-card-peach:hover {{
  transform: translate(-2px, -3px);
  box-shadow: 7px 7px 0px {active_colors['border_color']};
}}

.db-pill {{
  display: inline-block;
  font-family: 'Press Start 2P', monospace;
  font-size: 8px;
  background: #f7eed0;
  border: 2px solid {active_colors['border_color']};
  padding: 4px 8px;
  margin-right: 6px;
  box-shadow: 2px 2px 0px {active_colors['border_color']};
  color: #30352f;
}}
.db-pill-active {{
  display: inline-block;
  font-family: 'Press Start 2P', monospace;
  font-size: 8px;
  background: {accent_color};
  border: 2px solid {active_colors['border_color']};
  padding: 4px 8px;
  margin-right: 6px;
  color: #ffffff;
  animation: pillPulse 2s ease-in-out infinite;
}}
.db-pet-box {{
  background: {active_colors['card_bg']};
  border: 3px solid {active_colors['border_color']};
  box-shadow: 5px 5px 0px {active_colors['border_color']};
  padding: 20px;
  text-align: center;
  margin-bottom: 14px;
}}
.db-bunny-container {{
  display: inline-block;
  animation: dbBunnyBounce 1.4s ease-in-out infinite;
  margin: 6px 0;
}}
.db-garden-decor {{
  display: flex;
  justify-content: space-around;
  font-family: 'Press Start 2P', monospace;
  font-size: 9px;
  color: {accent_color};
  margin-bottom: 10px;
  letter-spacing: 2px;
  animation: plantSway 3s ease-in-out infinite;
}}
@keyframes plantSway {{
  0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
  50% {{ transform: translateY(-3px) rotate(2deg); }}
}}

.db-hourglass-box {{
  background: {active_colors['card_bg']};
  border: 3px solid {active_colors['border_color']};
  padding: 12px;
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 10px;
  box-shadow: inset 3px 3px 0px #d8d6c8;
}}
.db-hourglass-svg {{
  width: 52px;
  height: 52px;
  image-rendering: pixelated;
}}
.db-hourglass-active {{
  animation: dbSpinHourglass 2s steps(2, end) infinite;
}}
.db-glass-container {{
  flex: 1;
  height: 30px;
  background: #edf0e9;
  border: 2.5px solid {active_colors['border_color']};
  position: relative;
  overflow: hidden;
}}
.db-glass-fill {{
  height: 100%;
  background: linear-gradient(90deg, {accent_color}, #97b898);
  transition: width 0.4s ease;
}}
.db-glass-text {{
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-family: 'Press Start 2P', monospace;
  font-size: 7.5px;
  color: #30352f;
}}
.db-xp-track {{
  width: 100%;
  height: 14px;
  background: #edf0e9;
  border: 2.5px solid {active_colors['border_color']};
  margin-top: 8px;
  overflow: hidden;
}}
.db-xp-fill {{
  height: 100%;
  background: repeating-linear-gradient(
    -45deg,
    {accent_color},
    {accent_color} 6px,
    #97b898 6px,
    #97b898 12px
  );
  transition: width 0.5s ease;
}}
.db-footer {{
  margin-top: 28px;
  background: {active_colors['card_bg']};
  border: 3px solid {active_colors['border_color']};
  box-shadow: 4px 4px 0px {active_colors['border_color']};
  padding: 14px 18px;
  text-align: center;
  color: {active_colors['border_color']};
}}

.stButton > button, .stFormSubmitButton > button {{
  border-radius: 0px !important;
  border: 2.5px solid {active_colors['border_color']} !important;
  box-shadow: 3px 3px 0px {active_colors['border_color']} !important;
  background-color: {accent_color} !important;
  color: #ffffff !important;
  font-family: 'Press Start 2P', monospace !important;
  font-size: 8.5px !important;
  transition: all 0.15s ease !important;
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{
  background-color: {active_colors['btn_hover']} !important;
  transform: translate(-2px, -2px) !important;
  box-shadow: 5px 5px 0px {active_colors['border_color']} !important;
}}

@keyframes dbBunnyBounce {{
  0%, 100% {{ transform: translateY(0px) scale(1); }}
  50% {{ transform: translateY(-6px) scale(1.04); }}
}}
@keyframes dbSpinHourglass {{
  0%, 100% {{ transform: rotate(0deg); }}
  50% {{ transform: rotate(180deg); }}
}}
@keyframes bellRingZoom {{
  0% {{ transform: scale(0.5) rotate(0deg); opacity: 0; }}
  50% {{ transform: scale(1.3) rotate(-15deg); opacity: 1; }}
  70% {{ transform: scale(1.1) rotate(15deg); }}
  100% {{ transform: scale(1) rotate(0deg); opacity: 1; }}
}}
.bell-overlay-box {{
  position: fixed;
  top: 35%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: {active_colors['card_bg']};
  border: 4px solid {active_colors['border_color']};
  box-shadow: 8px 8px 0px {active_colors['border_color']};
  padding: 30px 50px;
  text-align: center;
  z-index: 99999;
  animation: bellRingZoom 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
}}
</style>""",
    unsafe_allow_html=True,
)

if is_trial_expired:
    st.markdown(
        f"""
        <div style="max-width: 600px; margin: 40px auto; background: {active_colors['card_bg']}; border: 3px solid {active_colors['border_color']}; box-shadow: 6px 6px 0px {active_colors['border_color']}; padding: 30px; text-align: center;">
            <div style="font-family: 'Press Start 2P', monospace; font-size: 10px; color: #b8573d; margin-bottom: 15px;">⚠️ 5-DAY FREE TRIAL EXPIRED</div>
            <div style="font-size: 28px; font-weight: bold; margin-bottom: 10px;">Masa Uji Coba Telah Habis</div>
            <div style="font-size: 18px; color: #556254; margin-bottom: 20px;">
                Halo <b>{st.session_state.user_name}</b>, masa uji coba 5 hari aplikasimu telah berakhir. Silakan lakukan pembayaran untuk berlangganan versi Pro!
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    col_pay1, col_pay2 = st.columns(2)
    with col_pay1:
        if st.button("💳 Langganan Pro (Rp 25.000 / Bulan)", use_container_width=True):
            users_db = load_users_db()
            if st.session_state.user_email in users_db:
                users_db[st.session_state.user_email]["is_pro"] = True
                save_users_db(users_db)
            st.session_state.notifications.append({
                "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "msg": f"🔔 PEMBAYARAN MASUK: {st.session_state.user_name} ({st.session_state.user_email}) telah berlangganan Pro!"
            })
            st.success("Pembayaran berhasil dikonfirmasi! Memuat ulang...")
            time.sleep(1.5)
            st.rerun()
    with col_pay2:
        if st.button("🔄 Ganti Akun Lain", use_container_width=True):
            st.session_state.is_logged_in = False
            st.session_state.welcome_done = False
            st.rerun()
    st.stop()

task_points = completed_count * 25
total_xp_raw = task_points + st.session_state.bonus_xp
current_xp = max(0, total_xp_raw - st.session_state.spent_xp)
current_level = 1 + (current_xp // 50)
badge_label = (
    "Garden Master" if current_xp >= 120 else ("Focus Buddy" if current_xp >= 60 else "Little Sprout")
)

total_care_actions = st.session_state.food_count + st.session_state.drink_count + st.session_state.sleep_count

if not st.session_state.pet_hatched:
    active_svg_sprite = EGG_PIXEL_SVG
    pet_label = "Egg (Unhatched)"
    pet_subtitle = "Telur Belum Menetas (-10 XP)"
    target_care_each = 5
else:
    if total_care_actions >= 35 or current_level >= 15:
        active_svg_sprite = BUNNY_STAGE_3
        pet_label = "Wow Crown Bunny (Level WOW 👑)"
        pet_subtitle = "Evolusi Tertinggi! Legenda Disiplin Saint John"
        target_care_each = 50
    elif total_care_actions >= 20 or current_level >= 10:
        active_svg_sprite = BUNNY_STAGE_3
        pet_label = "Royal Crown Bunny (Lv. 3)"
        pet_subtitle = "Target 35x Care Terbuka! Sangat Bahagia"
        target_care_each = 35
    elif total_care_actions >= 5 or current_level >= 5:
        active_svg_sprite = BUNNY_STAGE_2
        pet_label = "Super Bunny (Lv. 2)"
        pet_subtitle = "Target 20x Care Terbuka! Mulai Tangguh"
        target_care_each = 20
    else:
        active_svg_sprite = BUNNY_STAGE_1
        pet_label = "Baby Bunny (Lv. 1)"
        pet_subtitle = "Target awal 5x Care"
        target_care_each = 5

def try_crack_egg():
    if st.session_state.pet_hatched:
        return
    if current_xp < HATCH_COST_XP:
        st.warning(f"XP kamu {current_xp} XP, butuh {HATCH_COST_XP} XP untuk crack telur!")
        return
    st.session_state.spent_xp += HATCH_COST_XP
    st.session_state.pet_hatched = True
    st.session_state.just_hatched_anim = True
    st.session_state.pet_note = "you got a Pixel Bunny! (-10 XP used to hatch)"
    st.session_state.history = append_history(
        st.session_state.history,
        "Crack egg open (-10 XP) -> You got a Pixel Bunny!",
        "Pet Hatch",
        -HATCH_COST_XP,
    )
    st.toast("🌱🪴 Tanaman piksel rimbun menghiasi kebunmu!")
    st.success("🌱🪴 **TELUR MENETAS DI KEBUN!** Tanaman piksel tumbuh dengan subur dan indah! ✨")
    time.sleep(1.2)
    st.rerun()

def try_spend_care_xp(cost: int, action_type: str, action_label: str, status_msg: str):
    if current_xp < cost:
        st.warning(f"XP tidak cukup! Butuh {cost} XP, sedangkan XP kamu saat ini {current_xp} XP.")
        return
    st.session_state.spent_xp += cost
    
    if action_type == "food":
        st.session_state.food_count += 1
    elif action_type == "drink":
        st.session_state.drink_count += 1
    elif action_type == "sleep":
        st.session_state.sleep_count += 1

    st.session_state.pet_note = status_msg
    st.session_state.history = append_history(
        st.session_state.history,
        f"{action_label} (-{cost} XP) [Total: Food {st.session_state.food_count}, Drink {st.session_state.drink_count}, Sleep {st.session_state.sleep_count}]",
        "Pet Care",
        -cost,
    )
    st.rerun()

top_l, top_r = st.columns([8.3, 1.7])
with top_l:
    st.markdown(
        f"""<div class="db-hero"><div class="db-eyebrow">PIXEL ARCADE • SMA KRISTEN SAINT JOHN HARAPAN INDAH</div><div class="db-title">DayBloom Pixel Garden</div><div><span class="db-fire-badge">🔥</span> Daily Streak: {st.session_state.streak_days} Hari Beruntun!</div><div style="margin-top:8px;"><span class="db-pill">{pet_label.upper()}</span><span class="db-pill">LV.{current_level}</span><span class="db-pill">{badge_label}</span><span class="db-pill">{current_xp} XP</span></div></div>""",
        unsafe_allow_html=True,
    )
with top_r:
    st.write("")
    if st.button("✉️ Email", key="btn_email_top", use_container_width=True):
        st.session_state.show_email = not st.session_state.show_email
        st.rerun()

if st.session_state.show_email:
    score_pct = int((completed_count / total_count * 100)) if total_count > 0 else 0
    st.markdown(
        f"""<div class="db-card-peach"><strong>Email Digest</strong> — Halo {st.session_state.user_name} ({st.session_state.user_email}), hari ini kamu menyelesaikan <strong>{completed_count}/{total_count}</strong> target ({score_pct}%) dengan sisa <strong>{current_xp} XP</strong> dan streak aktif <strong>{st.session_state.streak_days} hari</strong>!</div>""",
        unsafe_allow_html=True,
    )

page_options = [t["nav_1"], t["nav_2"], t["nav_3"]]
selected_page = st.pills(
    "Navigasi Halaman",
    options=page_options,
    default=t["nav_1"],
    label_visibility="collapsed",
)
if selected_page and selected_page != st.session_state.active_page:
    st.session_state.active_page = selected_page
    st.rerun()

if st.session_state.active_page == t["nav_1"]:
    col_left, col_right = st.columns([5.0, 5.0])

    with col_left:
        today_date = date.today()
        current_weekday_idx = today_date.weekday() 
        
        days_list = [
            ("M", "Senin"), 
            ("T", "Selasa"), 
            ("W", "Rabu"), 
            ("T", "Kamis"), 
            ("F", "Jumat"), 
            ("S", "Sabtu"), 
            ("S", "Minggu")
        ]
        
        pills_html = ""
        for idx, (lbl, full_name) in enumerate(days_list):
            if idx == current_weekday_idx:
                pills_html += f'<span class="db-pill-active" title="{full_name} (Hari Ini)">{lbl}</span>'
            else:
                pills_html += f'<span class="db-pill" title="{full_name}">{lbl}</span>'

        formatted_date_str = today_date.strftime("%d %B %Y")

        st.markdown(
            f"""<div class="db-card-mint">
                <div class="db-garden-decor">🌱 🌿 [ PLANTS PIXEL GARDEN ] 🌿 🌱</div>
                <div style="font-size:26px;"><strong>Hello {st.session_state.user_name}</strong></div>
                <div>Welcome back to Daybloom Arcade! Selesaikan task pertamamu untuk menyalakan streak 🔥</div>
                <div style="font-size: 16px; margin-top: 6px; color: #556254;">📅 Hari Ini: <strong>{formatted_date_str}</strong></div>
                <div style="margin-top:8px;">{pills_html}</div>
            </div>""",
            unsafe_allow_html=True,
        )

        st.markdown('<div class="db-card"><strong>Weekly Productivity (Grafik Batang Estetik)</strong></div>', unsafe_allow_html=True)
        if not st.session_state.tasks_df.empty:
            df_wk = pd.DataFrame(
                {
                    "Periode": ["Hari Ini"],
                    "Jam": [float(st.session_state.tasks_df["Durasi (mnt)"].sum() / 60)]
                }
            )
            ch_wk = (
                alt.Chart(df_wk)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color=accent_color)
                .encode(
                    x=alt.X("Periode:N", title="Periode Aktif", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Jam:Q", title="Total Jam"),
                    tooltip=["Periode", "Jam"],
                )
                .properties(height=150)
            )
            st.altair_chart(ch_wk, use_container_width=True)
        else:
            st.info("Belum ada task yang ditambahkan. Tambahkan task untuk melihat grafik produktivitas.")

        st.markdown('<div class="db-card"><strong>Task Performance (3D Donut/Pie Chart)</strong></div>', unsafe_allow_html=True)
        tp1, tp2 = st.columns(2)
        score_today = int((completed_count / total_count * 100)) if total_count > 0 else 0
        
        with tp1:
            st.markdown(f'<div style="text-align:center; font-size:15px; margin-bottom:4px;"><strong>Today Score</strong></div>', unsafe_allow_html=True)
            if total_count > 0:
                df_pie = pd.DataFrame({
                    "Status": ["Selesai", "Belum"],
                    "Value": [completed_count, total_count - completed_count]
                })
                pie_chart = (
                    alt.Chart(df_pie)
                    .mark_arc(innerRadius=20, outerRadius=38, stroke="#3c453b", strokeWidth=2)
                    .encode(
                        theta=alt.Theta(field="Value", type="quantitative"),
                        color=alt.Color(field="Status", type="nominal", legend=alt.Legend(orient="bottom", title=None), scale=alt.Scale(domain=["Selesai", "Belum"], range=[accent_color, "#dcd6cd"])),
                        tooltip=["Status", "Value"]
                    )
                    .properties(width=120, height=105)
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(pie_chart, use_container_width=True)
                st.markdown(f'<div style="text-align:center; font-size:18px;"><strong>{score_today}%</strong></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="text-align:center; color:#777; padding:12px; font-size:15px;">Belum ada task. Pie chart disembunyikan sampai kamu menambahkan task!</div>', unsafe_allow_html=True)

        with tp2:
            st.markdown(f'<div style="text-align:center; font-size:15px; margin-bottom:4px;"><strong>Productivity Hours</strong></div>', unsafe_allow_html=True)
            if total_count > 0:
                df_hours_pie = pd.DataFrame({
                    "Metric": ["Aktif (2.5 h)", "Sisa (5.5 h)"],
                    "Hours": [2.5, 5.5]
                })
                radial_pie = (
                    alt.Chart(df_hours_pie)
                    .mark_arc(innerRadius=20, outerRadius=38, stroke="#3c453b", strokeWidth=2)
                    .encode(
                        theta=alt.Theta(field="Hours", type="quantitative"),
                        color=alt.Color(field="Metric", type="nominal", legend=alt.Legend(orient="bottom", title=None), scale=alt.Scale(domain=["Aktif (2.5 h)", "Sisa (5.5 h)"], range=[accent_color, "#edf0e9"])),
                        tooltip=["Metric", "Hours"]
                    )
                    .properties(width=120, height=105)
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(radial_pie, use_container_width=True)
                st.markdown('<div style="text-align:center; font-size:18px;"><strong>2.5 h</strong></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="text-align:center; color:#777; padding:12px; font-size:15px;">Belum ada task aktif.</div>', unsafe_allow_html=True)

        st.markdown(
            f"""<div class="db-card-peach" style="margin-top:14px;"><strong>Motivation Quote</strong> — "{QUOTES[st.session_state.quote_idx]}"</div>""",
            unsafe_allow_html=True,
        )
        if st.button("Ganti Quote", key="q_p1"):
            st.session_state.quote_idx = (st.session_state.quote_idx + 1) % len(QUOTES)
            st.rerun()

    with col_right:
        st.markdown(f'<div class="db-card"><strong>{t["add_task"]}</strong></div>', unsafe_allow_html=True)
        with st.form("form_add_task_arcade", clear_on_submit=True):
            new_kegiatan = st.text_input(t["task_name"], key="input_kegiatan")
            fc1, fc2 = st.columns(2)
            new_kategori = fc1.selectbox(t["category"], ["Belajar", "PR", "Rutinitas", "Ekskul", "Lainnya"], key="input_kategori")
            new_durasi = fc2.number_input(t["duration"], min_value=5, max_value=480, value=25, step=5, key="input_durasi")
            
            if st.form_submit_button(t["save_task"], use_container_width=True):
                if not new_kegiatan.strip():
                    st.warning("Nama kegiatan tidak boleh kosong ya!")
                else:
                    next_no = len(st.session_state.tasks_df) + 1
                    new_row = pd.DataFrame([{
                        "No": next_no,
                        "Selesai": False,
                        "Kegiatan": new_kegiatan.strip(),
                        "Kategori": new_kategori,
                        "Durasi (mnt)": int(new_durasi)
                    }])
                    if st.session_state.tasks_df.empty:
                        st.session_state.tasks_df = new_row
                    else:
                        st.session_state.tasks_df = pd.concat([st.session_state.tasks_df, new_row], ignore_index=True)
                    st.session_state.history = append_history(
                        st.session_state.history,
                        f"Tambah task: {new_kegiatan.strip()}",
                        new_kategori,
                        0,
                    )
                    st.success("Task berhasil ditambahkan ke task board!")
                    st.rerun()

        st.write("")

        st.markdown(
            f"""<div class="db-card-peach">
                <div class="db-eyebrow">{t['timer_title']}</div>
            """,
            unsafe_allow_html=True,
        )
        
        chosen_mode = st.radio(
            t["timer_mode"],
            [t["pomodoro"], t["custom"]],
            horizontal=True,
            key="radio_timer_mode"
        )

        if chosen_mode != st.session_state.timer_mode:
            st.session_state.timer_mode = chosen_mode
            st.session_state.timer_running = False
            if chosen_mode == t["pomodoro"]:
                st.session_state.timer_total_seconds = 25 * 60
                st.session_state.timer_seconds = 25 * 60
            st.rerun()

        if chosen_mode == t["custom"]:
            custom_mins = st.number_input("Durasi Custom (Menit Bebas):", min_value=1, max_value=1440, value=int(st.session_state.timer_total_seconds // 60), step=1, key="input_custom_mins")
            new_total_sec = int(custom_mins * 60)
            if new_total_sec != st.session_state.timer_total_seconds and not st.session_state.timer_running:
                st.session_state.timer_total_seconds = new_total_sec
                st.session_state.timer_seconds = new_total_sec
                st.rerun()

        mnt = st.session_state.timer_seconds // 60
        dtk = st.session_state.timer_seconds % 60
        tot_sec = max(1, st.session_state.timer_total_seconds)
        rem_sec = max(0, st.session_state.timer_seconds)
        glass_pct = int(((tot_sec - rem_sec) / tot_sec) * 100)
        
        spin_class = "db-hourglass-svg db-hourglass-active" if st.session_state.timer_running and st.session_state.timer_seconds > 0 else "db-hourglass-svg"

        hourglass_svg = (
            f'<svg class="{spin_class}" viewBox="0 0 16 16" shape-rendering="crispEdges">'
            '<path d="M2 1h12v2H13v2H12v2H10v2h2v2h1v2h1v2H2v-2h1v-2h1v-2h2V8H6V6H4V4H3V3H2V1z" fill="#3c453b"/>'
            '<path d="M4 3h8v2H10v2H8v2h2v2H4v-2h2V7H6V5H4V3z" fill="#f7e5d9"/>'
            f'<rect x="5" y="{max(5, 9 - int(glass_pct/25))}" width="6" height="{min(4, max(1, int(glass_pct/25)))}" fill="{accent_color}"/>'
            '</svg>'
        )

        st.markdown(
            f"""<div style="font-size:32px; margin-top:4px; text-align:center;"><strong>{mnt:02d}:{dtk:02d}</strong></div>
                <div class="db-hourglass-box">
                    {hourglass_svg}
                    <div class="db-glass-container">
                        <div class="db-glass-fill" style="width: {glass_pct}%;"></div>
                        <div class="db-glass-text">PROGRESS: {glass_pct}%</div>
                    </div>
                </div>""",
            unsafe_allow_html=True,
        )

        pm1, pm2, pm3 = st.columns(3)
        with pm1:
            if st.button("Start", key="pm_st", use_container_width=True):
                if st.session_state.timer_seconds > 0:
                    st.session_state.timer_running = True
                    st.rerun()
        with pm2:
            if st.button("Pause", key="pm_ps", use_container_width=True):
                st.session_state.timer_running = False
                st.rerun()
        with pm3:
            if st.button("Reset", key="pm_rs", use_container_width=True):
                st.session_state.timer_running = False
                st.session_state.timer_seconds = st.session_state.timer_total_seconds
                st.session_state.timer_just_ended = False
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        st.write("")

        st.markdown('<div class="db-card-mint">', unsafe_allow_html=True)
        st.markdown(f'<div class="db-eyebrow">{t["task_board"]}</div>', unsafe_allow_html=True)
        st.markdown('<div style="font-size:18px; margin-bottom:8px;"><strong>Arcade Task Manager</strong> — Centang status selesai di tabel interaktif bawah:</div>', unsafe_allow_html=True)

        if not st.session_state.tasks_df.empty:
            edited_df = st.data_editor(
                st.session_state.tasks_df,
                column_config={
                    "No": st.column_config.NumberColumn("No", width="small", disabled=True),
                    "Selesai": st.column_config.CheckboxColumn("Selesai", default=False),
                    "Kegiatan": st.column_config.TextColumn("Kegiatan", disabled=True),
                    "Kategori": st.column_config.TextColumn("Kategori", disabled=True),
                    "Durasi (mnt)": st.column_config.NumberColumn("Durasi (mnt)", disabled=True),
                },
                hide_index=True,
                use_container_width=True,
                key="arcade_task_editor"
            )

            if not edited_df.equals(st.session_state.tasks_df):
                st.session_state.tasks_df = edited_df
                st.rerun()
        else:
            st.info("Belum ada task yang ditambahkan. Silakan tambahkan task pada form di atas.")

        st.markdown('</div>', unsafe_allow_html=True)

elif st.session_state.active_page == t["nav_2"]:
    if st.session_state.just_hatched_anim and st.session_state.pet_hatched:
        st.markdown(
            f"""<div class="db-card-peach"><div class="db-eyebrow">HATCH CELEBRATION • ARCADE PETS</div><div style="font-size:24px;"><strong>🎉 Yeay! Telur Menetas Menjadi Baby Bunny!</strong></div><div>Rawat pet kamu melewati target 5x, 20x, 35x, hingga level WOW!</div></div>""",
            unsafe_allow_html=True,
        )
        if st.button("Tutup Banner", key="btn_dismiss_hatch"):
            st.session_state.just_hatched_anim = False
            st.rerun()

    p2_l, p2_r = st.columns([5.5, 4.5])

    with p2_l:
        status_kalimat = (
            "your egg hasn't hatched yet — need 10 XP to crack open"
            if not st.session_state.pet_hatched
            else f"your pet is {st.session_state.pet_note} (Evolusi: {pet_label})"
        )
            
        st.markdown(
            f"""<div class="db-card-mint">
                <div class="db-garden-decor">🌱 🌿 [ PLANTS PET GARDEN ] 🌿 🌱</div>
                <div style="font-size:26px;"><strong>Hello {st.session_state.user_name}</strong></div>
                <div>{status_kalimat}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        
        egg_bar_pct = 100 if st.session_state.pet_hatched else min(100, int((current_xp / HATCH_COST_XP) * 100))

        st.markdown(
            f"""<div class="db-pet-box">
                <div class="db-eyebrow">{pet_subtitle.upper()}</div>
                <div><div class="db-bunny-container">{active_svg_sprite}</div></div>
                <div><strong>{pet_label}</strong> • Lv.{current_level}</div>
                <div class="db-xp-track"><div class="db-xp-fill" style="width:{egg_bar_pct}%;"></div></div>
                <div style="margin-top:6px;color:#6f786d;">{'Target care berikutnya: ' + str(target_care_each) + 'x per aksi!' if st.session_state.pet_hatched else f'Crack cost: {HATCH_COST_XP} XP (Sisa XP: {current_xp})'}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        
        if not st.session_state.pet_hatched:
            if st.button("Crack the pet open (-10 XP)", key="btn_crack_left", use_container_width=True):
                try_crack_egg()

    with p2_r:
        e_col, b_col = st.columns(2)
        e_col.metric("Exp earned", f"{current_xp} XP", border=True)
        b_col.metric("Your badge", "Locked Egg" if not st.session_state.pet_hatched else pet_label, border=True)

        if not st.session_state.pet_hatched:
            st.markdown(
                """<div class="db-card-locked"><div><strong>TERKUNCI • Keep your pet healthy!</strong></div><div>Telur belum menetas. Klik tombol crack untuk membuka fitur perawatan.</div></div>""",
                unsafe_allow_html=True,
            )
            if st.button("Crack the pet open (-10 XP)", key="btn_crack_right", use_container_width=True):
                try_crack_egg()
        else:
            st.markdown(
                f"""<div class="db-card-mint">
                    <strong>TERBUKA • Care Progress (Target: {target_care_each}x)</strong><br>
                    🍖 Food: {st.session_state.food_count}/{target_care_each}<br>
                    🥤 Drinks: {st.session_state.drink_count}/{target_care_each}<br>
                    💤 Sleep: {st.session_state.sleep_count}/{target_care_each}
                </div>""",
                unsafe_allow_html=True,
            )
            c_fd, c_dr, c_sl = st.columns(3)
            with c_fd:
                if st.button("Food (-10 XP)", key="act_food", use_container_width=True):
                    try_spend_care_xp(10, "food", "Feed Pixel Bunny", "your bunny is eating yummy food! (-10 XP)")
            with c_dr:
                if st.button("Drinks (-5 XP)", key="act_drink", use_container_width=True):
                    try_spend_care_xp(5, "drink", "Give Pixel Bunny drink", "your bunny is sipping fresh drink! (-5 XP)")
            with c_sl:
                if st.button("Sleep (-20 XP)", key="act_sleep", use_container_width=True):
                    try_spend_care_xp(20, "sleep", "Pixel Bunny sleep & rest", "your bunny is sleeping peacefully! (-20 XP)")

else:
    st.markdown(
        f"""<div class="db-card-mint">
            <div class="db-eyebrow">ARCADE ANALYTICS • DATA DASHBOARD</div>
            <div style="font-size:24px;"><strong>DayBloom Arcade Analytics</strong></div>
            <div>Statistik performa kegiatan harian, grafik garis estetik (*line chart*), dan catatan audit gamifikasi.</div>
        </div>""",
        unsafe_allow_html=True,
    )

    if not st.session_state.tasks_df.empty:
        df_t = st.session_state.tasks_df
        per_kat = df_t.groupby("Kategori", as_index=False)["Durasi (mnt)"].sum()
        
        g1, g2 = st.columns(2)
        with g1:
            st.markdown('<div class="db-card"><strong>📈 Durasi per Kategori (Line Chart)</strong></div>', unsafe_allow_html=True)
            ch1 = (
                alt.Chart(per_kat)
                .mark_line(point=True, color=accent_color, strokeWidth=3.5)
                .encode(
                    x=alt.X("Kategori:N", title="Kategori", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Durasi (mnt):Q", title="Total Menit"),
                    tooltip=["Kategori", "Durasi (mnt)"],
                )
                .properties(height=260)
            )
            st.altair_chart(ch1, use_container_width=True)

        with g2:
            st.markdown('<div class="db-card"><strong>📈 Status Target (Line Chart)</strong></div>', unsafe_allow_html=True)
            done_cnt = int(df_t["Selesai"].sum())
            undone_cnt = len(df_t) - done_cnt
            df_st = pd.DataFrame({
                "Status": ["Selesai", "Belum Selesai"],
                "Jumlah": [done_cnt, undone_cnt]
            })
            ch2 = (
                alt.Chart(df_st)
                .mark_line(point=True, color="#df9f7c", strokeWidth=3.5)
                .encode(
                    x=alt.X("Status:N", title="Status", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Jumlah:Q", title="Jumlah Target"),
                    tooltip=["Status", "Jumlah"],
                )
                .properties(height=260)
            )
            st.altair_chart(ch2, use_container_width=True)

        st.markdown('<div class="db-card"><strong>📋 Master Task Arcade Board</strong></div>', unsafe_allow_html=True)
        st.dataframe(df_t, use_container_width=True)
    else:
        st.info("Belum ada data task untuk ditampilkan pada grafik.")

    st.markdown('<div class="db-card-mint" style="margin-top:20px;"><strong>📁 History Log & Audit Arcade</strong></div>', unsafe_allow_html=True)
    hc1, hc2, hc3 = st.columns([5, 1.8, 1.8])
    if st.session_state.history:
        csv_b = pd.DataFrame(st.session_state.history).to_csv(index=False).encode("utf-8")
        hc2.download_button("Unduh CSV", data=csv_b, file_name="history_daybloom.csv", mime="text/csv", use_container_width=True)
    else:
        hc2.button("Unduh CSV", disabled=True, use_container_width=True)
    if hc3.button("Hapus History", key="clr_h", use_container_width=True):
        st.session_state.history = clear_history()
        st.rerun()

    if not st.session_state.history:
        st.info("Belum ada history tersimpan.")
    else:
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)

st.markdown(
    f"""<div class="db-footer">
        <div><strong>DayBloom Pixel</strong> • Pelacak Disiplin Waktu</div>
        <div>{t['footer_2']}</div>
        <div>{t['footer_3']}</div>
    </div>""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------
# LOGIC TIMER PRESISI 00.00 + ALARM AUDIO HTML5 + OVERLAY BELL RAKSASA 5 DETIK
# ----------------------------------------------------
if st.session_state.timer_running:
    if st.session_state.timer_seconds > 0:
        time.sleep(1)
        st.session_state.timer_seconds -= 1
        st.rerun()
    else:
        st.session_state.timer_running = False
        st.session_state.timer_just_ended = True
        st.session_state.bonus_xp += 15
        st.session_state.pet_note = "your pixel bunny finished focus session!"
        st.session_state.history = append_history(st.session_state.history, "Pomodoro selesai", "Fokus", 15)
        st.rerun()

if st.session_state.timer_just_ended:
    st.markdown(
        """
        <audio autoplay>
          <source src="https://actions.google.com/sounds/v1/alarms/alarm_clock.ogg" type="audio/ogg">
        </audio>
        <div class="bell-overlay-box">
            <div style="font-size: 64px; animation: dbBunnyBounce 0.5s infinite;">🔔</div>
            <div style="font-family: 'Press Start 2P', monospace; font-size: 11px; color: #b8573d; margin-top: 10px;">WAKTU FOKUS SELESAI!</div>
            <div style="font-size: 24px; font-weight: bold; margin-top: 6px;">+15 XP Ditambahkan ke Akunmu! ✨</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    time.sleep(5.0)
    st.session_state.timer_just_ended = False
    st.rerun()