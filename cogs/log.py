import discord
from discord.ext import commands
from discord import app_commands
import json, os, datetime, aiofiles

class LogSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config_file = "config.json"
        if not os.path.exists(self.config_file):
            with open(self.config_file, "w") as f:
                json.dump({}, f)

    async def save_config(self, data):
        async with aiofiles.open(self.config_file, "w") as f:
            await f.write(json.dumps(data, indent=4))

    async def load_config(self):
        async with aiofiles.open(self.config_file, "r") as f:
            content = await f.read()
        return json.loads(content) if content else {}

    # === SETUP CHANNEL LOG ===
    @app_commands.command(name="semualog", description="Atur channel log desa 📜")
    @app_commands.checks.has_permissions(administrator=True)
    async def semualog(self, interaction: discord.Interaction, channel: discord.TextChannel):
        config = await self.load_config()
        guild_id = str(interaction.guild.id)

        if guild_id not in config:
            config[guild_id] = {}

        config[guild_id]["log_channel"] = channel.id
        await self.save_config(config)

        embed = discord.Embed(
            title="📜 Log Desa Ditetapkan",
            description=f"Channel log desa telah diatur ke {channel.mention}",
            color=discord.Color.gold()
        )
        embed.set_footer(text="Dicatat oleh Kepala Desa 🌾")
        await interaction.response.send_message(embed=embed)

        await channel.send(
            "🪶 Catatan Harian Desa dimulai.\nSemua kegiatan warga akan tercatat di sini 📖."
        )

    # === FUNGSI UMUM UNTUK MENGIRIM LOG ===
    async def send_log(self, guild, judul, deskripsi, warna=discord.Color.green(), ikon="🌾"):
        """Kirim log ke channel yang sudah diatur"""
        config = await self.load_config()
        guild_id = str(guild.id)
        log_channel_id = config.get(guild_id, {}).get("log_channel")

        if not log_channel_id:
            return

        log_channel = guild.get_channel(log_channel_id)
        if not log_channel:
            return

        waktu = datetime.datetime.now().strftime("%d/%m/%Y • %H:%M")
        embed = discord.Embed(
            title=f"{ikon} {judul}",
            description=deskripsi,
            color=warna,
            timestamp=datetime.datetime.now()
        )
        embed.set_footer(text=f"Dicatat oleh Balai Desa | {waktu}", icon_url=self.bot.user.avatar.url if self.bot.user.avatar else None)
        await log_channel.send(embed=embed)

    # === EVENT PEMANTAUAN AKTIVITAS ===
    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Otomatis catat warga baru yang masuk ke server"""
        judul = "Kedatangan Warga Baru 🚶"
        deskripsi = f"Warga baru **{member.name}** telah tiba di desa!\nSelamat datang di {member.guild.name} 🌾"
        await self.send_log(member.guild, judul, deskripsi, warna=discord.Color.green(), ikon="👋")

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        """Catat warga yang keluar"""
        judul = "Warga Meninggalkan Desa 🏚️"
        deskripsi = f"Warga **{member.name}** telah meninggalkan desa.\nSemoga perjalananmu damai, wahai perantau 🌙"
        await self.send_log(member.guild, judul, deskripsi, warna=discord.Color.dark_grey(), ikon="🌾")

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        """Catat pesan yang dihapus"""
        if message.author.bot or not message.guild:
            return
        konten = message.content if message.content else "[Embed/Attachment]"
        judul = "Pesan Terhapus di Desa 📜"
        deskripsi = f"🧑‍🌾 Pengirim: {message.author.mention}\n💬 Isi: {konten}\n📍 Channel: {message.channel.mention}"
        await self.send_log(message.guild, judul, deskripsi, warna=discord.Color.orange(), ikon="🔥")

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        """Catat pesan yang diedit"""
        if before.author.bot or not before.guild:
            return
        if before.content == after.content:
            return
        judul = "Pesan Diedit di Desa ✏️"
        deskripsi = (
            f"🧑‍🌾 {before.author.mention}\n"
            f"📍 Channel: {before.channel.mention}\n\n"
            f"**Sebelum:** {before.content}\n"
            f"**Sesudah:** {after.content}"
        )
        await self.send_log(before.guild, judul, deskripsi, warna=discord.Color.yellow(), ikon="📜")

async def setup(bot):
    await bot.add_cog(LogSystem(bot))
