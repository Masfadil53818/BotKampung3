import discord
from discord.ext import commands
from discord import app_commands

class SetupDesa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="setupdesa", description="🌾 Setup server desa full system dengan roles & channels")
    @app_commands.checks.has_permissions(administrator=True)
    async def setupdesa(self, interaction: discord.Interaction):
        await interaction.response.send_message("🌱 Memulai setup server desa full complex...", ephemeral=True)
        guild = interaction.guild

        # === Roles ===
        roles_data = [
            {"name": "Desa Admin", "color": discord.Color.red(), "permissions": discord.Permissions(administrator=True)},
            {"name": "Desa Moderator", "color": discord.Color.orange(), "permissions": discord.Permissions(manage_channels=True, manage_messages=True)},
            {"name": "Warga", "color": discord.Color.green(), "permissions": discord.Permissions(send_messages=True, read_messages=True)},
            {"name": "Pengunjung", "color": discord.Color.light_grey(), "permissions": discord.Permissions(read_messages=True)},
            {"name": "Desa Bot", "color": discord.Color.purple(), "permissions": discord.Permissions(send_messages=True, read_messages=True)}
        ]
        created_roles = {}
        for r in roles_data:
            role = await guild.create_role(name=r["name"], color=r["color"], permissions=r["permissions"], reason="Setup desa")
            created_roles[r["name"]] = role

        # === Kategori & Channel per sistem ===
        categories = {
            "👋 Welcome": [("👋 welcome-chat", "text"), ("🖼️ welcome-banner", "text")],
            "🛡️ Automod & Log": [("🚨 log", "text"), ("🛡️ automod", "text")],
            "💰 Ekonomi & Pasar": [("🛒 pasar", "text"), ("📊 leaderboard", "text")],
            "💬 Ruang Warga": [("💬 umum", "text"), ("🎮 bot-commands", "text"), ("🔊 voice warga", "voice")],
            "🎯 Quest & Event": [("🎉 event", "text"), ("🏆 quest", "text"), ("🎣 memancing", "voice")],
            "🛠️ Staff": [("🛡️ admin-chat", "text"), ("🔧 moderator-room", "text"), ("📞 staff-voice", "voice")]
        }

        for cat_name, channels in categories.items():
            # Permission: default read false, warga read/write, moderator/admin full
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                created_roles.get("Warga", guild.default_role): discord.PermissionOverwrite(read_messages=True, send_messages=True),
                created_roles.get("Desa Moderator", guild.default_role): discord.PermissionOverwrite(read_messages=True, send_messages=True),
                created_roles.get("Desa Admin", guild.default_role): discord.PermissionOverwrite(read_messages=True, send_messages=True),
                created_roles.get("Desa Bot", guild.default_role): discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            category = await guild.create_category(cat_name, overwrites=overwrites)
            for ch_name, ch_type in channels:
                if ch_type == "text":
                    await guild.create_text_channel(ch_name, category=category, overwrites=overwrites)
                elif ch_type == "voice":
                    await guild.create_voice_channel(ch_name, category=category, overwrites=overwrites)

        # === Embed selesai setup ===
        embed = discord.Embed(
            title="🌾 Server Desa Telah Disiapkan!",
            description="✅ Semua role, kategori, dan channel telah dibuat.\nSelamat datang di desa baru!",
            color=discord.Color.green()
        )
        embed.set_footer(text="Powered by Nexus X CornelloTeam")
        embed.set_thumbnail(url="https://i.ibb.co/7v5Rz6c/village-icon.png")  # contoh thumbnail keren desa
        await interaction.followup.send(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(SetupDesa(bot))
