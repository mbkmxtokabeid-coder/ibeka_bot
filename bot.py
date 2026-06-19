import requests
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
import numpy as np
import calendar
from datetime import date, timedelta, datetime

# === KONFIGURASI ===
TOKEN = "8201013191:AAEVgcU0jWqZzPIKhShFCzBzi0YJJbHHFGM"
API_URL = "https://ibeka.id/invoice/api/bot"  # base URL API kamu
API_TOKEN = "Ibeka123"
SECRET_CODE = "Ibeka>>*%#99ID"   # ganti sesuai kebutuhan

# === VAR AUTHORIZED USERS ===
AUTHORIZED_USERS = set()

# === CEK AUTH ===
def is_authorized(user_id):
    return user_id in AUTHORIZED_USERS

async def check_auth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_authorized(user_id):
        await update.message.reply_text("❌ Kamu belum punya akses.\nSilakan masukkan *kode rahasia* dulu.", parse_mode="Markdown")
        return False
    return True

# === HANDLE PESAN TEKS UNTUK KODE RAHASIA ===
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    text = update.message.text.strip()

    if not is_authorized(user_id):
        if text == SECRET_CODE:
            AUTHORIZED_USERS.add(user_id)
            await update.message.reply_text("✅ Akses diterima! Sekarang kamu bisa pakai semua command.")
        else:
            await update.message.reply_text("❌ Kode salah. Coba lagi.")
    else:
        await update.message.reply_text("✅ Kamu sudah terotorisasi. Gunakan command yang tersedia.")


# === COMMAND START ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Selamat datang di Bot!\n\n"
        "Untuk mulai, masukkan kode rahasia terlebih dahulu."
    )

# === MENU INVOICES ===
async def invoices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_auth(update, context): return
    keyboard = [
        [InlineKeyboardButton("📅 Daily", callback_data="invoice_daily_page_1")],
        [InlineKeyboardButton("📆 Weekly", callback_data="invoice_weekly_page_1")],
        [InlineKeyboardButton("🗓️ Monthly", callback_data="invoice_monthly_page_1")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Pilih filter invoice:", reply_markup=reply_markup)

# === MENU SPK ===
async def spk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_auth(update, context): return
    keyboard = [
        [InlineKeyboardButton("📅 Daily", callback_data="spk_daily_page_1")],
        [InlineKeyboardButton("📆 Weekly", callback_data="spk_weekly_page_1")],
        [InlineKeyboardButton("🗓️ Monthly", callback_data="spk_monthly_page_1")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Pilih filter SPK:", reply_markup=reply_markup)

# === MENU INCOME (tambah pilihan) ===
async def income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_auth(update, context): return
    keyboard = [
        [
            InlineKeyboardButton("📊 Daily", callback_data="income_daily"),
            InlineKeyboardButton("📊 Weekly", callback_data="income_weekly"),
        ],
        [
            InlineKeyboardButton("📊 Monthly", callback_data="income_monthly"),
            InlineKeyboardButton("📊 Yearly", callback_data="income_yearly"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Pilih periode income:", reply_markup=reply_markup)


# === FUNGSI INCOME (yearly, monthly, weekly) ===
# === YEARLY ===
async def income_yearly(query, context):
    # ambil data yearly dari API
    url = f"{API_URL}/income/{API_TOKEN}"
    resp = requests.get(url, timeout=10)
    if resp.status_code != 200:
        await query.message.reply_text("❌ Gagal mengambil data income yearly.")
        return
    data = resp.json()

    today = date.today()
    tahun = today.year

    bulan_raw = data.get("bulanPenjualan", []) or []
    total_raw = data.get("totalBulanan", []) or []

    if not bulan_raw or not total_raw:
        await query.message.reply_text("⚠️ Tidak ada data income yearly tersedia.")
        return

    # konversi factual totals (int) dan list months (YYYY-MM)
    factual_totals = [int(str(v).replace(",", "").strip()) for v in total_raw]
    months = [str(m) for m in bulan_raw]

    # Urutkan berdasarkan bulan string 'YYYY-MM'
    pairs = sorted(zip(months, factual_totals))
    months, factual_totals = map(list, zip(*pairs))

    # label tampilkan (singkatan bulan)
    months_label = [datetime.strptime(m, "%Y-%m").strftime("%b %Y") for m in months]

    # Hitung income setelah biaya per bulan
    biaya_harian = 500_000
    after_biaya = []
    total_beban = 0

    for m_str, val in zip(months, factual_totals):
        thn, bln = m_str.split("-")
        thn = int(thn); bln = int(bln)

        # jumlah hari dalam bulan
        jml_hari = calendar.monthrange(thn, bln)[1]

        # kalau bulan ini (tahun & bulan sama dengan today) → beban sampai hari ini saja
        if thn == today.year and bln == today.month:
            jml_hari_pakai = today.day
        else:
            jml_hari_pakai = jml_hari

        beban_bulan = biaya_harian * jml_hari_pakai
        total_beban += beban_bulan
        nilai_after = val - beban_bulan
        after_biaya.append(nilai_after)

    # Buat chart grouped
    x = np.arange(len(months))
    width = 0.35
    plt.figure(figsize=(10, 6))

    bars1 = plt.bar(x - width/2, factual_totals, width, label="Income Faktual", color="blue")
    colors = ["red" if v < 0 else "orange" for v in after_biaya]
    bars2 = plt.bar(x + width/2, after_biaya, width, label="Income Setelah Beban", color=colors)

    # format angka di sumbu Y
    plt.gca().yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))

    # kasih angka di atas bar (warna hitam semua)
    for bar, val in zip(bars1, factual_totals):
        plt.text(
            bar.get_x() + bar.get_width()/2,
            bar.get_height(),
            f"{val:,}",
            ha="center", va="bottom",
            fontsize=8, color="black"
        )
    for bar, val in zip(bars2, after_biaya):
        plt.text(
            bar.get_x() + bar.get_width()/2,
            bar.get_height(),
            f"{val:,}",
            ha="center", va="bottom",
            fontsize=8, color="black"
        )

    plt.xticks(x, months_label, rotation=45, ha="right")
    plt.title(f"Income Tahun {tahun}")
    plt.xlabel("Bulan")
    plt.ylabel("Total (Rp)")
    plt.legend()
    plt.tight_layout()

    filename = "pendapatan_yearly.png"
    plt.savefig(filename, dpi=150)
    plt.close()

    # Hitung total faktual
    total_faktual = sum(factual_totals)

    # Hitung total setelah beban (pakai aturan bulan sekarang dihitung sampai hari ini saja)
    total_after = sum(after_biaya)

    # Positif / Negatif setelah beban
    total_positif = sum(v for v in after_biaya if v >= 0)
    total_negatif = sum(v for v in after_biaya if v < 0)

    caption = (
        f"📅 Income Tahunan {tahun}\n\n"
        f"📊 Total Transaksi Faktual Lunas: Rp {total_faktual:,}\n"
        f"⚖️ Total Beban Operasional: Rp {total_beban:,}\n\n"
        f"📈 Income Setelah dikurang Beban Rp 500.000/hari:\n"
        f"   Positif Rp {total_faktual:,} - Negatif Rp {abs(total_beban):,}\n"
        f"   = Rp {total_after:,}"
    )
    # buka file manual agar tidak closed sebelum dikirim
    img = open(filename, "rb")
    await query.message.reply_photo(img, caption=caption)
    img.close()



# === MONTHLY ===
async def income_monthly(query, context):
    today = date.today()
    tahun, bulan = today.year, today.month

    url = f"{API_URL}/income/monthly/{API_TOKEN}?tahun={tahun}&bulan={bulan}"
    resp = requests.get(url, timeout=10)
    data = resp.json()

    tanggal_raw = data.get("tanggalPenjualan", [])
    total_raw = data.get("totalHarian", [])

    # mapping data dari API ke dict {tanggal: total}
    data_map = {}
    for t, v in zip(tanggal_raw, total_raw):
        hari = int(t.split("-")[2])  # ambil tanggalnya
        data_map[hari] = int(str(v).replace(",", ""))

    labels, totals, colors = [], [], []

    # loop dari tanggal 1 sampai hari ini
    for day in range(1, today.day + 1):
        faktual = data_map.get(day, 0)   # kalau tidak ada data = 0
        value = faktual - 500_000        # dikurangi 500rb
        labels.append(str(day))
        totals.append(value)
        colors.append("red" if value < 0 else "blue")

    # plotting grafik
    x = np.arange(len(labels))
    plt.figure(figsize=(10, 6))
    bars = plt.bar(x, totals, color=colors)

    # format angka di sumbu Y
    plt.gca().yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))

    # kasih angka di atas bar
    for bar, val in zip(bars, totals):
        plt.text(
            bar.get_x() + bar.get_width()/2,
            bar.get_height(),
            f"{val:,}",
            ha="center", va="bottom",
            fontsize=8
        )

    plt.xticks(x, labels)
    plt.title(f"Income Bulan {today.strftime('%B %Y')} (setelah biaya operasional Rp500.000/hari)")
    plt.xlabel("Tanggal")
    plt.ylabel("Total (Rp)")
    plt.tight_layout()

    filename = "pendapatan_monthly.png"
    plt.savefig(filename, dpi=150)
    plt.close()

    # === Hitung total untuk caption ===
    total_faktual = sum(data_map.get(day, 0) for day in range(1, today.day + 1))
    total_after = sum(totals)
    total_positif = sum(v for v in totals if v >= 0)
    total_negatif = sum(v for v in totals if v < 0)

    caption = (
        f"📊 Income Bulanan {today.strftime('%B %Y')}\n\n"
        f"🔹 Total Transaksi Faktual : Rp {total_faktual:,}\n\n"
        f"🔹 Income Setelah dikurang Beban Rp 500.000/hari:\n"
        f"   • Positif : Rp {total_positif:,}\n"
        f"   • Negatif : Rp {abs(total_negatif):,}\n"
        f"   ➡️ Total : Rp {total_after:,}"
    )

    # === Buka file manual (tidak auto-close) ===
    img = open(filename, "rb")
    await query.message.reply_photo(img, caption=caption)
    img.close()



# === WEEKLY (placeholder) ===
async def income_weekly(query, context):
    today = date.today()
    tahun, bulan = today.year, today.month

    url = f"{API_URL}/income/monthly/{API_TOKEN}?tahun={tahun}&bulan={bulan}"
    resp = requests.get(url, timeout=10)
    data = resp.json()

    tanggal_raw = data.get("tanggalPenjualan", [])
    total_raw = data.get("totalHarian", [])

    # mapping data {tanggal: total}
    data_map = {}
    for t, v in zip(tanggal_raw, total_raw):
        hari = int(t.split("-")[2])  # tanggal
        data_map[hari] = int(str(v).replace(",", ""))

    # cari hari senin minggu ini
    start_of_week = today - timedelta(days=today.weekday())  # Monday
    labels = []
    totals = []
    colors = []

    # loop dari Senin sampai hari ini
    for i in range(0, today.weekday() + 1):
        current_day = start_of_week + timedelta(days=i)
        day_num = current_day.day

        faktual = data_map.get(day_num, 0)
        value = faktual - 500_000
        labels.append(current_day.strftime("%a"))  # Mon, Tue, ...
        totals.append(value)

        if value < 0:
            colors.append("red")
        else:
            colors.append("blue")

    # plotting grafik
    x = np.arange(len(labels))
    plt.figure(figsize=(8, 5))
    bars = plt.bar(x, totals, color=colors)

    plt.gca().yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))

    # angka di atas bar
    for bar, val in zip(bars, totals):
        plt.text(
            bar.get_x() + bar.get_width()/2,
            bar.get_height(),
            f"{val:,}",
            ha="center", va="bottom",
            fontsize=8
        )

    plt.xticks(x, labels)
    plt.title(f"Income Mingguan (mulai {start_of_week.strftime('%d %b %Y')})")
    plt.xlabel("Hari")
    plt.ylabel("Total (Rp)")
    plt.tight_layout()

    filename = "pendapatan_weekly.png"
    plt.savefig(filename, dpi=150)
    plt.close()

    # Hitung total faktual
    total_faktual = sum(data_map.get((start_of_week + timedelta(days=i)).day, 0) 
                        for i in range(0, today.weekday() + 1))
    total_after = sum(totals)
    total_positif = sum(v for v in totals if v >= 0)
    total_negatif = sum(v for v in totals if v < 0)

    with open(filename, "rb") as img:
        caption = (
            f"Income Mingguan (mulai {start_of_week.strftime('%d %B %Y')})\n\n"
            f"Total Transaksi Faktual : Rp {total_faktual:,}\n"
            f"Income Setelah dikurang Beban Rp 500.000/hari:\n"
            f"Positif Rp {total_positif:,} - Negatif Rp {abs(total_negatif):,}\n"
            f"= Rp {total_after:,}"
        )
        await query.message.reply_photo(img, caption=caption)
        
# === DAILY PER HOUR ===
async def income_daily(query, context):
    today = date.today().strftime("%d-%m-%Y")
    url = f"{API_URL}/income/daily-hourly/{API_TOKEN}"
    resp = requests.get(url, timeout=10)
    
    if resp.status_code != 200:
        await query.message.reply_text("❌ Gagal mengambil data income harian.")
        return

    data = resp.json()
    rows = data.get("income_per_hour", [])

    if not rows:
        await query.message.reply_text("⚠️ Tidak ada data income hari ini.")
        return

    # Buat grafik batang
    labels = [r["jam"] for r in rows]
    values = [r["total"] for r in rows]

    x = np.arange(len(labels))
    plt.figure(figsize=(12, 6))
    bars = plt.bar(x, values, color="blue")

    plt.gca().yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
    plt.xticks(x, labels, rotation=45)
    plt.title(f"Income Harian {today} (per jam)")
    plt.xlabel("Jam")
    plt.ylabel("Total (Rp)")

    # kasih angka di atas bar
    for bar, val in zip(bars, values):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                 f"{val:,}", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    filename = "pendapatan_daily.png"
    plt.savefig(filename, dpi=150)
    plt.close()

    total_income = sum(values)
    caption = f"📊 Income Harian {today}\n\n💰 Total Faktual: Rp {total_income:,}"

    with open(filename, "rb") as img:
        await query.message.reply_photo(img, caption=caption)


# === CALLBACK HANDLER ===
async def income_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "income_yearly":
        await income_yearly(query, context)
    elif query.data == "income_monthly":
        await income_monthly(query, context)
    elif query.data == "income_weekly":
        await income_weekly(query, context)
    elif query.data == "income_daily":
        await income_daily(query, context)

# === FUNGSI FETCH DATA (untuk invoice & spk) ===
def fetch_data(endpoint, filter_type, page=1):
    try:
        url = f"{API_URL}/{endpoint}/{API_TOKEN}/{filter_type}?page={page}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                return {"items": data, "current_page": 1, "last_page": 1}
            return {
                "items": data.get("data", []),
                "current_page": data.get("current_page", 1),
                "last_page": data.get("last_page", 1)
            }
        return {"items": [], "current_page": 1, "last_page": 1}
    except Exception as e:
        print(f"Error fetch_data: {e}")
        return {"items": [], "current_page": 1, "last_page": 1}

# === HANDLE FILTER INVOICE & SPK ===
async def filter_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id

    # cek auth dulu
    if not is_authorized(user_id):
        await query.message.reply_text("❌ Kamu belum punya akses.\nSilakan masukkan kode rahasia dulu.")
        return

    await query.answer()
    parts = query.data.split("_")
    if parts[0] == "income":
        await income_handler(update, context)
        return

    endpoint = parts[0]
    filter_type = parts[1]
    page = int(parts[-1])
    result = fetch_data(endpoint, filter_type, page)
    items = result["items"]
    current_page = result["current_page"]
    last_page = result["last_page"]

    if not items:
        await query.edit_message_text(f"Tidak ada data {endpoint.upper()} untuk {filter_type}.")
        return

    pesan = f"📑 *Daftar {endpoint.upper()} ({filter_type.title()} Hal {current_page}/{last_page}):*\n\n"
    for item in items:
        if endpoint == "invoice":
            pesan += (
                f"📌 Nomor: {item['nomor_invoice']}\n"
                f"👤 Customer: {item['customer']}\n"
                f"🗓️ Tanggal: {item['tgl_penjualan']}\n"
                f"💰 Total: Rp{int(item['total_harga']):,d}\n"
                f"📊 Status: {item['status']}\n"
                "----------------------\n"
            )
        elif endpoint == "spk":
            pesan += (
                f"📌 Nomor SPK: {item['nomor_invoice']}\n"
                f"📌 Tanggal SPK: {item['created_at']}\n"
                f"👤 Customer: {item['customer']}\n"
                f"🔹 Pekerjaan: {item['pekerjaan']}\n"
                f"🔹 Jumlah: {item['jumlah']}\n"
                f"🔹 Satuan: {item['satuan']}\n"
                f"🔹 Jenis Bahan: {item['jenis_bahan']}\n"
                f"🔹 Ketebalan: {item['ketebalan']}\n"
                f"🔹 Ukuran: {item['ukuran']}\n"
                f"🔹 Keterangan: {item['lain']}\n"
                f"🔹 Status SPK: {item['status_spk']}\n"
                f"🔹 Status kerja: {item['status_kerja']}\n"
                "----------------------\n"
            )

    keyboard = []
    if filter_type in ["weekly", "monthly"]:
        nav_buttons = []
        if current_page > 1:
            nav_buttons.append(
                InlineKeyboardButton("⬅️ Prev", callback_data=f"{endpoint}_{filter_type}_page_{current_page-1}")
            )
        if current_page < last_page:
            nav_buttons.append(
                InlineKeyboardButton("Next ➡️", callback_data=f"{endpoint}_{filter_type}_page_{current_page+1}")
            )
        if nav_buttons:
            keyboard.append(nav_buttons)

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await query.edit_message_text(pesan, reply_markup=reply_markup, parse_mode="Markdown")


# === MAIN ===
def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("invoices", invoices))
    app.add_handler(CommandHandler("spk", spk))
    app.add_handler(CommandHandler("income", income))
    app.add_handler(CallbackQueryHandler(filter_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot sedang berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
