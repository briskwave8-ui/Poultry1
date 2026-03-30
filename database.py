"""
🗄️ database.py — قاعدة بيانات SQLite المحلية
"""
import aiosqlite
import json
import os
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(__file__), "farm.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                role TEXT DEFAULT 'agent',   -- admin | agent
                balance REAL DEFAULT 0.0,
                join_date TEXT,
                last_active TEXT,
                notifications INTEGER DEFAULT 1,
                theme TEXT DEFAULT 'default',
                lang TEXT DEFAULT 'ar'
            );

            CREATE TABLE IF NOT EXISTS flocks (
                flock_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                breed TEXT DEFAULT 'بروكلي',
                count INTEGER DEFAULT 0,
                age_days INTEGER DEFAULT 0,
                start_date TEXT,
                status TEXT DEFAULT 'active',  -- active | sold | dead | hatching
                house TEXT DEFAULT 'عنبر 1',
                notes TEXT
            );

            CREATE TABLE IF NOT EXISTS sensors (
                sensor_id INTEGER PRIMARY KEY AUTOINCREMENT,
                flock_id INTEGER,
                sensor_type TEXT,   -- temperature | humidity | symptoms
                value REAL,
                unit TEXT,
                timestamp TEXT,
                alert INTEGER DEFAULT 0,
                FOREIGN KEY (flock_id) REFERENCES flocks(flock_id)
            );

            CREATE TABLE IF NOT EXISTS health_records (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                flock_id INTEGER,
                diagnosis TEXT,
                treatment TEXT,
                severity TEXT DEFAULT 'low',   -- low | medium | high | critical
                agent TEXT DEFAULT 'health',
                timestamp TEXT,
                resolved INTEGER DEFAULT 0,
                FOREIGN KEY (flock_id) REFERENCES flocks(flock_id)
            );

            CREATE TABLE IF NOT EXISTS hatching_records (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_name TEXT,
                eggs_set INTEGER,
                eggs_fertile INTEGER DEFAULT 0,
                hatched INTEGER DEFAULT 0,
                hatch_date TEXT,
                status TEXT DEFAULT 'incubating', -- incubating | hatching | done
                temperature REAL DEFAULT 37.5,
                humidity REAL DEFAULT 60,
                notes TEXT
            );

            CREATE TABLE IF NOT EXISTS growth_records (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                flock_id INTEGER,
                avg_weight REAL,
                feed_consumed REAL,
                mortality INTEGER DEFAULT 0,
                date TEXT,
                FOREIGN KEY (flock_id) REFERENCES flocks(flock_id)
            );

            CREATE TABLE IF NOT EXISTS shop_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                category TEXT,   -- vaccine | feed | equipment | service
                stock INTEGER DEFAULT 999,
                emoji TEXT DEFAULT '📦',
                active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                item_id INTEGER,
                quantity INTEGER DEFAULT 1,
                total_price REAL,
                status TEXT DEFAULT 'pending', -- pending | confirmed | delivered
                timestamp TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (item_id) REFERENCES shop_items(item_id)
            );

            CREATE TABLE IF NOT EXISTS reports (
                report_id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_type TEXT,  -- daily | weekly | emergency
                content TEXT,
                timestamp TEXT
            );

            CREATE TABLE IF NOT EXISTS alerts (
                alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT,   -- temperature | humidity | health | system
                message TEXT,
                severity TEXT DEFAULT 'medium',
                flock_id INTEGER,
                timestamp TEXT,
                read INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE TABLE IF NOT EXISTS agent_status (
                agent_name TEXT PRIMARY KEY,
                status TEXT DEFAULT 'idle',
                last_run TEXT,
                tasks_completed INTEGER DEFAULT 0,
                config TEXT DEFAULT '{}'
            );
        """)
        await db.commit()

    # بيانات افتراضية
    await _seed_defaults()


async def _seed_defaults():
    async with aiosqlite.connect(DB_PATH) as db:
        # إعدادات افتراضية
        defaults = {
            "farm_name": "🐔 مزرعة النجم للدواجن",
            "temp_min": "32", "temp_max": "36",
            "humidity_min": "50", "humidity_max": "70",
            "report_hour": "07", "alert_enabled": "1",
            "theme_primary": "#2E7D32", "theme_secondary": "#FF8F00",
            "daily_mortality_limit": "5",
            "auto_sensors": "1",
        }
        for k, v in defaults.items():
            await db.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v)
            )

        # وكلاء افتراضيون
        agents = [
            ("coordinator", "idle", "{}"),
            ("health", "idle", "{}"),
            ("hatching", "idle", "{}"),
            ("growth", "idle", "{}"),
            ("research", "idle", "{}"),
            ("consultant", "idle", "{}"),
            ("sync", "idle", "{}"),
        ]
        for name, status, config in agents:
            await db.execute(
                "INSERT OR IGNORE INTO agent_status (agent_name, status, config) VALUES (?, ?, ?)",
                (name, status, config),
            )

        # عناصر المتجر الافتراضية
        items = [
            ("💉 لقاح نيوكاسل", "لقاح نيوكاسل Live B1", 15.0, "vaccine", 500, "💉"),
            ("💉 لقاح جامبورو", "لقاح جامبورو مخفف", 12.0, "vaccine", 400, "💉"),
            ("💊 مضاد حيوي تتراسيكلين", "100غم", 25.0, "vaccine", 200, "💊"),
            ("🌾 علف مركب طبقات", "كيس 50كغ", 180.0, "feed", 100, "🌾"),
            ("🌾 علف بادئة", "كيس 25كغ - للأفراخ", 120.0, "feed", 80, "🌾"),
            ("🌡️ مقياس حرارة رقمي", "حساس حرارة ورطوبة", 45.0, "equipment", 30, "🌡️"),
            ("💡 إضاءة دافئة", "لمبة حرارية 250 واط", 35.0, "equipment", 60, "💡"),
            ("🔬 تحليل مخبري", "فحص دم شامل للقطيع", 200.0, "service", 999, "🔬"),
            ("🏠 تصميم عنبر", "استشارة تصميم عنبر دواجن", 500.0, "service", 999, "🏠"),
            ("📋 خطة تطعيم", "برنامج تطعيم كامل للدورة", 300.0, "service", 999, "📋"),
        ]
        for name, desc, price, cat, stock, emoji in items:
            await db.execute(
                "INSERT OR IGNORE INTO shop_items (name, description, price, category, stock, emoji) "
                "SELECT ?,?,?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM shop_items WHERE name=?)",
                (name, desc, price, cat, stock, emoji, name),
            )

        await db.commit()


# ═══════════════════════════════════════
#  دوال الوصول
# ═══════════════════════════════════════

async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        return await cur.fetchone()


async def upsert_user(user_id: int, username: str = "", full_name: str = "", role: str = "agent"):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO users (user_id, username, full_name, role, join_date, last_active) "
            "VALUES (?,?,?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET username=?, full_name=?, last_active=?",
            (user_id, username, full_name, role, now, now, username, full_name, now),
        )
        await db.commit()


async def get_setting(key: str, default: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key=?", (key,))
        row = await cur.fetchone()
        return row[0] if row else default


async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO settings (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=?",
            (key, value, value),
        )
        await db.commit()


async def get_all_settings():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM settings")
        rows = await cur.fetchall()
        return {r["key"]: r["value"] for r in rows}


async def add_flock(name: str, breed: str, count: int, house: str = "عنبر 1"):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO flocks (name, breed, count, start_date, house) VALUES (?,?,?,?,?)",
            (name, breed, count, now, house),
        )
        await db.commit()


async def get_flocks(status: str = "active"):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM flocks WHERE status=? ORDER BY flock_id DESC", (status,))
        return await cur.fetchall()


async def get_flock(flock_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM flocks WHERE flock_id=?", (flock_id,))
        return await cur.fetchone()


async def add_sensor_reading(flock_id: int, sensor_type: str, value: float, unit: str, alert: int = 0):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO sensors (flock_id, sensor_type, value, unit, timestamp, alert) VALUES (?,?,?,?,?,?)",
            (flock_id, sensor_type, value, unit, now, alert),
        )
        await db.commit()


async def get_latest_sensors(flock_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM sensors WHERE flock_id=? ORDER BY sensor_id DESC LIMIT ?",
            (flock_id, limit),
        )
        return await cur.fetchall()


async def add_health_record(flock_id: int, diagnosis: str, treatment: str, severity: str = "low"):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO health_records (flock_id, diagnosis, treatment, severity, timestamp) VALUES (?,?,?,?,?)",
            (flock_id, diagnosis, treatment, severity, now),
        )
        await db.commit()


async def add_hatching_record(batch_name: str, eggs_set: int, temp: float = 37.5, humidity: float = 60):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO hatching_records (batch_name, eggs_set, hatch_date, temperature, humidity) VALUES (?,?,?,?,?)",
            (batch_name, eggs_set, (datetime.now() + timedelta(days=21)).isoformat(), temp, humidity),
        )
        await db.commit()


async def get_hatching_records(status: str = "incubating"):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM hatching_records WHERE status=? ORDER BY record_id DESC", (status,))
        return await cur.fetchall()


async def add_growth_record(flock_id: int, avg_weight: float, feed: float, mortality: int = 0):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO growth_records (flock_id, avg_weight, feed_consumed, mortality, date) VALUES (?,?,?,?,?)",
            (flock_id, avg_weight, feed, mortality, now),
        )
        # تحديث عدد الدجاج الحي
        await db.execute(
            "UPDATE flocks SET count = count - ? WHERE flock_id=?", (mortality, flock_id)
        )
        await db.commit()


async def get_growth_records(flock_id: int, limit: int = 30):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM growth_records WHERE flock_id=? ORDER BY record_id DESC LIMIT ?",
            (flock_id, limit),
        )
        return await cur.fetchall()


async def get_shop_items(category: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if category:
            cur = await db.execute("SELECT * FROM shop_items WHERE category=? AND active=1", (category,))
        else:
            cur = await db.execute("SELECT * FROM shop_items WHERE active=1")
        return await cur.fetchall()


async def get_shop_item(item_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM shop_items WHERE item_id=?", (item_id,))
        return await cur.fetchone()


async def place_order(user_id: int, item_id: int, quantity: int = 1):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT price, stock FROM shop_items WHERE item_id=?", (item_id,))
        row = await cur.fetchone()
        if not row or row[1] < quantity:
            return None
        total = row[0] * quantity
        await db.execute(
            "INSERT INTO orders (user_id, item_id, quantity, total_price, timestamp) VALUES (?,?,?,?,?)",
            (user_id, item_id, quantity, total, now),
        )
        await db.execute("UPDATE shop_items SET stock=stock-? WHERE item_id=?", (quantity, item_id))
        await db.commit()
        return total


async def get_user_orders(user_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT o.*, s.name, s.emoji FROM orders o JOIN shop_items s ON o.item_id=s.item_id "
            "WHERE o.user_id=? ORDER BY o.order_id DESC LIMIT ?",
            (user_id, limit),
        )
        return await cur.fetchall()


async def add_alert(alert_type: str, message: str, severity: str = "medium", flock_id: int = None):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO alerts (alert_type, message, severity, flock_id, timestamp) VALUES (?,?,?,?,?)",
            (alert_type, message, severity, flock_id, now),
        )
        await db.commit()


async def get_alerts(unread_only: bool = True, limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if unread_only:
            cur = await db.execute("SELECT * FROM alerts WHERE read=0 ORDER BY alert_id DESC LIMIT ?", (limit,))
        else:
            cur = await db.execute("SELECT * FROM alerts ORDER BY alert_id DESC LIMIT ?", (limit,))
        return await cur.fetchall()


async def add_report(report_type: str, content: str):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO reports (report_type, content, timestamp) VALUES (?,?,?)",
            (report_type, content, now),
        )
        await db.commit()


async def get_farm_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        stats = {}
        # إجمالي القطعان النشطة
        cur = await db.execute("SELECT COUNT(*) as c, COALESCE(SUM(count),0) as total_birds FROM flocks WHERE status='active'")
        r = await cur.fetchone()
        stats["flocks"] = r["c"]
        stats["total_birds"] = r["total_birds"]
        # التفريخ الجاري
        cur = await db.execute("SELECT COUNT(*) as c, COALESCE(SUM(eggs_set),0) as eggs FROM hatching_records WHERE status='incubating'")
        r = await cur.fetchone()
        stats["hatching_batches"] = r["c"]
        stats["incubating_eggs"] = r["eggs"]
        # التنبيهات غير المقروءة
        cur = await db.execute("SELECT COUNT(*) as c FROM alerts WHERE read=0")
        stats["unread_alerts"] = (await cur.fetchone())["c"]
        # آخر قراءة حرارة
        cur = await db.execute("SELECT AVG(value) as avg_temp FROM sensors WHERE sensor_type='temperature' AND timestamp > datetime('now','-1 hour')")
        r = await cur.fetchone()
        stats["avg_temp"] = round(r["avg_temp"], 1) if r["avg_temp"] else "—"
        # آخر قراءة رطوبة
        cur = await db.execute("SELECT AVG(value) as avg_hum FROM sensors WHERE sensor_type='humidity' AND timestamp > datetime('now','-1 hour')")
        r = await cur.fetchone()
        stats["avg_humidity"] = round(r["avg_hum"], 1) if r["avg_hum"] else "—"
        # وفيات آخر 24 ساعة
        cur = await db.execute("SELECT COALESCE(SUM(mortality),0) as mort FROM growth_records WHERE date > datetime('now','-1 day')")
        stats["daily_mortality"] = (await cur.fetchone())["mort"]
        # المستخدمون
        cur = await db.execute("SELECT COUNT(*) as c FROM users")
        stats["users"] = (await cur.fetchone())["c"]
        return stats


async def simulate_sensor_data():
    """توليد بيانات مستشعرات وهمية للاختبار"""
    flocks = await get_flocks()
    if not flocks:
        return
    for f in flocks:
        fid = f["flock_id"]
        temp = round(random.gauss(34, 1.5), 1)
        hum = round(random.gauss(60, 5), 1)
        temp_alert = 1 if (temp < 30 or temp > 38) else 0
        hum_alert = 1 if (hum < 40 or hum > 80) else 0
        await add_sensor_reading(fid, "temperature", temp, "°C", temp_alert)
        await add_sensor_reading(fid, "humidity", hum, "%", hum_alert)
        if temp_alert:
            await add_alert("temperature", f"⚠️ حرارة غير طبيعية في {f['name']}: {temp}°C", "high", fid)
        if hum_alert:
            await add_alert("humidity", f"⚠️ رطوبة غير طبيعية في {f['name']}: {hum}%", "high", fid)
