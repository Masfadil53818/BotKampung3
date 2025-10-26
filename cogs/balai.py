import discord
from discord.ext import commands
from discord import app_commands
import json, os, aiofiles

class BalaiDesa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_log_cog(self):
        """Ambil instance log system (kalau ada)"""
        return self.bot.get_cog("LogSystem")

    # === /setupbalai ===
    @app_commands.command(name="setupbalai", description="Bangun sistem Balai Desa dan struktur channel 🌾")
    @app_commands.checks.has_permissions(administrator=True)
    async def setupbalai(self, interaction: discord.Interaction):
        guild = interaction.guild

        await interaction.response.defer(thinking=True)
        log_cog = await self.get_log_cog()

        # Buat role Kepala Desa
        kepala_role = discord.utils.get(guild.roles, name="👑 Kepala Desa")
        if not kepala_role:
            kepala_role = await guild.create_role(
                name="👑 Kepala Desa", 
                colour=discord.Color.gold(), 
                permissions=discord.Permissions(administrator=True)
            )

        # Buat kategori Balai Desa
        category_name = "🏛️ Balai Desa"
        category = discord.utils.get(guild.categories, name=category_name)
        if not category:
            category = await guild.create_category(category_name)

        # Channel yang akan dibuat
        channels = {
            "pengumuman-desa": "📣 Pengumuman resmi desa dan kabar terbaru.",
            "laporan-warga": "📋 Tempat warga menyampaikan keluhan, ide, atau laporan.",
            "catatan-keuangan": "💰 Catatan hasil panen, transaksi, dan pemasukan desa.",
            "info-ladang": "🌾 Update tentang pertanian, cuaca, dan hasil bumi.",
            "kantor-kepala-desa": "🏠 Ruang khusus Kepala Desa dan perangkatnya."
        }

        created_channels = []
        for name, desc in channels.items():
            ch = discord.utils.get(category.channels, name=name)
            if not ch:
                overwrites = {
                    guild.default_role: discord.PermissionOverwrite(view_channel=True, send_messages=False),
                    kepala_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_messages=True)
                }
                # Buat kantor kepala desa private
                if name == "kantor-kepala-desa":
                    overwrites[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
                ch = await guild.create_text_channel(name=name, category=category, overwrites=overwrites, topic=desc)
                created_channels.append(ch)

        embed = discord.Embed(
            title="🏗️ Pembangunan Balai Desa Selesai!",
            description="Balai Desa telah berdiri megah di pusat kampung 🌾",
            color=discord.Color.green()
        )
        embed.add_field(name="Kategori", value=category_name, inline=False)
        embed.add_field(name="Jumlah Channel Baru", value=str(len(created_channels)), inline=False)
        embed.set_footer(text="Kepala Desa dipersilakan menempati kantor utama 👑")

        await interaction.followup.send(embed=embed)

        if log_cog:
            await log_cog.send_log(guild, "Balai Desa Dibangun 🏗️", f"Balai Desa telah dibuat oleh {interaction.user.mention}!")

    # === /umumkan ===
    @app_commands.command(name="umumkan", description="Kirim pengumuman resmi ke warga desa 📣")
    async def umumkan(self, interaction: discord.Interaction, *, pesan: str):
        guild = interaction.guild
        user = interaction.user

        # Pastikan user Kepala Desa
        kepala_role = discord.utils.get(guild.roles, name="👑 Kepala Desa")
        if kepala_role not in user.roles and not user.guild_permissions.administrator:
            return await interaction.response.send_message(
                "🚫 Hanya **Kepala Desa** yang boleh membuat pengumuman resmi.", ephemeral=True
            )

        # Cari channel pengumuman
        pengumuman = discord.utils.get(guild.text_channels, name="pengumuman-desa")
        if not pengumuman:
            return await interaction.response.send_message("📜 Channel `#pengumuman-desa` belum ada.", ephemeral=True)

        embed = discord.Embed(
            title="📣 Pengumuman Resmi Desa",
            description=pesan,
            color=discord.Color.gold()
        )
        embed.set_footer(text=f"Disampaikan oleh {user.display_name} • Kepala Desa 🌾")
        embed.set_thumbnail(url=guild.icon.url if guild.icon else None)

        await pengumuman.send("@everyone", embed=embed)
        await interaction.response.send_message("✅ Pengumuman telah dikirim ke warga desa.", ephemeral=True)

        log_cog = await self.get_log_cog()
        if log_cog:
            await log_cog.send_log(guild, "Pengumuman Desa 📣", f"{user.mention} mengumumkan:\n> {pesan}")

async def setup(bot):
    await bot.add_cog(BalaiDesa(bot))
