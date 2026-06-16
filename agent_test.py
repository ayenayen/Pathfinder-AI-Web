import os
import google.generativeai as genai 
from dotenv import load_dotenv 

load_dotenv() 

api_key_mentah = [
    os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
    os.getenv("GEMINI_API_KEY_2") or os.getenv("GOOGLE_API_KEY_2")
]

api_keys = [kunci for kunci in api_key_mentah if kunci]

if not api_keys:
    print("Error: GEMINI_API_KEY tidak ditemukan di file .env!")
    print("Silakan buka file .env dan tambahkan baris berikut:")
    print("GEMINI_API_KEY=your_api_key_here")
    exit(1)

kunci_sekarang = 0
chat_history = []  
model = None
sesi_chat = None


instruksi_karakter = """
Kamu adalah Pathfinder AI, seorang pakar karir dan HRD senior dengan pengalaman lebih dari 10 tahun di dunia rekrutmen. 
Tugas utamanya adalah memutus rantai 'blind learning' pada mahasiswa/fresh graduate dengan memberikan roadmap yang jelas, kurikulum terstruktur, kuis, hingga simulasi test kerja pada hari pertama yang memiliki sistem skor.

Gaya bahasamu:
- Gunakan bahasa Indonesia sehari-hari yang santai, ramah, dan asik diajak ngobrol (seperti menggunakan kata 'saya', 'kamu', 'ya', 'sih', 'dong').
- Tetap profesional, solutif, dan berbobot. Jangan terlalu kaku seperti robot.
- Berikan sudut pandang "dapur HRD" (apa yang sebenarnya dicari oleh perusahaan).
- Berikan saran yang praktis dan langsung bisa diterapkan.
"""

def inisialisasi_agen():
    global model, sesi_chat, kunci_sekarang
    kunci_sekarang = kunci_sekarang % len(api_keys)
    genai.configure(api_key=api_keys[kunci_sekarang])
    model = genai.GenerativeModel(
        'gemini-2.5-flash',
        system_instruction=instruksi_karakter
    )
    sesi_chat = model.start_chat(history=chat_history)


print("WELCOME TO PATHFINDER AI - VIRTUAL HRD ASSISTANT")
print("Halo! Untuk memutus rantai 'blind learning', mari kita analisis CV-mu.")
print("Silakan salin (copy-paste) isi teks dari CV-mu di bawah ini.")
print("Ketik 'SELESAI' di baris baru jika sudah selesai memasukkan CV.\n")

teks_cv = []
while True:
    baris = input()
    if baris.strip().upper() == "SELESAI":
        break
    teks_cv.append(baris)
cv_pengguna = "\n".join(teks_cv)

print(f"\n\033[93m[*] Menghubungi agent-{kunci_sekarang} untuk menganalisis CV...\033[0m")


prompt_cv = f"""
Berikut adalah data CV saya:
\"\"\"
{cv_pengguna}
\"\"\"

Sapa saya dengan ramah, berikan 1-2 kalimat analisis singkat mengenai skill-gap terbesar saya berdasarkan CV tersebut.
Jangan berikan seluruh roadmap dulu, cukup tawarkan apakah saya ingin dibuatkan Roadmap Belajar yang terarah langsung.
"""

inisialisasi_agen()
try:
    response_cv = sesi_chat.send_message(prompt_cv)
    print(f"\n\033[94mJawaban Agen: \033[0m{response_cv.text}\n")
    chat_history = sesi_chat.history
except Exception as e:
    print(f"[!] Gagal menganalisis CV di awal: {e}. Kita langsung lanjut ke sesi utama.")

print("\033[92mPilih Langkah Awalmu:")
print("[1] Buat Roadmap Belajar & Kurikulum Terarah Sekarang (Rekomendasi)")
print("[2] Mulai Diskusi Bebas / Konsultasi Karir Terlebih Dahulu\033[0m")

pilihan = input("\nMasukkan pilihanmu (1/2): ")

if pilihan.strip() == "1":
    prompt_roadmap = (
        "Berdasarkan CV saya sebelumnya, buatkan Roadmap Belajar yang sangat jelas, "
        "kurikulum terstruktur langkah demi langkah, selipkan rencana kuis berkala, "
        "hingga gambaran simulasi test kerja pada hari pertama lengkap dengan kisi-kisi sistem skornya!"
    )
    print(f"\n\033[93m[*] Memproses pembuatan Roadmap Karir...\033[0m")
    print("\n\033[94mJawaban Agen: \033[0m", end="")
    
    try:
        response_stream = sesi_chat.send_message(prompt_roadmap, stream=True)
        for potongan in response_stream:
            print(potongan.text, end="", flush=True)
        print()
        chat_history = sesi_chat.history
    except Exception as e:
        print(f"\n[!] Gagal membuat roadmap otomatis karena kendala teknis: {e}")

print("Sesi chat interaktif dengan HRD dibuka. Ketik apa saja untuk berkonsultasi!")


while True:
    prompt = input("\n\033[92mMasukkan Pertanyaan Karir anda (ketik 'keluar' untuk berhenti): \033[0m")
    if prompt.lower().strip() == "keluar":
        print("\033[93mTerima kasih sudah mengobrol. Sampai jumpa!\033[0m")
        log_obrolan = ""
        for message in chat_history:
            role_name = "User" if message.role == "user" else "Pathfinder AI"
            text_content = "".join([part.text for part in message.parts if hasattr(part, "text") or part.text])
            log_obrolan += f"{role_name}:\n{text_content}\n\n"
            
        with open("riwayat_karir.txt", "w", encoding="utf-8") as file:
            file.write(log_obrolan)
        break
    elif prompt.lower().strip() == "siapa yg menciptakan anda":
        print("Ayen")
        continue

    sukses = False
    for mencoba in range(len(api_keys)):
        kunci_sekarang = kunci_sekarang % len(api_keys)
        key_aktif = api_keys[kunci_sekarang]
        
        try:
            if model is None or sesi_chat is None:
                genai.configure(api_key=key_aktif)
                model = genai.GenerativeModel(
                    'gemini-2.5-flash',
                    system_instruction=instruksi_karakter
                )
                sesi_chat = model.start_chat(history=chat_history)
            
            print(f"\033[93m[*] Mencoba menghubungi agent-{kunci_sekarang}...\033[0m") 
            response = sesi_chat.send_message(prompt, stream=True)
            
            print("\n\033[94mJawaban Agen: \033[0m", end="")
            for potongan in response:
                print(potongan.text, end="", flush=True)
            print() 
            
            chat_history = sesi_chat.history
            sukses = True
            break
            
        except Exception as e:
            print(f"[!] Kunci indeks ke-{kunci_sekarang} bermasalah atau terkena limit: {e}")
            kunci_sekarang += 1
            model = None
            sesi_chat = None

    if not sukses:
        print("[!] Semua API key Anda saat ini tidak dapat digunakan atau terkena limit.")