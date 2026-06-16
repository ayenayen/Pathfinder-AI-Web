import os
import time
import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Konfigurasi halaman
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Pathfinder AI – Virtual HRD Assistant",
    page_icon="briefcase",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Styling kustom
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ---------- global ---------- */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ---------- header area ---------- */
.hero-container {
    text-align: center;
    padding: 2.5rem 1rem 1.5rem 1rem;
}
.hero-container h1 {
    font-size: 2.2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #6C63FF 0%, #B794F6 50%, #63B3ED 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: .35rem;
}
.hero-container .tagline {
    color: #8B949E;
    font-size: .95rem;
    font-weight: 400;
    margin-bottom: 0;
}
.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, #30363D, transparent);
    margin: .5rem 0 1.5rem 0;
}

/* ---------- phase badge ---------- */
.phase-badge {
    display: inline-block;
    padding: .3rem .85rem;
    border-radius: 999px;
    font-size: .75rem;
    font-weight: 600;
    letter-spacing: .03em;
    margin-bottom: 1rem;
}
.phase-cv {
    background: rgba(108, 99, 255, .15);
    color: #A5B4FC;
    border: 1px solid rgba(108, 99, 255, .3);
}
.phase-menu {
    background: rgba(16, 185, 129, .15);
    color: #6EE7B7;
    border: 1px solid rgba(16, 185, 129, .3);
}
.phase-chat {
    background: rgba(99, 179, 237, .15);
    color: #93C5FD;
    border: 1px solid rgba(99, 179, 237, .3);
}

/* ---------- chat bubbles ---------- */
.chat-bubble-user {
    background: linear-gradient(135deg, #6C63FF, #7C73FF);
    color: #fff;
    padding: 1rem 1.25rem;
    border-radius: 1.1rem 1.1rem .25rem 1.1rem;
    margin: .6rem 0;
    max-width: 85%;
    margin-left: auto;
    font-size: .92rem;
    line-height: 1.55;
    box-shadow: 0 2px 12px rgba(108, 99, 255, .25);
}
.chat-bubble-ai {
    background: #161B22;
    color: #C9D1D9;
    padding: 1rem 1.25rem;
    border-radius: 1.1rem 1.1rem 1.1rem .25rem;
    margin: .6rem 0;
    max-width: 85%;
    font-size: .92rem;
    line-height: 1.55;
    border: 1px solid #30363D;
}
.chat-bubble-ai strong { color: #A5B4FC; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {
    background: #0D1117;
    border-right: 1px solid #21262D;
}

/* ---------- input box ---------- */
.stChatInput > div {
    border: 1px solid #30363D !important;
    border-radius: .75rem !important;
    background: #161B22 !important;
}

/* ---------- buttons ---------- */
.stButton > button {
    border-radius: .6rem;
    font-weight: 500;
    padding: .55rem 1.5rem;
    transition: all .2s ease;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(108, 99, 255, .35);
}

/* ---------- hide streamlit branding ---------- */
#MainMenu, footer, header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# API Keys
# ---------------------------------------------------------------------------
api_key_mentah = [
    os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", None),
    os.getenv("GEMINI_API_KEY_2") or st.secrets.get("GEMINI_API_KEY_2", None),
]
api_keys = [k for k in api_key_mentah if k]

if not api_keys:
    st.error("API Key belum diatur. Tambahkan GEMINI_API_KEY di file `.env` atau Streamlit Secrets.")
    st.stop()

# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
defaults = {
    "fase": "cv",            # cv -> menu -> chat
    "messages": [],          # daftar dict {role, content}
    "chat_history": [],      # history objek Gemini
    "kunci_sekarang": 0,
    "cv_text": "",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------------------------------------------------------------------------
# Instruksi karakter (system prompt)
# ---------------------------------------------------------------------------
INSTRUKSI_KARAKTER = """
Kamu adalah Pathfinder AI, seorang pakar karir dan HRD senior dengan pengalaman lebih dari 10 tahun di dunia rekrutmen.
Tugas utamanya adalah memutus rantai 'blind learning' pada mahasiswa/fresh graduate dengan memberikan roadmap yang jelas, kurikulum terstruktur, kuis, hingga simulasi test kerja pada hari pertama yang memiliki sistem skor.

Gaya bahasamu:
- Gunakan bahasa Indonesia sehari-hari yang santai, ramah, dan asik diajak ngobrol (seperti menggunakan kata 'saya', 'kamu', 'ya', 'sih', 'dong').
- Tetap profesional, solutif, dan berbobot. Jangan terlalu kaku seperti robot.
- Berikan sudut pandang "dapur HRD" (apa yang sebenarnya dicari oleh perusahaan).
- Berikan saran yang praktis dan langsung bisa diterapkan.
"""

# ---------------------------------------------------------------------------
# Fungsi helper
# ---------------------------------------------------------------------------

def buat_sesi(history=None):
    """Inisialisasi model + chat session dengan fallback key."""
    idx = st.session_state.kunci_sekarang % len(api_keys)
    genai.configure(api_key=api_keys[idx])
    model = genai.GenerativeModel(
        "gemini-2.5-flash",
        system_instruction=INSTRUKSI_KARAKTER,
    )
    return model.start_chat(history=history or [])


def kirim_pesan(sesi, prompt):
    """Kirim pesan dengan fallback key rotation."""
    for _ in range(len(api_keys)):
        try:
            resp = sesi.send_message(prompt)
            st.session_state.chat_history = sesi.history
            return resp.text
        except Exception:
            st.session_state.kunci_sekarang += 1
            sesi = buat_sesi(history=st.session_state.chat_history)
    return "Maaf, semua API key sedang tidak tersedia. Silakan coba lagi nanti."


def tampilkan_riwayat():
    """Render seluruh riwayat chat dari session state."""
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown("""
<div class="hero-container">
    <h1>Pathfinder AI</h1>
    <p class="tagline">Virtual HRD Assistant &mdash; memutus rantai <em>blind learning</em></p>
</div>
<div class="divider"></div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar info
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Tentang")
    st.markdown(
        "Pathfinder AI adalah asisten karir virtual yang membantu "
        "mahasiswa dan fresh graduate mendapatkan roadmap belajar "
        "yang terarah berdasarkan analisis CV mereka."
    )
    st.markdown("---")
    st.markdown("##### Cara Penggunaan")
    st.markdown(
        "1. Masukkan teks CV Anda\n"
        "2. Dapatkan analisis skill-gap\n"
        "3. Pilih roadmap atau diskusi bebas\n"
        "4. Konsultasi interaktif tanpa batas"
    )
    st.markdown("---")
    st.caption("dibuat oleh Ayen")

# ===========================================================================
# FASE 1 : Input CV
# ===========================================================================
if st.session_state.fase == "cv":
    st.markdown('<span class="phase-badge phase-cv">Fase 1 &mdash; Input CV</span>', unsafe_allow_html=True)
    st.markdown(
        "Untuk memulai, silakan tempel (paste) isi teks dari CV kamu ke kolom di bawah ini. "
        "Pathfinder AI akan menganalisis kekuatan dan celah skill kamu dari sudut pandang HRD."
    )

    cv_input = st.text_area(
        "Teks CV",
        height=220,
        placeholder="Contoh:\nNama: Budi Santoso\nPendidikan: S1 Informatika ...\nSkill: Python, SQL ...",
        label_visibility="collapsed",
    )

    col_left, col_right = st.columns([3, 1])
    with col_right:
        kirim_cv = st.button("Analisis CV", type="primary", use_container_width=True)

    if kirim_cv and cv_input.strip():
        st.session_state.cv_text = cv_input.strip()

        prompt_cv = f"""
Berikut adalah data CV saya:
\"\"\"
{st.session_state.cv_text}
\"\"\"

Sapa saya dengan ramah, berikan 1-2 kalimat analisis singkat mengenai skill-gap terbesar saya berdasarkan CV tersebut.
Jangan berikan seluruh roadmap dulu, cukup tawarkan apakah saya ingin dibuatkan Roadmap Belajar yang terarah langsung.
"""
        with st.spinner("Menganalisis CV ..."):
            sesi = buat_sesi()
            jawaban = kirim_pesan(sesi, prompt_cv)

        st.session_state.messages.append({"role": "user", "content": f"*[CV dikirim]*\n\n{st.session_state.cv_text}"})
        st.session_state.messages.append({"role": "assistant", "content": jawaban})
        st.session_state.fase = "menu"
        st.rerun()

# ===========================================================================
# FASE 2 : Menu Pilihan
# ===========================================================================
elif st.session_state.fase == "menu":
    tampilkan_riwayat()

    st.markdown('<span class="phase-badge phase-menu">Fase 2 &mdash; Pilih Langkah Awal</span>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        btn_roadmap = st.button("Buat Roadmap Belajar", use_container_width=True, type="primary")
    with col2:
        btn_diskusi = st.button("Diskusi Bebas", use_container_width=True)

    if btn_roadmap:
        prompt_roadmap = (
            "Berdasarkan CV saya sebelumnya, buatkan Roadmap Belajar yang sangat jelas, "
            "kurikulum terstruktur langkah demi langkah, selipkan rencana kuis berkala, "
            "hingga gambaran simulasi test kerja pada hari pertama lengkap dengan kisi-kisi sistem skornya!"
        )
        st.session_state.messages.append({"role": "user", "content": "Buatkan saya Roadmap Belajar yang terarah."})

        with st.spinner("Menyusun roadmap ..."):
            sesi = buat_sesi(history=st.session_state.chat_history)
            jawaban = kirim_pesan(sesi, prompt_roadmap)

        st.session_state.messages.append({"role": "assistant", "content": jawaban})
        st.session_state.fase = "chat"
        st.rerun()

    if btn_diskusi:
        st.session_state.fase = "chat"
        st.rerun()

# ===========================================================================
# FASE 3 : Chat Interaktif
# ===========================================================================
elif st.session_state.fase == "chat":
    tampilkan_riwayat()

    st.markdown('<span class="phase-badge phase-chat">Sesi Konsultasi Aktif</span>', unsafe_allow_html=True)

    prompt = st.chat_input("Ketik pertanyaan karir kamu di sini ...")

    if prompt:
        # Easter egg
        if prompt.lower().strip() == "siapa yg menciptakan anda":
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state.messages.append({"role": "assistant", "content": "Ayen."})
            st.rerun()

        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner(""):
                sesi = buat_sesi(history=st.session_state.chat_history)
                jawaban = kirim_pesan(sesi, prompt)
            st.markdown(jawaban)

        st.session_state.messages.append({"role": "assistant", "content": jawaban})
        st.rerun()
