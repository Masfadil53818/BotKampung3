import discord
from discord.ext import commands, tasks
from discord import app_commands
import random, asyncio, json, os
from datetime import datetime, timedelta

DATA_FILE = "data/quests.json"

# === Helper untuk data ===
def load_data():
    if not os.path.exists(DATA_FILE):
        os.makedirs("data", exist_ok=True)
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# === Cog utama ===
class Quest(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.daily_reset.start()

    def cog_unload(self):
        self.daily_reset.cancel()

    # 🔁 Reset misi tiap jam 00.00
    @tasks.loop(minutes=1)
    async def daily_reset(self):
        now = datetime.now()
        if now.hour == 0 and now.minute == 0:
            data = load_data()
            for user_id in data:
                data[user_id]["active_quest"] = None
                data[user_id]["completed_today"] = False
            save_data(data)
            print("🌅 Semua misi harian direset!")

    # === /quest ambil ===
    @app_commands.command(name="quest", description="Ambil atau lihat misi harianmu")
    async def quest(self, interaction: discord.Interaction):
        user = str(interaction.user.id)
        data = load_data()
        if user not in data:
            data[user] = {"active_quest": None, "completed_today": False, "last_claim": None}

        quests = [
            {"nama": "Mancing di Kolam Desa", "deskripsi": "Tangkap 3 ikan di kolam desa", "reward": 1200, "xp": 15},
            {"nama": "Panen Padi di Sawah", "deskripsi": "Bantu warga memanen padi", "reward": 1000, "xp": 10},
            {"nama": "Jaga Pos Ronda", "deskripsi": "Jaga keamanan desa selama 10 menit", "reward": 1500, "xp": 20},
            {"nama": "Antar Surat ke Rumah Kepala Desa", "deskripsi": "Bantu pos mengantar surat penting", "reward": 800, "xp": 8},
            {"nama": "Membersihkan Balai Desa", "deskripsi": "Bersihkan ruang rapat balai desa", "reward": 700, "xp": 7}
        ]

        user_data = data[user]
        if user_data["completed_today"]:
            return await interaction.response.send_message("📜 Kamu sudah menyelesaikan misi hari ini, tunggu besok!", ephemeral=True)

        if not user_data["active_quest"]:
            quest = random.choice(quests)
            user_data["active_quest"] = quest
            save_data(data)

            embed = discord.Embed(
                title="📋 Misi Harian Desa",
                description=f"**{quest['nama']}**\n{quest['deskripsi']}",
                color=discord.Color.green()
            )
            embed.add_field(name="💰 Hadiah", value=f"{quest['reward']} koin", inline=True)
            embed.add_field(name="⭐ XP", value=f"{quest['xp']} XP", inline=True)
            embed.set_footer(text="Gunakan /quest selesai setelah kamu menyelesaikan tugas!")
            await interaction.response.send_message(embed=embed)
        else:
            quest = user_data["active_quest"]
            embed = discord.Embed(
                title="📋 Misi Aktif",
                description=f"**{quest['nama']}**\n{quest['deskripsi']}",
                color=discord.Color.orange()
            )
            embed.add_field(name="💰 Hadiah", value=f"{quest['reward']} koin", inline=True)
            embed.add_field(name="⭐ XP", value=f"{quest['xp']} XP", inline=True)
            embed.set_footer(text="Gunakan /quest selesai untuk klaim hadiah.")
            await interaction.response.send_message(embed=embed)

    # === /quest selesai ===
    @app_commands.command(name="quest_selesai", description="Selesaikan misi harianmu dan klaim hadiah!")
    async def quest_selesai(self, interaction: discord.Interaction):
        user = str(interaction.user.id)
        data = load_data()
        if user not in data or not data[user]["active_quest"]:
            return await interaction.response.send_message("❌ Kamu belum punya misi aktif!", ephemeral=True)
        if data[user]["completed_today"]:
            return await interaction.response.send_message("📜 Kamu sudah menyelesaikan misi hari ini!", ephemeral=True)

        quest = data[user]["active_quest"]
        data[user]["completed_today"] = True
        data[user]["active_quest"] = None
        save_data(data)

        embed = discord.Embed(
            title="🎉 Misi Selesai!",
            description=f"**{quest['nama']}** berhasil diselesaikan!",
            color=discord.Color.gold()
        )
        embed.add_field(name="💰 Uang Diterima", value=f"{quest['reward']} koin", inline=True)
        embed.add_field(name="⭐ XP Diterima", value=f"{quest['xp']} XP", inline=True)
        embed.set_footer(text="Kamu bisa ambil misi baru besok pagi 🌅")

        await interaction.response.send_message(embed=embed)

        # Log ke channel log (kalau ada)
        log_channel = discord.utils.get(interaction.guild.text_channels, name="📜・log-kerja")
        if log_channel:
            log_embed = discord.Embed(
                title="🪓 Laporan Pekerjaan Warga",
                description=f"**{interaction.user.mention}** telah menyelesaikan `{quest['nama']}`",
                color=discord.Color.teal()
            )
            log_embed.add_field(name="Hadiah", value=f"{quest['reward']} koin")
            log_embed.add_field(name="XP", value=f"{quest['xp']} XP")
            log_embed.timestamp = datetime.utcnow()
            await log_channel.send(embed=log_embed)


async def setup(bot):
    await bot.add_cog(Quest(bot))
