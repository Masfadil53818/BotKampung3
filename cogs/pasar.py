import discord
from discord.ext import commands, tasks
from discord import app_commands
import random, json, os
from datetime import datetime

DATA_FILE = "data/pasar.json"
PLAYER_FILE = "data/warga.json"

def load_data(file):
    if not os.path.exists(file):
        os.makedirs("data", exist_ok=True)
        with open(file, "w") as f:
            json.dump({}, f)
    with open(file, "r") as f:
        return json.load(f)

def save_data(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=2)

class Pasar(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.update_harga.start()

    def cog_unload(self):
        self.update_harga.cancel()

    # 🔁 Harga berubah tiap 6 jam
    @tasks.loop(hours=6)
    async def update_harga(self):
        pasar = load_data(DATA_FILE)
        items = {
            "ikan": {"harga": random.randint(80, 150)},
            "padi": {"harga": random.randint(100, 180)},
            "sayur": {"harga": random.randint(60, 120)},
            "telur": {"harga": random.randint(70, 140)},
            "kayu": {"harga": random.randint(90, 200)}
        }
        pasar["items"] = items
        pasar["last_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Event acak: Pasar Malam 🌙
        event = random.choice([None, "Pasar Malam", "Diskon Panen Raya"])
        if event:
            pasar["event"] = event
            for item in items:
                if event == "Pasar Malam":
                    items[item]["harga"] = int(items[item]["harga"] * 0.8)
                elif event == "Diskon Panen Raya":
                    items[item]["harga"] = int(items[item]["harga"] * 0.9)
        else:
            pasar["event"] = "Tidak ada event"

        save_data(DATA_FILE, pasar)
        print("🛒 Harga pasar diperbarui!")

    # === /pasar ===
    @app_commands.command(name="pasar", description="Lihat harga barang di pasar desa")
    async def pasar(self, interaction: discord.Interaction):
        pasar = load_data(DATA_FILE)
        if "items" not in pasar:
            await self.update_harga()

        embed = discord.Embed(
            title="🛍️ Pasar Desa",
            description=f"Update terakhir: `{pasar.get('last_update', 'Baru')}`",
            color=discord.Color.green()
        )

        for item, info in pasar["items"].items():
            embed.add_field(name=f"🌾 {item.capitalize()}", value=f"💰 {info['harga']} koin", inline=True)

        embed.add_field(name="🎉 Event", value=pasar.get("event", "Tidak ada event"), inline=False)
        embed.set_footer(text="Harga berubah tiap 6 jam — Rajin pantau pasar ya!")
        await interaction.response.send_message(embed=embed)

    # === /beli ===
    @app_commands.command(name="beli", description="Beli barang dari pasar desa")
    async def beli(self, interaction: discord.Interaction, item: str, jumlah: int):
        user = str(interaction.user.id)
        pasar = load_data(DATA_FILE)
        warga = load_data(PLAYER_FILE)

        item = item.lower()
        if item not in pasar.get("items", {}):
            return await interaction.response.send_message("❌ Barang tidak ditemukan di pasar!", ephemeral=True)

        harga = pasar["items"][item]["harga"] * jumlah

        if user not in warga:
            warga[user] = {"uang": 1000, "inventory": {}}

        if warga[user]["uang"] < harga:
            return await interaction.response.send_message("💸 Uangmu tidak cukup!", ephemeral=True)

        warga[user]["uang"] -= harga
        warga[user]["inventory"][item] = warga[user]["inventory"].get(item, 0) + jumlah

        save_data(PLAYER_FILE, warga)

        embed = discord.Embed(
            title="🛒 Pembelian Berhasil",
            description=f"Kamu membeli **{jumlah}x {item}** seharga **{harga} koin**",
            color=discord.Color.teal()
        )
        embed.add_field(name="Sisa Uang", value=f"{warga[user]['uang']} koin", inline=True)
        await interaction.response.send_message(embed=embed)

    # === /jual ===
    @app_commands.command(name="jual", description="Jual barang ke pasar desa")
    async def jual(self, interaction: discord.Interaction, item: str, jumlah: int):
        user = str(interaction.user.id)
        pasar = load_data(DATA_FILE)
        warga = load_data(PLAYER_FILE)

        item = item.lower()
        if user not in warga or item not in warga[user].get("inventory", {}):
            return await interaction.response.send_message("❌ Kamu tidak punya barang itu!", ephemeral=True)

        if warga[user]["inventory"][item] < jumlah:
            return await interaction.response.send_message("📦 Barangmu tidak cukup!", ephemeral=True)

        harga = pasar["items"][item]["harga"] * jumlah
        warga[user]["inventory"][item] -= jumlah
        warga[user]["uang"] += harga

        if warga[user]["inventory"][item] <= 0:
            del warga[user]["inventory"][item]

        save_data(PLAYER_FILE, warga)

        embed = discord.Embed(
            title="💰 Penjualan Berhasil",
            description=f"Kamu menjual **{jumlah}x {item}** dan menerima **{harga} koin**",
            color=discord.Color.gold()
        )
        embed.add_field(name="Total Uang", value=f"{warga[user]['uang']} koin", inline=True)
        await interaction.response.send_message(embed=embed)

    # === /inventory ===
    @app_commands.command(name="inventory", description="Lihat barang yang kamu miliki")
    async def inventory(self, interaction: discord.Interaction):
        user = str(interaction.user.id)
        warga = load_data(PLAYER_FILE)

        if user not in warga or not warga[user].get("inventory"):
            return await interaction.response.send_message("📦 Kamu belum punya barang apapun.", ephemeral=True)

        inv = warga[user]["inventory"]
        embed = discord.Embed(
            title=f"🎒 Inventori {interaction.user.display_name}",
            color=discord.Color.blurple()
        )
        for item, jumlah in inv.items():
            embed.add_field(name=f"🌾 {item.capitalize()}", value=f"{jumlah} unit", inline=True)

        embed.add_field(name="💰 Saldo", value=f"{warga[user]['uang']} koin", inline=False)
        await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Pasar(bot))
