import json
import os
import re
import smtplib
import time
import urllib.parse
from datetime import date, datetime
from email.message import EmailMessage

import altair as alt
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

USERS_DB_FILE = "users_db.json"
CUSTOMER_QA_FILE = "customer_qa_db.json"
ALARM_MP3_URL = "https://actions.google.com/sounds/v1/alarms/digital_watch_alarm_long.mp3"
ADMIN_TRIAL_EMAIL = "ellonlov27@gmail.com"
MAX_PET_LEVEL = 50

EGG_OPTIONS = [
    {
        "id": "sprout",
        "name": "Sprout Egg",
        "pet_name": "Mossy Sprout",
        "cost_xp": 10,
        "desc": "Telur hijau mint berpola daun — biaya unlock 10 XP.",
        "bg_grad": "linear-gradient(145deg, #dff4ff 0%, #dcfce7 52%, #ffedd5 100%)",
    },
    {
        "id": "amber",
        "name": "Sunburst Egg",
        "pet_name": "Sunflare Fox",
        "cost_xp": 20,
        "desc": "Telur peach hangat bergaris senja — biaya unlock 20 XP.",
        "bg_grad": "linear-gradient(145deg, #ffe4e6 0%, #ffedd5 52%, #fef08a 100%)",
    },
    {
        "id": "starlight",
        "name": "Starlight Egg",
        "pet_name": "Nebula Owl",
        "cost_xp": 35,
        "desc": "Telur ungu lavender bertitik bintang — biaya unlock 35 XP.",
        "bg_grad": "linear-gradient(145deg, #ede9fe 0%, #fce7f3 52%, #e0f2fe 100%)",
    },
]

CATEGORY_STYLES = {
    "Belajar": ("#dbeafe", "#1e3a8a"),
    "PR": ("#fce7f3", "#831843"),
    "Rutinitas": ("#dcfce7", "#14532d"),
    "Ekskul": ("#fef3c7", "#78350f"),
    "Lainnya": ("#ede9fe", "#4c1d95"),
}


def escape_xml(text):
    teks = str(text)
    teks = teks.replace("&", "&")
    teks = teks.replace("<", "<")
    teks = teks.replace(">", ">")
    teks = teks.replace('"', '"')
    return teks


def hex_to_rgb(hex_color: str):
    hex_clean = (hex_color or "#6b8a6c").lstrip("#")
    if len(hex_clean) != 6:
        return (107, 138, 108)
    try:
        return tuple(int(hex_clean[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return (107, 138, 108)


def shift_hex_color(hex_color: str, delta: int = 55) -> str:
    r, g, b = hex_to_rgb(hex_color)
    r2 = max(0, min(255, r + delta))
    g2 = max(0, min(255, g - int(delta * 0.25)))
    b2 = max(0, min(255, b + delta))
    return f"#{r2:02x}{g2:02x}{b2:02x}"


def get_care_target_by_level(level: int) -> int:
    if level <= 3:
        return 15
    elif level <= 6:
        return 25
    elif level <= 15:
        return 35
    elif level <= 30:
        return 50
    else:
        return 75


def get_pet_evolution_info(egg_id: str, level: int, care_actions: int):
    names_by_egg = {
        "sprout": (
            "Mossy Sprout",
            "Sproutling",
            "Leaf Scout",
            "Flora Guardian",
            "Verdant Sovereign",
        ),
        "amber": (
            "Sunflare Fox",
            "Ember Cub",
            "Blaze Runner",
            "Solar Ranger",
            "Solstice Apex",
        ),
        "starlight": (
            "Nebula Owl",
            "Star Fledgling",
            "Comet Flyer",
            "Astral Sage",
            "Celestial Archon",
        ),
    }
    base_name, s1, s2, s3, s4 = names_by_egg.get(
        egg_id, ("Pixel Pet", "Stage 1", "Stage 2", "Stage 3", "Stage 4")
    )

    if level >= 16 or care_actions >= 35:
        return 4, s4, f"{base_name} • {s4}"
    elif level >= 7 or care_actions >= 25:
        return 3, s3, f"{base_name} • {s3}"
    elif level >= 4 or care_actions >= 15:
        return 2, s2, f"{base_name} • {s2}"
    else:
        return 1, s1, f"{base_name} • {s1}"


def build_trial_mailto_link(
    nama: str,
    email_user: str,
    paket: str,
    metode_bayar: str,
    catatan: str,
) -> str:
    subject = f"[Trial / Pembayaran DayBloom] {paket} - {nama}"
    body = (
        "Halo Owner,\n\n"
        "Ada pengajuan trial / pembayaran baru dari DayBloom Pixel:\n"
        f"- Nama: {nama}\n"
        f"- Email Pengaju: {email_user}\n"
        f"- Paket / Trial: {paket}\n"
        f"- Metode Pembayaran: {metode_bayar}\n"
        f"- Catatan: {catatan or '-'}\n"
    )
    query = urllib.parse.urlencode({"subject": subject, "body": body})
    return f"mailto:{ADMIN_TRIAL_EMAIL}?{query}"


def build_qa_saran_mailto_link(
    nama: str,
    email_user: str,
    topik: str,
    pesan: str,
) -> str:
    subject = f"[Q&A / Saran Customer DayBloom] {topik} - {nama}"
    body = (
        "Halo Owner DayBloom,\n\n"
        "Ada Q&A / Saran baru dari customer:\n"
        f"- Nama Customer: {nama}\n"
        f"- Email Balasan: {email_user}\n"
        f"- Topik: {topik}\n"
        f"- Isi Pesan:\n{pesan}\n"
    )
    query = urllib.parse.urlencode({"subject": subject, "body": body})
    return f"mailto:{ADMIN_TRIAL_EMAIL}?{query}"


def save_qa_submission_to_json(entry: dict):
    try:
        existing = []
        if os.path.exists(CUSTOMER_QA_FILE):
            with open(CUSTOMER_QA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    existing = loaded
        existing.append(entry)
        with open(CUSTOMER_QA_FILE, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def send_qa_email_via_smtp(
    owner_email: str,
    nama: str,
    email_user: str,
    topik: str,
    pesan: str,
) -> tuple[bool, str]:
    smtp_cfg = st.secrets.get("smtp", {}) if hasattr(st, "secrets") else {}
    host = smtp_cfg.get("host", "")
    port = int(smtp_cfg.get("port", 587))
    sender = smtp_cfg.get("sender", "")
    app_password = smtp_cfg.get("password", "")

    if not (host and sender and app_password and owner_email):
        return False, "SMTP belum dikonfigurasi."

    msg = EmailMessage()
    msg["Subject"] = f"[DayBloom Q&A / Saran] {topik} - {nama}"
    msg["From"] = sender
    msg["To"] = owner_email
    msg.set_content(
        "Pesan baru untuk Owner dari customer:\n"
        f"- Nama: {nama}\n"
        f"- Email Balasan: {email_user}\n"
        f"- Topik: {topik}\n\n"
        f"Isi Pesan:\n{pesan}\n"
    )

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.starttls()
            server.login(sender, app_password)
            server.send_message(msg)
        return True, "Pesan berhasil dikirim langsung ke email Owner!"
    except Exception as exc:
        return False, f"Gagal kirim otomatis ({exc})."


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


def persist_user_progress():
    email = st.session_state.get("user_email", "").strip().lower()
    if not email:
        return
    users_db = load_users_db()
    if email not in users_db:
        users_db[email] = {
            "name": st.session_state.get("user_name", "Elicia"),
            "join_date": str(date.today()),
            "last_login": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "login_count": 1,
            "is_pro": False,
        }

    tasks_records = (
        st.session_state.tasks_df.to_dict(orient="records")
        if not st.session_state.tasks_df.empty
        else []
    )

    users_db[email]["name"] = st.session_state.user_name
    users_db[email]["progress"] = {
        "streak_days": int(st.session_state.streak_days),
        "last_active_date": str(st.session_state.last_active_date),
        "bonus_xp": int(st.session_state.bonus_xp),
        "spent_xp": int(st.session_state.spent_xp),
        "focus_sessions_count": int(st.session_state.focus_sessions_count),
        "streak_shield_count": int(st.session_state.streak_shield_count),
        "selected_egg_idx": int(st.session_state.selected_egg_idx),
        "pet_hatched": bool(st.session_state.pet_hatched),
        "pet_note": st.session_state.pet_note,
        "food_count": int(st.session_state.food_count),
        "drink_count": int(st.session_state.drink_count),
        "sleep_count": int(st.session_state.sleep_count),
        "custom_theme": st.session_state.custom_theme,
        "custom_accent_color": st.session_state.custom_accent_color,
        "language": st.session_state.language,
        "history": st.session_state.history,
        "tasks": tasks_records,
    }
    save_users_db(users_db)
    st.session_state.registered_users = users_db


def load_user_progress_into_session(email: str, fallback_name: str):
    users_db = load_users_db()
    user_rec = users_db.get(email, {})
    prog = user_rec.get("progress", {})

    st.session_state.user_name = user_rec.get("name", fallback_name)
    st.session_state.streak_days = int(prog.get("streak_days", 0))
    st.session_state.last_active_date = prog.get("last_active_date", str(date.today()))
    st.session_state.bonus_xp = int(prog.get("bonus_xp", 100))
    st.session_state.spent_xp = int(prog.get("spent_xp", 0))
    st.session_state.focus_sessions_count = int(prog.get("focus_sessions_count", 0))
    st.session_state.streak_shield_count = int(prog.get("streak_shield_count", 0))
    st.session_state.selected_egg_idx = int(prog.get("selected_egg_idx", 0))
    st.session_state.pet_hatched = bool(prog.get("pet_hatched", False))
    st.session_state.pet_note = prog.get(
        "pet_note", "pilih telur dengan panah lalu unlock dengan XP"
    )
    st.session_state.food_count = int(prog.get("food_count", 0))
    st.session_state.drink_count = int(prog.get("drink_count", 0))
    st.session_state.sleep_count = int(prog.get("sleep_count", 0))
    st.session_state.custom_theme = prog.get(
        "custom_theme", "Classic Mint (Hijau Pastel)"
    )
    st.session_state.custom_accent_color = prog.get("custom_accent_color", "#6b8a6c")
    st.session_state.language = prog.get("language", "ID")

    saved_history = prog.get("history")
    if isinstance(saved_history, list):
        st.session_state.history = saved_history
    else:
        st.session_state.history = load_history()

    saved_tasks = prog.get("tasks", [])
    if saved_tasks:
        st.session_state.tasks_df = pd.DataFrame(saved_tasks)
    else:
        st.session_state.tasks_df = pd.DataFrame(
            columns=["No", "Selesai", "Kegiatan", "Kategori", "Durasi (mnt)"]
        )


def is_valid_real_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        return False
    blocked_domains = [
        "example.com",
        "test.com",
        "fake.com",
        "mailinator.com",
        "tempmail.com",
        "asdf.com",
    ]
    domain = email.split("@")[1].lower()
    if domain in blocked_domains:
        return False
    return True


def render_pixel_table_html(df: pd.DataFrame, border_color: str, accent_color: str) -> str:
    if df is None or df.empty:
        return ""
    grad_end = shift_hex_color(accent_color, 55)
    headers = "".join(f"<th>{escape_xml(col)}</th>" for col in df.columns)
    rows_html = []
    for _, row in df.iterrows():
        cells = []
        for col in df.columns:
            val = row[col]
            if col == "Selesai":
                badge = (
                    '<span class="px-tag-done">DONE</span>'
                    if bool(val)
                    else '<span class="px-tag-todo">TODO</span>'
                )
                cells.append(f"<td>{badge}</td>")
            elif col == "Kategori":
                bg_c, fg_c = CATEGORY_STYLES.get(str(val), ("#e0f2fe", "#0f172a"))
                cells.append(
                    f'<td><span class="px-cat-tag" style="background:{bg_c};color:{fg_c};">{escape_xml(val)}</span></td>'
                )
            elif col == "Durasi (mnt)":
                cells.append(f'<td><span class="px-dur-tag">{escape_xml(val)} mnt</span></td>')
            else:
                cells.append(f"<td>{escape_xml(val)}</td>")
        rows_html.append(f"<tr>{''.join(cells)}</tr>")
    return (
        f'<div class="px-table-wrap" style="--px-border:{border_color}; --px-accent:{accent_color}; --px-accent-end:{grad_end};">'
        f'<table class="px-table"><thead><tr>{headers}</tr></thead>'
        f"<tbody>{''.join(rows_html)}</tbody></table></div>"
    )


def build_donut_svg_complete(
    title: str,
    pct_val: float,
    center_label: str,
    leg_1: str,
    leg_2: str,
    criteria_text: str,
    user_accent: str,
    border_color: str,
    text_color: str,
) -> str:
    pct_clamped = max(0.0, min(100.0, float(pct_val)))
    grad_start = user_accent
    grad_end = shift_hex_color(user_accent, 55)
    sec_start = "#f472b6"
    sec_end = "#fb923c"

    radius = 32
    circumference = 2 * 3.14159265 * radius
    dash_1 = (pct_clamped / 100.0) * circumference
    uid = abs(hash(f"{title}_{user_accent}_{pct_clamped}_{center_label}_{criteria_text}")) % 1000000

    e_title = escape_xml(title)
    e_center = escape_xml(center_label)
    e_leg1 = escape_xml(leg_1)
    e_leg2 = escape_xml(leg_2)
    e_crit = escape_xml(criteria_text)

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 280 244" '
        f'style="width:100%;max-width:280px;height:auto;display:block;margin:0 auto;font-family:\'VT323\',monospace;">'
        f"<defs>"
        f'<linearGradient id="gMain_{uid}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{grad_start}" />'
        f'<stop offset="100%" stop-color="{grad_end}" />'
        f"</linearGradient>"
        f'<linearGradient id="gSub_{uid}" x1="100%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{sec_start}" />'
        f'<stop offset="100%" stop-color="{sec_end}" />'
        f"</linearGradient>"
        f'<linearGradient id="gLeg1_{uid}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{grad_start}" />'
        f'<stop offset="100%" stop-color="{grad_end}" />'
        f"</linearGradient>"
        f'<linearGradient id="gLeg2_{uid}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{sec_start}" />'
        f'<stop offset="100%" stop-color="{sec_end}" />'
        f"</linearGradient>"
        f"</defs>"
        f'<text x="140" y="22" text-anchor="middle" font-size="18" font-weight="bold" fill="{text_color}">{e_title}</text>'
        f'<g transform="translate(90, 30)">'
        f'<circle cx="50" cy="50" r="{radius}" fill="none" stroke="url(#gSub_{uid})" stroke-width="14" />'
        f'<circle cx="50" cy="50" r="{radius}" fill="none" stroke="url(#gMain_{uid})" stroke-width="14" '
        f'stroke-dasharray="{dash_1:.2f} {circumference:.2f}" transform="rotate(-90 50 50)" />'
        f'<circle cx="50" cy="50" r="{radius + 7}" fill="none" stroke="{border_color}" stroke-width="1.8" />'
        f'<circle cx="50" cy="50" r="{radius - 7}" fill="none" stroke="{border_color}" stroke-width="1.8" />'
        f'<text x="50" y="55" text-anchor="middle" font-size="16" font-weight="bold" fill="{text_color}">{e_center}</text>'
        f"</g>"
        f'<rect x="14" y="144" width="10" height="10" rx="5" fill="url(#gLeg1_{uid})" stroke="{border_color}" stroke-width="1.5" />'
        f'<text x="29" y="154" font-size="13.5" fill="{text_color}">{e_leg1}</text>'
        f'<rect x="148" y="144" width="10" height="10" rx="5" fill="url(#gLeg2_{uid})" stroke="{border_color}" stroke-width="1.5" />'
        f'<text x="163" y="154" font-size="13.5" fill="{text_color}">{e_leg2}</text>'
        f'<rect x="10" y="166" width="260" height="68" fill="#fef9c3" fill-opacity="0.45" stroke="{border_color}" stroke-width="1.5" />'
        f'<text x="140" y="184" text-anchor="middle" font-size="13.5" font-weight="bold" fill="{text_color}">Kriteria & Status Aktif</text>'
        f'<text x="140" y="203" text-anchor="middle" font-size="12.5" fill="{text_color}">{e_crit}</text>'
        f'<text x="140" y="222" text-anchor="middle" font-size="12.5" fill="{text_color}">Persentase: {pct_clamped:.1f}%</text>'
        f"</svg>"
    )


def render_dynamic_donut_svg(
    title: str,
    pct_val: float,
    center_label: str,
    leg_1: str,
    leg_2: str,
    criteria_text: str,
    user_accent: str,
    border_color: str,
    text_color: str,
    dl_key: str,
):
    svg_full = build_donut_svg_complete(
        title=title,
        pct_val=pct_val,
        center_label=center_label,
        leg_1=leg_1,
        leg_2=leg_2,
        criteria_text=criteria_text,
        user_accent=user_accent,
        border_color=border_color,
        text_color=text_color,
    )

    st.components.v1.html(
        f"""
        <div style="text-align:center;color:{text_color};width:100%;overflow:visible;">
          {svg_full}
        </div>
        """,
        height=268,
    )

    safe_name = title.lower().replace(" ", "_")
    st.download_button(
        f"📥 SVG {title}",
        data=svg_full.encode("utf-8"),
        file_name=f"{safe_name}.svg",
        mime="image/svg+xml",
        key=dl_key,
        use_container_width=True,
    )


def make_chart_gradient(start_hex: str, end_hex: str = "#f4a261") -> alt.Gradient:
    return alt.Gradient(
        gradient="linear",
        stops=[
            alt.GradientStop(color=start_hex, offset=0.0),
            alt.GradientStop(color=end_hex, offset=1.0),
        ],
        x1=0,
        y1=1,
        x2=0,
        y2=0,
    )


def render_mobile_bell_alert(mp3_url: str, border_color: str):
    st.components.v1.html(
        f"""
        <script>
          (function() {{
            const doc = window.parent ? window.parent.document : document;
            const win = window.parent || window;

            // Hapus pop-up lama jika masih ada
            const oldOverlay = doc.getElementById("dbParentBellOverlay");
            if (oldOverlay) oldOverlay.remove();

            // Inject keyframe animasi ke parent document
            if (!doc.getElementById("dbBellAnimStyle")) {{
              const styleEl = doc.createElement("style");
              styleEl.id = "dbBellAnimStyle";
              styleEl.textContent = `
                @keyframes dbPopIn {{
                  0% {{ opacity: 0; transform: scale(0.65) translateY(20px); }}
                  70% {{ opacity: 1; transform: scale(1.05) translateY(-4px); }}
                  100% {{ opacity: 1; transform: scale(1) translateY(0); }}
                }}
                @keyframes dbBellRing {{
                  0%, 100% {{ transform: rotate(0deg) scale(1); }}
                  15% {{ transform: rotate(-18deg) scale(1.15); }}
                  30% {{ transform: rotate(18deg) scale(1.15); }}
                  45% {{ transform: rotate(-14deg) scale(1.1); }}
                  60% {{ transform: rotate(14deg) scale(1.1); }}
                  75% {{ transform: rotate(-8deg) scale(1.05); }}
                }}
                @keyframes dbCardPulse {{
                  0%, 100% {{ box-shadow: 8px 8px 0px {border_color}, 0 0 0px rgba(224,122,95,0.0); }}
                  50% {{ box-shadow: 8px 8px 0px {border_color}, 0 0 26px rgba(224,122,95,0.85); }}
                }}
              `;
              doc.head.appendChild(styleEl);
            }}

            const overlay = doc.createElement("div");
            overlay.id = "dbParentBellOverlay";
            overlay.style.cssText = `
              position: fixed;
              inset: 0;
              width: 100vw;
              height: 100vh;
              background: rgba(15, 20, 16, 0.62);
              backdrop-filter: blur(2px);
              display: flex;
              align-items: center;
              justify-content: center;
              z-index: 9999999;
              padding: 16px;
            `;

            overlay.innerHTML = `
              <div id="dbParentBellCard" style="
                background: #fffefa;
                border: 4px solid {border_color};
                padding: 22px 24px;
                max-width: 430px;
                width: 100%;
                text-align: center;
                font-family: 'VT323', monospace;
                color: {border_color};
                animation: dbPopIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) forwards, dbCardPulse 1.1s ease-in-out infinite;
              ">
                <div style="
                  display: inline-block;
                  background: #fef08a;
                  border: 2.5px solid {border_color};
                  padding: 4px 10px;
                  font-family: 'Press Start 2P', monospace;
                  font-size: 8px;
                  margin-bottom: 12px;
                ">
                  ALARM • WAKTU HABIS
                </div>

                <div style="
                  font-size: 54px;
                  line-height: 1.1;
                  margin: 6px 0;
                  display: inline-block;
                  animation: dbBellRing 0.85s ease-in-out infinite;
                ">🔔</div>

                <div style="
                  font-family: 'Press Start 2P', monospace;
                  font-size: 12px;
                  color: #b8573d;
                  margin: 8px 0;
                ">
                  SESI FOKUS SELESAI!
                </div>

                <div style="
                  display: inline-block;
                  background: #dcfce7;
                  color: #14532d;
                  border: 2.5px solid {border_color};
                  padding: 5px 14px;
                  font-family: 'Press Start 2P', monospace;
                  font-size: 12px;
                  margin: 6px 0 12px 0;
                ">
                  +15 XP
                </div>

                <div style="font-size: 19px; color: #556254; margin-bottom: 14px;">
                  Menutup otomatis dalam <strong id="dbParentCountdown">5</strong> detik
                </div>

                <button id="dbParentBeepBtn" style="
                  font-family: 'Press Start 2P', monospace;
                  font-size: 9px;
                  padding: 11px 14px;
                  background: #e07a5f;
                  color: #ffffff;
                  border: 3px solid {border_color};
                  box-shadow: 3px 3px 0px {border_color};
                  cursor: pointer;
                  width: 100%;
                ">
                  🔊 BEEP BEEP BEEP (KLIK JIKA SUNYI)
                </button>

                <audio id="dbParentAudio" src="{mp3_url}" preload="auto"></audio>
              </div>
            `;

            doc.body.appendChild(overlay);

            let audioCtx = null;
            function playLoudBeepBeepBeep() {{
              try {{
                const AudioContextClass = win.AudioContext || win.webkitAudioContext;
                if (AudioContextClass) {{
                  if (!audioCtx) audioCtx = new AudioContextClass();
                  if (audioCtx.state === "suspended") {{
                    audioCtx.resume();
                  }}

                  const base = audioCtx.currentTime;
                  const hits = [0.0, 0.26, 0.52, 1.0, 1.26, 1.52, 2.0, 2.26, 2.52];
                  hits.forEach((offset) => {{
                    const osc = audioCtx.createOscillator();
                    const gain = audioCtx.createGain();
                    osc.type = "square";
                    osc.frequency.setValueAtTime(1520, base + offset);

                    gain.gain.setValueAtTime(0.001, base + offset);
                    gain.gain.linearRampToValueAtTime(0.45, base + offset + 0.015);
                    gain.gain.setValueAtTime(0.45, base + offset + 0.13);
                    gain.gain.exponentialRampToValueAtTime(0.0001, base + offset + 0.17);

                    osc.connect(gain);
                    gain.connect(audioCtx.destination);
                    osc.start(base + offset);
                    osc.stop(base + offset + 0.18);
                  }});
                }}
              }} catch (err) {{}}

              const aud = doc.getElementById("dbParentAudio");
              if (aud) {{
                aud.currentTime = 0;
                aud.play().catch(() => {{}});
              }}
            }}

            const btn = doc.getElementById("dbParentBeepBtn");
            if (btn) {{
              btn.addEventListener("click", playLoudBeepBeepBeep);
            }}

            setTimeout(playLoudBeepBeepBeep, 120);

            let left = 5;
            const cdEl = doc.getElementById("dbParentCountdown");
            const iv = setInterval(() => {{
              left -= 1;
              if (cdEl && left >= 0) cdEl.textContent = String(left);
              if (left <= 0) {{
                clearInterval(iv);
                const el = doc.getElementById("dbParentBellOverlay");
                if (el) el.remove();
              }}
            }}, 1000);
          }})();
        </script>
        """,
        height=10,
    )


def render_egg_svg(egg_id: str) -> str:
    palettes = {
        "sprout": ("#2f4f36", "#dcfce7", "#38bdf8"),
        "amber": ("#6e3526", "#ffedd5", "#fb7185"),
        "starlight": ("#3b2d63", "#ede9fe", "#f472b6"),
    }
    stroke, body, accent = palettes.get(egg_id, ("#3c453b", "#fffdfa", "#d8d6c8"))
    return (
        f'<svg width="108" height="108" viewBox="0 0 16 16" style="image-rendering:pixelated;display:block;">'
        f'<rect x="5" y="1" width="6" height="1" fill="{stroke}"/>'
        f'<rect x="3" y="2" width="10" height="1" fill="{stroke}"/>'
        f'<rect x="2" y="3" width="12" height="2" fill="{stroke}"/>'
        f'<rect x="1" y="5" width="14" height="6" fill="{stroke}"/>'
        f'<rect x="2" y="11" width="12" height="1" fill="{stroke}"/>'
        f'<rect x="3" y="12" width="10" height="1" fill="{stroke}"/>'
        f'<rect x="5" y="13" width="6" height="1" fill="{stroke}"/>'
        f'<rect x="4" y="2" width="8" height="2" fill="{body}"/>'
        f'<rect x="2" y="4" width="12" height="7" fill="{body}"/>'
        f'<rect x="4" y="11" width="8" height="1" fill="{body}"/>'
        f'<rect x="4" y="6" width="3" height="2" fill="{accent}"/>'
        f'<rect x="9" y="8" width="3" height="2" fill="{accent}"/>'
        f"</svg>"
    )


def render_pet_svg(egg_id: str, stage: int) -> str:
    px_size = {1: 108, 2: 122, 3: 136, 4: 150}.get(stage, 120)

    if egg_id == "sprout":
        aura = (
            '<rect x="2" y="4" width="2" height="2" fill="#bbf7d0"/><rect x="16" y="4" width="2" height="2" fill="#bbf7d0"/>'
            if stage >= 2
            else ""
        )
        wings = (
            '<rect x="1" y="8" width="3" height="4" fill="#86efac"/><rect x="16" y="8" width="3" height="4" fill="#86efac"/>'
            if stage >= 3
            else ""
        )
        crown = (
            '<rect x="7" y="0" width="6" height="1" fill="#facc15"/><rect x="8" y="1" width="4" height="1" fill="#fde047"/>'
            if stage >= 4
            else ""
        )
        sprout_top = (
            '<rect x="9" y="2" width="2" height="2" fill="#38bdf8"/><rect x="7" y="3" width="2" height="1" fill="#22c55e"/><rect x="11" y="3" width="2" height="1" fill="#22c55e"/>'
        )
        cheeks = (
            '<rect x="5" y="9" width="1" height="1" fill="#f472b6"/><rect x="14" y="9" width="1" height="1" fill="#f472b6"/>'
            if stage >= 2
            else ""
        )
        body = (
            '<rect x="4" y="5" width="12" height="10" fill="#4ade80"/><rect x="5" y="6" width="10" height="8" fill="#16a34a"/><rect x="6" y="6" width="8" height="7" fill="#4ade80"/><rect x="6" y="7" width="2" height="2" fill="#14261a"/><rect x="12" y="7" width="2" height="2" fill="#14261a"/><rect x="7" y="7" width="1" height="1" fill="#ffffff"/><rect x="13" y="7" width="1" height="1" fill="#ffffff"/><rect x="8" y="11" width="4" height="2" fill="#fef08a"/><rect x="5" y="15" width="3" height="2" fill="#16a34a"/><rect x="12" y="15" width="3" height="2" fill="#16a34a"/>'
        )
        if stage >= 3:
            body += '<rect x="8" y="8" width="4" height="1" fill="#dcfce7"/>'

    elif egg_id == "amber":
        aura = (
            '<rect x="2" y="3" width="2" height="2" fill="#fed7aa"/><rect x="16" y="3" width="2" height="2" fill="#fed7aa"/>'
            if stage >= 2
            else ""
        )
        wings = (
            '<rect x="1" y="9" width="3" height="5" fill="#fdba74"/><rect x="16" y="9" width="3" height="5" fill="#fdba74"/>'
            if stage >= 3
            else ""
        )
        crown = (
            '<rect x="7" y="0" width="6" height="1" fill="#facc15"/><rect x="9" y="1" width="2" height="1" fill="#fb7185"/>'
            if stage >= 4
            else ""
        )
        sprout_top = (
            '<rect x="4" y="2" width="2" height="2" fill="#ea580c"/><rect x="5" y="3" width="2" height="2" fill="#fb923c"/><rect x="14" y="2" width="2" height="2" fill="#ea580c"/><rect x="13" y="3" width="2" height="2" fill="#fb923c"/>'
        )
        cheeks = (
            '<rect x="5" y="9" width="1" height="1" fill="#fb7185"/><rect x="14" y="9" width="1" height="1" fill="#fb7185"/>'
            if stage >= 2
            else ""
        )
        body = (
            '<rect x="4" y="5" width="12" height="6" fill="#fb923c"/><rect x="5" y="10" width="10" height="2" fill="#fff7ed"/><rect x="6" y="7" width="2" height="2" fill="#29150d"/><rect x="12" y="7" width="2" height="2" fill="#29150d"/><rect x="7" y="7" width="1" height="1" fill="#ffffff"/><rect x="13" y="7" width="1" height="1" fill="#ffffff"/><rect x="9" y="9" width="2" height="1" fill="#29150d"/><rect x="5" y="12" width="10" height="4" fill="#fb923c"/><rect x="15" y="12" width="3" height="3" fill="#fde047"/><rect x="5" y="16" width="3" height="2" fill="#ea580c"/><rect x="12" y="16" width="3" height="2" fill="#ea580c"/>'
        )
        if stage >= 3:
            body += '<rect x="16" y="10" width="3" height="2" fill="#f97316"/>'

    else:
        aura = (
            '<rect x="2" y="3" width="2" height="2" fill="#ddd6fe"/><rect x="16" y="3" width="2" height="2" fill="#ddd6fe"/>'
            if stage >= 2
            else ""
        )
        wings = (
            '<rect x="1" y="7" width="3" height="6" fill="#c4b5fd"/><rect x="16" y="7" width="3" height="6" fill="#c4b5fd"/>'
            if stage >= 3
            else ""
        )
        crown = (
            '<rect x="7" y="0" width="6" height="1" fill="#facc15"/><rect x="9" y="1" width="2" height="1" fill="#38bdf8"/>'
            if stage >= 4
            else ""
        )
        sprout_top = (
            '<rect x="4" y="2" width="3" height="2" fill="#f472b6"/><rect x="13" y="2" width="3" height="2" fill="#f472b6"/>'
        )
        cheeks = (
            '<rect x="4" y="10" width="1" height="1" fill="#f472b6"/><rect x="15" y="10" width="1" height="1" fill="#f472b6"/>'
            if stage >= 2
            else ""
        )
        body = (
            '<rect x="4" y="4" width="12" height="12" fill="#a78bfa"/><rect x="5" y="6" width="4" height="4" fill="#f8f7ff"/><rect x="11" y="6" width="4" height="4" fill="#f8f7ff"/><rect x="6" y="7" width="2" height="2" fill="#19132b"/><rect x="12" y="7" width="2" height="2" fill="#19132b"/><rect x="9" y="9" width="2" height="2" fill="#facc15"/><rect x="6" y="12" width="8" height="3" fill="#7c3aed"/><rect x="7" y="13" width="6" height="1" fill="#f472b6"/><rect x="5" y="16" width="3" height="2" fill="#7c3aed"/><rect x="12" y="16" width="3" height="2" fill="#7c3aed"/>'
        )
        if stage >= 3:
            body += '<rect x="9" y="2" width="2" height="2" fill="#38bdf8"/>'

    glow_css = (
        "filter:drop-shadow(0 0 10px rgba(250,204,21,0.85));"
        if stage == 4
        else ("filter:drop-shadow(0 0 6px rgba(56,189,248,0.65));" if stage == 3 else "")
    )

    return (
        f'<svg width="{px_size}" height="{px_size}" viewBox="0 0 20 20" style="image-rendering:pixelated;display:block;{glow_css}">'
        f"{aura}{wings}{crown}{sprout_top}{body}{cheeks}</svg>"
    )


def render_badge_svg(badge_key: str) -> str:
    palettes = {
        "legend": ("#5c3d00", "#ffd166", "#fff3b0", "#ff9f1c"),
        "sprinter": ("#1b3b5a", "#72efdd", "#e0fbfc", "#48bfe3"),
        "caregiver": ("#4a2c40", "#ffafcc", "#ffe5ec", "#fb6f92"),
        "slayer": ("#2b4c32", "#95d5b2", "#d8f3dc", "#52b788"),
        "keeper": ("#592519", "#ff9e7d", "#ffe8e0", "#e07a5f"),
        "sprout": ("#3c453b", "#b7e4c7", "#eefaf0", "#74a879"),
    }
    stroke, body, hi, core = palettes.get(
        badge_key, ("#3c453b", "#b7e4c7", "#eefaf0", "#74a879")
    )
    return (
        f'<svg width="26" height="26" viewBox="0 0 12 12" style="image-rendering:pixelated;flex-shrink:0;display:block;">'
        f'<rect x="2" y="1" width="8" height="1" fill="{stroke}"/>'
        f'<rect x="1" y="2" width="10" height="5" fill="{stroke}"/>'
        f'<rect x="2" y="7" width="8" height="2" fill="{stroke}"/>'
        f'<rect x="3" y="9" width="6" height="1" fill="{stroke}"/>'
        f'<rect x="5" y="10" width="2" height="1" fill="{stroke}"/>'
        f'<rect x="2" y="2" width="8" height="5" fill="{body}"/>'
        f'<rect x="3" y="7" width="6" height="2" fill="{body}"/>'
        f'<rect x="5" y="9" width="2" height="1" fill="{body}"/>'
        f'<rect x="3" y="2" width="3" height="2" fill="{hi}"/>'
        f'<rect x="5" y="4" width="2" height="3" fill="{core}"/>'
        f"</svg>"
    )


translations = {
    "ID": {
        "title": "DayBloom Pixel • Kebun Disiplin",
        "streak": "Hari Beruntun",
        "email_acc": "Akun Email",
        "account_status": "Status Akun",
        "trial_active": "5-Day Free Trial Aktif",
        "logout": "Ganti Akun / Logout",
        "vinyl_player": "Pixel Vinyl Record Player",
        "music_playing": "♪ Now Playing Music",
        "music_paused": "⏸️ Vinyl Paused",
        "music_input": "🔗 Link YouTube atau Audio (.mp3)",
        "theme_label": "Preset Theme Web",
        "color_label": "Pilih Warna Utama (Aksen & Tombol)",
        "lang_label": "🌐 Pilih Bahasa / Language",
        "nav_1": "Overview",
        "nav_2": "Pet & Care",
        "nav_3": "Grafik & History",
        "nav_4": "Panduan",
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
        "footer_2": "Created since 2026 by Elicia",
        "footer_3": "Capstone Project SMA Kristen Saint John Harapan Indah — Arcade Edition",
    },
    "EN": {
        "title": "DayBloom Pixel • Discipline Garden",
        "streak": "Day Streak",
        "email_acc": "Email Account",
        "account_status": "Account Status",
        "trial_active": "5-Day Free Trial Active",
        "logout": "Switch Account / Logout",
        "vinyl_player": "Pixel Vinyl Record Player",
        "music_playing": "♪ Now Playing Music",
        "music_paused": "⏸️ Vinyl Paused",
        "music_input": "🔗 YouTube Link or Audio (.mp3)",
        "theme_label": "Web Theme Preset",
        "color_label": "Choose Primary Color (Accent & Buttons)",
        "lang_label": "🌐 Select Language / Pilih Bahasa",
        "nav_1": "Overview",
        "nav_2": "Pet & Care",
        "nav_3": "Charts & History",
        "nav_4": "Guide",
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
        "footer_2": "Created since 2026 by Elicia",
        "footer_3": "Capstone Project SMA Kristen Saint John Harapan Indah — Arcade Edition",
    },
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
    st.session_state.tasks_df = pd.DataFrame(
        columns=["No", "Selesai", "Kegiatan", "Kategori", "Durasi (mnt)"]
    )
if "history" not in st.session_state:
    st.session_state.history = load_history()
if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"
if "user_name" not in st.session_state:
    st.session_state.user_name = "Elicia"
if "bonus_xp" not in st.session_state:
    st.session_state.bonus_xp = 100
if "spent_xp" not in st.session_state:
    st.session_state.spent_xp = 0
if "focus_sessions_count" not in st.session_state:
    st.session_state.focus_sessions_count = 0
if "streak_shield_count" not in st.session_state:
    st.session_state.streak_shield_count = 0
if "selected_egg_idx" not in st.session_state:
    st.session_state.selected_egg_idx = 0
if "pet_hatched" not in st.session_state:
    st.session_state.pet_hatched = False
if "just_hatched_anim" not in st.session_state:
    st.session_state.just_hatched_anim = False
if "pet_note" not in st.session_state:
    st.session_state.pet_note = "pilih telur dengan panah lalu unlock dengan XP"
if "quote_idx" not in st.session_state:
    st.session_state.quote_idx = 0
if "timer_just_ended" not in st.session_state:
    st.session_state.timer_just_ended = False
if "admin_preview_trial_page" not in st.session_state:
    st.session_state.admin_preview_trial_page = False
if "trial_gform_open" not in st.session_state:
    st.session_state.trial_gform_open = False
if "trial_submissions" not in st.session_state:
    st.session_state.trial_submissions = []
if "customer_qa_open" not in st.session_state:
    st.session_state.customer_qa_open = False
if "customer_qa_submissions" not in st.session_state:
    st.session_state.customer_qa_submissions = []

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
        completed_yesterday = (
            int(st.session_state.tasks_df["Selesai"].sum())
            if not st.session_state.tasks_df.empty
            else 0
        )
        if completed_yesterday == 0:
            if st.session_state.streak_shield_count > 0:
                st.session_state.streak_shield_count -= 1
                st.session_state.history = append_history(
                    st.session_state.history,
                    "Streak Shield otomatis dipakai! Streak terjaga.",
                    "Streak Shield",
                    0,
                )
            else:
                st.session_state.streak_days = 0
    elif delta_days > 1:
        st.session_state.streak_days = 0

    st.session_state.tasks_df = pd.DataFrame(
        columns=["No", "Selesai", "Kegiatan", "Kategori", "Durasi (mnt)"]
    )
    st.session_state.last_active_date = today_str
    if st.session_state.is_logged_in:
        persist_user_progress()

theme_dict = {
    "Classic Mint (Hijau Pastel)": {
        "bg_app": "#f7f6f1",
        "card_bg": "#fffefa",
        "mint_bg": "#eff5ed",
        "peach_bg": "#fdf2ea",
        "btn_hover": "#456147",
        "border_color": "#3c453b",
        "grid_color": "rgba(107, 138, 108, 0.08)",
    },
    "Cherry Blossom (Pink Imut)": {
        "bg_app": "#fcf5f7",
        "card_bg": "#fffafc",
        "mint_bg": "#faedf2",
        "peach_bg": "#fce4ed",
        "btn_hover": "#ab4c6b",
        "border_color": "#4a353d",
        "grid_color": "rgba(214, 111, 145, 0.08)",
    },
    "Cyberpunk Neon (Gelap Keren)": {
        "bg_app": "#121216",
        "card_bg": "#1c1c24",
        "mint_bg": "#222a24",
        "peach_bg": "#2b1e26",
        "btn_hover": "#5c338f",
        "border_color": "#a275ff",
        "grid_color": "rgba(162, 117, 255, 0.08)",
    },
    "Sunset Peach (Senja Hangat)": {
        "bg_app": "#fdf8f5",
        "card_bg": "#ffffff",
        "mint_bg": "#faebe1",
        "peach_bg": "#fce0d2",
        "btn_hover": "#b8573d",
        "border_color": "#4d3830",
        "grid_color": "rgba(224, 122, 95, 0.08)",
    },
}

active_colors = theme_dict[st.session_state.custom_theme]
accent_color = st.session_state.custom_accent_color

completed_count = (
    int(st.session_state.tasks_df["Selesai"].sum())
    if not st.session_state.tasks_df.empty
    else 0
)
total_count = len(st.session_state.tasks_df)

if completed_count > 0 and st.session_state.streak_days == 0:
    st.session_state.streak_days = 1

# LOGIN PAGE
if not st.session_state.is_logged_in:
    st.markdown(
        f"<style>@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');.stApp{{background-color:{active_colors['bg_app']};color:{active_colors['border_color']};font-family:'VT323',monospace;font-size:21px;}}.login-box{{max-width:440px;margin:50px auto;background:{active_colors['card_bg']};border:3px solid {active_colors['border_color']};box-shadow:6px 6px 0px {active_colors['border_color']};padding:30px;text-align:center;}}</style>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="login-box"><div style="font-family:\'Press Start 2P\',monospace;font-size:9px;margin-bottom:15px;color:{accent_color};">DAYBLOOM ARCADE • LOGIN</div><div style="font-size:28px;font-weight:bold;margin-bottom:8px;">Masuk dengan Email Aktif</div><div style="font-size:18px;color:#556254;margin-bottom:10px;">Gunakan email asli kamu untuk mengaktifkan 5 Hari Free Trial, mendapatkan <strong>100 XP Awal</strong>, dan menyimpan seluruh progres perjalananmu!</div></div>',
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
                st.error(
                    "⚠️ Format email tidak valid atau menggunakan domain palsu! Harap masukkan alamat email sungguhan."
                )
            else:
                st.session_state.is_logged_in = True
                st.session_state.user_email = clean_email
                st.session_state.admin_preview_trial_page = False

                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                users_db = load_users_db()

                if clean_email not in users_db:
                    users_db[clean_email] = {
                        "name": clean_name,
                        "join_date": str(date.today()),
                        "last_login": now_str,
                        "login_count": 1,
                        "is_pro": False,
                    }
                    save_users_db(users_db)
                    load_user_progress_into_session(clean_email, clean_name)
                    st.session_state.history = append_history(
                        st.session_state.history,
                        "Welcome Bonus Pengguna Baru (+100 XP)",
                        "Starter Bonus",
                        100,
                    )
                    persist_user_progress()
                    st.session_state.notifications.append(
                        {
                            "time": now_str,
                            "msg": f"User baru mendaftar: {clean_name} ({clean_email})",
                        }
                    )
                else:
                    users_db[clean_email]["last_login"] = now_str
                    users_db[clean_email]["login_count"] = (
                        users_db[clean_email].get("login_count", 1) + 1
                    )
                    if nama_input.strip():
                        users_db[clean_email]["name"] = clean_name
                    save_users_db(users_db)
                    load_user_progress_into_session(clean_email, clean_name)
                    persist_user_progress()

                st.toast("🌱 Progres akunmu dimuat!")
                st.success(
                    f"⏰ **SELAMAT DATANG KEMBALI, {st.session_state.user_name}!** Progres dan XP kamu siap digunakan."
                )
                time.sleep(1.0)
                st.rerun()
    st.stop()

ADMIN_EMAILS_RAHASIA = ["eliciamoriko1@gmail.com", "ellonlov27@gmail.com"]
is_current_user_admin = st.session_state.user_email.strip().lower() in [
    e.lower() for e in ADMIN_EMAILS_RAHASIA
]

st.session_state.registered_users = load_users_db()
current_user_data = st.session_state.registered_users.get(
    st.session_state.user_email,
    {"join_date": str(date.today()), "is_pro": False},
)
join_date_obj = datetime.strptime(current_user_data["join_date"], "%Y-%m-%d").date()
days_active = (date.today() - join_date_obj).days
remaining_trial_days = max(0, 5 - days_active)
is_trial_expired = (
    (days_active >= 5)
    and (not current_user_data.get("is_pro", False))
    and (not is_current_user_admin)
) or (is_current_user_admin and st.session_state.admin_preview_trial_page)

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

st.markdown(
    f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');
.stApp{{background-color:{active_colors['bg_app']};background-image:linear-gradient({active_colors['grid_color']} 1px,transparent 1px),linear-gradient(90deg,{active_colors['grid_color']} 1px,transparent 1px);background-size:20px 20px;background-attachment:fixed;color:{active_colors['border_color']};font-family:'VT323',monospace;font-size:21px;}}
@media (max-width:768px){{.stApp{{font-size:18px;}}div[data-testid="column"]{{width:100%!important;flex:100%!important;min-width:100%!important;}}}}
@keyframes cardFloatIn{{0%{{opacity:0;transform:translateY(10px);}}100%{{opacity:1;transform:translateY(0);}}}}
@keyframes fireGlowPulse{{0%,100%{{transform:scale(1) rotate(-3deg);filter:drop-shadow(0 0 2px rgba(224,122,95,0.6));}}50%{{transform:scale(1.18) rotate(3deg);filter:drop-shadow(0 0 10px rgba(224,122,95,0.95));}}}}
@keyframes gradShift{{0%{{background-position:0% 50%;}}50%{{background-position:100% 50%;}}100%{{background-position:0% 50%;}}}}
@keyframes waveFillUp{{0%{{transform:translateY(100%);opacity:0.35;}}100%{{transform:translateY(0%);opacity:0.9;}}}}
.db-badge-frame{{display:inline-flex;align-items:center;gap:6px;padding:5px 10px;border:2.5px solid {active_colors['border_color']};box-shadow:3px 3px 0px {active_colors['border_color']};color:#1f261e;font-family:'Press Start 2P',monospace;font-size:8px;background:linear-gradient(120deg,#dff4ff,#ffe4e6,#ede9fe,#fef08a,#dff4ff);background-size:280% 280%;animation:gradShift 4s ease infinite;}}
.welcome-wave-wrap{{position:relative;overflow:hidden;background:{active_colors['card_bg']};border:3px solid {active_colors['border_color']};box-shadow:6px 6px 0px {active_colors['border_color']};padding:34px 24px;text-align:center;margin-top:70px;}}
.welcome-wave-fill{{position:absolute;left:0;right:0;bottom:0;background:linear-gradient(180deg,rgba(125,211,252,0.35) 0%,rgba(116,168,121,0.5) 55%,rgba(244,114,182,0.38) 100%);animation:waveFillUp 2.2s ease-out forwards;z-index:0;}}
.welcome-wave-content{{position:relative;z-index:1;}}
.db-fire-badge{{display:inline-block;animation:fireGlowPulse 1.6s ease-in-out infinite;}}
.db-hero{{background:linear-gradient(125deg,{active_colors['card_bg']} 0%,{active_colors['mint_bg']} 60%,{active_colors['peach_bg']} 100%);border:3px solid {active_colors['border_color']};box-shadow:6px 6px 0px {active_colors['border_color']};padding:20px 24px;margin-bottom:14px;}}
.db-title{{font-family:'Press Start 2P',monospace;font-size:16px;line-height:1.5;color:{active_colors['border_color']};margin:4px 0 6px 0;}}
.db-eyebrow{{font-family:'Press Start 2P',monospace;font-size:8px;letter-spacing:1px;color:{accent_color};}}
.db-card,.db-card-mint,.db-card-peach,.db-card-locked{{border:3px solid {active_colors['border_color']};box-shadow:4px 4px 0px {active_colors['border_color']};padding:16px 20px;margin-bottom:14px;animation:cardFloatIn 0.45s ease-out;}}
.db-card,.db-card-locked{{background:{active_colors['card_bg']};}}
.db-card-mint{{background:linear-gradient(135deg,{active_colors['mint_bg']} 0%,#e0f2fe 100%);}}
.db-card-peach{{background:linear-gradient(135deg,{active_colors['peach_bg']} 0%,#fce7f3 100%);}}
.db-pill{{display:inline-block;font-family:'Press Start 2P',monospace;font-size:8px;background:#fef9c3;border:2px solid {active_colors['border_color']};padding:4px 8px;margin-right:6px;box-shadow:2px 2px 0px {active_colors['border_color']};color:#30352f;}}
.db-pill-active{{display:inline-block;font-family:'Press Start 2P',monospace;font-size:8px;background:linear-gradient(120deg,{accent_color},#f4a261);border:2px solid {active_colors['border_color']};padding:4px 8px;margin-right:6px;color:#ffffff;box-shadow:2px 2px 0px {active_colors['border_color']};}}
div[data-testid="stVerticalBlockBorderWrapper"]{{background:{active_colors['card_bg']}!important;border:3px solid {active_colors['border_color']}!important;border-radius:0px!important;box-shadow:5px 5px 0px {active_colors['border_color']}!important;padding:14px!important;}}
.px-table-wrap{{overflow-x:auto;border:3px solid var(--px-border,#3c453b);box-shadow:5px 5px 0px var(--px-border,#3c453b);background:{active_colors['card_bg']};margin-top:8px;margin-bottom:12px;}}
.px-table{{width:100%;border-collapse:collapse;font-family:'VT323',monospace;font-size:20px;}}
.px-table thead tr{{background:linear-gradient(90deg,var(--px-accent,#2563eb),#7c3aed,var(--px-accent-end,#ec4899));color:#ffffff;}}
.px-table th{{font-family:'Press Start 2P',monospace;font-size:8px;line-height:1.4;text-align:left;padding:10px 12px;border-right:1.5px dashed rgba(255,255,255,0.45);border-bottom:3px solid var(--px-border,#3c453b);}}
.px-table td{{padding:8px 12px;border-right:1.5px dashed rgba(60,69,59,0.35);border-bottom:1.5px solid rgba(60,69,59,0.22);}}
.px-table tbody tr:nth-child(even){{background:rgba(56,189,248,0.10);}}
.px-tag-done{{display:inline-block;font-family:'Press Start 2P',monospace;font-size:7px;padding:3px 7px;background:#4ade80;color:#14261a;border:2px solid #3c453b;box-shadow:2px 2px 0px #3c453b;}}
.px-tag-todo{{display:inline-block;font-family:'Press Start 2P',monospace;font-size:7px;padding:3px 7px;background:#fef08a;color:#3c453b;border:2px solid #3c453b;box-shadow:2px 2px 0px #3c453b;}}
.px-cat-tag{{display:inline-block;font-family:'Press Start 2P',monospace;font-size:7px;padding:3px 7px;border:2px solid #3c453b;box-shadow:2px 2px 0px #3c453b;}}
.px-dur-tag{{display:inline-block;font-family:'Press Start 2P',monospace;font-size:7px;padding:3px 7px;background:#e0f2fe;color:#0f172a;border:2px solid #3c453b;}}
.db-bunny-container{{display:inline-block;animation:dbBunnyBounce 1.4s ease-in-out infinite;margin:6px 0;}}
.db-garden-decor{{display:flex;justify-content:space-around;font-family:'Press Start 2P',monospace;font-size:9px;color:{accent_color};margin-bottom:10px;letter-spacing:2px;}}
.db-hourglass-box{{background:{active_colors['card_bg']};border:3px solid {active_colors['border_color']};padding:12px;display:flex;align-items:center;gap:14px;margin-top:10px;box-shadow:inset 3px 3px 0px #d8d6c8;}}
.db-hourglass-svg{{width:52px;height:52px;image-rendering:pixelated;}}
.db-hourglass-active{{animation:dbSpinHourglass 2s steps(2,end) infinite;}}
.db-glass-container{{flex:1;height:30px;background:#edf0e9;border:2.5px solid {active_colors['border_color']};position:relative;overflow:hidden;}}
.db-glass-fill{{height:100%;background:linear-gradient(90deg,{accent_color},#38bdf8);transition:width 0.4s ease;}}
.db-glass-text{{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-family:'Press Start 2P',monospace;font-size:7.5px;color:#30352f;}}
.db-xp-track{{width:100%;height:14px;background:#edf0e9;border:2.5px solid {active_colors['border_color']};margin-top:8px;overflow:hidden;}}
.db-xp-fill{{height:100%;background:linear-gradient(90deg,{accent_color},#38bdf8,#f472b6);transition:width 0.5s ease;}}
.db-footer{{margin-top:28px;background:{active_colors['card_bg']};border:3px solid {active_colors['border_color']};box-shadow:4px 4px 0px {active_colors['border_color']};padding:14px 18px;text-align:center;color:{active_colors['border_color']};}}
.stButton > button,.stFormSubmitButton > button,.stDownloadButton > button{{border-radius:0px!important;border:2.5px solid {active_colors['border_color']}!important;box-shadow:3px 3px 0px {active_colors['border_color']}!important;background-color:{accent_color}!important;color:#ffffff!important;font-family:'Press Start 2P',monospace!important;font-size:8.5px!important;transition:all 0.15s ease!important;}}
.stButton > button:hover,.stFormSubmitButton > button:hover,.stDownloadButton > button:hover{{background-color:{active_colors['btn_hover']}!important;transform:translate(-2px,-2px)!important;box-shadow:5px 5px 0px {active_colors['border_color']}!important;}}
@keyframes dbBunnyBounce{{0%,100%{{transform:translateY(0px) scale(1);}}50%{{transform:translateY(-6px) scale(1.04);}}}}
@keyframes dbSpinHourglass{{0%,100%{{transform:rotate(0deg);}}50%{{transform:rotate(180deg);}}}}
</style>""",
    unsafe_allow_html=True,
)

if not st.session_state.welcome_done:
    plant_slot = st.empty()
    total_steps = len(PLANT_LOADING_FRAMES)
    for idx, frame_text in enumerate(PLANT_LOADING_FRAMES):
        fill_pct = int(((idx + 1) / total_steps) * 100)
        with plant_slot.container():
            st.markdown(
                f'<div class="welcome-wave-wrap" style="color:{active_colors["border_color"]};"><div class="welcome-wave-fill" style="height:{fill_pct}%;"></div><div class="welcome-wave-content"><div style="font-family:\'Press Start 2P\',monospace;font-size:10px;letter-spacing:1px;margin-bottom:12px;color:{accent_color};">DAYBLOOM PIXEL • WAVE GARDEN ({fill_pct}%)</div><div style="font-size:24px;font-weight:bold;margin-bottom:10px;">Halo {st.session_state.user_name}! 🔥 Streak: {st.session_state.streak_days} Hari</div><div style="font-size:26px;">{frame_text}</div></div></div>',
                unsafe_allow_html=True,
            )
            st.progress(
                (idx + 1) / total_steps,
                text=f"🌊 Mengisi ombak & kebun tanaman pixel... {fill_pct}%",
            )
        time.sleep(0.5)
    plant_slot.empty()
    st.session_state.welcome_done = True
    st.toast("🌱 Welcome user!")
    st.rerun()

if is_trial_expired:
    st.markdown(
        f'<div style="max-width:640px;margin:36px auto;background:{active_colors["card_bg"]};border:3px solid {active_colors["border_color"]};box-shadow:6px 6px 0px {active_colors["border_color"]};padding:28px;text-align:center;"><div style="font-family:\'Press Start 2P\',monospace;font-size:10px;color:#b8573d;margin-bottom:14px;">⏳ 5-DAY FREE TRIAL WINDOW</div><div style="font-size:28px;font-weight:bold;margin-bottom:10px;">Status Masa Uji Coba 5 Hari</div><div style="font-size:18px;color:#556254;margin-bottom:18px;">Halo <b>{st.session_state.user_name}</b> ({st.session_state.user_email}), paket <strong>5-Day Free Trial</strong> aktif selama 5 hari sejak bergabung (<b>{current_user_data.get("join_date", str(date.today()))}</b>, hari aktif ke-<b>{days_active}</b>, sisa <b>{remaining_trial_days} hari</b>).</div><div style="background:linear-gradient(120deg,#e0f2fe,#fce7f3);border:2px solid {active_colors["border_color"]};padding:12px;font-size:17px;margin-bottom:10px;">✅ 5 Hari Gratis: Task Board, Focus Timer, Pet & Care, Grafik, & Penyimpanan Progres<br>💎 Pro Unlimited: Akses tanpa batas waktu + prioritas fitur baru</div></div>',
        unsafe_allow_html=True,
    )

    col_pay1, col_pay2, col_pay3 = st.columns(3)
    with col_pay1:
        if st.button("💳 Form Trial / Bayar", key="btn_trial_form_expired", use_container_width=True):
            st.session_state.trial_gform_open = not st.session_state.trial_gform_open
            st.rerun()
    with col_pay2:
        if is_current_user_admin and st.button(
            "🛠️ Keluar Preview Trial", use_container_width=True
        ):
            st.session_state.admin_preview_trial_page = False
            st.rerun()
        elif not is_current_user_admin and st.button(
            "🔄 Ganti Akun Lain", use_container_width=True
        ):
            st.session_state.is_logged_in = False
            st.session_state.welcome_done = False
            st.rerun()
    with col_pay3:
        if st.button("🚪 Logout", key="trial_logout_btn", use_container_width=True):
            persist_user_progress()
            st.session_state.is_logged_in = False
            st.session_state.welcome_done = False
            st.rerun()

    if st.session_state.trial_gform_open:
        with st.container(border=True):
            st.markdown("**Form Trial & Pembayaran (Kirim ke Owner)**")
            with st.form("gform_trial_expired_form"):
                t_nama = st.text_input("Nama Lengkap *", value=st.session_state.user_name)
                t_email = st.text_input("Email Pengaju *", value=st.session_state.user_email)
                t_paket = st.selectbox(
                    "Paket / Trial *", ["5-Day Trial", "Pro Monthly", "Pro Yearly"]
                )
                t_bayar = st.selectbox(
                    "Metode Pembayaran *", ["Trial", "Transfer Bank", "QRIS / E-Wallet"]
                )
                t_catatan = st.text_area(
                    "Catatan / Bukti Bayar", placeholder="Tulis catatan atau info pembayaran..."
                )
                if st.form_submit_button("Kirim ke Owner", use_container_width=True):
                    if not t_nama.strip() or not t_email.strip():
                        st.error("Nama dan email wajib diisi.")
                    else:
                        rec = {
                            "waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "nama": t_nama.strip(),
                            "email": t_email.strip(),
                            "paket": t_paket,
                            "metode": t_bayar,
                            "catatan": t_catatan.strip(),
                        }
                        st.session_state.trial_submissions.append(rec)
                        m_link = build_trial_mailto_link(
                            rec["nama"],
                            rec["email"],
                            rec["paket"],
                            rec["metode"],
                            rec["catatan"],
                        )
                        st.success("Pengajuan tersimpan! Klik tombol di bawah untuk kirim ke Owner.")
                        st.link_button("✉️ Kirim ke Owner", m_link, use_container_width=True)
    st.stop()

task_points = completed_count * 25
total_xp_raw = task_points + st.session_state.bonus_xp
current_xp = max(0, total_xp_raw - st.session_state.spent_xp)
raw_level = 1 + (current_xp // 50)
display_level = min(MAX_PET_LEVEL, raw_level)
is_max_pet_level = raw_level >= MAX_PET_LEVEL
target_care_each = get_care_target_by_level(display_level)

total_care_actions = (
    st.session_state.food_count
    + st.session_state.drink_count
    + st.session_state.sleep_count
)

if current_xp >= 150 and st.session_state.streak_days >= 3:
    badge_key = "legend"
    badge_label = "Arcade Garden Legend"
elif st.session_state.focus_sessions_count >= 2:
    badge_key = "sprinter"
    badge_label = "Focus Sprinter"
elif total_care_actions >= 5:
    badge_key = "caregiver"
    badge_label = "Pet Caregiver"
elif completed_count >= 3:
    badge_key = "slayer"
    badge_label = "Task Slayer"
elif st.session_state.streak_days >= 1:
    badge_key = "keeper"
    badge_label = "Streak Keeper"
else:
    badge_key = "sprout"
    badge_label = "Little Sprout"

badge_svg_icon = render_badge_svg(badge_key)
selected_egg = EGG_OPTIONS[st.session_state.selected_egg_idx % len(EGG_OPTIONS)]

if not st.session_state.pet_hatched:
    pet_stage = 0
    stage_title = "Unhatched"
    active_svg_sprite = render_egg_svg(selected_egg["id"])
    pet_label = f"{selected_egg['name']} (Unhatched)"
    pet_subtitle = f"Unlock {selected_egg['cost_xp']} XP -> {selected_egg['pet_name']}"
else:
    pet_stage, stage_title, pet_label = get_pet_evolution_info(
        selected_egg["id"], display_level, total_care_actions
    )
    active_svg_sprite = render_pet_svg(selected_egg["id"], pet_stage)
    pet_subtitle = f"Evolusi Stage {pet_stage}/4 • Target {target_care_each}x Care"


def try_crack_egg():
    if st.session_state.pet_hatched:
        return
    cost = selected_egg["cost_xp"]
    if current_xp < cost:
        st.warning(
            f"XP kamu {current_xp} XP, butuh {cost} XP untuk membuka {selected_egg['name']}!"
        )
        return
    st.session_state.spent_xp += cost
    st.session_state.pet_hatched = True
    st.session_state.just_hatched_anim = True
    st.session_state.pet_note = (
        f"you got {selected_egg['pet_name']}! (-{cost} XP used to hatch)"
    )
    st.session_state.history = append_history(
        st.session_state.history,
        f"Crack {selected_egg['name']} (-{cost} XP) -> You got {selected_egg['pet_name']}!",
        "Pet Hatch",
        -cost,
    )
    persist_user_progress()
    st.toast(f"🌱 {selected_egg['pet_name']} menetas di kebunmu!")
    st.success(f"🌱 **{selected_egg['pet_name'].upper()} MENETAS DI KEBUN!** ✨")
    time.sleep(0.8)
    st.rerun()


def try_spend_care_xp(cost: int, action_type: str, action_label: str, status_msg: str):
    if current_xp < cost:
        st.warning(
            f"XP tidak cukup! Butuh {cost} XP, sedangkan XP kamu saat ini {current_xp} XP."
        )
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
    persist_user_progress()
    st.rerun()


total_task_minutes = (
    int(st.session_state.tasks_df["Durasi (mnt)"].sum())
    if not st.session_state.tasks_df.empty
    else 0
)
if total_task_minutes >= 240:
    coach_status = (
        f"⚠️ Overloaded ({total_task_minutes} mnt) — pecah tugas biar tidak burnout."
    )
elif total_task_minutes >= 120:
    coach_status = (
        f"🌿 Padat Terukur ({total_task_minutes} mnt) — ingat jeda istirahat tiap sesi."
    )
else:
    coach_status = (
        f"✨ Aman & Terkendali ({total_task_minutes} mnt) — ritme pas buat fokus."
    )

with st.sidebar:
    selected_lang = st.selectbox(
        t["lang_label"],
        options=["ID", "EN"],
        format_func=lambda x: "🇮🇩 Bahasa Indonesia" if x == "ID" else "🇬🇧 English",
        index=0 if st.session_state.language == "ID" else 1,
        key="lang_selector",
    )
    if selected_lang != st.session_state.language:
        st.session_state.language = selected_lang
        persist_user_progress()
        st.rerun()

    status_display_text = (
        "Owner (Unlimited)"
        if is_current_user_admin
        else f'{t["trial_active"]} ({remaining_trial_days}/5 hari)'
    )

    st.markdown(
        f'<div class="db-card-mint" style="font-size:16px;"><strong>📧 {t["email_acc"]}</strong><br><span style="color:#556254;font-size:15px;">{st.session_state.user_email}</span><br><br><strong>⏳ {t["account_status"]}</strong><br><span style="color:{"#b8573d" if is_trial_expired else "#456147"};font-weight:bold;">{status_display_text}</span><br><br><strong>🔥 {t["streak"]}</strong><br><span class="db-fire-badge" style="color:#b8573d;font-size:20px;font-weight:bold;">{st.session_state.streak_days}</span> • 🛡️ {st.session_state.streak_shield_count}</div>',
        unsafe_allow_html=True,
    )

    if st.button(f"🔄 {t['logout']}", use_container_width=True):
        persist_user_progress()
        st.session_state.is_logged_in = False
        st.session_state.welcome_done = False
        st.session_state.admin_preview_trial_page = False
        st.session_state.user_email = ""
        st.rerun()

    if is_current_user_admin:
        with st.expander("🛠️ Private Admin Panel & Form Trial", expanded=True):
            users_list = load_users_db()
            st.markdown(f"**Total Pengunjung Terdaftar:** `{len(users_list)} Orang`")
            st.caption(
                f"5-Day Trial Info: Sisa {remaining_trial_days} hari dari 5 hari (Hari ke-{days_active})."
            )

            adm_c1, adm_c2 = st.columns(2)
            with adm_c1:
                if st.button(
                    "⏳ Tampilan 5 Hari Trial", key="adm_btn_trial", use_container_width=True
                ):
                    st.session_state.admin_preview_trial_page = True
                    st.rerun()
            with adm_c2:
                if st.button(
                    "📝 Form Trial (GForm)", key="adm_btn_gform", use_container_width=True
                ):
                    st.session_state.trial_gform_open = not st.session_state.trial_gform_open
                    st.rerun()

            if st.session_state.trial_gform_open:
                st.caption("Target kirim: ke Owner")
                with st.form("sidebar_gform_trial"):
                    gf_nama = st.text_input("Nama *", value=st.session_state.user_name)
                    gf_email = st.text_input("Email *", value=st.session_state.user_email)
                    gf_paket = st.selectbox(
                        "Paket Trial *", ["5-Day Trial", "Pro Monthly", "Pro Yearly"]
                    )
                    gf_bayar = st.selectbox(
                        "Pembayaran *", ["Trial", "Transfer Bank", "QRIS / E-Wallet"]
                    )
                    gf_catatan = st.text_input("Catatan", placeholder="Opsional")
                    if st.form_submit_button("Kirim ke Owner", use_container_width=True):
                        if not gf_nama.strip() or not gf_email.strip():
                            st.error("Nama & email wajib diisi.")
                        else:
                            entry = {
                                "waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "nama": gf_nama.strip(),
                                "email": gf_email.strip(),
                                "paket": gf_paket,
                                "pembayaran": gf_bayar,
                                "catatan": gf_catatan.strip(),
                            }
                            st.session_state.trial_submissions.append(entry)
                            mailto_href = build_trial_mailto_link(
                                entry["nama"],
                                entry["email"],
                                entry["paket"],
                                entry["pembayaran"],
                                entry["catatan"],
                            )
                            st.success("Tercatat! Klik tombol di bawah untuk kirim ke Owner.")
                            st.link_button(
                                "✉️ Kirim ke Owner", mailto_href, use_container_width=True
                            )

            if st.session_state.trial_submissions:
                st.markdown("**Riwayat Form Trial / Bayar:**")
                st.markdown(
                    render_pixel_table_html(
                        pd.DataFrame(st.session_state.trial_submissions),
                        active_colors["border_color"],
                        accent_color,
                    ),
                    unsafe_allow_html=True,
                )

            if users_list:
                df_users = pd.DataFrame(
                    [
                        {
                            "Email": k,
                            "Nama": v.get("name", "-"),
                            "Tgl Gabung": v.get("join_date", "-"),
                            "Login Terakhir": v.get("last_login", "-"),
                            "Total Login": v.get("login_count", 1),
                            "Status": "Pro" if v.get("is_pro", False) else "5-Day Trial",
                        }
                        for k, v in users_list.items()
                    ]
                )
                st.markdown(
                    render_pixel_table_html(
                        df_users, active_colors["border_color"], accent_color
                    ),
                    unsafe_allow_html=True,
                )

                csv_users = df_users.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "📥 Unduh Rekap User (CSV)",
                    data=csv_users,
                    file_name="rekap_user_daybloom.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

    st.markdown(f"### 💿 {t['vinyl_player']}")

    vinyl_spin_class = (
        "vinyl-disk vinyl-spinning" if st.session_state.bgm_enabled else "vinyl-disk"
    )
    st.markdown(
        f'<style>.vinyl-container{{display:flex;flex-direction:column;align-items:center;justify-content:center;background:{active_colors["card_bg"]};border:2.5px solid {active_colors["border_color"]};padding:14px;margin-bottom:12px;box-shadow:3px 3px 0px {active_colors["border_color"]};}}.vinyl-disk{{width:110px;height:110px;background:#1c1c1c;border-radius:50%;border:6px dashed #3c453b;position:relative;}}.vinyl-center{{width:36px;height:36px;background:{accent_color};border-radius:50%;position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);border:2px solid #ffffff;}}@keyframes spinRecord{{0%{{transform:rotate(0deg);}}100%{{transform:rotate(360deg);}}}}.vinyl-spinning{{animation:spinRecord 2s linear infinite!important;}}</style><div class="vinyl-container"><div class="{vinyl_spin_class}"><div class="vinyl-center"></div></div><div style="font-family:\'Press Start 2P\',monospace;font-size:7px;margin-top:10px;text-align:center;">{t["music_playing"] if st.session_state.bgm_enabled else t["music_paused"]}</div></div>',
        unsafe_allow_html=True,
    )

    bgm_toggle = st.checkbox("Putar Musik Piringan", value=st.session_state.bgm_enabled)
    if bgm_toggle != st.session_state.bgm_enabled:
        st.session_state.bgm_enabled = bgm_toggle
        st.rerun()

    custom_input_url = st.text_input(
        t["music_input"], value=st.session_state.custom_music_url
    )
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
                f'<iframe width="100%" height="80" src="https://www.youtube.com/embed/{yt_id}?autoplay=1&loop=1" title="YouTube video player" frameborder="0" allow="accelerometer;autoplay;clipboard-write;encrypted-media;gyroscope;picture-in-picture" allowfullscreen style="margin-top:5px;"></iframe>',
                unsafe_allow_html=True,
            )
        else:
            st.audio(yt_url, format="audio/mp3", autoplay=True)

    st.markdown(f"### 🎨 {t['theme_label']}")
    theme_choices = [
        "Classic Mint (Hijau Pastel)",
        "Cherry Blossom (Pink Imut)",
        "Cyberpunk Neon (Gelap Keren)",
        "Sunset Peach (Senja Hangat)",
    ]
    selected_theme = st.selectbox(
        t["theme_label"],
        theme_choices,
        index=theme_choices.index(st.session_state.custom_theme)
        if st.session_state.custom_theme in theme_choices
        else 0,
        key="theme_selector",
        label_visibility="collapsed",
    )
    if selected_theme != st.session_state.custom_theme:
        st.session_state.custom_theme = selected_theme
        persist_user_progress()
        st.rerun()

    chosen_color = st.color_picker(t["color_label"], accent_color)
    if chosen_color != st.session_state.custom_accent_color:
        st.session_state.custom_accent_color = chosen_color
        persist_user_progress()
        st.rerun()

top_l, top_r = st.columns([7.4, 2.6])
with top_l:
    st.markdown(
        f'<div class="db-hero"><div class="db-eyebrow">PIXEL ARCADE • SMA KRISTEN SAINT JOHN HARAPAN INDAH</div><div class="db-title">DayBloom Pixel Garden</div><div><span class="db-fire-badge">🔥</span> Daily Streak: {st.session_state.streak_days} Hari Beruntun! • 🛡️ Shield: {st.session_state.streak_shield_count}</div><div style="margin-top:8px;display:flex;flex-wrap:wrap;align-items:center;gap:6px;"><span class="db-pill">{pet_label.upper()}</span><span class="db-pill">LV.{display_level}</span><span class="db-badge-frame">{badge_svg_icon}<span>{badge_label.upper()}</span></span><span class="db-pill">{current_xp} XP</span></div></div>',
        unsafe_allow_html=True,
    )
with top_r:
    st.write("")
    if st.button("✉️ Email", key="btn_email_top", use_container_width=True):
        st.session_state.show_email = not st.session_state.show_email
        st.rerun()
    if st.button("💬 Q&A & Saran", key="btn_qa_top", use_container_width=True):
        st.session_state.customer_qa_open = not st.session_state.customer_qa_open
        st.rerun()

if st.session_state.show_email:
    score_pct = int((completed_count / total_count * 100)) if total_count > 0 else 0
    st.markdown(
        f'<div class="db-card-peach"><strong>Email Digest</strong> — Halo {st.session_state.user_name} ({st.session_state.user_email}), hari ini kamu menyelesaikan <strong>{completed_count}/{total_count}</strong> target ({score_pct}%) dengan sisa <strong>{current_xp} XP</strong> dan streak aktif <strong>{st.session_state.streak_days} hari</strong>!</div>',
        unsafe_allow_html=True,
    )

if st.session_state.customer_qa_open:
    with st.container(border=True):
        st.markdown(
            '<div class="db-eyebrow">CUSTOMER Q&A & SARAN • TERHUBUNG KE OWNER</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div style="font-size:18px;margin-bottom:8px;">Punya pertanyaan (Q&A) atau saran? Kirim pesanmu langsung ke Owner.</div>',
            unsafe_allow_html=True,
        )
        with st.form("customer_qa_form"):
            qa_c1, qa_c2 = st.columns(2)
            qa_nama = qa_c1.text_input("Nama Kamu *", value=st.session_state.user_name)
            qa_email = qa_c2.text_input("Email Balasan *", value=st.session_state.user_email)
            qa_topik = st.selectbox(
                "Jenis Pesan *",
                ["Q&A (Pertanyaan)", "Saran Fitur", "Masukan / Bug"],
            )
            qa_pesan = st.text_area(
                "Pertanyaan atau Saran *",
                placeholder="Tulis pertanyaan atau saranmu untuk Owner di sini...",
            )
            if st.form_submit_button("Kirim ke Owner", use_container_width=True):
                if not qa_nama.strip() or not qa_email.strip() or not qa_pesan.strip():
                    st.error("Nama, email, dan isi pertanyaan/saran wajib diisi.")
                else:
                    qa_entry = {
                        "waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "nama": qa_nama.strip(),
                        "email": qa_email.strip(),
                        "topik": qa_topik,
                        "pesan": qa_pesan.strip(),
                    }
                    st.session_state.customer_qa_submissions.append(qa_entry)
                    save_qa_submission_to_json(qa_entry)

                    sent_ok, status_info = send_qa_email_via_smtp(
                        ADMIN_TRIAL_EMAIL,
                        qa_entry["nama"],
                        qa_entry["email"],
                        qa_entry["topik"],
                        qa_entry["pesan"],
                    )
                    qa_mailto = build_qa_saran_mailto_link(
                        qa_entry["nama"],
                        qa_entry["email"],
                        qa_entry["topik"],
                        qa_entry["pesan"],
                    )
                    if sent_ok:
                        st.success(f"✅ {status_info}")
                    else:
                        st.info(
                            "Pesanmu sudah tercatat di sistem! Kamu juga bisa klik tombol di bawah untuk kirim lewat aplikasi email ke Owner."
                        )
                    st.link_button(
                        "✉️ Kirim ke Owner via Email",
                        qa_mailto,
                        use_container_width=True,
                    )

        if st.session_state.customer_qa_submissions:
            st.markdown("**Riwayat Q&A & Saran Terkirim:**")
            st.markdown(
                render_pixel_table_html(
                    pd.DataFrame(st.session_state.customer_qa_submissions),
                    active_colors["border_color"],
                    accent_color,
                ),
                unsafe_allow_html=True,
            )

nav_items = [
    ("Overview", f"🏠 {t['nav_1']}"),
    ("Pet & Care", f"🐣 {t['nav_2']}"),
    ("Grafik & History", f"📊 {t['nav_3']}"),
    ("Panduan", f"📖 {t['nav_4']}"),
]
nav_cols = st.columns(len(nav_items))
for idx, (page_key, page_btn_label) in enumerate(nav_items):
    is_act = st.session_state.active_page == page_key
    active_mark = "▶ " if is_act else ""
    with nav_cols[idx]:
        if st.button(
            f"{active_mark}{page_btn_label}",
            key=f"nav_tab_btn_{idx}",
            use_container_width=True,
            type="primary" if is_act else "secondary",
        ):
            st.session_state.active_page = page_key
            st.rerun()

st.markdown(
    f'<div style="font-family:\'Press Start 2P\',monospace;font-size:8px;color:{accent_color};margin:6px 0 12px 0;">TAB AKTIF: {st.session_state.active_page.upper()}</div>',
    unsafe_allow_html=True,
)

if st.session_state.active_page == "Overview":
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
            ("S", "Minggu"),
        ]

        pills_html = ""
        for idx, (lbl, full_name) in enumerate(days_list):
            if idx == current_weekday_idx:
                pills_html += (
                    f'<span class="db-pill-active" title="{full_name} (Hari Ini)">{lbl}</span>'
                )
            else:
                pills_html += f'<span class="db-pill" title="{full_name}">{lbl}</span>'

        formatted_date_str = today_date.strftime("%d %B %Y")

        st.markdown(
            f'<div class="db-card-mint"><div class="db-garden-decor">🌱 🌿 [ PLANTS PIXEL GARDEN ] 🌿 🌱</div><div style="font-size:26px;"><strong>Hello {st.session_state.user_name}</strong></div><div>Welcome back to Daybloom Arcade! Selesaikan task pertamamu untuk menyalakan streak 🔥</div><div style="font-size:16px;margin-top:6px;color:#556254;">📅 Hari Ini: <strong>{formatted_date_str}</strong></div><div style="margin-top:8px;">{pills_html}</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="db-card-peach"><div class="db-eyebrow">🧠 SMART DISCIPLINE COACH & CHALLENGE</div><div style="font-size:17px;"><strong>Beban Hari Ini:</strong> {coach_status}</div><div style="font-size:17px;margin-top:4px;"><strong>Daily Challenge:</strong> {"✅ Minimal 1 task selesai!" if completed_count >= 1 else "⏳ Selesaikan minimal 1 task hari ini!"}</div></div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "🛡️ Beli Streak Shield (-15 XP)", key="btn_buy_shield", use_container_width=True
        ):
            if current_xp >= 15:
                st.session_state.spent_xp += 15
                st.session_state.streak_shield_count += 1
                st.session_state.history = append_history(
                    st.session_state.history,
                    "Beli Streak Shield (-15 XP)",
                    "Streak Shield",
                    -15,
                )
                persist_user_progress()
                st.rerun()
            else:
                st.warning(
                    f"XP kamu {current_xp} XP, butuh 15 XP untuk membeli Streak Shield."
                )

        st.markdown(
            '<div class="db-card"><strong>Weekly Productivity (Altair Bar Gradasi)</strong></div>',
            unsafe_allow_html=True,
        )
        if not st.session_state.tasks_df.empty:
            df_wk = pd.DataFrame(
                {
                    "Periode": ["Hari Ini"],
                    "Jam": [float(st.session_state.tasks_df["Durasi (mnt)"].sum() / 60)],
                }
            )
            bar_grad = make_chart_gradient(accent_color, "#38bdf8")
            ch_wk = (
                alt.Chart(df_wk)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color=bar_grad)
                .encode(
                    x=alt.X(
                        "Periode:N", title="Periode Aktif", axis=alt.Axis(labelAngle=0)
                    ),
                    y=alt.Y("Jam:Q", title="Total Jam"),
                    tooltip=["Periode", "Jam"],
                )
                .properties(height=150)
            )
            st.altair_chart(ch_wk, use_container_width=True)
            st.download_button(
                "📥 Download CSV Weekly Productivity",
                data=df_wk.to_csv(index=False).encode("utf-8"),
                file_name="weekly_productivity.csv",
                mime="text/csv",
                key="dl_weekly_bar_csv",
                use_container_width=True,
            )
        else:
            st.info(
                "Belum ada task yang ditambahkan. Tambahkan task untuk melihat grafik produktivitas."
            )

        st.markdown(
            '<div class="db-card" style="margin-top:12px;"><strong>Task Performance (SVG Donut Chart)</strong></div>',
            unsafe_allow_html=True,
        )
        tp1, tp2 = st.columns(2)
        score_today = int((completed_count / total_count * 100)) if total_count > 0 else 0
        belum_count = max(0, total_count - completed_count)
        active_hours = round(total_task_minutes / 60.0, 1) if total_count > 0 else 0.0
        hours_pct = min(100.0, (active_hours / 8.0) * 100.0) if total_count > 0 else 0.0

        with tp1:
            render_dynamic_donut_svg(
                title="Today Score",
                pct_val=score_today,
                center_label=f"{score_today}%",
                leg_1=f"Aktif ({completed_count})",
                leg_2=f"Belum ({belum_count})",
                criteria_text=f"Selesai {completed_count}/{total_count} task • Target 100%",
                user_accent=accent_color,
                border_color=active_colors["border_color"],
                text_color=active_colors["border_color"],
                dl_key="dl_donut_today_score",
            )

        with tp2:
            render_dynamic_donut_svg(
                title="Productivity Hours",
                pct_val=hours_pct,
                center_label=f"{active_hours} h",
                leg_1=f"Aktif ({active_hours} h)",
                leg_2="Target (8.0 h)",
                criteria_text=f"Durasi aktif {total_task_minutes} mnt • Batas 8.0 jam",
                user_accent=accent_color,
                border_color=active_colors["border_color"],
                text_color=active_colors["border_color"],
                dl_key="dl_donut_prod_hours",
            )

        st.markdown(
            f'<div class="db-card-peach" style="margin-top:14px;"><strong>Motivation Quote</strong> — "{QUOTES[st.session_state.quote_idx]}"</div>',
            unsafe_allow_html=True,
        )
        if st.button("Ganti Quote", key="q_p1"):
            st.session_state.quote_idx = (st.session_state.quote_idx + 1) % len(QUOTES)
            st.rerun()

    with col_right:
        st.markdown(
            f'<div class="db-card"><strong>{t["add_task"]}</strong></div>',
            unsafe_allow_html=True,
        )
        with st.form("form_add_task_arcade", clear_on_submit=True):
            new_kegiatan = st.text_input(t["task_name"], key="input_kegiatan")
            fc1, fc2 = st.columns(2)
            new_kategori = fc1.selectbox(
                t["category"],
                ["Belajar", "PR", "Rutinitas", "Ekskul", "Lainnya"],
                key="input_kategori",
            )
            new_durasi = fc2.number_input(
                t["duration"],
                min_value=5,
                max_value=480,
                value=25,
                step=5,
                key="input_durasi",
            )

            if st.form_submit_button(t["save_task"], use_container_width=True):
                if not new_kegiatan.strip():
                    st.warning("Nama kegiatan tidak boleh kosong ya!")
                else:
                    next_no = len(st.session_state.tasks_df) + 1
                    new_row = pd.DataFrame(
                        [
                            {
                                "No": next_no,
                                "Selesai": False,
                                "Kegiatan": new_kegiatan.strip(),
                                "Kategori": new_kategori,
                                "Durasi (mnt)": int(new_durasi),
                            }
                        ]
                    )
                    if st.session_state.tasks_df.empty:
                        st.session_state.tasks_df = new_row
                    else:
                        st.session_state.tasks_df = pd.concat(
                            [st.session_state.tasks_df, new_row], ignore_index=True
                        )
                    st.session_state.history = append_history(
                        st.session_state.history,
                        f"Tambah task: {new_kegiatan.strip()}",
                        new_kategori,
                        0,
                    )
                    persist_user_progress()
                    st.success("Task berhasil ditambahkan ke task board!")
                    st.rerun()

        st.write("")

        st.markdown(
            f'<div class="db-card-peach"><div class="db-eyebrow">{t["timer_title"]}</div>',
            unsafe_allow_html=True,
        )

        chosen_mode = st.radio(
            t["timer_mode"],
            [t["pomodoro"], t["custom"]],
            horizontal=True,
            key="radio_timer_mode",
        )

        if chosen_mode != st.session_state.timer_mode:
            st.session_state.timer_mode = chosen_mode
            st.session_state.timer_running = False
            if chosen_mode == t["pomodoro"]:
                st.session_state.timer_total_seconds = 25 * 60
                st.session_state.timer_seconds = 25 * 60
            st.rerun()

        if chosen_mode == t["custom"]:
            custom_mins = st.number_input(
                "Durasi Custom (Menit Bebas):",
                min_value=1,
                max_value=1440,
                value=int(st.session_state.timer_total_seconds // 60),
                step=1,
                key="input_custom_mins",
            )
            new_total_sec = int(custom_mins * 60)
            if (
                new_total_sec != st.session_state.timer_total_seconds
                and not st.session_state.timer_running
            ):
                st.session_state.timer_total_seconds = new_total_sec
                st.session_state.timer_seconds = new_total_sec
                st.rerun()

        mnt = st.session_state.timer_seconds // 60
        dtk = st.session_state.timer_seconds % 60
        tot_sec = max(1, st.session_state.timer_total_seconds)
        rem_sec = max(0, st.session_state.timer_seconds)
        glass_pct = int(((tot_sec - rem_sec) / tot_sec) * 100)

        spin_class = (
            "db-hourglass-svg db-hourglass-active"
            if st.session_state.timer_running and st.session_state.timer_seconds > 0
            else "db-hourglass-svg"
        )

        hourglass_svg = (
            f'<svg class="{spin_class}" viewBox="0 0 16 16" shape-rendering="crispEdges">'
            '<path d="M2 1h12v2H13v2H12v2H10v2h2v2h1v2h1v2H2v-2h1v-2h1v-2h2V8H6V6H4V4H3V3H2V1z" fill="#3c453b"/>'
            '<path d="M4 3h8v2H10v2H8v2h2v2H4v-2h2V7H6V5H4V3z" fill="#f7e5d9"/>'
            f'<rect x="5" y="{max(5, 9 - int(glass_pct/25))}" width="6" height="{min(4, max(1, int(glass_pct/25)))}" fill="{accent_color}"/>'
            "</svg>"
        )

        st.markdown(
            f'<div style="font-size:32px;margin-top:4px;text-align:center;"><strong>{mnt:02d}:{dtk:02d}</strong></div><div class="db-hourglass-box">{hourglass_svg}<div class="db-glass-container"><div class="db-glass-fill" style="width:{glass_pct}%;"></div><div class="db-glass-text">PROGRESS: {glass_pct}%</div></div></div>',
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
        st.markdown("</div>", unsafe_allow_html=True)

        st.write("")

        st.markdown('<div class="db-card-mint">', unsafe_allow_html=True)
        st.markdown(f'<div class="db-eyebrow">{t["task_board"]}</div>', unsafe_allow_html=True)
        st.markdown(
            '<div style="font-size:18px;margin-bottom:6px;"><strong>Arcade Task Table</strong> — Tabel kegiatan bergaya pixel + tombol toggle status selesai:</div>',
            unsafe_allow_html=True,
        )

        if not st.session_state.tasks_df.empty:
            st.markdown(
                render_pixel_table_html(
                    st.session_state.tasks_df,
                    active_colors["border_color"],
                    accent_color,
                ),
                unsafe_allow_html=True,
            )

            st.markdown(
                '<div style="font-family:\'Press Start 2P\',monospace;font-size:7.5px;margin-bottom:6px;">UBAH STATUS SELESAI (+25 XP):</div>',
                unsafe_allow_html=True,
            )
            toggle_cols = st.columns(min(4, len(st.session_state.tasks_df)))
            for r_idx, r_data in st.session_state.tasks_df.iterrows():
                is_done = bool(r_data["Selesai"])
                lbl_btn = f"{'✓' if is_done else '○'} #{int(r_data['No'])}"
                with toggle_cols[r_idx % len(toggle_cols)]:
                    if st.button(
                        lbl_btn,
                        key=f"toggle_task_row_{r_idx}",
                        use_container_width=True,
                    ):
                        new_state = not is_done
                        st.session_state.tasks_df.at[r_idx, "Selesai"] = new_state
                        if new_state:
                            st.session_state.streak_days = max(
                                1, st.session_state.streak_days
                            )
                            st.session_state.history = append_history(
                                st.session_state.history,
                                f"Selesai task: {r_data['Kegiatan']}",
                                str(r_data["Kategori"]),
                                25,
                            )
                        else:
                            st.session_state.history = append_history(
                                st.session_state.history,
                                f"Batalkan selesai: {r_data['Kegiatan']}",
                                str(r_data["Kategori"]),
                                -25,
                            )
                        persist_user_progress()
                        st.rerun()
        else:
            st.info(
                "Belum ada task yang ditambahkan. Silakan tambahkan task pada form di atas."
            )

        st.markdown("</div>", unsafe_allow_html=True)

elif st.session_state.active_page == "Pet & Care":
    can_show_egg_arrows = (not st.session_state.pet_hatched) or is_max_pet_level

    if st.session_state.just_hatched_anim and st.session_state.pet_hatched:
        st.markdown(
            f'<div class="db-card-peach"><div class="db-eyebrow">NEW CREATURE UNLOCKED</div><div style="font-size:24px;"><strong>✨ {selected_egg["pet_name"]} menetas dari {selected_egg["name"]}!</strong></div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Tutup Banner", key="btn_dismiss_hatch"):
            st.session_state.just_hatched_anim = False
            st.rerun()

    p2_l, p2_r = st.columns([5.6, 4.4])

    with p2_l:
        with st.container(border=True):
            status_tag = "MAX LV.50 UNLOCKED" if is_max_pet_level else pet_subtitle.upper()
            stage_badge_html = (
                f'<div style="margin-top:6px;"><span class="db-pill-active">STAGE {pet_stage}/4 • {stage_title.upper()}</span></div>'
                if st.session_state.pet_hatched
                else '<div style="margin-top:6px;"><span class="db-pill">EGG STAGE</span></div>'
            )
            st.markdown(
                f'<div style="text-align:center;"><div class="db-eyebrow">{status_tag}</div>{stage_badge_html}</div>',
                unsafe_allow_html=True,
            )

            arr_l, sprite_c, arr_r = st.columns([1.8, 6.4, 1.8])
            with arr_l:
                if can_show_egg_arrows:
                    st.write("")
                    st.write("")
                    if st.button(
                        "◀",
                        key="egg_arrow_left",
                        use_container_width=True,
                        help="Telur sebelumnya",
                    ):
                        st.session_state.selected_egg_idx = (
                            st.session_state.selected_egg_idx - 1
                        ) % len(EGG_OPTIONS)
                        if is_max_pet_level:
                            st.session_state.pet_hatched = False
                        persist_user_progress()
                        st.rerun()
            with sprite_c:
                st.markdown(
                    f'<div style="background:{selected_egg["bg_grad"]};border:3px solid {active_colors["border_color"]};padding:14px;display:flex;justify-content:center;align-items:center;min-height:175px;"><div class="db-bunny-container">{active_svg_sprite}</div></div>',
                    unsafe_allow_html=True,
                )
            with arr_r:
                if can_show_egg_arrows:
                    st.write("")
                    st.write("")
                    if st.button(
                        "▶",
                        key="egg_arrow_right",
                        use_container_width=True,
                        help="Telur berikutnya",
                    ):
                        st.session_state.selected_egg_idx = (
                            st.session_state.selected_egg_idx + 1
                        ) % len(EGG_OPTIONS)
                        if is_max_pet_level:
                            st.session_state.pet_hatched = False
                        persist_user_progress()
                        st.rerun()

            egg_bar_pct = (
                100
                if st.session_state.pet_hatched
                else min(100, int((current_xp / max(1, selected_egg["cost_xp"])) * 100))
            )
            sub_info_text = (
                "Level pet mentok di Lv.50! Panah ◀ / ▶ aktif lagi buat ganti telur."
                if is_max_pet_level and st.session_state.pet_hatched
                else (
                    selected_egg["desc"]
                    if not st.session_state.pet_hatched
                    else st.session_state.pet_note
                )
            )
            care_hint_text = (
                f"MAX LEVEL 50 TERCAPAI • Target care: {target_care_each}x"
                if is_max_pet_level and st.session_state.pet_hatched
                else (
                    f"Target care berikutnya: {target_care_each}x per aksi!"
                    if st.session_state.pet_hatched
                    else f"Unlock cost: {selected_egg['cost_xp']} XP (Sisa XP: {current_xp})"
                )
            )

            st.markdown(
                f'<div style="text-align:center;margin-top:8px;"><div style="font-size:22px;"><strong>{pet_label}</strong> • Lv.{display_level}</div><div style="font-size:16px;color:#556254;margin-top:2px;">{sub_info_text}</div></div><div class="db-xp-track"><div class="db-xp-fill" style="width:{egg_bar_pct}%;"></div></div><div style="text-align:center;margin-top:6px;font-size:16px;color:#6f786d;">{care_hint_text}</div>',
                unsafe_allow_html=True,
            )

        if not st.session_state.pet_hatched:
            if st.button(
                f"Unlock {selected_egg['name']} (-{selected_egg['cost_xp']} XP)",
                key="btn_crack_left",
                use_container_width=True,
            ):
                try_crack_egg()

    with p2_r:
        e_col, b_col = st.columns([4.5, 5.5])
        e_col.metric("Exp earned", f"{current_xp} XP", border=True)
        with b_col:
            st.markdown(
                f'<div class="db-card-mint" style="padding:10px 14px;margin-bottom:10px;"><div style="font-size:14px;color:#556254;margin-bottom:4px;">Your badge</div><div class="db-badge-frame">{badge_svg_icon}<span>{badge_label}</span></div></div>',
                unsafe_allow_html=True,
            )

        if not st.session_state.pet_hatched:
            st.markdown(
                f'<div class="db-card-locked"><div><strong>TERKUNCI • {selected_egg["pet_name"]}</strong></div><div>Klik panah ◀ / ▶ di samping telur untuk memilih egg & biaya XP berbeda.</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(
                f"Unlock {selected_egg['name']} (-{selected_egg['cost_xp']} XP)",
                key="btn_crack_right",
                use_container_width=True,
            ):
                try_crack_egg()
        else:
            st.markdown(
                f'<div class="db-card-mint"><strong>TERBUKA • Care Progress (Stage {pet_stage}/4 • Lv.{display_level} • Target: {target_care_each}x)</strong><br>🍖 Food: {st.session_state.food_count}/{target_care_each}<br>🥤 Drinks: {st.session_state.drink_count}/{target_care_each}<br>💤 Sleep: {st.session_state.sleep_count}/{target_care_each}</div>',
                unsafe_allow_html=True,
            )
            c_fd, c_dr, c_sl = st.columns(3)
            with c_fd:
                if st.button("Food (-10 XP)", key="act_food", use_container_width=True):
                    try_spend_care_xp(
                        10,
                        "food",
                        f"Feed {selected_egg['pet_name']}",
                        "lagi makan dengan lahap! (-10 XP)",
                    )
            with c_dr:
                if st.button("Drinks (-5 XP)", key="act_drink", use_container_width=True):
                    try_spend_care_xp(
                        5,
                        "drink",
                        f"Give {selected_egg['pet_name']} drink",
                        "lagi minum segar! (-5 XP)",
                    )
            with c_sl:
                if st.button("Sleep (-20 XP)", key="act_sleep", use_container_width=True):
                    try_spend_care_xp(
                        20,
                        "sleep",
                        f"{selected_egg['pet_name']} sleep & rest",
                        "lagi tidur nyenyak! (-20 XP)",
                    )

elif st.session_state.active_page == "Grafik & History":
    st.markdown(
        '<div class="db-card-mint"><div class="db-eyebrow">ARCADE ANALYTICS • DATA DASHBOARD</div><div style="font-size:24px;"><strong>DayBloom Arcade Analytics</strong></div><div>Statistik performa kegiatan harian dengan grafik Altair bergradasi, SVG donut, dan tabel pixel audit gamifikasi.</div></div>',
        unsafe_allow_html=True,
    )

    if not st.session_state.tasks_df.empty:
        df_t = st.session_state.tasks_df
        per_kat = df_t.groupby("Kategori", as_index=False)["Durasi (mnt)"].sum()
        grad_1 = make_chart_gradient(accent_color, "#38bdf8")
        grad_2 = make_chart_gradient("#f472b6", "#facc15")

        g1, g2 = st.columns(2)
        with g1:
            st.markdown(
                '<div class="db-card"><strong>📈 Durasi per Kategori (Altair Area & Line Gradasi)</strong></div>',
                unsafe_allow_html=True,
            )
            area1 = (
                alt.Chart(per_kat)
                .mark_area(
                    color=alt.Gradient(
                        gradient="linear",
                        stops=[
                            alt.GradientStop(color=accent_color, offset=1.0),
                            alt.GradientStop(color="rgba(56, 189, 248, 0.14)", offset=0.0),
                        ],
                        x1=0,
                        y1=1,
                        x2=0,
                        y2=0,
                    )
                )
                .encode(
                    x=alt.X("Kategori:N", title="Kategori", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Durasi (mnt):Q", title="Total Menit"),
                )
            )
            line1 = (
                alt.Chart(per_kat)
                .mark_line(point=True, color=grad_1, strokeWidth=3.5)
                .encode(
                    x=alt.X("Kategori:N", title="Kategori", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Durasi (mnt):Q", title="Total Menit"),
                    tooltip=["Kategori", "Durasi (mnt)"],
                )
            )
            st.altair_chart((area1 + line1).properties(height=260), use_container_width=True)
            st.download_button(
                "📥 Download CSV Durasi per Kategori",
                data=per_kat.to_csv(index=False).encode("utf-8"),
                file_name="durasi_per_kategori.csv",
                mime="text/csv",
                key="dl_cat_chart_csv",
                use_container_width=True,
            )

        with g2:
            st.markdown(
                '<div class="db-card"><strong>📈 Status Target (Altair Gradasi Line)</strong></div>',
                unsafe_allow_html=True,
            )
            done_cnt = int(df_t["Selesai"].sum())
            undone_cnt = len(df_t) - done_cnt
            df_st = pd.DataFrame(
                {"Status": ["Selesai", "Belum Selesai"], "Jumlah": [done_cnt, undone_cnt]}
            )
            ch2 = (
                alt.Chart(df_st)
                .mark_line(point=True, color=grad_2, strokeWidth=3.5)
                .encode(
                    x=alt.X("Status:N", title="Status", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Jumlah:Q", title="Jumlah Target"),
                    tooltip=["Status", "Jumlah"],
                )
                .properties(height=260)
            )
            st.altair_chart(ch2, use_container_width=True)
            st.download_button(
                "📥 Download CSV Status Target",
                data=df_st.to_csv(index=False).encode("utf-8"),
                file_name="status_target.csv",
                mime="text/csv",
                key="dl_status_csv",
                use_container_width=True,
            )

        st.markdown(
            '<div class="db-card" style="margin-top:12px;"><strong>📋 Master Task Pixel Table</strong></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            render_pixel_table_html(df_t, active_colors["border_color"], accent_color),
            unsafe_allow_html=True,
        )
    else:
        st.info("Belum ada data task untuk ditampilkan pada grafik.")

    st.markdown(
        '<div class="db-card-mint" style="margin-top:20px;"><strong>📁 History Log Pixel Table</strong></div>',
        unsafe_allow_html=True,
    )
    hc1, hc2, hc3 = st.columns([5, 1.8, 1.8])
    if st.session_state.history:
        csv_b = pd.DataFrame(st.session_state.history).to_csv(index=False).encode("utf-8")
        hc2.download_button(
            "Unduh CSV",
            data=csv_b,
            file_name="history_daybloom.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        hc2.button("Unduh CSV", disabled=True, use_container_width=True)
    if hc3.button("Hapus History", key="clr_h", use_container_width=True):
        st.session_state.history = clear_history()
        persist_user_progress()
        st.rerun()

    if not st.session_state.history:
        st.info("Belum ada history tersimpan.")
    else:
        st.markdown(
            render_pixel_table_html(
                pd.DataFrame(st.session_state.history),
                active_colors["border_color"],
                accent_color,
            ),
            unsafe_allow_html=True,
        )

else:
    st.markdown(
        '<div class="db-card-mint"><div class="db-eyebrow">USER GUIDE • PANDUAN LENGKAP</div><div style="font-size:24px;"><strong>Panduan DayBloom Pixel Garden</strong></div><div>Semua aturan XP, pet, evolusi 4 tahap, target care per level, timer, notifikasi bel, Q&A/saran ke Owner, dan masa trial dirangkum di tab ini.</div></div>',
        unsafe_allow_html=True,
    )

    p_col1, p_col2 = st.columns(2)
    with p_col1:
        st.markdown(
            '<div class="db-card"><strong>🏠 Tab Overview</strong><br>• Tambah kegiatan harian di form <em>Tambah Task Arcade Baru</em>.<br>• Ubah status <em>DONE / TODO</em> di tabel kegiatan pixel (+25 XP per tugas).<br>• Jalankan <em>Focus Timer Arcade</em> (Pomodoro 25 menit atau Custom) untuk dapat +15 XP per sesi selesai.<br>• Beli <em>Streak Shield</em> (-15 XP) agar streak aman jika terlewat sehari.</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="db-card-peach"><strong>🔔 Notifikasi Bel & Alarm</strong><br>• Saat timer mencapai <code>00:00</code>, kotak notifikasi & alarm berulang muncul.<br>• Klik <strong>🚨 NYALAKAN ALARM</strong> bila diblokir browser, dan <strong>🔇 MATIKAN SUARA</strong> untuk menghentikan bunyi.</div>',
            unsafe_allow_html=True,
        )

    with p_col2:
        st.markdown(
            '<div class="db-card-mint"><strong>🐣 Tab Pet & Care</strong><br>• Pilih telur dengan <strong>◀</strong> / <strong>▶</strong> (<em>Sprout Egg</em> 10 XP, <em>Sunburst Egg</em> 20 XP, atau <em>Starlight Egg</em> 35 XP).<br>• Evolusi 4 tahap terlihat jelas (ukuran membesar, pipi/aura, sayap/detail, hingga mahkota & glow puncak).<br>• Target care bertahap per level: <strong>Lv.1–3 = 15</strong>, <strong>Lv.4–6 = 25</strong>, <strong>Lv.7–15 = 35</strong>, <strong>Lv.16–30 = 50</strong>, <strong>Lv.31–50 = 75</strong>.<br>• Setelah pet mentok di <strong>Lv.50</strong>, panah <strong>◀</strong> / <strong>▶</strong> aktif lagi untuk ganti telur.</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="db-card"><strong>📊 Tab Grafik & History + Q&A / Saran</strong><br>• Pantau grafik Altair & SVG, unduh SVG/CSV, dan cek riwayat XP.<br>• Tombol <strong>Q&A & Saran</strong> maupun form trial/pembayaran terhubung ke Owner.</div>',
            unsafe_allow_html=True,
        )

st.markdown(
    f'<div class="db-footer"><div><strong>DayBloom Pixel</strong> • Pelacak Disiplin Waktu</div><div>{t["footer_2"]}</div><div>{t["footer_3"]}</div></div>',
    unsafe_allow_html=True,
)

# ----------------------------------------------------
# LOGIC TIMER PRESISI 00.00 + KOTAK NOTIF ALARM
# ----------------------------------------------------
bell_slot = st.empty()

if st.session_state.timer_running:
    if st.session_state.timer_seconds > 0:
        time.sleep(1)
        st.session_state.timer_seconds -= 1
        st.rerun()
    else:
        st.session_state.timer_running = False
        st.session_state.timer_just_ended = True
        st.session_state.focus_sessions_count += 1
        st.session_state.bonus_xp += 15
        st.session_state.pet_note = "selesai sesi fokus!"
        st.session_state.history = append_history(
            st.session_state.history, "Pomodoro selesai", "Fokus", 15
        )
        persist_user_progress()
        st.rerun()

if st.session_state.timer_just_ended:
    with bell_slot.container():
        render_mobile_bell_alert(ALARM_MP3_URL, active_colors["border_color"])
    time.sleep(5)
    st.session_state.timer_just_ended = False
    bell_slot.empty()
    st.rerun()