import discord
from discord.ext import commands
from discord import app_commands
import json, os, aiofiles, random, asyncio
from datetime import datetime, timedelta

class EkonomiDesa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.file = "data/ekonomi.json"
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.file):
            with open(self.file, "w") as f:
                json.dump({}, f)
        self.cooldowns = {}

    async def load_data(self):
        async with aiofiles.open(self.file, "r") as f:
            content = await f.read()
        return json.loads(content) if content else {}

    async def save_data(self, data):
        async with aiofiles.open(self.file, "w") as f:
            await f.write(json.dumps(data, indent=4))

    async def get_user(self, user_id):
        data = await self.load_data()
        if str(user_id) not in data:
            data[str(user_id)] = {
                "saldo": 1000,
                "ikan": 0,
                "tanaman": False,
                "xp": 0,
                "last_kerja": "none",
                "last_tanam": "none",
                "last_mancing": "none"
            }
            await self.save_data(data)
        return data

    async def update_user(self, user_id, update: dict):
        data = await self.load_data()
        if str(user_id) not in data:
            data[str(user_id)] = {}
        data[str(user_id)].update(update)
        await self.save_data(data)

    def check_cooldown(self, user_id, action, cooldown_seconds):
        now = datetime.utcnow()
        if user_id not in self.cooldowns:
            self.cooldowns[user_id] = {}
        user_cd = self.cooldowns[user_id]
        if action in user_cd and now < user_cd[action]:
            remaining = (user_cd[action] - now).seconds
            return remaining
        user_cd[action] = now + timedelta(seconds=cooldown_seconds)
        return 0

    async def send_log(self, guild, title, message):
        log_cog = self.bot.get_cog("LogSystem")
        if log_cog:
            await log_cog.send_log(guild, title, message)

    # === /saldo ===
    @app_commands.command(name="saldo", description="💰 Cek saldo dan aset warga")
    async def saldo(self, interaction: discord.Interaction):
        user = interaction.user
        data = await self.get_user(user.id)
        saldo = data[str(user.id)]["saldo"]
        ikan = data[str(user.id)]["ikan"]
        xp = data[str(user.id)]["xp"]

        embed = discord.Embed(
            title=f"💰 Dompet Warga {user.display_name}",
            color=discord.Color.gold()
        )
        embed.add_field(name="Saldo", value=f"Rp {saldo:,}", inline=True)
        embed.add_field(name="Ikan", value=f"{ikan} ekor 🎣", inline=True)
        embed.add_field(name="XP", value=f"{xp} 🧠", inline=True)
        embed.set_footer(text="Gunakan uangmu untuk memperkaya desa 🌾")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # === /kerja ===
    @app_commands.command(name="kerja", description="👷 Bekerja untuk mendapatkan uang")
    async def kerja(self, interaction: discord.Interaction):
        user = interaction.user
        cd = self.check_cooldown(user.id, "kerja", 120)
        if cd:
            return await interaction.response.send_message(f"⏳ Kamu harus istirahat dulu {cd} detik sebelum kerja lagi.", ephemeral=True)

        upah = random.randint(100, 500)
        data = await self.get_user(user.id)
        data[str(user.id)]["saldo"] += upah
        data[str(user.id)]["xp"] += random.randint(1, 5)
        await self.save_data(data)

        jobs = ["membangun rumah warga", "membersihkan balai desa", "memanen padi", "memperbaiki jalan", "mengurus ternak"]
        pekerjaan = random.choice(jobs)

        embed = discord.Embed(
            title="👷 Kerja Selesai!",
            description=f"{user.mention} telah **{pekerjaan}** dan mendapat **Rp {upah:,}** 💵",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
        await self.send_log(interaction.guild, "Kerja Warga 👷", f"{user.mention} bekerja dan memperoleh Rp {upah:,}")

    # === /tanam ===
    @app_commands.command(name="tanam", description="🌱 Menanam tanaman di ladang pribadi")
    async def tanam(self, interaction: discord.Interaction):
        user = interaction.user
        cd = self.check_cooldown(user.id, "tanam", 300)
        if cd:
            return await interaction.response.send_message(f"🌾 Kamu baru menanam, tunggu {cd} detik sebelum menanam lagi.", ephemeral=True)

        data = await self.get_user(user.id)
        if data[str(user.id)]["tanaman"]:
            return await interaction.response.send_message("🌿 Kamu sudah punya tanaman yang tumbuh. Panen dulu sebelum menanam lagi!", ephemeral=True)

        data[str(user.id)]["tanaman"] = True
        await self.save_data(data)
        await interaction.response.send_message(f"🌱 {user.mention} menanam bibit di ladangnya. Tunggu beberapa waktu untuk panen 🌾")
        await self.send_log(interaction.guild, "Tanam Bibit 🌱", f"{user.mention} menanam bibit di ladangnya.")

    # === /panen ===
    @app_commands.command(name="panen", description="🌾 Panen tanaman yang sudah tumbuh")
    async def panen(self, interaction: discord.Interaction):
        user = interaction.user
        data = await self.get_user(user.id)
        if not data[str(user.id)]["tanaman"]:
            return await interaction.response.send_message("🚫 Kamu belum menanam apapun!", ephemeral=True)

        hasil = random.randint(300, 800)
        data[str(user.id)]["tanaman"] = False
        data[str(user.id)]["saldo"] += hasil
        await self.save_data(data)

        embed = discord.Embed(
            title="🌾 Panen Berhasil!",
            description=f"{user.mention} memanen hasil tanamannya dan mendapat **Rp {hasil:,}** 💰",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed)
        await self.send_log(interaction.guild, "Panen 🌾", f"{user.mention} memanen hasil ladangnya dan mendapat Rp {hasil:,}")

    # === /mancing ===
    @app_commands.command(name="mancing", description="🎣 Memancing ikan di sungai desa")
    async def mancing(self, interaction: discord.Interaction):
        user = interaction.user
        cd = self.check_cooldown(user.id, "mancing", 180)
        if cd:
            return await interaction.response.send_message(f"🐟 Kamu baru saja memancing. Tunggu {cd} detik dulu.", ephemeral=True)

        hasil = random.choice(["ikan kecil", "ikan besar", "tidak dapat apa-apa", "ikan langka"])
        data = await self.get_user(user.id)

        if hasil == "tidak dapat apa-apa":
            msg = f"🎣 {user.mention} memancing tapi sayang, tidak dapat apa-apa..."
        else:
            jumlah = random.randint(1, 3)
            data[str(user.id)]["ikan"] += jumlah
            msg = f"🐟 {user.mention} mendapat **{jumlah} ekor {hasil}**!"
            await self.send_log(interaction.guild, "Hasil Mancing 🎣", msg)

        await self.save_data(data)
        await interaction.response.send_message(msg)

    # === /jualikan ===
    @app_commands.command(name="jualikan", description="💸 Jual hasil ikanmu di pasar desa")
    async def jualikan(self, interaction: discord.Interaction):
        user = interaction.user
        data = await self.get_user(user.id)
        ikan = data[str(user.id)]["ikan"]

        if ikan <= 0:
            return await interaction.response.send_message("🎣 Kamu belum punya ikan untuk dijual!", ephemeral=True)

        harga = ikan * random.randint(80, 200)
        data[str(user.id)]["saldo"] += harga
        data[str(user.id)]["ikan"] = 0
        await self.save_data(data)

        embed = discord.Embed(
            title="💸 Penjualan Ikan",
            description=f"{user.mention} menjual **{ikan} ekor ikan** dan mendapat **Rp {harga:,}**",
            color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)
        await self.send_log(interaction.guild, "Penjualan Ikan 💸", f"{user.mention} menjual {ikan} ikan senilai Rp {harga:,}")

    # === /transfer ===
    @app_commands.command(name="transfer", description="💱 Kirim uang ke warga lain")
    async def transfer(self, interaction: discord.Interaction, member: discord.Member, jumlah: int):
        if jumlah <= 0 or jumlah > 10000:
            return await interaction.response.send_message("⚠️ Jumlah harus antara 1–10000.", ephemeral=True)

        sender = interaction.user
        data = await self.get_user(sender.id)
        receiver_data = await self.get_user(member.id)

        if data[str(sender.id)]["saldo"] < jumlah:
            return await interaction.response.send_message("💸 Uangmu tidak cukup!", ephemeral=True)

        data[str(sender.id)]["saldo"] -= jumlah
        receiver_data[str(member.id)]["saldo"] += jumlah
        await self.save_data(data)
        await self.save_data(receiver_data)

        await interaction.response.send_message(f"✅ {sender.mention} mentransfer **Rp {jumlah:,}** ke {member.mention}")
        await self.send_log(interaction.guild, "Transfer Uang 💱", f"{sender.mention} mengirim Rp {jumlah:,} ke {member.mention}")

async def setup(bot):
    await bot.add_cog(EkonomiDesa(bot))
