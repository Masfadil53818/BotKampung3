import discord
from discord.ext import commands, tasks
from discord import app_commands
import json, os, random
from datetime import datetime

DATA_FILE = "data/rank.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        os.makedirs("data", exist_ok=True)
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

class Rank(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 🧾 Helper — nambah XP
    async def add_xp(self, user_id: str, amount: int):
        data = load_data()
        if user_id not in data:
            data[user_id] = {"xp": 0, "level": 1}
        data[user_id]["xp"] += amount

        # Perhitungan Level
        level_up = int(data[user_id]["xp"] / 100)
        if level_up >= data[user_id]["level"]:
            data[user_id]["level"] = level_up
        save_data(data)
        return data[user_id]["level"]

    # 🧠 /rank — lihat profil warga
    @app_commands.command(name="rank", description="Lihat level dan XP kamu di desa")
    async def rank(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        user = str(member.id)
        data = load_data()
        if user not in data:
            data[user] = {"xp": 0, "level": 1}
            save_data(data)
        xp = data[user]["xp"]
        level = data[user]["level"]

        # Role berdasarkan level
        jabatan = self.get_jabatan(level)

        embed = discord.Embed(
            title=f"📜 Profil Warga Desa — {member.display_name}",
            color=discord.Color.yellow()
        )
        embed.add_field(name="🏅 Level", value=f"{level}", inline=True)
        embed.add_field(name="⭐ XP", value=f"{xp}", inline=True)
        embed.add_field(name="🎖️ Jabatan", value=f"{jabatan}", inline=True)
        embed.set_footer(text="Rajin bekerja untuk naik jabatan!")

        await interaction.response.send_message(embed=embed)

    def get_jabatan(self, level: int):
        if level < 3:
            return "🧺 Warga Baru"
        elif level < 6:
            return "🌾 Petani"
        elif level < 10:
            return "🐟 Nelayan"
        elif level < 15:
            return "👮 Satpam Desa"
        elif level < 20:
            return "🏠 Ketua RT"
        elif level < 30:
            return "🏛️ Kepala Desa"
        else:
            return "👑 Sesepuh Kampung"

    # 🎯 /top — papan peringkat warga
    @app_commands.command(name="top", description="Lihat 10 warga paling rajin di desa!")
    async def top(self, interaction: discord.Interaction):
        data = load_data()
        if not data:
            return await interaction.response.send_message("Belum ada warga yang bekerja 😅", ephemeral=True)

        sorted_users = sorted(data.items(), key=lambda x: x[1]["xp"], reverse=True)[:10]

        embed = discord.Embed(
            title="🏆 Papan Peringkat Warga Desa",
            description="Warga paling rajin dan berdedikasi 🌾",
            color=discord.Color.gold()
        )

        for i, (user_id, info) in enumerate(sorted_users, start=1):
            member = interaction.guild.get_member(int(user_id))
            name = member.display_name if member else f"User {user_id}"
            embed.add_field(
                name=f"#{i} — {name}",
                value=f"Level {info['level']} | XP: {info['xp']} | {self.get_jabatan(info['level'])}",
                inline=False
            )

        embed.set_footer(text="Kerja kerasmu akan tercatat di sejarah desa 🧱")
        await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Rank(bot))
