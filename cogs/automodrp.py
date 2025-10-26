import discord
from discord.ext import commands
from discord import app_commands
import re
import json
import os
from datetime import datetime

class AutoModRP(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.log_channel_id = None
        self.log_config_path = "config_automod.json"
        self.banned_words = ["bego", "anjing", "tolol", "bangsat", "kontol", "memek"]  # kata kasar

        # Muat konfigurasi log channel jika ada
        if os.path.exists(self.log_config_path):
            with open(self.log_config_path, "r") as f:
                data = json.load(f)
                self.log_channel_id = data.get("log_channel_id")

    # === Command untuk set channel laporan RP ===
    @app_commands.command(name="logchannel", description="Set channel laporan pelanggaran Satpam Kampung 🚓")
    @app_commands.checks.has_permissions(administrator=True)
    async def logchannel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        self.log_channel_id = channel.id
        with open(self.log_config_path, "w") as f:
            json.dump({"log_channel_id": channel.id}, f, indent=4)

        embed = discord.Embed(
            title="🚨 Pos Keamanan Desa Ditetapkan",
            description=f"Laporan pelanggaran akan dikirim ke {channel.mention}",
            color=discord.Color.dark_gray()
        )
        embed.set_footer(text="Satpam Kampung v9.0 — Mode Automod Aktif")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # === Help Command ===
    @app_commands.command(name="help", description="Daftar perintah Satpam Kampung 🌾")
    async def help(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📜 Daftar Perintah Satpam Kampung",
            description="Berikut daftar perintah yang tersedia di Kampung Roleplay:",
            color=discord.Color.green()
        )
        embed.add_field(
            name="/setupdesa",
            value="Bangun kampung otomatis lengkap dengan role dan channel.",
            inline=False
        )
        embed.add_field(
            name="/logchannel #channel",
            value="Tentukan channel tempat laporan pelanggaran dikirim.",
            inline=False
        )
        embed.add_field(
            name="/help",
            value="Lihat daftar perintah kampung.",
            inline=False
        )
        embed.set_footer(text="Satpam Kampung v9.0 — Powered by CornelloTeam")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # === Deteksi pelanggaran pesan ===
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        if not self.log_channel_id:
            return  # belum diset

        # Deteksi kata kasar
        if any(re.search(rf"\b{word}\b", message.content.lower()) for word in self.banned_words):
            await message.delete()
            log_channel = message.guild.get_channel(self.log_channel_id)
            if log_channel:
                embed = discord.Embed(
                    title="🚓 LAPORAN PELANGGARAN RP",
                    description=f"**Tersangka:** {message.author.mention}\n"
                                f"**Lokasi:** {message.channel.mention}\n"
                                f"**Waktu:** <t:{int(datetime.now().timestamp())}:F>\n"
                                f"**Pelanggaran:** Bahasa tidak sopan di wilayah desa.\n"
                                f"**Pesan Asli:** `{message.content}`",
                    color=discord.Color.red()
                )
                embed.set_thumbnail(url="https://cdn-icons-png.flaticon.com/512/1159/1159763.png")
                embed.set_footer(text="🧢 Satpam Kampung RP System — v9.0")
                await log_channel.send(embed=embed)

                try:
                    await message.author.send(
                        f"🚨 Anda telah dilaporkan oleh Satpam Kampung karena berkata kasar di {message.guild.name}.\n"
                        f"Pesan Anda telah dihapus dan dicatat oleh sistem keamanan desa."
                    )
                except:
                    pass

    # === Command untuk menambah kata kasar baru ===
    @app_commands.command(name="tambahkata", description="Tambahkan kata terlarang baru ke sistem automod 🚧")
    @app_commands.checks.has_permissions(administrator=True)
    async def tambahkata(self, interaction: discord.Interaction, kata: str):
        kata = kata.lower()
        if kata not in self.banned_words:
            self.banned_words.append(kata)
            embed = discord.Embed(
                title="✅ Kata Kasar Baru Ditambahkan",
                description=f"**'{kata}'** telah dimasukkan ke daftar pelanggaran Satpam Kampung.",
                color=discord.Color.orange()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ Kata '{kata}' sudah ada di daftar pelanggaran.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(AutoModRP(bot))
