import discord
from discord.ext import commands
from discord import app_commands
import json, os

CONFIG_FILE = "data/welcome.json"

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = self.load_config()

    def load_config(self):
        if not os.path.exists(CONFIG_FILE):
            os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
            with open(CONFIG_FILE, "w") as f:
                json.dump({}, f)
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)

    def save_config(self):
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.config, f, indent=4)

    # === SET CHANNEL SAMBUTAN ===
    @app_commands.command(name="welcomechannel", description="🌾 Atur channel untuk sambutan warga baru.")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def set_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        guild_id = str(interaction.guild.id)
        self.config.setdefault(guild_id, {})["channel"] = channel.id
        self.save_config()
        await interaction.response.send_message(
            f"✅ Channel sambutan diatur ke {channel.mention}!",
            ephemeral=True
        )

    # === SET BANNER ===
    @app_commands.command(name="welcomebanner", description="🌅 Atur banner sambutan (URL gambar).")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def set_banner(self, interaction: discord.Interaction, banner_url: str):
        guild_id = str(interaction.guild.id)
        self.config.setdefault(guild_id, {})["banner"] = banner_url
        self.save_config()
        await interaction.response.send_message("✅ Banner sambutan diperbarui!", ephemeral=True)

    # === SET AUTO ROLE ===
    @app_commands.command(name="welcomerole", description="🧑‍🌾 Atur role otomatis untuk warga baru.")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def set_role(self, interaction: discord.Interaction, role: discord.Role):
        guild_id = str(interaction.guild.id)
        self.config.setdefault(guild_id, {})["role"] = role.id
        self.save_config()
        await interaction.response.send_message(
            f"✅ Role otomatis diatur ke **{role.name}**!", ephemeral=True
        )

    # === TEST WELCOME ===
    @app_commands.command(name="testwelcome", description="🪶 Coba kirim pesan sambutan seolah kamu member baru.")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔍 Mengirim pesan sambutan uji coba...", ephemeral=True)
        await self.send_welcome(interaction.user)

    # === EVENT: MEMBER JOIN ===
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        await self.send_welcome(member)

    # === FUNGSI KIRIM WELCOME EMBED ===
    async def send_welcome(self, member: discord.Member):
        guild_id = str(member.guild.id)
        config = self.config.get(guild_id, {})
        channel_id = config.get("channel")
        if not channel_id:
            return

        channel = member.guild.get_channel(channel_id)
        banner = config.get("banner", "https://i.imgur.com/DO3LybH.png")
        role_id = config.get("role")

        # === AUTO ROLE ===
        if role_id:
            role = member.guild.get_role(role_id)
            if role:
                try:
                    await member.add_roles(role, reason="Auto assign welcome role")
                except discord.Forbidden:
                    pass

        # === EMBED ===
        embed = discord.Embed(
            title="🌾 Selamat Datang di Kampung!",
            description=(
                f"Halo {member.mention}, selamat datang di **{member.guild.name}**!\n\n"
                "🛖 Kami semua warga desa menyambutmu dengan tangan terbuka.\n"
                "📜 Jangan lupa baca peraturan di <#1430932339676024972> selamat bersenang senang ucap Owner 😊!\n\n"
                "Semoga kamu betah di desa ini 🌿"
            ),
            color=discord.Color.green()
        )
        embed.set_image(url=banner)
        embed.set_footer(text="Desa Roleplay Community", icon_url=member.display_avatar.url)

        if channel:
            await channel.send(embed=embed)

        try:
            await member.send(f"👋 Selamat datang di {member.guild.name}! Nikmati suasana desa 🌾")
        except:
            pass

async def setup(bot):
    await bot.add_cog(Welcome(bot))
