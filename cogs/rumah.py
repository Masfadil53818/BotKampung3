import discord
from discord.ext import commands
from discord import app_commands
import json, os, aiofiles

class RumahDesa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = "data/rumah.json"
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.data_file):
            with open(self.data_file, "w") as f:
                json.dump({}, f)

    async def save_data(self, data):
        async with aiofiles.open(self.data_file, "w") as f:
            await f.write(json.dumps(data, indent=4))

    async def load_data(self):
        async with aiofiles.open(self.data_file, "r") as f:
            content = await f.read()
        return json.loads(content) if content else {}

    async def get_log_cog(self):
        return self.bot.get_cog("LogSystem")

    # === /rumahbuat ===
    @app_commands.command(name="rumahbuat", description="Bangun rumah pribadi untuk warga 🏡")
    @app_commands.checks.has_permissions(administrator=True)
    async def rumahbuat(self, interaction: discord.Interaction, member: discord.Member):
        guild = interaction.guild
        user = member
        await interaction.response.defer(thinking=True)

        log_cog = await self.get_log_cog()
        data = await self.load_data()
        user_id = str(user.id)

        # Cegah duplikasi
        if user_id in data:
            return await interaction.followup.send(f"⚠️ {user.mention} sudah punya rumah di desa!", ephemeral=True)

        # Buat role pemilik rumah
        role_name = f"🏠 Pemilik Rumah ({user.display_name})"
        role = discord.utils.get(guild.roles, name=role_name)
        if not role:
            role = await guild.create_role(
                name=role_name,
                colour=discord.Colour.from_rgb(128, 85, 40)
            )

        # Buat kategori rumah
        category_name = f"🏡 Rumah {user.display_name}"
        category = await guild.create_category(category_name)

        # Permission
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            role: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_messages=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)
        }

        # Channel di dalam rumah
        rooms = {
            f"ruang-tamu-{user.name.lower()}": "🛋️ Tempat ngobrol santai dengan tamu.",
            f"dapur-{user.name.lower()}": "🍳 Tempat masak dan makan bersama.",
            f"kamar-{user.name.lower()}": "🛏️ Tempat istirahat pribadi.",
            f"ladang-{user.name.lower()}": "🌾 Lahan kecil untuk bercocok tanam."
        }

        created_channels = []
        for ch_name, desc in rooms.items():
            ch = await guild.create_text_channel(ch_name, category=category, overwrites=overwrites, topic=desc)
            created_channels.append(ch)

        # Simpan data rumah
        data[user_id] = {
            "owner": user.id,
            "category": category.id,
            "role": role.id,
            "channels": [ch.id for ch in created_channels]
        }
        await self.save_data(data)

        embed = discord.Embed(
            title="🏡 Rumah Baru Dibangun!",
            description=f"Selamat {user.mention}, rumahmu telah berdiri megah di desa 🌾",
            color=discord.Color.green()
        )
        embed.add_field(name="Pemilik", value=user.display_name)
        embed.add_field(name="Jumlah Ruangan", value=str(len(created_channels)))
        embed.set_footer(text="Dibangun dengan gotong royong warga desa 🪵")

        await interaction.followup.send(embed=embed)
        if log_cog:
            await log_cog.send_log(guild, "Rumah Baru Dibangun 🪵", f"{user.mention} kini memiliki rumah di desa!")

    # === /hapusrumah ===
    @app_commands.command(name="hapusrumah", description="Hancurkan rumah warga (izin Kepala Desa) 🔨")
    @app_commands.checks.has_permissions(administrator=True)
    async def hapusrumah(self, interaction: discord.Interaction, member: discord.Member):
        guild = interaction.guild
        user_id = str(member.id)

        data = await self.load_data()
        if user_id not in data:
            return await interaction.response.send_message("❌ Warga ini belum memiliki rumah.", ephemeral=True)

        rumah = data[user_id]
        role = guild.get_role(rumah.get("role"))
        category = guild.get_channel(rumah.get("category"))
        channels = [guild.get_channel(ch) for ch in rumah.get("channels")]

        # Hapus semua elemen rumah
        for ch in channels:
            if ch:
                await ch.delete()
        if category:
            await category.delete()
        if role:
            await role.delete()

        del data[user_id]
        await self.save_data(data)

        embed = discord.Embed(
            title="💥 Rumah Dihancurkan",
            description=f"Rumah milik {member.mention} telah dihapus oleh Kepala Desa.",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)

        log_cog = await self.get_log_cog()
        if log_cog:
            await log_cog.send_log(guild, "Rumah Dihancurkan 💥", f"Rumah milik {member.mention} telah dihancurkan oleh {interaction.user.mention}.")

    # === /masukrumah ===
    @app_commands.command(name="masukrumah", description="Masuk ke rumah warga untuk inspeksi 🕵️")
    @app_commands.checks.has_permissions(administrator=True)
    async def masukrumah(self, interaction: discord.Interaction, member: discord.Member):
        data = await self.load_data()
        user_id = str(member.id)

        if user_id not in data:
            return await interaction.response.send_message("🚫 Warga ini belum punya rumah.", ephemeral=True)

        rumah = data[user_id]
        category_id = rumah["category"]
        category = interaction.guild.get_channel(category_id)
        if not category:
            return await interaction.response.send_message("🏚️ Rumah tidak ditemukan!", ephemeral=True)

        mention_list = " | ".join(f"<#{ch}>" for ch in rumah["channels"])
        embed = discord.Embed(
            title="🚪 Inspeksi Rumah Warga",
            description=f"{interaction.user.mention} sedang melakukan inspeksi ke rumah {member.mention}.",
            color=discord.Color.blurple()
        )
        embed.add_field(name="Ruang yang bisa diakses", value=mention_list, inline=False)
        embed.set_footer(text="Kepala Desa berhak melakukan pemeriksaan sewaktu-waktu.")

        await interaction.response.send_message(embed=embed)

        log_cog = await self.get_log_cog()
        if log_cog:
            await log_cog.send_log(interaction.guild, "Inspeksi Rumah 🕵️", f"{interaction.user.mention} memeriksa rumah {member.mention}.")

async def setup(bot):
    await bot.add_cog(RumahDesa(bot))
