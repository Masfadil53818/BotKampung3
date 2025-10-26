import discord
from discord.ext import commands, tasks
from discord import app_commands
import json, os

CONFIG_FILE = "data/leaderboard.json"

class Leaderboard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.auto_post.start()

    @app_commands.command(name="leaderboard", description="📊 Tampilkan leaderboard desa")
    async def leaderboard(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                config = json.load(f)
        else:
            config = {}
        
        data = config.get(guild_id, {}).get("members", {})

        # Dummy data jika kosong
        if not data:
            data = {str(member.id): {"saldo":1000,"xp":50,"level":2} 
                    for member in interaction.guild.members if not member.bot}

        sorted_data = sorted(data.items(), key=lambda x: x[1].get("saldo",0), reverse=True)

        embed = discord.Embed(title="📊 Leaderboard Desa", color=discord.Color.green())
        description = ""
        for i, (user_id, stats) in enumerate(sorted_data[:10], start=1):
            member = interaction.guild.get_member(int(user_id))
            if member:
                description += f"{i}. {member.display_name} | 💰 {stats.get('saldo',0)} | ⭐ XP {stats.get('xp',0)} | 🏅 Level {stats.get('level',0)}\n"
        embed.description = description or "Belum ada data"
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="lbchannel", description="📊 Atur channel leaderboard otomatis")
    @app_commands.checks.has_permissions(administrator=True)
    async def lbchannel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        guild_id = str(interaction.guild.id)
        config = {}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                config = json.load(f)
        config.setdefault(guild_id, {})["channel"] = channel.id
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=4)
        await interaction.response.send_message(f"✅ Channel leaderboard diatur ke {channel.mention}", ephemeral=True)

    # === AUTO POST EVERY 1 HOUR ===
    @tasks.loop(hours=1)
    async def auto_post(self):
        if not os.path.exists(CONFIG_FILE):
            return
        with open(CONFIG_FILE, "r") as f:
            config = json.load(f)
        for guild_id, cfg in config.items():
            channel_id = cfg.get("channel")
            guild = self.bot.get_guild(int(guild_id))
            if not guild or not channel_id:
                continue
            channel = guild.get_channel(channel_id)
            if not channel:
                continue
            data = cfg.get("members", {})
            # Dummy data jika kosong
            if not data:
                data = {str(member.id): {"saldo":1000,"xp":50,"level":2} 
                        for member in guild.members if not member.bot}
            sorted_data = sorted(data.items(), key=lambda x: x[1].get("saldo",0), reverse=True)
            embed = discord.Embed(title="📊 Leaderboard Desa (Auto)", color=discord.Color.gold())
            description = ""
            for i, (user_id, stats) in enumerate(sorted_data[:10], start=1):
                member = guild.get_member(int(user_id))
                if member:
                    description += f"{i}. {member.display_name} | 💰 {stats.get('saldo',0)} | ⭐ XP {stats.get('xp',0)} | 🏅 Level {stats.get('level',0)}\n"
            embed.description = description or "Belum ada data"
            await channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Leaderboard(bot))
