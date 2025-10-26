import discord
from discord.ext import commands
from discord import app_commands

class ResetDesa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="resetdesa", description="⚠️ Hapus semua channel dan role")
    @app_commands.checks.has_permissions(administrator=True)
    async def resetdesa(self, interaction: discord.Interaction):
        await interaction.response.send_message("⚠️ Sedang menghapus semua channel dan role... Mohon tunggu.", ephemeral=True)

        # Hapus semua channel
        for channel in interaction.guild.channels:
            try:
                await channel.delete(reason="Reset desa by bot")
            except:
                continue

        # Hapus semua role kecuali @everyone
        for role in interaction.guild.roles:
            if role.is_default():
                continue
            try:
                await role.delete(reason="Reset desa by bot")
            except:
                continue

        # Konfirmasi selesai
        await interaction.followup.send("✅ Semua channel dan role berhasil dihapus!", ephemeral=True)


async def setup(bot):
    await bot.add_cog(ResetDesa(bot))
