import discord
from discord.ext import commands
from discord import app_commands
import json, os, aiofiles, random
from datetime import datetime, timedelta

class ProfesiDesa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = "data/profesi.json"
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.data_file):
            with open(self.data_file, "w") as f:
                json.dump({}, f)
        self.profesi_list = {
            "🌾 Petani": {"bonus": "Panen +20%", "kode": "petani"},
            "🎣 Nelayan": {"bonus": "Hasil mancing +2 ikan", "kode": "nelayan"},
            "👷 Tukang": {"bonus": "Upah kerja +25%", "kode": "tukang"},
            "🛡️ Penjaga": {"bonus": "Cooldown kerja -25%", "kode": "penjaga"},
            "💰 Pedagang": {"bonus": "Penjualan ikan +30%", "kode": "pedagang"}
        }
        self.cooldowns = {}

    async def load_data(self):
        async with aiofiles.open(self.data_file, "r") as f:
            content = await f.read()
        return json.loads(content) if content else {}

    async def save_data(self, data):
        async with aiofiles.open(self.data_file, "w") as f:
            await f.write(json.dumps(data, indent=4))

    async def get_profesi(self, user_id):
        data = await self.load_data()
        return data.get(str(user_id), None)

    def is_on_cooldown(self, user_id):
        now = datetime.utcnow()
        if user_id in self.cooldowns and now < self.cooldowns[user_id]:
            remaining = self.cooldowns[user_id] - now
            return int(remaining.total_seconds())
        return 0

    async def update_profesi(self, user_id, profesi):
        data = await self.load_data()
        data[str(user_id)] = {
            "profesi": profesi,
            "last_change": datetime.utcnow().isoformat()
        }
        await self.save_data(data)

    async def send_log(self, guild, title, message):
        log_cog = self.bot.get_cog("LogSystem")
        if log_cog:
            await log_cog.send_log(guild, title, message)

    # === /profesi daftar ===
    @app_commands.command(name="profesi_daftar", description="📜 Lihat daftar profesi yang tersedia di desa")
    async def profesi_daftar(self, interaction: discord.Interaction):
        embed = discord.Embed(title="💼 Profesi Warga Desa", color=discord.Color.blurple())
        for nama, info in self.profesi_list.items():
            embed.add_field(name=nama, value=f"Bonus: `{info['bonus']}`", inline=False)
        embed.set_footer(text="Gunakan /profesi_pilih untuk memilih profesimu 🌾")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # === /profesi pilih ===
    @app_commands.command(name="profesi_pilih", description="⚙️ Pilih profesi kamu di desa")
    async def profesi_pilih(self, interaction: discord.Interaction, profesi: str):
        user = interaction.user
        profesi = profesi.lower()

        available = [p["kode"] for p in self.profesi_list.values()]
        if profesi not in available:
            return await interaction.response.send_message(
                f"⚠️ Profesi tidak ditemukan! Ketik `/profesi_daftar` untuk melihat pilihan yang benar.",
                ephemeral=True
            )

        cd = self.is_on_cooldown(user.id)
        if cd:
            return await interaction.response.send_message(
                f"⏳ Kamu bisa mengganti profesi lagi dalam {cd//3600} jam.",
                ephemeral=True
            )

        self.cooldowns[user.id] = datetime.utcnow() + timedelta(hours=24)
        await self.update_profesi(user.id, profesi)

        nama_profesi = [n for n, p in self.profesi_list.items() if p["kode"] == profesi][0]
        embed = discord.Embed(
            title="🧑‍🌾 Profesi Baru Dipilih!",
            description=f"{user.mention} sekarang berprofesi sebagai **{nama_profesi}**!",
            color=discord.Color.green()
        )
        embed.add_field(name="Bonus Aktif", value=self.profesi_list[nama_profesi]["bonus"])
        embed.set_footer(text="Profesi hanya bisa diganti setiap 24 jam.")
        await interaction.response.send_message(embed=embed)
        await self.send_log(interaction.guild, "Profesi Baru 🧑‍🌾", f"{user.mention} memilih profesi {nama_profesi}")

    # === /profesi info ===
    @app_commands.command(name="profesi_info", description="ℹ️ Lihat profesimu saat ini")
    async def profesi_info(self, interaction: discord.Interaction):
        user = interaction.user
        data = await self.get_profesi(user.id)

        if not data:
            return await interaction.response.send_message(
                "🌾 Kamu belum memilih profesi. Gunakan `/profesi_pilih` untuk memilih.",
                ephemeral=True
            )

        profesi_kode = data["profesi"]
        nama_profesi = [n for n, p in self.profesi_list.items() if p["kode"] == profesi_kode][0]
        bonus = self.profesi_list[nama_profesi]["bonus"]

        embed = discord.Embed(
            title=f"💼 Profesi {user.display_name}",
            color=discord.Color.gold()
        )
        embed.add_field(name="Profesi", value=nama_profesi, inline=False)
        embed.add_field(name="Bonus Aktif", value=bonus, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # === /profesi reset ===
    @app_commands.command(name="profesi_reset", description="🔧 Reset profesi warga (admin only)")
    @app_commands.checks.has_permissions(administrator=True)
    async def profesi_reset(self, interaction: discord.Interaction, member: discord.Member):
        data = await self.load_data()
        if str(member.id) in data:
            del data[str(member.id)]
            await self.save_data(data)
            await interaction.response.send_message(f"✅ Profesi {member.mention} telah direset.")
            await self.send_log(interaction.guild, "Profesi Direset 🔧", f"Profesi {member.mention} telah direset oleh {interaction.user.mention}.")
        else:
            await interaction.response.send_message("⚠️ Warga ini belum punya profesi.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(ProfesiDesa(bot))
