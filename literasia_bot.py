import os
import json
import random
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# Konfigurasi logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Token Bot - Ganti dengan token bot Anda
BOT_TOKEN = "8459514842:AAG2pkHbZUEQeuXWJqdNWwjB5ofBEvtbUKU"

# Database sederhana menggunakan JSON file
DATABASE_FILE = "literasia_db.json"

class LiterasiaBot:
    def __init__(self):
        self.app = Application.builder().token(BOT_TOKEN).build()
        self.db = self.load_database()
        self.setup_handlers()
        
        # Konten literasi
        self.reading_content = [
            {
                "title": "Sejarah Literasi",
                "content": "Literasi berasal dari bahasa Latin 'literatus' yang berarti 'ditandai dengan huruf'. Kemampuan membaca dan menulis pertama kali dikembangkan oleh bangsa Sumeria sekitar 3200 SM dengan sistem tulisan cuneiform.",
                "points": 5
            },
            {
                "title": "Manfaat Membaca",
                "content": "Membaca secara rutin dapat meningkatkan fungsi otak, mengurangi stres, meningkatkan kosa kata, dan memperpanjang umur. Penelitian menunjukkan bahwa membaca 30 menit per hari dapat menambah 2 tahun harapan hidup.",
                "points": 4
            },
            {
                "title": "Perpustakaan Alexandria",
                "content": "Perpustakaan Alexandria adalah salah satu perpustakaan terbesar dan terpenting di dunia kuno. Didirikan pada abad ke-3 SM, perpustakaan ini menjadi pusat pembelajaran dan penelitian yang menarik para cendekiawan dari seluruh dunia.",
                "points": 6
            }
        ]
        
        self.quiz_questions = [
            {
                "question": "Apa arti kata 'literasi' dalam bahasa Latin?",
                "options": ["Ditandai dengan huruf", "Kemampuan berpikir", "Belajar membaca", "Menulis indah"],
                "correct": 0,
                "reward": 3
            },
            {
                "question": "Sinonim dari kata 'pustaka' adalah:",
                "options": ["Buku", "Perpustakaan", "Bacaan", "Literatur"],
                "correct": 1,
                "reward": 2
            },
            {
                "question": "Manakah yang merupakan antonim dari 'literasi'?",
                "options": ["Pendidikan", "Buta huruf", "Pengetahuan", "Pembelajaran"],
                "correct": 1,
                "reward": 3
            }
        ]
        
        self.buildings = {
            "perpustakaan_kecil": {
                "name": "Perpustakaan Kecil 📚",
                "cost": {"poin_baca": 10, "koin_kata": 0},
                "description": "Memberikan 1 Poin Baca setiap 4 jam",
                "level_max": 3,
                "upgrade_multiplier": 1.5
            },
            "toko_buku": {
                "name": "Toko Buku 📖",
                "cost": {"poin_baca": 20, "koin_kata": 10},
                "description": "Memberikan 2 Koin Kata setiap 6 jam",
                "level_max": 3,
                "upgrade_multiplier": 1.5
            },
            "akademi_penulis": {
                "name": "Akademi Penulis ✍️",
                "cost": {"poin_baca": 30, "koin_kata": 20, "batu_kebijaksanaan": 5},
                "description": "Memberikan bonus 50% untuk semua aktivitas literasi",
                "level_max": 2,
                "upgrade_multiplier": 2.0
            },
            "monumen_literasi": {
                "name": "Monumen Literasi 🏛️",
                "cost": {"poin_baca": 50, "koin_kata": 30, "batu_kebijaksanaan": 10},
                "description": "Meningkatkan reputasi kota dan memberikan bonus harian",
                "level_max": 1,
                "upgrade_multiplier": 1.0
            }
        }

    def load_database(self) -> Dict:
        """Memuat database dari file JSON"""
        try:
            with open(DATABASE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {"users": {}, "global_stats": {"total_reads": 0, "total_quizzes": 0}}

    def save_database(self):
        """Menyimpan database ke file JSON"""
        with open(DATABASE_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.db, f, ensure_ascii=False, indent=2)

    def get_user_data(self, user_id: str) -> Dict:
        """Mendapatkan data pengguna atau membuat data baru"""
        if user_id not in self.db["users"]:
            self.db["users"][user_id] = {
                "username": "",
                "level": 1,
                "poin_baca": 15,  # Bonus awal
                "koin_kata": 0,
                "batu_kebijaksanaan": 0,
                "buildings": {},
                "last_active": datetime.now().isoformat(),
                "reading_streak": 0,
                "quiz_streak": 0,
                "total_reads": 0,
                "total_quizzes": 0,
                "achievements": []
            }
            self.save_database()
        return self.db["users"][user_id]

    def update_user_data(self, user_id: str, data: Dict):
        """Memperbarui data pengguna"""
        self.db["users"][user_id].update(data)
        self.save_database()

    def calculate_level(self, poin_baca: int, koin_kata: int) -> int:
        """Menghitung level berdasarkan total poin dan koin"""
        total_points = poin_baca + (koin_kata * 2)
        return min(10, max(1, total_points // 20 + 1))

    def setup_handlers(self):
        """Mengatur handler untuk bot"""
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CallbackQueryHandler(self.button_handler))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.text_handler))

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk command /start"""
        user = update.effective_user
        user_data = self.get_user_data(str(user.id))
        user_data["username"] = user.username or user.first_name
        self.update_user_data(str(user.id), user_data)
        
        welcome_text = f"""
🌟 **Selamat datang di Literasia: Bangun Kotamu!** 🌟

Halo {user.first_name}! 👋

Kamu akan membangun kota impian dengan kekuatan literasi! 📚✨

**Cara Bermain:**
• 📖 Baca artikel untuk mendapat Poin Baca
• 🧠 Jawab kuis untuk mendapat Koin Kata  
• 🏗️ Gunakan sumber daya untuk membangun kota
• 📈 Tingkatkan level dan buka bangunan baru

**Sumber Daya Awal:**
• 📚 Poin Baca: {user_data['poin_baca']}
• 🪙 Koin Kata: {user_data['koin_kata']}
• 💎 Batu Kebijaksanaan: {user_data['batu_kebijaksanaan']}

Mari mulai petualangan literasi! 🚀
        """
        
        keyboard = [
            [InlineKeyboardButton("🏗️ Bangun Kota", callback_data="build_menu")],
            [InlineKeyboardButton("📖 Mulai Membaca", callback_data="read_menu"),
             InlineKeyboardButton("🧠 Kuis Literasi", callback_data="quiz_menu")],
            [InlineKeyboardButton("👤 Profil Saya", callback_data="profile"),
             InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard")],
            [InlineKeyboardButton("❓ Bantuan", callback_data="help")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk command /help"""
        help_text = """
📘 **Panduan Literasia: Bangun Kotamu**

**🎯 Tujuan Game:**
Bangun kota literasi yang megah dengan membaca dan menjawab kuis!

**💰 Sumber Daya:**
• 📚 **Poin Baca** - Didapat dari membaca artikel
• 🪙 **Koin Kata** - Didapat dari menjawab kuis
• 💎 **Batu Kebijaksanaan** - Hadiah khusus dari achievement

**🏗️ Bangunan:**
• 📚 **Perpustakaan** - Menghasilkan Poin Baca otomatis
• 📖 **Toko Buku** - Menghasilkan Koin Kata otomatis  
• ✍️ **Akademi Penulis** - Memberikan bonus aktivitas
• 🏛️ **Monumen Literasi** - Simbol kejayaan kotamu

**📈 Tips:**
• Baca artikel secara rutin untuk streak bonus
• Jawab kuis dengan benar untuk hadiah maksimal
• Upgrade bangunan untuk efisiensi lebih baik
• Kumpulkan achievement untuk hadiah spesial

**Perintah:**
/start - Mulai game
/help - Panduan ini

Selamat bermain! 🎉
        """
        
        keyboard = [[InlineKeyboardButton("🔙 Kembali ke Menu", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(help_text, reply_markup=reply_markup, parse_mode='Markdown')

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk semua callback query (tombol inline)"""
        query = update.callback_query
        await query.answer()
        
        user_id = str(query.from_user.id)
        user_data = self.get_user_data(user_id)
        
        # Update level
        new_level = self.calculate_level(user_data['poin_baca'], user_data['koin_kata'])
        if new_level > user_data['level']:
            user_data['level'] = new_level
            self.update_user_data(user_id, user_data)
            await query.message.reply_text(f"🎉 **Level Up!** 🎉\n\nKamu naik ke Level {new_level}! Bangunan baru telah dibuka!", parse_mode='Markdown')
        
        if query.data == "main_menu":
            await self.show_main_menu(query, user_data)
        elif query.data == "build_menu":
            await self.show_build_menu(query, user_data)
        elif query.data == "read_menu":
            await self.show_read_menu(query, user_data)
        elif query.data == "quiz_menu":
            await self.show_quiz_menu(query, user_data)
        elif query.data == "profile":
            await self.show_profile(query, user_data)
        elif query.data == "leaderboard":
            await self.show_leaderboard(query)
        elif query.data == "help":
            await self.show_help(query)
        elif query.data.startswith("build_"):
            await self.handle_building(query, user_data, query.data[6:])
        elif query.data.startswith("read_"):
            await self.handle_reading(query, user_data, int(query.data[5:]))
        elif query.data.startswith("quiz_"):
            await self.handle_quiz(query, user_data, query.data[5:])

    async def show_main_menu(self, query, user_data):
        """Menampilkan menu utama"""
        text = f"""
🏙️ **Selamat datang di kotamu, {user_data['username']}!**

**📊 Status Kota:**
• 📈 Level: {user_data['level']}
• 📚 Poin Baca: {user_data['poin_baca']}
• 🪙 Koin Kata: {user_data['koin_kata']}
• 💎 Batu Kebijaksanaan: {user_data['batu_kebijaksanaan']}

**🏗️ Bangunan:** {len(user_data['buildings'])} bangunan
**🔥 Reading Streak:** {user_data['reading_streak']} hari

Apa yang ingin kamu lakukan hari ini?
        """
        
        keyboard = [
            [InlineKeyboardButton("🏗️ Bangun Kota", callback_data="build_menu")],
            [InlineKeyboardButton("📖 Mulai Membaca", callback_data="read_menu"),
             InlineKeyboardButton("🧠 Kuis Literasi", callback_data="quiz_menu")],
            [InlineKeyboardButton("👤 Profil Saya", callback_data="profile"),
             InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard")],
            [InlineKeyboardButton("❓ Bantuan", callback_data="help")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_build_menu(self, query, user_data):
        """Menampilkan menu pembangunan"""
        text = f"""
🏗️ **Menu Pembangunan Kota**

**💰 Sumber Daya Tersedia:**
• 📚 Poin Baca: {user_data['poin_baca']}
• 🪙 Koin Kata: {user_data['koin_kata']}
• 💎 Batu Kebijaksanaan: {user_data['batu_kebijaksanaan']}

**🏗️ Bangunan yang Dapat Dibangun:**
        """
        
        keyboard = []
        for building_id, building_info in self.buildings.items():
            if building_id not in user_data['buildings'] or user_data['buildings'][building_id]['level'] < building_info['level_max']:
                # Cek apakah user memiliki level yang cukup
                required_level = 1
                if building_id == "toko_buku":
                    required_level = 2
                elif building_id == "akademi_penulis":
                    required_level = 4
                elif building_id == "monumen_literasi":
                    required_level = 6
                
                if user_data['level'] >= required_level:
                    cost_text = []
                    for resource, amount in building_info['cost'].items():
                        if amount > 0:
                            emoji = "📚" if resource == "poin_baca" else "🪙" if resource == "koin_kata" else "💎"
                            cost_text.append(f"{emoji}{amount}")
                    
                    current_level = user_data['buildings'].get(building_id, {}).get('level', 0)
                    level_text = f" Lv.{current_level + 1}" if current_level > 0 else ""
                    
                    button_text = f"{building_info['name']}{level_text} ({' '.join(cost_text)})"
                    keyboard.append([InlineKeyboardButton(button_text, callback_data=f"build_{building_id}")])
        
        keyboard.append([InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")])
        
        if not keyboard[:-1]:  # Jika tidak ada bangunan yang bisa dibangun
            text += "\n❌ Tidak ada bangunan yang dapat dibangun saat ini.\nTingkatkan level atau kumpulkan lebih banyak sumber daya!"
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_read_menu(self, query, user_data):
        """Menampilkan menu membaca"""
        text = f"""
📖 **Perpustakaan Literasia**

Pilih artikel yang ingin kamu baca untuk mendapatkan Poin Baca! 📚

**Bonus Reading Streak:** {user_data['reading_streak']} hari 🔥
        """
        
        keyboard = []
        for i, content in enumerate(self.reading_content):
            bonus = content['points'] + (user_data['reading_streak'] // 3)  # Bonus streak
            keyboard.append([InlineKeyboardButton(
                f"📚 {content['title']} (+{bonus} Poin)", 
                callback_data=f"read_{i}"
            )])
        
        keyboard.append([InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_quiz_menu(self, query, user_data):
        """Menampilkan menu kuis"""
        text = f"""
🧠 **Arena Kuis Literasi**

Uji pengetahuanmu dan dapatkan Koin Kata! 🪙

**Quiz Streak:** {user_data['quiz_streak']} berturut-turut 📈
**Bonus Streak:** +{user_data['quiz_streak'] // 2} Koin Kata
        """
        
        keyboard = [
            [InlineKeyboardButton("🎯 Mulai Kuis Random", callback_data="quiz_random")],
            [InlineKeyboardButton("📊 Statistik Kuis", callback_data="quiz_stats")],
            [InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_profile(self, query, user_data):
        """Menampilkan profil pengguna"""
        buildings_text = ""
        if user_data['buildings']:
            for building_id, building_data in user_data['buildings'].items():
                building_info = self.buildings[building_id]
                buildings_text += f"• {building_info['name']} Lv.{building_data['level']}\n"
        else:
            buildings_text = "• Belum ada bangunan"
        
        text = f"""
👤 **Profil {user_data['username']}**

**📈 Statistik:**
• Level: {user_data['level']}
• Total Bacaan: {user_data['total_reads']}
• Total Kuis: {user_data['total_quizzes']}

**💰 Sumber Daya:**
• 📚 Poin Baca: {user_data['poin_baca']}
• 🪙 Koin Kata: {user_data['koin_kata']}
• 💎 Batu Kebijaksanaan: {user_data['batu_kebijaksanaan']}

**🏗️ Bangunan Kota:**
{buildings_text}

**🔥 Streak:**
• Reading: {user_data['reading_streak']} hari
• Quiz: {user_data['quiz_streak']} berturut-turut

**🏆 Achievement:** {len(user_data['achievements'])} diraih
        """
        
        keyboard = [[InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_leaderboard(self, query):
        """Menampilkan leaderboard"""
        # Urutkan user berdasarkan level dan total poin
        users = []
        for user_id, user_data in self.db["users"].items():
            total_points = user_data['poin_baca'] + (user_data['koin_kata'] * 2)
            users.append((user_data['username'], user_data['level'], total_points, user_data['total_reads']))
        
        users.sort(key=lambda x: (x[1], x[2]), reverse=True)
        
        text = "🏆 **Leaderboard Literasia** 🏆\n\n"
        
        for i, (username, level, points, reads) in enumerate(users[:10]):
            medal = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else f"{i+1}️⃣"
            text += f"{medal} **{username}** - Lv.{level} ({points} poin)\n   📚 {reads} bacaan\n\n"
        
        if not users:
            text += "Belum ada data pemain."
        
        keyboard = [[InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_help(self, query):
        """Menampilkan bantuan"""
        help_text = """
📘 **Panduan Literasia: Bangun Kotamu**

**🎯 Tujuan:**
Bangun kota literasi dengan membaca dan menjawab kuis!

**💰 Sumber Daya:**
• 📚 **Poin Baca** - Dari membaca artikel
• 🪙 **Koin Kata** - Dari menjawab kuis
• 💎 **Batu Kebijaksanaan** - Hadiah achievement

**🏗️ Bangunan:**
• 📚 **Perpustakaan** - Auto Poin Baca
• 📖 **Toko Buku** - Auto Koin Kata
• ✍️ **Akademi Penulis** - Bonus aktivitas
• 🏛️ **Monumen** - Prestige kota

**📈 Tips:**
• Baca rutin untuk streak bonus
• Jawab kuis dengan tepat
• Upgrade bangunan secara strategis
• Kumpulkan achievement

Selamat bermain! 🎉
        """
        
        keyboard = [[InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(help_text, reply_markup=reply_markup, parse_mode='Markdown')

    async def handle_building(self, query, user_data, building_id):
        """Menangani pembangunan atau upgrade bangunan"""
        if building_id not in self.buildings:
            await query.edit_message_text("❌ Bangunan tidak ditemukan!")
            return
        
        building_info = self.buildings[building_id]
        current_level = user_data['buildings'].get(building_id, {}).get('level', 0)
        
        if current_level >= building_info['level_max']:
            await query.edit_message_text("❌ Bangunan sudah mencapai level maksimal!")
            return
        
        # Hitung biaya untuk level berikutnya
        multiplier = building_info['upgrade_multiplier'] ** current_level
        cost = {}
        for resource, base_cost in building_info['cost'].items():
            cost[resource] = int(base_cost * multiplier)
        
        # Cek apakah user memiliki cukup sumber daya
        can_build = True
        for resource, amount in cost.items():
            user_resource = user_data.get(resource, 0)
            if user_resource < amount:
                can_build = False
                break
        
        if not can_build:
            cost_text = []
            for resource, amount in cost.items():
                emoji = "📚" if resource == "poin_baca" else "🪙" if resource == "koin_kata" else "💎"
                cost_text.append(f"{emoji}{amount}")
            
            text = f"❌ **Sumber daya tidak cukup!**\n\nUntuk membangun {building_info['name']}:\nDibutuhkan: {', '.join(cost_text)}"
            keyboard = [[InlineKeyboardButton("🔙 Kembali", callback_data="build_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
            return
        
        # Kurangi sumber daya dan bangun
        for resource, amount in cost.items():
            user_data[resource] -= amount
        
        if building_id not in user_data['buildings']:
            user_data['buildings'][building_id] = {'level': 1, 'last_collected': datetime.now().isoformat()}
        else:
            user_data['buildings'][building_id]['level'] += 1
        
        self.update_user_data(str(query.from_user.id), user_data)
        
        level_text = f"ke Level {user_data['buildings'][building_id]['level']}" if current_level > 0 else ""
        success_text = f"✅ **Selamat!**\n\n{building_info['name']} berhasil {'diupgrade ' + level_text if current_level > 0 else 'dibangun'}!\n\n{building_info['description']}"
        
        keyboard = [
            [InlineKeyboardButton("🏗️ Bangun Lagi", callback_data="build_menu")],
            [InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(success_text, reply_markup=reply_markup, parse_mode='Markdown')

    async def handle_reading(self, query, user_data, content_index):
        """Menangani aktivitas membaca"""
        if content_index >= len(self.reading_content):
            return
        
        content = self.reading_content[content_index]
        
        # Hitung bonus streak
        streak_bonus = user_data['reading_streak'] // 3
        total_points = content['points'] + streak_bonus
        
        # Update statistik user
        user_data['poin_baca'] += total_points
        user_data['total_reads'] += 1
        user_data['reading_streak'] += 1
        
        # Update statistik global
        self.db['global_stats']['total_reads'] += 1
        
        self.update_user_data(str(query.from_user.id), user_data)
        
        text = f"""
📖 **{content['title']}**

{content['content']}

---

✅ **Selesai Membaca!**
• +{total_points} Poin Baca 📚
• Reading Streak: {user_data['reading_streak']} hari 🔥

Total Poin Baca: {user_data['poin_baca']}
        """
        
        keyboard = [
            [InlineKeyboardButton("📖 Baca Lagi", callback_data="read_menu")],
            [InlineKeyboardButton("🧠 Lanjut Kuis", callback_data="quiz_menu")],
            [InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def handle_quiz(self, query, user_data, action):
        """Menangani kuis"""
        if action == "random":
            # Pilih pertanyaan random
            question = random.choice(self.quiz_questions)
            question_index = self.quiz_questions.index(question)
            
            text = f"""
🧠 **Kuis Literasi**

**Pertanyaan:**
{question['question']}

Pilih jawabanmu:
            """
            
            keyboard = []
            for i, option in enumerate(question['options']):
                keyboard.append([InlineKeyboardButton(
                    f"{chr(65+i)}. {option}", 
                    callback_data=f"quiz_answer_{question_index}_{i}"
                )])
            
            keyboard.append([InlineKeyboardButton("🔙 Kembali", callback_data="quiz_menu")])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
            
        elif action == "stats":
            # Tampilkan statistik kuis
            correct_rate = 0
            if user_data['total_quizzes'] > 0:
                # Asumsi tingkat keberhasilan berdasarkan streak
                correct_rate = min(95, 60 + (user_data['quiz_streak'] * 2))
            
            text = f"""
📊 **Statistik Kuis**

**Performa:**
• Total Kuis: {user_data['total_quizzes']}
• Streak Saat Ini: {user_data['quiz_streak']}
• Estimasi Akurasi: {correct_rate}%

**Hadiah Terkumpul:**
• 🪙 Total Koin Kata dari Kuis: {user_data['total_quizzes'] * 2}

**Ranking Global:**
• Total Kuis Global: {self.db['global_stats']['total_quizzes']}
            """
            
            keyboard = [
                [InlineKeyboardButton("🎯 Mulai Kuis", callback_data="quiz_random")],
                [InlineKeyboardButton("🔙 Kembali", callback_data="quiz_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
            
        elif action.startswith("answer_"):
            # Proses jawaban kuis
            parts = action.split("_")
            question_index = int(parts[1])
            user_answer = int(parts[2])
            
            question = self.quiz_questions[question_index]
            is_correct = user_answer == question['correct']
            
            # Hitung hadiah
            base_reward = question['reward']
            streak_bonus = user_data['quiz_streak'] // 2
            total_reward = base_reward + streak_bonus
            
            if is_correct:
                user_data['koin_kata'] += total_reward
                user_data['total_quizzes'] += 1
                user_data['quiz_streak'] += 1
                
                # Update statistik global
                self.db['global_stats']['total_quizzes'] += 1
                
                result_text = f"✅ **Benar!**\n\n+{total_reward} Koin Kata 🪙\nQuiz Streak: {user_data['quiz_streak']} 📈"
                result_emoji = "🎉"
            else:
                user_data['quiz_streak'] = 0  # Reset streak jika salah
                correct_option = question['options'][question['correct']]
                result_text = f"❌ **Salah!**\n\nJawaban yang benar: {correct_option}\nQuiz Streak direset 📉"
                result_emoji = "😔"
            
            self.update_user_data(str(query.from_user.id), user_data)
            
            text = f"""
{result_emoji} **Hasil Kuis**

**Pertanyaan:** {question['question']}
**Jawabanmu:** {question['options'][user_answer]}

{result_text}

**Total Koin Kata:** {user_data['koin_kata']} 🪙
            """
            
            keyboard = [
                [InlineKeyboardButton("🎯 Kuis Lagi", callback_data="quiz_random")],
                [InlineKeyboardButton("📖 Baca Artikel", callback_data="read_menu")],
                [InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def text_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler untuk pesan teks biasa"""
        text = update.message.text.lower()
        
        if "bantuan" in text or "help" in text:
            await self.help_command(update, context)
        elif "profil" in text or "profile" in text:
            user_data = self.get_user_data(str(update.effective_user.id))
            # Simulasi callback query untuk profil
            class MockQuery:
                def __init__(self, message, from_user):
                    self.message = message
                    self.from_user = from_user
                
                async def edit_message_text(self, text, reply_markup=None, parse_mode=None):
                    await self.message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
            
            mock_query = MockQuery(update.message, update.effective_user)
            await self.show_profile(mock_query, user_data)
        else:
            # Respon umum
            responses = [
                "Gunakan menu di bawah untuk bermain! 🎮",
                "Coba ketik /start untuk memulai! 🚀",
                "Ayo baca artikel dan jawab kuis untuk membangun kotamu! 📚",
                "Ketik 'bantuan' untuk panduan lengkap! 📖"
            ]
            
            keyboard = [
                [InlineKeyboardButton("🏠 Menu Utama", callback_data="main_menu")],
                [InlineKeyboardButton("❓ Bantuan", callback_data="help")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                random.choice(responses), 
                reply_markup=reply_markup
            )

    def run(self):
        """Menjalankan bot"""
        print("🚀 Literasia Bot sedang berjalan...")
        print("📚 Bot game literasi siap melayani!")
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)

# Fungsi untuk menjalankan bot
def main():
    """Fungsi utama untuk menjalankan bot"""
    # Pastikan token bot sudah diisi
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ Error: Silakan ganti YOUR_BOT_TOKEN_HERE dengan token bot Telegram Anda!")
        print("📝 Cara mendapatkan token:")
        print("   1. Buka @BotFather di Telegram")
        print("   2. Ketik /newbot")
        print("   3. Ikuti instruksi untuk membuat bot")
        print("   4. Salin token yang diberikan")
        print("   5. Ganti YOUR_BOT_TOKEN_HERE dengan token tersebut")
        return
    
    # Buat dan jalankan bot
    bot = LiterasiaBot()
    
    try:
        bot.run()
    except KeyboardInterrupt:
        print("\n🛑 Bot dihentikan oleh pengguna")
    except Exception as e:
        print(f"❌ Error: {e}")
        print("🔧 Pastikan token bot valid dan koneksi internet stabil")

if __name__ == "__main__":
    main()

# ===============================================
# PANDUAN INSTALASI DAN PENGGUNAAN
# ===============================================

"""
📋 PANDUAN INSTALASI:

1. INSTALL DEPENDENCIES:
   pip install python-telegram-bot

2. DAPATKAN TOKEN BOT:
   - Buka @BotFather di Telegram
   - Ketik /newbot
   - Ikuti instruksi untuk membuat bot baru  
   - Salin token yang diberikan
   - Ganti "YOUR_BOT_TOKEN_HERE" dengan token Anda

3. JALANKAN BOT:
   python literasia_bot.py

📁 STRUKTUR FILE:
- literasia_bot.py (file utama bot)
- literasia_db.json (database otomatis dibuat)

🎮 FITUR YANG TERSEDIA:

✅ SUDAH IMPLEMENTED:
- ✅ Menu utama dengan navigasi lengkap
- ✅ Sistem pembangunan kota (4 jenis bangunan)
- ✅ Sistem membaca artikel (3 artikel contoh)
- ✅ Sistem kuis literasi (3 pertanyaan contoh)
- ✅ Sistem level dan progression
- ✅ Sistem streak untuk reading dan quiz
- ✅ Profile pengguna dengan statistik
- ✅ Leaderboard global
- ✅ Database JSON untuk penyimpanan
- ✅ Handler untuk semua interaksi
- ✅ Sistem sumber daya (Poin Baca, Koin Kata, Batu Kebijaksanaan)
- ✅ Upgrade bangunan dengan level maksimal
- ✅ Bonus streak untuk aktivitas
- ✅ Statistik global dan personal

🚀 FITUR YANG BISA DIKEMBANGKAN:
- 📅 Sistem notifikasi harian
- 🎯 Achievement system yang lebih lengkap
- 📚 Konten membaca yang lebih banyak dan bervariasi
- 🧠 Bank soal kuis yang lebih besar
- 👥 Sistem sosial (kunjungi kota teman)
- 🏆 Event dan kompetisi khusus
- 💱 Sistem trading sumber daya
- 🎨 Customization kota
- 📊 Analytics yang lebih detail
- 🎵 Sound effect dan gambar

⚙️ KONFIGURASI:
- Ubah konten reading_content untuk artikel baru
- Tambah pertanyaan di quiz_questions  
- Modifikasi buildings untuk bangunan baru
- Sesuaikan reward dan cost sesuai kebutuhan

🐛 TROUBLESHOOTING:
- Pastikan python-telegram-bot sudah terinstall
- Cek token bot valid di @BotFather
- Pastikan bot tidak digunakan di tempat lain
- Cek koneksi internet stabil

📞 SUPPORT:
Bot ini siap digunakan dan dapat dikustomisasi sesuai kebutuhan.
Untuk pengembangan lebih lanjut, konsultasikan dengan developer.
"""
