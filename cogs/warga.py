import discord
from discord.ext import commands
from discord import app_commands
import json, os, datetime, random, aiofiles

class Warga(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = "data/warga.json"
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.data_file):
            with open(self.data_file, "w") as f:
                json.dump({}, f)

    async def save_data(self, data):
        async with aiofiles.open(self.data_file, "w") as f:
            await f.write(json.dumps(data, indent=4))

    async def load_data(self):
        async with aiofiles.open(self.data_file, "r") as f:
            content = await f.read()
        return json.loads(content) if content else {}

    async def send_log(self, guild, embed):
        """Kirim ke channel log kalau ada"""
        if not os.path.exists("config.json"):
            return
        with open("config.json", "r") as f:
            conf = json.load(f)
        log_id = conf.get(str(guild.id), {}).get("log_channel")
        if log_id:
            ch = guild.get_channel(log_id)
            if ch:
                await ch.send(embed=embed)

    # === /daftar ===
    @app_commands.command(name="daftar", description="Daftar menjadi warga desa 🌾")
    async def daftar(self, interaction: discord.Interaction):
        data = await self.load_data()
        user_id = str(interaction.user.id)

        if user_id in data:
            return await interaction.response.send_message(
                f"😄 {interaction.user.mention}, kamu sudah terdaftar sebagai warga desa!",
                ephemeral=True
            )

        now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        pekerjaan = random.choice(["Petani", "Nelayan", "Pedagang", "Penjaga", "Penebang"])
        data[user_id] = {
            "nama": interaction.user.name,
            "pekerjaan": pekerjaan,
            "uang": 500,
            "tanggal": now,
        }
        await self.save_data(data)

        # Buat role "Warga Desa" kalau belum ada
        role_name = "👨‍🌾 Warga Desa"
        role = discord.utils.get(interaction.guild.roles, name=role_name)
        if not role:
            role = await interaction.guild.create_role(name=role_name, colour=discord.Colour.green())

        await interaction.user.add_roles(role)

        embed = discord.Embed(
            title="🌾 Pendaftaran Warga Baru 🌾",
            description=f"Selamat datang di desa, {interaction.user.mention}!",
            color=discord.Color.green(),
        )
        embed.add_field(name="👤 Nama", value=interaction.user.name, inline=True)
        embed.add_field(name="💼 Pekerjaan", value=pekerjaan, inline=True)
        embed.add_field(name="💰 Modal Awal", value="500 Uang Desa", inline=True)
        embed.add_field(name="📅 Tanggal Gabung", value=now, inline=False)
        embed.set_footer(text="Kampung Roleplay • Desa Makmur Sentosa")
        embed.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else None)

        await interaction.response.send_message(embed=embed)
        await self.send_log(interaction.guild, embed)

    # === /ktp ===
    @app_commands.command(name="ktp", description="Lihat identitas warga 🌾")
    async def ktp(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        data = await self.load_data()
        user_id = str(member.id)

        if user_id not in data:
            return await interaction.response.send_message(
                f"🚫 {member.mention} belum terdaftar sebagai warga desa.", ephemeral=True
            )

        warga = data[user_id]
        embed = discord.Embed(
            title="🪪 Kartu Tanda Penduduk Desa",
            description=f"**Nama:** {warga['nama']}\n**Pekerjaan:** {warga['pekerjaan']}",
            color=discord.Color.green(),
        )
        embed.add_field(name="💰 Uang Desa", value=f"{warga['uang']} 💸", inline=True)
        embed.add_field(name="📅 Terdaftar Sejak", value=warga['tanggal'], inline=True)
        embed.set_footer(text=f"Warga Terdaftar di Desa {interaction.guild.name}")
        embed.set_thumbnail(url=member.avatar.url if member.avatar else None)

        await interaction.response.send_message(embed=embed)

    # === /wargalist ===
    @app_commands.command(name="wargalist", description="Lihat daftar semua warga desa 👥")
    async def wargalist(self, interaction: discord.Interaction):
        data = await self.load_data()
        if not data:
            return await interaction.response.send_message("🚜 Belum ada warga yang terdaftar.", ephemeral=True)

        desc = ""
        for uid, warga in data.items():
            desc += f"<@{uid}> — 💼 {warga['pekerjaan']} | 💰 {warga['uang']} Uang Desa\n"

        embed = discord.Embed(
            title="📜 Daftar Warga Desa",
            description=desc,
            color=discord.Color.gold(),
        )
        embed.set_footer(text=f"Jumlah Warga: {len(data)}")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Warga(bot))
