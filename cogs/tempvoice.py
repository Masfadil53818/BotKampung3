import discord
from discord.ext import commands, tasks
from discord import app_commands
import json, os

DATA_FILE = "data/tempvoice.json"

class TempVoice(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cleanup_channels.start()
        # Load data
        if not os.path.exists("data"):
            os.makedirs("data")
        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, "w") as f:
                json.dump({}, f)

    # === Tempvoice Set Trigger Channel ===
    @app_commands.command(name="tempvoiceset", description="⚡ Set channel trigger untuk tempvoice")
    @app_commands.checks.has_permissions(administrator=True)
    async def tempvoiceset(self, interaction: discord.Interaction, channel: discord.VoiceChannel):
        guild_id = str(interaction.guild.id)
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        data.setdefault(guild_id, {})["trigger"] = channel.id
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)
        await interaction.response.send_message(f"✅ Channel trigger tempvoice diset ke {channel.mention}", ephemeral=True)

    # === Event Listener ===
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot:
            return
        if before.channel == after.channel:
            return
        guild = member.guild
        guild_id = str(guild.id)
        if not os.path.exists(DATA_FILE):
            return
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        trigger_id = data.get(guild_id, {}).get("trigger")
        if not trigger_id:
            return

        # User join trigger channel
        if after.channel and after.channel.id == trigger_id:
            # Create temp voice channel
            category = after.channel.category
            vc_name = f"🔊 {member.display_name}'s Room"
            vc = await guild.create_voice_channel(vc_name, category=category, reason="TempVoice AutoCreate")
            # Create temp text channel in same category or default
            txt_cat = discord.utils.get(guild.categories, name="💬 TempVoice") or category
            txt_name = f"💬 {member.display_name}-commands"
            txt = await guild.create_text_channel(txt_name, category=txt_cat, reason="TempVoice Command Channel")
            # Set permissions: only owner full, everyone else read only if public
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(connect=False, read_messages=False),
                member: discord.PermissionOverwrite(connect=True, read_messages=True, send_messages=True)
            }
            await vc.edit(overwrites=overwrites)
            await txt.edit(overwrites=overwrites)
            # Save data
            data[guild_id].setdefault("tempchannels", {})[str(vc.id)] = {"owner": member.id, "text": txt.id, "public": True, "limit": 0}
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=4)
            # Move user
            await member.move_to(vc)

    # === Commands: create/delete/claim/add/limit/rename/public/private ===
    @app_commands.command(name="tempvoice", description="⚡ Kelola tempvoice channel")
    async def tempvoice(self, interaction: discord.Interaction, action: str, *, value: str = None):
        guild_id = str(interaction.guild.id)
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        tempchannels = data.get(guild_id, {}).get("tempchannels", {})

        # Cari channel milik user
        user_channel_id = None
        for vc_id, info in tempchannels.items():
            if info["owner"] == interaction.user.id:
                user_channel_id = int(vc_id)
                break

        # === ACTIONS ===
        if action.lower() == "delete":
            if not user_channel_id:
                await interaction.response.send_message("❌ Kamu tidak punya tempvoice channel.", ephemeral=True)
                return
            vc = interaction.guild.get_channel(user_channel_id)
            txt = interaction.guild.get_channel(tempchannels[str(user_channel_id)]["text"])
            await vc.delete()
            await txt.delete()
            del tempchannels[str(user_channel_id)]
            data[guild_id]["tempchannels"] = tempchannels
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=4)
            await interaction.response.send_message("✅ Tempvoice dan text channel berhasil dihapus.", ephemeral=True)
            return

        if action.lower() == "rename":
            if not user_channel_id or not value:
                await interaction.response.send_message("❌ Kamu tidak punya channel atau nama tidak diberikan.", ephemeral=True)
                return
            vc = interaction.guild.get_channel(user_channel_id)
            txt = interaction.guild.get_channel(tempchannels[str(user_channel_id)]["text"])
            await vc.edit(name=f"🔊 {value}'s Room")
            await txt.edit(name=f"💬 {value}-commands")
            await interaction.response.send_message(f"✅ Channel diubah menjadi {value}", ephemeral=True)
            return

        if action.lower() == "limit":
            if not user_channel_id or not value:
                await interaction.response.send_message("❌ Kamu tidak punya channel atau limit tidak diberikan.", ephemeral=True)
                return
            try:
                limit = int(value)
            except:
                await interaction.response.send_message("❌ Limit harus angka.", ephemeral=True)
                return
            vc = interaction.guild.get_channel(user_channel_id)
            await vc.edit(user_limit=limit)
            tempchannels[str(user_channel_id)]["limit"] = limit
            data[guild_id]["tempchannels"] = tempchannels
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=4)
            await interaction.response.send_message(f"✅ Limit diubah menjadi {limit}", ephemeral=True)
            return

        if action.lower() == "public":
            if not user_channel_id:
                await interaction.response.send_message("❌ Kamu tidak punya channel.", ephemeral=True)
                return
            vc = interaction.guild.get_channel(user_channel_id)
            txt = interaction.guild.get_channel(tempchannels[str(user_channel_id)]["text"])
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(connect=True, read_messages=True),
                interaction.user: discord.PermissionOverwrite(connect=True, read_messages=True, send_messages=True)
            }
            await vc.edit(overwrites=overwrites)
            await txt.edit(overwrites=overwrites)
            tempchannels[str(user_channel_id)]["public"] = True
            data[guild_id]["tempchannels"] = tempchannels
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=4)
            await interaction.response.send_message("✅ Channel diubah menjadi public.", ephemeral=True)
            return

        if action.lower() == "private":
            if not user_channel_id:
                await interaction.response.send_message("❌ Kamu tidak punya channel.", ephemeral=True)
                return
            vc = interaction.guild.get_channel(user_channel_id)
            txt = interaction.guild.get_channel(tempchannels[str(user_channel_id)]["text"])
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(connect=False, read_messages=False),
                interaction.user: discord.PermissionOverwrite(connect=True, read_messages=True, send_messages=True)
            }
            await vc.edit(overwrites=overwrites)
            await txt.edit(overwrites=overwrites)
            tempchannels[str(user_channel_id)]["public"] = False
            data[guild_id]["tempchannels"] = tempchannels
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=4)
            await interaction.response.send_message("✅ Channel diubah menjadi private.", ephemeral=True)
            return

        await interaction.response.send_message("❌ Action tidak dikenali. Gunakan create/delete/rename/limit/public/private", ephemeral=True)
         # Tambahkan di class TempVoice

    @app_commands.command(name="tempvoice_claim", description="⚡ Ambil alih tempvoice channel orang lain (Admin/Mod)")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def tempvoice_claim(self, interaction: discord.Interaction, channel: discord.VoiceChannel):
        guild_id = str(interaction.guild.id)
        with open(DATA_FILE, "r") as f:
            data = json.load(f)

        tempchannels = data.get(guild_id, {}).get("tempchannels", {})
        if str(channel.id) not in tempchannels:
            await interaction.response.send_message("❌ Channel ini bukan tempvoice.", ephemeral=True)
            return

        # Set user baru sebagai owner
        tempchannels[str(channel.id)]["owner"] = interaction.user.id
        data[guild_id]["tempchannels"] = tempchannels
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)
        await interaction.response.send_message(f"✅ Kamu berhasil claim channel {channel.name}", ephemeral=True)

    @app_commands.command(name="tempvoice_add", description="⚡ Tambahkan member ke tempvoice private")
    async def tempvoice_add(self, interaction: discord.Interaction, member: discord.Member):
        guild_id = str(interaction.guild.id)
        with open(DATA_FILE, "r") as f:
            data = json.load(f)

        tempchannels = data.get(guild_id, {}).get("tempchannels", {})
        # Cari channel milik user
        user_channel_id = None
        for vc_id, info in tempchannels.items():
            if info["owner"] == interaction.user.id:
                user_channel_id = int(vc_id)
                break

        if not user_channel_id:
            await interaction.response.send_message("❌ Kamu tidak punya tempvoice channel.", ephemeral=True)
            return

        vc = interaction.guild.get_channel(user_channel_id)
        txt = interaction.guild.get_channel(tempchannels[str(user_channel_id)]["text"])
        # Update permission untuk member
        await vc.set_permissions(member, connect=True, read_messages=True)
        await txt.set_permissions(member, read_messages=True, send_messages=True)
        await interaction.response.send_message(f"✅ {member.display_name} berhasil ditambahkan ke channel.", ephemeral=True)

    # === Cleanup task: delete empty channels every 1 min ===
    @tasks.loop(minutes=1)
    async def cleanup_channels(self):
        if not os.path.exists(DATA_FILE):
            return
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        for guild_id, gdata in data.items():
            tempchannels = gdata.get("tempchannels", {})
            for vc_id, info in list(tempchannels.items()):
                vc = self.bot.get_channel(int(vc_id))
                txt = self.bot.get_channel(info["text"])
                if vc and len(vc.members) == 0:
                    try:
                        await vc.delete()
                        await txt.delete()
                    except:
                        continue
                    del tempchannels[vc_id]
            data[guild_id]["tempchannels"] = tempchannels
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)


async def setup(bot):
    await bot.add_cog(TempVoice(bot))
