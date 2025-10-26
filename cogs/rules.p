import discord
from discord.ext import commands
from discord import app_commands

ROLE_WARGA_NAME = "Warga"  # Role yang diberikan setelah setuju rules

class Rules(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rules", description="📜 Tampilkan rules desa/kampung")
    async def rules(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🌾 Peraturan Desa",
            description="Selamat datang di server kampung! Tolong patuhi peraturan berikut agar suasana tetap damai 🌿",
            color=discord.Color.green()
        )

        # Tambahkan rules dengan emoji tema desa/kampung
        rules_list = [
            "🌱 Hormati semua warga desa. Tidak boleh berkata kasar atau menyinggung.",
            "🏡 Jangan spam chat atau voice.",
            "🎣 Gunakan channel sesuai fungsinya.",
            "🛡️ Tidak boleh melakukan penipuan, cheating, atau kecurangan dalam game/aktivitas.",
            "🌿 Dilarang share konten NSFW, ilegal, atau yang melanggar Discord TOS.",
            "🔔 Ikuti instruksi Admin/Moderator saat dibutuhkan.",
            "🎉 Nikmati komunitas dan bantu warga baru agar merasa diterima!"
        ]

        embed.add_field(name="📜 Rules Desa:", value="\n".join(rules_list), inline=False)
        embed.set_footer(text="🌿 Powered by Nexus X CornelloTeam")
        embed.set_thumbnail(url="https://i.ibb.co/7v5Rz6c/village-icon.png")

        # Kirim embed
        message = await interaction.response.send_message(embed=embed)
        # Dapatkan objek pesan setelah dikirim
        sent_msg = await interaction.original_response()
        # Tambahkan reaction untuk setuju
        await sent_msg.add_reaction("✅")

    # Listener reaction untuk otomatis assign role
    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        if str(payload.emoji) != "✅":
            return
        guild = self.bot.get_guild(payload.guild_id)
        member = guild.get_member(payload.user_id)
        if member.bot:
            return
        # Cari role Warga
        role = discord.utils.get(guild.roles, name=ROLE_WARGA_NAME)
        if not role:
            role = await guild.create_role(name=ROLE_WARGA_NAME, color=discord.Color.green(), reason="Auto create Warga role")
        await member.add_roles(role)

async def setup(bot):
    await bot.add_cog(Rules(bot))
