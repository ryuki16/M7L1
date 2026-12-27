# MARK: Persiapan dan import library
import json
import discord
from discord.ext import commands
import os
from model import get_class

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# * MARK: File untuk menyimpan data poin pengguna

DATA_FILE = "eco_points.json"
API_KEY_CUACA = "c27c8b77dffb78602546d3f14c569aad"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def tambah_poin(user_id, nama, jumlah):
    data = load_data()
    uid = str(user_id)
    if uid not in data:
        data[uid] = {"nama": nama, "poin": 0}
    data[uid]["poin"] += jumlah
    data[uid]["nama"] = nama  # Memperbarui nama jika user ganti username
    save_data(data)
    return data[uid]["poin"]

@bot.event
async def on_ready():
    print(f"Hore! Bot {bot.user.name} sudah aktif dan siap bantu remaja! ketik `!daftar_perintah` untuk melihat perintah yang tersedia.")

# * MARK: Perintah untuk tanya cara pilah sampah (!pilah [nama_benda])

@bot.command(aliases=['sort'])
async def pilah(ctx, *, benda: str):
    
    if "plastik" in benda or "botol" in benda:
        respons = f"🥤 **{benda.capitalize()}** masuk ke sampah **Anorganik (Bisa Didaur Ulang)**. Kumpulin dulu, nanti bisa dibawa ke Bank Sampah terdekat ya!"
    elif "makanan" in benda or "daun" in benda or "sayur" in benda:
        respons = f"🍎 **{benda.capitalize()}** masuk ke sampah **Organik**. Cocok banget dijadiin pupuk kompos di halaman rumah!"
    elif "kardus" in benda or "kertas" in benda:
        respons = f"📦 **{benda.capitalize()}** bisa didaur ulang! Tapi pastikan kondisinya kering dan gak kena minyak ya."
    else:
        respons = f"🔍 Waduh, bot belum tahu pasti tentang **{benda}**. Coba pilah berdasarkan bahannya: plastik/kertas (anorganik) atau sisa makanan (organik)!"
        
    await ctx.send(respons)

# * MARK: Perintah untuk minta ide kerajinan dari sampah

@bot.command(aliases=['craft', 'upcycle'])
async def ide(ctx, *, bahan: str):
    bahan = bahan.lower()
    
    if "kardus" in bahan:
        respons = "✨ **Ide Upcycle Kardus:** Jangan dibuang! Kamu bisa potong dan rakit jadi **tempat skincare aesthetic** atau kotak pembatas laci kamarmu."
    elif "botol" in bahan:
        respons = "✨ **Ide Upcycle Botol Plastik:** Potong bagian tengahnya, hias pakai cat akrilik, dan sulap jadi **pot tanaman hidroponik** kamar yang keren!"
    elif "baju" in bahan or "kaos" in bahan:
        respons = "✨ **Ide Upcycle Baju Bekas:** Gunting bagian lengan dan jahit bawahnya untuk diubah jadi **tote bag belanja** tanpa perlu keahlian menjahit rumit!"
    else:
        respons = f"💡 Belum ada ide spesifik untuk **{bahan}**. Tapi coba cek Pinterest untuk cari keyword: *'DIY upcycle {bahan}'*!"

    await ctx.send(respons)

# ! MARK: help command

@bot.command(aliases=['commands'])
async def daftar_perintah(ctx):
    help_message = [
        "📚 **Daftar Perintah Bot Lingkungan:**",
        "1. `!pilah [nama_benda]` - Tanyakan cara memilah sampah dari benda tertentu.",
        "2. `!ide [bahan]` - Dapatkan ide kerajinan dari bahan bekas.",
        "3. `!daftar_perintah` - Menampilkan daftar perintah ini.",
        "4. `!check` - Analisis gambar sampah yang dikirimkan.",
        "5. `!leaderboard` - Lihat papan peringkat Poin Hijau dari pengguna.",
        "6. `!hitung_listrik [alat] [jam]` - Hitung emisi karbon dari pemakaian listrik alat elektronik tertentu.",
        "7. `!info_iklim` - Dapatkan informasi tentang perubahan iklim dan tips mengatasinya."
    ]
    help_message = "\n".join(help_message)
    await ctx.send(f"Available commands:\n{help_message}")


# * MARK: Perintah untuk menganalisis gambar sampah

@bot.command()
async def check(ctx):
    if ctx.message.attachments:
        for attachment in ctx.message.attachments:
            file_name = attachment.filename
            if not file_name.lower().endswith(('.png', '.jpg', '.jpeg')):
                await ctx.send("❌ Format file salah! Harap kirim gambar berformat **.png**, **.jpg**, atau **.jpeg**.")
                return
            file_path = f"./{file_name}"

            pesan_tunggu = await ctx.send("Sedang menganalisis gambar...")

            try:
                await attachment.save(file_path)
                await ctx.send("⏳ Sedang memproses gambar...")

                class_name, _ = get_class(
                    model_path="./keras_model.h5",
                    labels_path="./labels.txt",
                    image_path=file_path
                )
                hasil = class_name.strip()
                if "Organik" in hasil:
                    saran = f"✅ Gambar terdeteksi sebagai **Sampah Organik**. Sebaiknya dibuang ke tempat sampah organik atau dijadikan kompos."
                elif "Anorganik" in hasil:
                    saran = f"✅ Gambar terdeteksi sebagai **Sampah Anorganik**. Pastikan bersih dan kering sebelum disetor ke bank sampah."
                elif "Sampah B3" in hasil:
                    saran = f"⚠️ Gambar terdeteksi sebagai **Sampah B3 (Bahan Berbahaya dan Beracun)**. Harap ditangani dengan hati-hati."
                elif "Sampah Residu" in hasil:
                    saran = f"⚠️ Gambar terdeteksi sebagai **Sampah Residu**. Harap dibuang sesuai aturan setempat."

                total_poin = tambah_poin(ctx.author.id, ctx.author.display_name, 10)
                await pesan_tunggu.edit(
                content=f"{saran}\nKamu mendapat **+10 Poin Hijau**! (Total poinmu: **{total_poin}**)"
                )

            except Exception as e:
                await ctx.send(f"⚠️ Maaf, terjadi kesalahan teknis saat memproses gambar Anda. Detail: `{e}`")
            
            finally:
                if os.path.exists(file_path):
                    os.remove(file_path)
    else:
        await ctx.send("Anda belum mengirimkan gambar. Silakan kirim gambar untuk dianalisis.")

# * MARK: Perintah leaderboard

@bot.command()
async def leaderboard(ctx):
    data = load_data()
    if not data:
        await ctx.send("Belum ada yang mengumpulkan Poin Hijau. Yuk mulai dengan `!cek_sampah`!")
        return

    # Mengurutkan pengguna dari poin tertinggi ke terendah
    peringkat = sorted(data.values(), key=lambda x: x["poin"], reverse=True)[:5]
    teks = "**Papan Peringkat Pahlawan Iklim**\n"
    for i, user in enumerate(peringkat, start=1):
        teks += f"{i}. **{user['nama']}** — {user['poin']} Poin\n"

    await ctx.send(teks)

# * MARK: Perintah untuk menghitung emisi karbon dari pemakaian listrik alat elektronik

# Data daya rata-rata alat elektronik dalam satuan Watt
daya_alat = {
    "ac": 800,
    "tv": 100,
    "kipas": 50,
    "lampu": 15,
    "komputer": 250,
    "laptop": 65,
    "kulkas": 150,
    "setrika": 350,
    "rice_cooker": 400,
    "mesin_cuci": 300,
    "dispenser": 350,
    "hair_dryer": 1000,
    "microwave": 800,
    "charger_hp": 20,
    "ps5": 200
}

@bot.command()
async def hitung_listrik(ctx, alat: str, jam: float):
    nama_alat = alat.lower()
    
    # Mengecek apakah alat ada di dalam dictionary
    if nama_alat not in daya_alat:
        daftar = ", ".join(daya_alat.keys())
        await ctx.send(f"Alat tidak dikenal! Pilih salah satu dari: **{daftar}**\nContoh: `!hitung_listrik ac 5`")
        return

    watt = daya_alat[nama_alat]
    # Rumus dasar listrik: (Watt x Jam) dibagi 1000 = kWh
    kwh = (watt * jam) / 1000
    # Rata-rata 1 kWh listrik di Indonesia menghasilkan sekitar 0.85 kg CO2
    emisi_co2 = round(kwh * 0.85, 2)

    await ctx.send(
        f"**Laporan Pemakaian Listrik ({nama_alat.upper()})**\n"
        f"• Lama menyala: **{jam} jam** (Daya: {watt} Watt)\n"
        f"• Energi terpakai: **{kwh} kWh**\n"
        f"• Emisi karbon dihasilkan: **{emisi_co2} kg CO2**\n"
        f"*Tip: Mengurangi pemakaian 1 jam saja sudah membantu mengurangi emisi gas rumah kaca!*"
    )

# * MARK: Informasi perubahan iklimm

class InfoIklimView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)  # Tombol aktif selama 60 detik

    @discord.ui.button(label="Apa Itu Perubahan Iklim?", style=discord.ButtonStyle.blurple)
    async def pengertian(self, interaction: discord.Interaction, button: discord.ui.Button):
        teks = (
            "**Apa Itu Perubahan Iklim?**\n"
            "Perubahan iklim adalah pergeseran jangka panjang pada suhu dan pola cuaca bumi. "
            "Penyebab utamanya adalah gas rumah kaca dari pembakaran bahan bakar fosil (seperti batu bara dan bensin) yang memerangkap panas matahari di atmosfer."
        )
        await interaction.response.edit_message(content=teks, view=self)

    @discord.ui.button(label="Dampak Nyata", style=discord.ButtonStyle.red)
    async def dampak(self, interaction: discord.Interaction, button: discord.ui.Button):
        teks = (
            "**Dampak Perubahan Iklim**\n"
            "• Suhu bumi makin panas dan memicu gelombang panas.\n"
            "• Cuaca ekstrem lebih sering terjadi (banjir besar, badai, dan kekeringan panjang).\n"
            "• Mencairnya es di kutub yang membuat permukaan air laut naik dan mengancam wilayah pesisir."
        )
        await interaction.response.edit_message(content=teks, view=self)

    @discord.ui.button(label="Cara Mengatasinya", style=discord.ButtonStyle.green)
    async def solusi(self, interaction: discord.Interaction, button: discord.ui.Button):
        teks = (
            "**Apa yang Bisa Kita Lakukan?**\n"
            "• **Hemat Listrik:** Matikan alat elektronik saat tidak dipakai.\n"
            "• **Pilah Sampah:** Pisahkan sampah organik untuk kompos dan anorganik untuk didaur ulang.\n"
            "• **Kurangi Emisi:** Jalan kaki, bersepeda, atau naik transportasi umum untuk jarak dekat."
        )
        await interaction.response.edit_message(content=teks, view=self)

@bot.command()
async def info_iklim(ctx):
    view = InfoIklimView()
    await ctx.send(
        "**Pusat Informasi Perubahan Iklim**\nKlik salah satu tombol di bawah ini untuk membaca penjelasannya:",
        view=view
    )

bot.run('TOKEN_BOT_DISCORD_ANDA')  # Ganti dengan token bot Discord Anda