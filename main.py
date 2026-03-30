"""
🐔 main.py — بوت مزرعة الدواجن الذكي
Smart Poultry Farm Bot for Termux
"""
import logging
import random
from datetime import datetime, timedelta
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    BotCommand, BotCommandScopeChat, BotCommandScopeDefault,
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler,
)
from telegram.constants import ParseMode
import database as db
from agents import (
    CoordinatorAgent, HealthAgent, HatchingAgent,
    GrowthAgent, ResearchAgent, ConsultantAgent, SyncAgent,
)

# ═══════════════════════════════════════
#  التهيئة
# ═══════════════════════════════════════
TOKEN = "8560514467:AAGlINplUtweJBihyjf816nmEbOK0WlBUms"
ADMIN_IDS = set()  # أول من يرسل /start يصبح أدمن

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# الوكلاء
agents = {
    "coordinator": CoordinatorAgent(),
    "health": HealthAgent(),
    "hatching": HatchingAgent(),
    "growth": GrowthAgent(),
    "research": ResearchAgent(),
    "consultant": ConsultantAgent(),
    "sync": SyncAgent(),
}

# حالات المحادثة
(
    CHOOSING, FLOCK_NAME, FLOCK_BREED, FLOCK_COUNT, FLOCK_HOUSE,
    DIAGNOSIS_SYMPTOMS, HATCH_BATCH, HATCH_eggs, GROWTH_DATA,
    SETTING_KEY, SETTING_VALUE, SHOP_CATEGORY, SHOP_ORDER,
    ADMIN_PANEL, SENSOR_FLOCK, RESEARCH_TOPIC,
) = range(16)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def main_menu_kb(user_id: int):
    kb = [
        [InlineKeyboardButton("📊 لوحة التحكم", callback_data="dashboard"),
         InlineKeyboardButton("🐔 القطعان", callback_data="flocks_menu")],
        [InlineKeyboardButton("🏥 الصحة", callback_data="health_menu"),
         InlineKeyboardButton("🥚 التفريخ", callback_data="hatching_menu")],
        [InlineKeyboardButton("📈 النمو", callback_data="growth_menu"),
         InlineKeyboardButton("🔬 البحث", callback_data="research_menu")],
        [InlineKeyboardButton("💡 المستشار", callback_data="consultant_menu"),
         InlineKeyboardButton("🔄 التقارير", callback_data="sync_menu")],
        [InlineKeyboardButton("🛒 المتجر", callback_data="shop_menu"),
         InlineKeyboardButton("⚙️ الإعدادات", callback_data="settings_menu")],
    ]
    if is_admin(user_id):
        kb.append([InlineKeyboardButton("👑 لوحة الأدمن", callback_data="admin_panel")])
    return InlineKeyboardMarkup(kb)


def back_kb(target="main"):
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data=target)]])


# ═══════════════════════════════════════
#  أوامر البوت
# ═══════════════════════════════════════
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await db.upsert_user(user.id, user.username or "", user.full_name)
    # أول مستخدم = أدمن
    if not ADMIN_IDS:
        stats = await db.get_farm_stats()
        if stats["users"] <= 1:
            ADMIN_IDS.add(user.id)
            await db.upsert_user(user.id, user.username or "", user.full_name, "admin")

    farm_name = await db.get_setting("farm_name", "🐔 مزرعة النجم للدواجن")
    admin_badge = " 👑" if is_admin(user.id) else ""
    text = (
        f"╔══════════════════════════════╗\n"
        f"║  {farm_name}  ║\n"
        f"╚══════════════════════════════╝\n\n"
        f"مرحباً {user.first_name}{admin_badge}! 👋\n\n"
        f"🤖 أ这里有 7 وكلاء ذكاء لمساعدتك:\n"
        f"  🎯 المنسق — ينسق المهام\n"
        f"  🏥 الصحة — رصد الأمراض\n"
        f"  🥚 التفريخ — إدارة الحضانات\n"
        f"  📈 النمو — تتبع الأداء\n"
        f"  🔬 البحث — مكتبة معرفية\n"
        f"  💡 المستشار — تحليل وتوصيات\n"
        f"  🔄 المزامنة — تقارير شاملة\n\n"
        f"اختر من القائمة أدناه 👇"
    )
    await update.message.reply_text(text, reply_markup=main_menu_kb(user.id), parse_mode=ParseMode.HTML)


async def cmd_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text("⛔ هذه اللوحة للأدمن فقط.")
        return

    stats = await db.get_farm_stats()
    text = (
        f"👑 **لوحة الأدمن**\n\n"
        f"📊 إحصائيات سريعة:\n"
        f"  🐔 قطعان: {stats['flocks']} | طيور: {stats['total_birds']}\n"
        f"  🥚 تفريخ: {stats['hatching_batches']} | 🔔 تنبيهات: {stats['unread_alerts']}\n"
        f"  👤 مستخدمون: {stats['users']}\n"
    )
    kb = [
        [InlineKeyboardButton("➕ إضافة قطيع", callback_data="admin_add_flock"),
         InlineKeyboardButton("📊 توليد مستشعرات", callback_data="admin_gen_sensors")],
        [InlineKeyboardButton("🔄 التقرير اليومي", callback_data="admin_daily_report"),
         InlineKeyboardButton("🚨 تقرير طوارئ", callback_data="admin_emergency")],
        [InlineKeyboardButton("📋 إدارة المستخدمين", callback_data="admin_users"),
         InlineKeyboardButton("⚙️ الإعدادات", callback_data="settings_menu")],
        [InlineKeyboardButton("🗄️ فحص قاعدة البيانات", callback_data="admin_db_check"),
         InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main")],
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════
#  معالج الأزرار (Callback Query)
# ═══════════════════════════════════════
async def button_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    # ─── القائمة الرئيسية ───
    if data == "main":
        await query.edit_message_text(
            "🏠 **القائمة الرئيسية**\n\nاختر القسم:",
            reply_markup=main_menu_kb(user_id),
            parse_mode=ParseMode.MARKDOWN,
        )

    # ─── لوحة التحكم ───
    elif data == "dashboard":
        stats = await db.get_farm_stats()
        temp_status = "🟢" if 32 <= float(stats.get("avg_temp", 0) or 0) <= 36 else "🔴"
        hum_status = "🟢" if 50 <= float(stats.get("avg_humidity", 0) or 0) <= 70 else "🔴"
        text = (
            f"📊 **لوحة التحكم**\n"
            f"{'═' * 25}\n\n"
            f"🐔 ** القطعان والطيور**\n"
            f"  ├── قطعان نشطة: {stats['flocks']}\n"
            f"  └── إجمالي الطيور: {stats['total_birds']}\n\n"
            f"🥚 **التفريخ**\n"
            f"  ├── دفعات: {stats['hatching_batches']}\n"
            f"  └── بيض في الحضانة: {stats['incubating_eggs']}\n\n"
            f"🌡️ **البيئة (آخر ساعة)**\n"
            f"  ├── الحرارة: {temp_status} {stats['avg_temp']}°م\n"
            f"  └── الرطوبة: {hum_status} {stats['avg_humidity']}%\n\n"
            f"⚠️ **التنبيهات**\n"
            f"  └── غير مقروءة: {stats['unread_alerts']}\n\n"
            f"💀 **الوفيات (24 ساعة):** {stats['daily_mortality']}\n"
            f"👤 **المستخدمون:** {stats['users']}"
        )
        await query.edit_message_text(text, reply_markup=back_kb(), parse_mode=ParseMode.MARKDOWN)

    # ─── القطعان ───
    elif data == "flocks_menu":
        flocks = await db.get_flocks()
        if not flocks:
            text = "🐔 **القطعان**\n\nلا توجد قطعان حالياً."
            kb = back_kb()
            if is_admin(user_id):
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ إضافة قطيع", callback_data="admin_add_flock")],
                    [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
                ])
        else:
            text = f"🐔 **القطعان النشطة** ({len(flocks)})\n\n"
            for f in flocks:
                age = f["age_days"]
                status = "🐣" if age < 7 else "🐥" if age < 21 else "🐔"
                text += f"{status} **{f['name']}**\n"
                text += f"   👥 {f['count']} طائر | 🏠 {f['house']} | 📅 {age} يوم\n"
                text += f"   🐤 {f['breed']}\n\n"
            kb_rows = [[InlineKeyboardButton(f"👁️ {f['name']}", callback_data=f"flock_{f['flock_id']}")] for f in flocks]
            if is_admin(user_id):
                kb_rows.append([InlineKeyboardButton("➕ إضافة قطيع", callback_data="admin_add_flock")])
            kb_rows.append([InlineKeyboardButton("🔙 رجوع", callback_data="main")])
            kb = InlineKeyboardMarkup(kb_rows)
        await query.edit_message_text(text, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)

    # ─── تفاصيل قطيع ───
    elif data.startswith("flock_"):
        fid = int(data.split("_")[1])
        flock = await db.get_flock(fid)
        if not flock:
            await query.edit_message_text("❌ القطيع غير موجود.", reply_markup=back_kb())
            return
        sensors = await db.get_latest_sensors(fid, 6)
        temp_vals = [s["value"] for s in sensors if s["sensor_type"] == "temperature"]
        hum_vals = [s["value"] for s in sensors if s["sensor_type"] == "humidity"]
        text = (
            f"🐔 **{flock['name']}**\n"
            f"{'─' * 20}\n"
            f"📋 النوع: {flock['breed']}\n"
            f"👥 العدد: {flock['count']}\n"
            f"🏠 العنبر: {flock['house']}\n"
            f"📅 العمر: {flock['age_days']} يوم\n"
            f"📌 الحالة: {flock['status']}\n\n"
        )
        if temp_vals:
            t = temp_vals[0]
            text += f"🌡️ آخر حرارة: {t}°م {'🟢' if 32<=t<=36 else '🔴'}\n"
        if hum_vals:
            h = hum_vals[0]
            text += f"💧 آخر رطوبة: {h}% {'🟢' if 50<=h<=70 else '🔴'}\n"
        if flock["notes"]:
            text += f"\n📝 ملاحظات: {flock['notes']}\n"

        kb_rows = []
        if is_admin(user_id):
            kb_rows.extend([
                [InlineKeyboardButton("🌡️ إضافة قراءة مستشعر", callback_data=f"add_sensor_{fid}"),
                 InlineKeyboardButton("📋 سجل صحي", callback_data=f"health_record_{fid}")],
                [InlineKeyboardButton("📈 سجل نمو", callback_data=f"growth_record_{fid}"),
                 InlineKeyboardButton("✏️ تعديل", callback_data=f"edit_flock_{fid}")],
            ])
        kb_rows.append([InlineKeyboardButton("🔙 القطعان", callback_data="flocks_menu")])
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb_rows), parse_mode=ParseMode.MARKDOWN)

    # ─── الصحة ───
    elif data == "health_menu":
        agent = agents["health"]
        report = await agent.run()
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔬 تشخيص أعراض", callback_data="health_diagnose")],
            [InlineKeyboardButton("📋 السجلات الصحية", callback_data="health_records_list")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
        ])
        await query.edit_message_text(report, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)

    elif data == "health_diagnose":
        await query.edit_message_text(
            "🔬 **تشخيص المرض**\n\n"
            "أرسل الأعراض الملاحظة على الطيور:\n"
            "مثال: إسهال أخضر + سعال + هبوط في الأكل",
            reply_markup=back_kb("health_menu"),
            parse_mode=ParseMode.MARKDOWN,
        )
        ctx.user_data["awaiting"] = "diagnosis"

    # ─── التفريخ ───
    elif data == "hatching_menu":
        agent = agents["hatching"]
        report = await agent.run()
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📅 جدول يومي", callback_data="hatch_schedule")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
        ])
        await query.edit_message_text(report, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)

    elif data == "hatch_schedule":
        kb_rows = [[InlineKeyboardButton(f"📅 يوم {d}", callback_data=f"hatch_day_{d}")] for d in range(1, 22)]
        kb_rows.append([InlineKeyboardButton("🔙 رجوع", callback_data="hatching_menu")])
        await query.edit_message_text(
            "📅 **اختر يوماً من أيام الحضانة:**",
            reply_markup=InlineKeyboardMarkup(kb_rows),
            parse_mode=ParseMode.MARKDOWN,
        )

    elif data.startswith("hatch_day_"):
        day = int(data.split("_")[2])
        agent = agents["hatching"]
        info = await agent.incubation_schedule(day)
        await query.edit_message_text(
            f"📅 **اليوم {day}/21**\n\n{info}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 جدول الحضانة", callback_data="hatch_schedule")]
            ]),
            parse_mode=ParseMode.MARKDOWN,
        )

    # ─── النمو ───
    elif data == "growth_menu":
        agent = agents["growth"]
        report = await agent.run()
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ إضافة قراءة نمو", callback_data="growth_add")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
        ])
        await query.edit_message_text(report, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)

    # ─── البحث ───
    elif data == "research_menu":
        agent = agents["research"]
        report = await agent.run()
        await query.edit_message_text(report, reply_markup=back_kb(), parse_mode=ParseMode.MARKDOWN)

    # ─── المستشار ───
    elif data == "consultant_menu":
        agent = agents["consultant"]
        report = await agent.run()
        await query.edit_message_text(report, reply_markup=back_kb(), parse_mode=ParseMode.MARKDOWN)

    # ─── التقارير ───
    elif data == "sync_menu":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 التقرير اليومي", callback_data="sync_daily")],
            [InlineKeyboardButton("🚨 تقرير طوارئ", callback_data="sync_emergency")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
        ])
        await query.edit_message_text(
            "🔄 **التقارير**\n\nاختر نوع التقرير:",
            reply_markup=kb,
            parse_mode=ParseMode.MARKDOWN,
        )

    elif data == "sync_daily":
        agent = agents["sync"]
        await query.edit_message_text("⏳ جاري إعداد التقرير...", parse_mode=ParseMode.MARKDOWN)
        report = await agent.run()
        await query.edit_message_text(report, reply_markup=back_kb("sync_menu"), parse_mode=ParseMode.MARKDOWN)

    elif data == "sync_emergency":
        agent = agents["sync"]
        report = await agent.emergency_report()
        await query.edit_message_text(report, reply_markup=back_kb("sync_menu"), parse_mode=ParseMode.MARKDOWN)

    # ─── المتجر ───
    elif data == "shop_menu":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("💉 لقاحات", callback_data="shop_cat_vaccine"),
             InlineKeyboardButton("🌾 علف", callback_data="shop_cat_feed")],
            [InlineKeyboardButton("🔧 معدات", callback_data="shop_cat_equipment"),
             InlineKeyboardButton("🔬 خدمات", callback_data="shop_cat_service")],
            [InlineKeyboardButton("📋 طلباتي", callback_data="shop_my_orders")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
        ])
        await query.edit_message_text(
            "🛒 **متجر المزرعة**\n\n"
            "اختر الفئة للتصفح:",
            reply_markup=kb,
            parse_mode=ParseMode.MARKDOWN,
        )

    elif data.startswith("shop_cat_"):
        cat = data.replace("shop_cat_", "")
        items = await db.get_shop_items(cat)
        cat_names = {"vaccine": "💉 اللقاحات", "feed": "🌾 العلف", "equipment": "🔧 المعدات", "service": "🔬 الخدمات"}
        if not items:
            await query.edit_message_text(
                f"لا توجد عناصر في {cat_names.get(cat, cat)}.",
                reply_markup=back_kb("shop_menu"),
            )
            return
        text = f"🛒 **{cat_names.get(cat, cat)}**\n\n"
        kb_rows = []
        for item in items:
            text += f"{item['emoji']} **{item['name']}** — {item['price']}💰\n"
            text += f"   📝 {item['description']} | المخزون: {item['stock']}\n\n"
            kb_rows.append([InlineKeyboardButton(
                f"🛒 شراء {item['name']}",
                callback_data=f"shop_buy_{item['item_id']}"
            )])
        kb_rows.append([InlineKeyboardButton("🔙 المتجر", callback_data="shop_menu")])
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb_rows), parse_mode=ParseMode.MARKDOWN)

    elif data.startswith("shop_buy_"):
        item_id = int(data.split("_")[2])
        item = await db.get_shop_item(item_id)
        if not item:
            await query.answer("❌ العنصر غير موجود!", show_alert=True)
            return
        total = await db.place_order(user_id, item_id)
        if total is None:
            await query.answer("❌ المخزون غير كافٍ!", show_alert=True)
            return
        await query.edit_message_text(
            f"✅ **تم الطلب بنجاح!**\n\n"
            f"{item['emoji']} {item['name']}\n"
            f"💰 السعر: {item['price']} × 1 = {total}\n"
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
            f"سيتم التواصل معك لتأكيد التوصيل.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🛒 المتجر", callback_data="shop_menu")],
                [InlineKeyboardButton("📋 طلباتي", callback_data="shop_my_orders")],
                [InlineKeyboardButton("🏠 الرئيسية", callback_data="main")],
            ]),
            parse_mode=ParseMode.MARKDOWN,
        )

    elif data == "shop_my_orders":
        orders = await db.get_user_orders(user_id)
        if not orders:
            text = "📋 **طلباتي**\n\nلا توجد طلبات سابقة."
        else:
            text = f"📋 **طلباتي** ({len(orders)})\n\n"
            for o in orders:
                status_emoji = {"pending": "⏳", "confirmed": "✅", "delivered": "📦"}.get(o["status"], "❓")
                text += f"{o['emoji']} {o['name']} × {o['quantity']}\n"
                text += f"   💰 {o['total_price']} | {status_emoji} {o['status']}\n"
                text += f"   📅 {o['timestamp'][:16]}\n\n"
        await query.edit_message_text(text, reply_markup=back_kb("shop_menu"), parse_mode=ParseMode.MARKDOWN)

    # ─── الإعدادات ───
    elif data == "settings_menu":
        settings = await db.get_all_settings()
        text = (
            f"⚙️ **الإعدادات الحالية**\n\n"
            f"🏷️ اسم المزرعة: {settings.get('farm_name', '—')}\n"
            f"🌡️ حد الحرارة: {settings.get('temp_min', '32')}-{settings.get('temp_max', '36')}°م\n"
            f"💧 حد الرطوبة: {settings.get('humidity_min', '50')}-{settings.get('humidity_max', '70')}%\n"
            f"⏰ ساعة التقرير: {settings.get('report_hour', '07')}:00\n"
            f"🚨 حد الوفيات اليومي: {settings.get('daily_mortality_limit', '5')}\n"
            f"🔔 التنبيهات: {'مفعلة' if settings.get('alert_enabled', '1') == '1' else 'معطلة'}\n"
            f"🎨 اللون الأساسي: {settings.get('theme_primary', '#2E7D32')}\n"
            f"🎨 اللون الثانوي: {settings.get('theme_secondary', '#FF8F00')}\n"
        )
        kb_rows = []
        if is_admin(user_id):
            kb_rows.extend([
                [InlineKeyboardButton("✏️ تعديل إعداد", callback_data="setting_edit")],
                [InlineKeyboardButton("🎨 تغيير الألوان", callback_data="setting_colors")],
                [InlineKeyboardButton("🏷️ تغيير اسم المزرعة", callback_data="setting_farm_name")],
                [InlineKeyboardButton("🚨 حد الحرارة", callback_data="setting_temp")],
                [InlineKeyboardButton("💧 حد الرطوبة", callback_data="setting_humidity")],
                [InlineKeyboardButton("⏰ ساعة التقرير", callback_data="setting_report_hour")],
            ])
        kb_rows.append([InlineKeyboardButton("🔙 رجوع", callback_data="main")])
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb_rows), parse_mode=ParseMode.MARKDOWN)

    elif data == "setting_farm_name":
        await query.edit_message_text(
            "🏷️ أرسل اسم المزرعة الجديد:",
            reply_markup=back_kb("settings_menu"),
        )
        ctx.user_data["awaiting"] = "setting_farm_name"

    elif data == "setting_temp":
        await query.edit_message_text(
            "🌡️ أرسل حد الحرارة الأدنى والأعلى مفصولين بشرطة:\nمثال: 32-36",
            reply_markup=back_kb("settings_menu"),
        )
        ctx.user_data["awaiting"] = "setting_temp"

    elif data == "setting_humidity":
        await query.edit_message_text(
            "💧 أرسل حد الرطوبة الأدنى والأعلى مفصولين بشرطة:\nمثال: 50-70",
            reply_markup=back_kb("settings_menu"),
        )
        ctx.user_data["awaiting"] = "setting_humidity"

    elif data == "setting_report_hour":
        await query.edit_message_text(
            "⏰ أرسل ساعة التقرير اليومي (0-23):",
            reply_markup=back_kb("settings_menu"),
        )
        ctx.user_data["awaiting"] = "setting_report_hour"

    elif data == "setting_colors":
        await query.edit_message_text(
            "🎨 **تخصيص الألوان**\n\n"
            "أرسل اللونين مفصولين بمسافة:\n"
            "مثال: #2E7D32 #FF8F00\n\n"
            "الأول = أساسي (أخضر فاتح)\n"
            "الثاني = ثانوي (برتقالي)",
            reply_markup=back_kb("settings_menu"),
            parse_mode=ParseMode.MARKDOWN,
        )
        ctx.user_data["awaiting"] = "setting_colors"

    # ─── لوحة الأدمن ───
    elif data == "admin_panel":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        stats = await db.get_farm_stats()
        text = (
            f"👑 **لوحة الإدارة**\n\n"
            f"📊 {stats['flocks']} قطعان | {stats['total_birds']} طائر\n"
            f"🔔 {stats['unread_alerts']} تنبيه | 👤 {stats['users']} مستخدم\n"
        )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ إضافة قطيع", callback_data="admin_add_flock"),
             InlineKeyboardButton("📊 توليد مستشعرات", callback_data="admin_gen_sensors")],
            [InlineKeyboardButton("🔄 التقرير اليومي", callback_data="admin_daily_report"),
             InlineKeyboardButton("🚨 طوارئ", callback_data="admin_emergency")],
            [InlineKeyboardButton("👥 المستخدمون", callback_data="admin_users"),
             InlineKeyboardButton("🗄️ فحص قاعدة البيانات", callback_data="admin_db_check")],
            [InlineKeyboardButton("🔙 الرئيسية", callback_data="main")],
        ])
        await query.edit_message_text(text, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)

    elif data == "admin_add_flock":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        await query.edit_message_text(
            "➕ **إضافة قطيع جديد**\n\n"
            "أرسل بيانات القطيع بهذا الشكل:\n"
            "الاسم | النوع | العدد | العنبر\n\n"
            "مثال:\n"
            "قطيع 1 | بروكلي | 500 | عنبر 1",
            reply_markup=back_kb("admin_panel"),
            parse_mode=ParseMode.MARKDOWN,
        )
        ctx.user_data["awaiting"] = "add_flock"

    elif data == "admin_gen_sensors":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        await db.simulate_sensor_data()
        await query.answer("✅ تم توليد بيانات مستشعرات وهمية!", show_alert=True)

    elif data == "admin_daily_report":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        agent = agents["sync"]
        report = await agent.run()
        await query.edit_message_text(report, reply_markup=back_kb("admin_panel"), parse_mode=ParseMode.MARKDOWN)

    elif data == "admin_emergency":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        agent = agents["sync"]
        report = await agent.emergency_report()
        await query.edit_message_text(report, reply_markup=back_kb("admin_panel"), parse_mode=ParseMode.MARKDOWN)

    elif data == "admin_users":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        import aiosqlite
        async with aiosqlite.connect(db.DB_PATH) as dbc:
            dbc.row_factory = aiosqlite.Row
            cur = await dbc.execute("SELECT * FROM users ORDER BY last_active DESC LIMIT 20")
            users = await cur.fetchall()
        text = f"👥 **المستخدمون** ({len(users)})\n\n"
        for u in users:
            admin_tag = " 👑" if is_admin(u["user_id"]) else ""
            text += f"• {u['full_name']}{admin_tag}\n"
            text += f"  @{u['username'] or '—'} | آخر نشاط: {u['last_active'][:10]}\n\n"
        await query.edit_message_text(text, reply_markup=back_kb("admin_panel"), parse_mode=ParseMode.MARKDOWN)

    elif data == "admin_db_check":
        if not is_admin(user_id):
            await query.answer("⛔ غير مصرح!", show_alert=True)
            return
        import aiosqlite
        async with aiosqlite.connect(db.DB_PATH) as dbc:
            tables = []
            cur = await dbc.execute("SELECT name FROM sqlite_master WHERE type='table'")
            for row in await cur.fetchall():
                cur2 = await dbc.execute(f"SELECT COUNT(*) FROM {row[0]}")
                count = (await cur2.fetchone())[0]
                tables.append(f"  📁 {row[0]}: {count} صفوف")
        text = "🗄️ **قاعدة البيانات**\n\n" + "\n".join(tables)
        await query.edit_message_text(text, reply_markup=back_kb("admin_panel"), parse_mode=ParseMode.MARKDOWN)


# ═══════════════════════════════════════
#  معالج النصوص (للمدخلات)
# ═══════════════════════════════════════
async def text_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.strip()
    awaiting = ctx.user_data.get("awaiting")

    if not awaiting:
        # البحث في قاعدة المعرفة
        agent = agents["research"]
        for key in agent.KNOWLEDGE:
            if key in text:
                info = await agent.lookup(text)
                await update.message.reply_text(info, parse_mode=ParseMode.MARKDOWN)
                return
        # رد افتراضي
        await update.message.reply_text(
            "💡 أرسل /start لعرض القائمة الرئيسية.\n"
            "أو اكتب اسم موضوع (مثل: التهوية، التغذية، التطعيم) للبحث.",
        )
        return

    # ─── إضافة قطيع ───
    if awaiting == "add_flock":
        parts = [p.strip() for p in text.split("|")]
        if len(parts) < 3:
            await update.message.reply_text("❌ الشكل غير صحيح. أرسل:\nالاسم | النوع | العدد | العنبر")
            return
        name = parts[0]
        breed = parts[1] if len(parts) > 1 else "بروكلي"
        try:
            count = int(parts[2])
        except ValueError:
            await update.message.reply_text("❌ العدد يجب أن يكون رقماً.")
            return
        house = parts[3] if len(parts) > 3 else "عنبر 1"
        await db.add_flock(name, breed, count, house)
        ctx.user_data.pop("awaiting", None)
        await update.message.reply_text(
            f"✅ تم إضافة القطيع!\n\n"
            f"🐔 {name} | {breed} | {count} طائر | {house}",
            reply_markup=main_menu_kb(user.id),
        )

    # ─── تشخيص أعراض ───
    elif awaiting == "diagnosis":
        agent = agents["health"]
        result = await agent.diagnose(text)
        ctx.user_data.pop("awaiting", None)
        await update.message.reply_text(result, parse_mode=ParseMode.MARKDOWN)

    # ─── إعدادات ───
    elif awaiting == "setting_farm_name":
        await db.set_setting("farm_name", text)
        ctx.user_data.pop("awaiting", None)
        await update.message.reply_text(f"✅ تم تغيير اسم المزرعة إلى: {text}")

    elif awaiting == "setting_temp":
        parts = text.split("-")
        if len(parts) == 2:
            await db.set_setting("temp_min", parts[0].strip())
            await db.set_setting("temp_max", parts[1].strip())
            ctx.user_data.pop("awaiting", None)
            await update.message.reply_text(f"✅ تم تحديث حدود الحرارة: {parts[0]}-{parts[1]}°م")
        else:
            await update.message.reply_text("❌ الشكل غير صحيح. مثال: 32-36")

    elif awaiting == "setting_humidity":
        parts = text.split("-")
        if len(parts) == 2:
            await db.set_setting("humidity_min", parts[0].strip())
            await db.set_setting("humidity_max", parts[1].strip())
            ctx.user_data.pop("awaiting", None)
            await update.message.reply_text(f"✅ تم تحديث حدود الرطوبة: {parts[0]}-{parts[1]}%")
        else:
            await update.message.reply_text("❌ الشكل غير صحيح. مثال: 50-70")

    elif awaiting == "setting_report_hour":
        try:
            hour = int(text)
            if 0 <= hour <= 23:
                await db.set_setting("report_hour", str(hour).zfill(2))
                ctx.user_data.pop("awaiting", None)
                await update.message.reply_text(f"✅ تم تحديث ساعة التقرير: {hour}:00")
            else:
                await update.message.reply_text("❌ الساعة بين 0 و 23.")
        except ValueError:
            await update.message.reply_text("❌ أرسل رقماً بين 0 و 23.")

    elif awaiting == "setting_colors":
        parts = text.split()
        if len(parts) == 2:
            await db.set_setting("theme_primary", parts[0])
            await db.set_setting("theme_secondary", parts[1])
            ctx.user_data.pop("awaiting", None)
            await update.message.reply_text(f"✅ تم تحديث الألوان!\n🎨 أساسي: {parts[0]} | ثانوي: {parts[1]}")
        else:
            await update.message.reply_text("❌ أرسل لونين مفصولين بمسافة. مثال: #2E7D32 #FF8F00")


# ═══════════════════════════════════════
#  التقرير اليومي التلقائي
# ═══════════════════════════════════════
async def daily_report_job(ctx: ContextTypes.DEFAULT_TYPE):
    """مهمة مجدولة: تقرير يومي"""
    agent = agents["sync"]
    report = await agent.run()
    # إرسال إلى جميع المستخدمين المفعلين
    import aiosqlite
    async with aiosqlite.connect(db.DB_PATH) as dbc:
        dbc.row_factory = aiosqlite.Row
        cur = await dbc.execute("SELECT user_id FROM users WHERE notifications=1")
        users = await cur.fetchall()
    for u in users:
        try:
            await ctx.bot.send_message(u["user_id"], report, parse_mode=ParseMode.MARKDOWN)
        except Exception:
            pass


async def sensor_check_job(ctx: ContextTypes.DEFAULT_TYPE):
    """مهمة مجدولة: فحص المستشعرات وتنبيهات"""
    await db.simulate_sensor_data()
    alerts = await db.get_alerts(unread_only=True)
    critical = [a for a in alerts if a["severity"] in ("high", "critical")]
    if critical:
        import aiosqlite
        async with aiosqlite.connect(db.DB_PATH) as dbc:
            dbc.row_factory = aiosqlite.Row
            cur = await dbc.execute("SELECT user_id FROM users WHERE notifications=1")
            users = await cur.fetchall()
        msg = "🚨 **تنبيه طوارئ!**\n\n"
        for a in critical[:5]:
            msg += f"• {a['message']}\n"
        for u in users:
            try:
                await ctx.bot.send_message(u["user_id"], msg, parse_mode=ParseMode.MARKDOWN)
            except Exception:
                pass


# ═══════════════════════════════════════
#  التشغيل
# ═══════════════════════════════════════
async def post_init(app: Application):
    """إعداد الأوامر بعد التهيئة"""
    await app.bot.set_my_commands([
        BotCommand("start", "🏠 القائمة الرئيسية"),
        BotCommand("admin", "👑 لوحة الأدمن"),
        BotCommand("shop", "🛒 المتجر"),
    ])
    logger.info("✅ Bot commands set")


async def post_shutdown(app: Application):
    logger.info("🛑 Bot stopped")


def main():
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(db.init_db())
    logger.info("✅ Database initialized")

    app = Application.builder().token(TOKEN).post_init(post_init).post_shutdown(post_shutdown).build()

    # المعالجات
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("admin", cmd_admin))
    async def cmd_shop(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("💉 لقاحات", callback_data="shop_cat_vaccine"),
             InlineKeyboardButton("🌾 علف", callback_data="shop_cat_feed")],
            [InlineKeyboardButton("🔧 معدات", callback_data="shop_cat_equipment"),
             InlineKeyboardButton("🔬 خدمات", callback_data="shop_cat_service")],
            [InlineKeyboardButton("📋 طلباتي", callback_data="shop_my_orders")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="main")],
        ])
        await update.message.reply_text(
            "🛒 **متجر المزرعة**\n\nاختر الفئة للتصفح:",
            reply_markup=kb,
            parse_mode=ParseMode.MARKDOWN,
        )

    app.add_handler(CommandHandler("shop", cmd_shop))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    # المهام المجدولة (كل ساعة: مستشعرات، كل يوم 7 صباحاً: تقرير)
    if app.job_queue:
        app.job_queue.run_repeating(sensor_check_job, interval=3600, first=10)
        app.job_queue.run_daily(daily_report_job, time=datetime.strptime("07:00", "%H:%M").time())

    logger.info("🚀 Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
