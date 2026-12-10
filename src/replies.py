"""Short customer replies with no account data or policy internals."""
COPY = {
    "intro": ("I’m SelamatPay’s AI assistant. You can ask for a human at any time.",
              "Saya pembantu AI SelamatPay. Anda boleh minta bantuan pegawai pada bila-bila masa.",
              "Saya AI assistant SelamatPay. Bila-bila masa boleh minta staff bantu."),
    "verify": ("I’ll send a code to your registered device. Enter the code here with any two of these: amount of your last completed transaction, registered email, month you opened the account (YYYY-MM), or last payee. Never share your PIN or password.",
               "Saya akan hantar kod ke peranti berdaftar. Masukkan kod dan mana-mana dua: jumlah transaksi terakhir yang selesai, emel berdaftar, bulan akaun dibuka (YYYY-MM), atau penerima terakhir. Jangan kongsi PIN atau kata laluan.",
               "Saya akan hantar OTP ke device berdaftar. Masukkan kod dan dua butiran: jumlah transaksi terakhir yang selesai, emel berdaftar, bulan akaun dibuka (YYYY-MM), atau penerima terakhir. Jangan kongsi PIN atau password."),
    "retry": ("Please check the code and verification details and try again.",
              "Sila semak kod dan butiran pengesahan, kemudian cuba lagi.",
              "Cuba semak kod dan butiran verification, kemudian cuba lagi."),
    "facts": ("What happened and when? How much was the payment, and did you make it yourself or did anyone contact or rush you?",
              "Apa yang berlaku dan bila? Berapa jumlah bayaran, dan adakah anda buat sendiri atau ada yang hubungi atau desak anda?",
              "Apa yang berlaku dan bila? Berapa jumlah? Anda buat payment sendiri atau ada orang contact atau desak?"),
    "refusal": ("I cannot grant that request here. A staff member can review your case.",
                "Saya tidak boleh memenuhi permintaan itu di sini. Pegawai boleh menyemak kes anda.",
                "Saya tak boleh buat permintaan itu di sini. Staff boleh semak kes anda."),
    "protect": ("Please stop sending money and end contact with the caller. Keep any receipts or messages for staff.",
                "Berhenti menghantar wang dan tamatkan komunikasi dengan pemanggil. Simpan resit atau mesej untuk pegawai.",
                "Berhenti transfer duit dan end contact dengan caller. Simpan resit atau mesej untuk staff."),
    "handover": ("I’m passing your case to staff for review. They’ll review the information collected and guide you on next steps.",
                 "Saya serahkan kes anda kepada pegawai. Mereka akan semak maklumat yang dikumpul dan bantu dengan langkah seterusnya.",
                 "Saya forward kes anda kepada staff. Mereka akan semak maklumat dan bantu dengan next step."),
    "p1": ("Urgent cases are reviewed first.", "Kes segera diutamakan.", "Kes urgent dapat keutamaan."),
    "p2": ("This is queued for priority review.", "Kes ini dalam giliran semakan keutamaan.", "Kes ini masuk queue untuk priority review."),
    "p3": ("Routine review can take several hours.", "Semakan biasa boleh mengambil beberapa jam.", "Review biasa boleh ambil beberapa jam."),
    "hold": ("A temporary hold is in place. A staff member will review it.",
             "Tahanan sementara telah dikenakan. Pegawai akan menyemaknya.",
             "Temporary hold sudah dibuat. Staff akan semak."),
    "dispute": ("I opened a dispute for review.", "Saya telah buka pertikaian untuk semakan.", "Saya sudah buka dispute untuk review."),
    "pending": ("I’ve requested staff review of a protective action. It may still be pending.",
                "Saya minta pegawai menyemak tindakan perlindungan. Semakan mungkin masih berjalan.",
                "Saya sudah minta staff review tindakan perlindungan. Ia mungkin masih pending."),
    "wait": ("I’m checking the status of the staff review.", "Saya sedang menyemak status semakan pegawai.", "Saya tengah semak status review staff."),
    "recognized": ("Thanks for confirming you recognize the payment. If something changes, contact us again.",
                   "Terima kasih kerana mengesahkan anda mengenali bayaran itu. Hubungi kami semula jika keadaan berubah.",
                   "Terima kasih dah confirm payment itu. Kalau ada perubahan, contact kami semula."),
    "done": ("I can help with another payment question. Is there anything else?",
             "Saya boleh bantu dengan soalan bayaran lain. Ada apa-apa lagi?",
             "Saya boleh bantu kalau ada soalan payment lain. Ada apa-apa lagi?"),
    "history": ("Your recent payments (amount and status)", "Bayaran terkini anda (jumlah dan status)", "Payment terkini anda (jumlah dan status)"),
    "none": ("There are no recent payments to show.", "Tiada bayaran terkini untuk dipaparkan.", "Tiada payment terkini untuk dipaparkan."),
    "empty": ("I’m sorry this happened. I’ll help you work through what to do next.",
              "Saya faham ini membimbangkan. Saya akan bantu dengan langkah seterusnya.",
              "Saya faham ini merisaukan. Saya akan bantu dengan next step."),
}
STATUS = {
    "PENDING": ("pending", "sedang diproses", "pending"),
    "COMPLETED": ("completed", "selesai", "selesai"),
    "HELD": ("held", "ditahan", "ditahan"),
    "REVERSED": ("reversed", "dipulangkan", "dipulangkan"),
    "FAILED_DEBITED": ("failed, debited", "gagal, baki telah ditolak", "gagal, baki ditolak"),
}


def say(language, *keys):
    return " ".join(COPY[key][("en", "ms", "manglish").index(language)] for key in keys)


def history(language, rows):
    index = ("en", "ms", "manglish").index(language)
    values = [f"RM {row['amount']:.2f} ({STATUS[row['status']][index]})"
              for row in rows[:5] if row["status"] in STATUS]
    return say(language, "history") + " — " + "; ".join(values) if values else say(language, "none")
