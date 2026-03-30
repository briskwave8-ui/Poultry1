"""
🤖 agents.py — سبعة وكلاء ذكاء اصطناعي لإدارة المزرعة
  1. 🎯 المنسق (Coordinator) — ينسق بين الوكلاء ويوزع المهام
  2. 🏥 الصحة (Health) — يراقب صحة القطعان ويقترح علاجات
  3. 🥚 التفريخ (Hatching) — يدير حضانات البيض
  4. 📈 النمو (Growth) — يتبع نمو الدجاج واستهلاك العلف
  5. 🔬 البحث (Research) — يقدم معلومات ونصائح بحثية
  6. 💡 المستشار (Consultant) — يحلل البيانات ويقدم توصيات استراتيجية
  7. 🔄 المزامنة (Sync) — يجمع البيانات من الوكلاء ويولّد التقارير
"""
import random
from datetime import datetime, timedelta
import database as db


# ═══════════════════════════════════════════════════
#  1. 🎯 المنسق (Coordinator Agent)
# ═══════════════════════════════════════════════════
class CoordinatorAgent:
    """ينسق بين الوكلاء ويوزع المهام"""
    name = "coordinator"
    emoji = "🎯"
    label = "المنسق"

    async def run(self):
        flocks = await db.get_flocks()
        if not flocks:
            return "لا توجد قطعان نشطة حالياً."

        alerts = await db.get_alerts(unread_only=True)
        lines = [f"📋 **تقرير المنسق — {datetime.now().strftime('%Y-%m-%d %H:%M')}**\n"]

        # فحص الحرارة
        for flock in flocks:
            sensors = await db.get_latest_sensors(flock["flock_id"], 2)
            for s in sensors:
                if s["alert"]:
                    lines.append(f"⚠️ {flock['name']}: {s['sensor_type']} = {s['value']}{s['unit']} — مطلوب تدخل فوري!")

        if alerts:
            lines.append(f"\n🔔 تنبيهات غير مقروءة: {len(alerts)}")
            for a in alerts[:5]:
                lines.append(f"  • [{a['severity']}] {a['message']}")

        lines.append(f"\n📊 ملخص: {len(flocks)} قطيع نشط | {sum(f['count'] for f in flocks)} طائر")
        await db.set_setting("agent_coordinator_last", datetime.now().isoformat())
        return "\n".join(lines)

    async def dispatch(self, task: str, context: dict = None):
        """توجيه مهمة إلى الوكيل المناسب"""
        mapping = {
            "صحة": "health", "مرض": "health", "علاج": "health",
            "تفريخ": "hatching", "حضانة": "hatching", "بيض": "hatching",
            "نمو": "growth", "علف": "growth", "وزن": "growth",
            "بحث": "research", "معلومات": "research",
            "تقرير": "sync", "مزامنة": "sync",
        }
        for keyword, agent in mapping.items():
            if keyword in task:
                return agent
        return "consultant"


# ═══════════════════════════════════════════════════
#  2. 🏥 وكيل الصحة (Health Agent)
# ═══════════════════════════════════════════════════
class HealthAgent:
    """يراقب صحة القطعان ويقترح علاجات"""
    name = "health"
    emoji = "🏥"
    label = "الصحة"

    # قاعدة معرفة الأمراض الشائعة
    DISEASE_DB = {
        "نزلات": {
            "تشخيص": "التهاب تنفسي علوي — سببه تيار هوائي أو فرق حرارة",
            "علاج": "إضافة أوكسي تتراسيكلين للماء (1غ/لتر) لمدة 5 أيام",
            "وقاية": "تهوية جيدة، تجنب التيار الهوائي المباشر",
            "خطورة": "medium",
        },
        "إسهال": {
            "تشخيص": "التهاب معدي معوي — قد يكون بكتيري أو تغذوي",
            "علاج": "فحص نوع الإسهال (أبيض=pullorum، أخضر=كبد، bloody=كوكسيديا)",
            "وقاية": "نظافة مصادر الماء، برنامج كوكسيديوستات",
            "خطورة": "medium",
        },
        " نيوكاسل": {
            "تشخيص": "مرض نيوكاسل (NCD) — فيروسي شديد العدوى",
            "علاج": "عزل الفرد فوراً، تطعيم بقية القطيع باللقاح Lasota",
            "وقاية": "برنامج تطعيم منتظم: يوم 1 + يوم 7 + يوم 28",
            "خطورة": "critical",
        },
        "BitFields": {
            "تشخيص": "التهاب بروش (Gumboro) — يؤثر على المناعة",
            "علاج": "إضافة فيتامينات + إلكتروليتات، عزل المصابين",
            "وقاية": "تطعيم يوم 14 و 21",
            "خطورة": "high",
        },
        "BitFieldsالقدم": {
            "تشخيص": "التهاب مفاصل / عرج — بكتيري أو فيتاميني",
            "علاج": "فحص المفصل، إضافة فيتامينات B + مضاد حيوي",
            "وقاية": "سطح ناعم، تغذية متوازنة",
            "خطورة": "low",
        },
    }

    async def run(self):
        flocks = await db.get_flocks()
        if not flocks:
            return "لا توجد قطعان للمراقبة."

        lines = [f"🏥 **تقرير الصحة — {datetime.now().strftime('%H:%M')}**\n"]
        health_ok = 0

        for flock in flocks:
            sensors = await db.get_latest_sensors(flock["flock_id"], 5)
            temp_vals = [s["value"] for s in sensors if s["sensor_type"] == "temperature"]
            hum_vals = [s["value"] for s in sensors if s["sensor_type"] == "humidity"]

            status = "✅"
            issues = []

            if temp_vals:
                avg_t = sum(temp_vals) / len(temp_vals)
                if avg_t < 30:
                    status = "⚠️"
                    issues.append(f"الحرارة منخفضة ({avg_t:.1f}°C) — رفع التدفئة")
                elif avg_t > 38:
                    status = "⚠️"
                    issues.append(f"الحرارة مرتفعة ({avg_t:.1f}°C) — تهوية فورية")

            if hum_vals:
                avg_h = sum(hum_vals) / len(hum_vals)
                if avg_h < 45:
                    issues.append(f"الرطوبة منخفضة ({avg_h:.0f}%)")
                elif avg_h > 75:
                    issues.append(f"الرطوبة مرتفعة ({avg_h:.0f}%) — خطر الأمراض التنفسية")

            if issues:
                lines.append(f"{status} **{flock['name']}** ({flock['count']} طائر)")
                for i in issues:
                    lines.append(f"   └ {i}")
            else:
                health_ok += 1

        if health_ok == len(flocks):
            lines.append("✅ جميع القطعان بحالة صحية جيدة!")

        return "\n".join(lines)

    async def diagnose(self, symptoms: str):
        """تشخيص بناءً على الأعراض المدخلة"""
        results = []
        for disease, info in self.DISEASE_DB.items():
            if any(s in symptoms for s in [disease, info["تشخيص"][:10]]):
                results.append(info)
                results[-1]["name"] = disease

        if not results:
            return ("🔬 لم يتم التعرف على المرض بدقة.\n\n"
                    "الأعراض الشائعة والبحث:\n"
                    "• نزلات / سعال → التهاب تنفسي\n"
                    "• إسهال (أبيض/أخضر/دموي) → أمراض معوية\n"
                    "• شلل / عرج → التهاب مفاصل أو نقص فيتامينات\n"
                    "• هبوط مفاجئ → نيوكاسل أو إنفلونزا\n\n"
                    "💡 أرسل وصف الأعراض بشكل أكثر تفصيلاً للحصول على تشخيص أفضل.")

        lines = [f"🔬 **نتائج التشخيص** ({len(results)} احتمال):\n"]
        for r in results:
            sev_emoji = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}.get(r["خطورة"], "⚪")
            lines.append(f"{sev_emoji} **{r['name']}** (خطورة: {r['خطورة']})")
            lines.append(f"  📋 التشخيص: {r['تشخيص']}")
            lines.append(f"  💊 العلاج: {r['علاج']}")
            lines.append(f"  🛡️ الوقاية: {r['وقاية']}")
            lines.append("")

        return "\n".join(lines)


# ═══════════════════════════════════════════════════
#  3. 🥚 وكيل التفريخ (Hatching Agent)
# ═══════════════════════════════════════════════════
class HatchingAgent:
    """يدير حضانات البيض ومراحل التفريخ"""
    name = "hatching"
    emoji = "🥚"
    label = "التفريخ"

    STAGES = {
        range(1, 8): ("🔵", "المرحلة الأولى (يوم 1-7)", "تدوير البيض 3-5 مرات يومياً، الحرارة 37.8°م، الرطوبة 55-60%"),
        range(8, 15): ("🟡", "المرحلة الثانية (يوم 8-14)", "متابعة النمو، الحرارة 37.5°م، الرطوبة 55%"),
        range(15, 19): ("🟠", "المرحلة الثالثة (يوم 15-18)", "إيقاف التقليب، الحرارة 37.5°م، الرطوبة 60-65%"),
        range(19, 22): ("🔴", "المرحلة الأخيرة (يوم 19-21)", "التفقيس! الحرارة 37°م، الرطوبة 70-75%، لا تفتح الحاضنة!"),
    }

    async def run(self):
        records = await db.get_hatching_records()
        if not records:
            return ("🥚 لا توجد دفعات تفريخ حالياً.\n\n"
                    "💡 استخدم أمر التفريخ لإضافة دفعة جديدة.")

        lines = [f"🥚 **تقرير التفريخ — {datetime.now().strftime('%H:%M')}**\n"]
        for rec in records:
            start = datetime.fromisoformat(rec["hatch_date"]) - timedelta(days=21)
            day = (datetime.now() - start).days
            stage_emoji, stage_name, stage_tip = self._get_stage(day)
            remaining = max(0, 21 - day)

            lines.append(f"{stage_emoji} **{rec['batch_name']}**")
            lines.append(f"  📅 اليوم {day}/21 | متبقي {remaining} يوم")
            lines.append(f"  🥚 البيض: {rec['eggs_set']} | الحرارة: {rec['temperature']}°م | الرطوبة: {rec['humidity']}%")
            lines.append(f"  📌 {stage_name}")
            lines.append(f"  💡 {stage_tip}")
            lines.append("")

        return "\n".join(lines)

    def _get_stage(self, day):
        for days, info in self.STAGES.items():
            if day in days:
                return info
        return ("⚪", "مكتمل", "التفقيس اكتمل — نقل الكتاكيت إلى الحاضنة الحرارية")

    async def incubation_schedule(self, day: int):
        """جدول يومي للحضانة"""
        if day < 1 or day > 21:
            return "اليوم خارج فترة الحضانة (21 يوم)."

        tips = {
            1: "🥚 وضع البيض في الحاضنة. الحرارة 37.8°م",
            3: "🔄 التحقق من التقليب التلقائي",
            7: "🔍 إضاءة أولى (candling) — إزالة البيض غير المخصب",
            10: "💧 إضافة ماء للحافظ الرطوبة",
            14: "🔍 إضاءة ثانية — التأكد من نمو الأجنة",
            18: "🛑 إيقاف التقليب! نقل البيض إلى حاضنة التفقيس",
            19: "💧 رفع الرطوبة إلى 70%+",
            20: "👂 سماع أصوات الفقس",
            21: "🐣 يوم التفقيس المتوقع! الرطوبة 75%",
        }
        return tips.get(day, f"اليوم {day}: التقليب 3 مرات، الحرارة 37.5°م، الرطوبة 60%")


# ═══════════════════════════════════════════════════
#  4. 📈 وكيل النمو (Growth Agent)
# ═══════════════════════════════════════════════════
class GrowthAgent:
    """يتبع نمو الدجاج واستهلاك العلف"""
    name = "growth"
    emoji = "📈"
    label = "النمو"

    # الأوزان المثالية (بالغرام) حسب العمر بالأيام
    IDEAL_WEIGHTS = {
        7: 170, 14: 420, 21: 780, 28: 1250,
        35: 1800, 42: 2400, 49: 3100, 56: 3800,
    }

    async def run(self):
        flocks = await db.get_flocks()
        if not flocks:
            return "لا توجد قطعان نشطة."

        lines = [f"📈 **تقرير النمو — {datetime.now().strftime('%H:%M')}**\n"]
        for flock in flocks:
            age = flock["age_days"]
            ideal = self._get_ideal_weight(age)
            growth = await db.get_growth_records(flock["flock_id"], 1)
            current_weight = growth[0]["avg_weight"] if growth else "—"

            lines.append(f"🐔 **{flock['name']}** ({flock['breed']})")
            lines.append(f"  👥 العدد: {flock['count']} | العمر: {age} يوم")
            lines.append(f"  ⚖️ الوزن الحالي: {current_weight}غ | المثالي: {ideal}غ")

            if growth and ideal and isinstance(current_weight, (int, float)):
                ratio = current_weight / ideal * 100
                if ratio < 90:
                    lines.append(f"  ⚠️ النمو أقل من المعدل ({ratio:.0f}%) — زيادة العلف أو فحص صحي")
                elif ratio > 110:
                    lines.append(f"  ✅ نمو ممتاز ({ratio:.0f}%)!")
                else:
                    lines.append(f"  ✅ ضمن المعدل الطبيعي ({ratio:.0f}%)")

            # جدول العلف
            feed = self._feed_schedule(age)
            if feed:
                lines.append(f"  🌾 العلف: {feed}")
            lines.append("")

        return "\n".join(lines)

    def _get_ideal_weight(self, age):
        if age <= 0:
            return 42
        for days, weight in sorted(self.IDEAL_WEIGHTS.items()):
            if age <= days:
                return weight
        return 3800

    def _feed_schedule(self, age):
        if age <= 7:
            return "علف بادئة (Starter) — بروتين 23%"
        elif age <= 21:
            return "علف نامية (Grower) — بروتين 20%"
        elif age <= 35:
            return "علف نامية (Grower) — بروتين 18%"
        elif age <= 56:
            return "علf نهائية (Finisher) — بروטין 16%"
        return "جاهزة للتسويق"


# ═══════════════════════════════════════════════════
#  5. 🔬 وكيل البحث (Research Agent)
# ═══════════════════════════════════════════════════
class ResearchAgent:
    """يقدم معلومات بحثية ونصائح تقنية"""
    name = "research"
    emoji = "🔬"
    label = "البحث"

    KNOWLEDGE = {
        "التهوية": "🌬️ **التهوية في مزارع الدواجن**\n\n"
                   "• تُعد التهوية أهم عامل في نجاح التربية\n"
                   "• الهدف: إدخال أوكسجين + إخراج أمونيا + سيطرة على الحرارة\n"
                   "• المعدل: 0.055 م³/دقيقة لكل كغ حية\n"
                   "• أمونيا > 25 ppm = خطر على الجهاز التنفسي\n"
                   "• استخدم مراوح استخلاص + فتحات علوية\n"
                   "• تجنب التيار الهوائي المباشر على الطيور",

        "التغذية": "🌾 **تغذية الدجاج**\n\n"
                   "• بروتين البداية: 23% (أيام 1-21)\n"
                   "• بروتين النمو: 18-20% (أيام 22-35)\n"
                   "• بروتين الإنهاء: 16% (أيام 36+)\n"
                   "• الطاقة: 3000-3200 كيلو كالوري/كغ\n"
                   "• مياه نظيفة دائمة: 2 ضعف وزن العلف\n"
                   "• فيتامينات: A, D3, E ضرورية\n"
                   "• نسبة تحويل علف جيدة: 1.6-1.8",

        "التطعيم": "💉 **برنامج تطعيم الدجاج**\n"
                   "• يوم 1: نيوكاسل (IVND) + برونشيتيس\n"
                   "• يوم 7: نيوكاسل (Lasota) + IB\n"
                   "• يوم 14: جامبورو (IBD)\n"
                   "• يوم 21: نيوكاسل (Lasota) تنشيط\n"
                   "• يوم 28: جامبورو تنشيط\n"
                   "• يوم 35: نيوكاسل + إنفلونزا (اختياري)\n\n"
                   "⚠️ لا تطعيم أثناء مرض أو إجهاد القطيع",

        "الأمان": "🛡️ **الإ biosecurity في المزرعة**\n\n"
                   "• حوض تعقيم عند مدخل كل عنبر\n"
                   "• ملابس وأحذية مخصصة لكل عنبر\n"
                   "• تطهير العنابر بين الدورات (7-14 يوم)\n"
                   "• إبادة القوارض والحشرات\n"
                   "• تقليل الزيارات الخارجية\n"
                   "• سجل تطهير يومي\n"
                   "• عزل الطيور الجديدة 14 يوم قبل الخلط",

        "الحرارة": "🌡️ **التحكم بالحرارة**\n\n"
                   "• يوم 1-7: 33-35°م (밑رارة الكتاكيت)\n"
                   "• يوم 8-14: 30-32°م\n"
                   "• يوم 15-21: 28-30°م\n"
                   "• يوم 22+: 24-26°م\n"
                   "• سلوك الطيور أفضل مؤشر: متجمعة = بارد، متباعدة = حار\n"
                   "• إجهاد حراري > 40°م = وفيات\n"
                   "• برد < 20°م = بطء نمو + أمراض",
    }

    async def run(self):
        lines = [f"🔬 **مكتبة البحث — اختر موضوعاً:**\n"]
        for topic, _ in self.KNOWLEDGE.items():
            lines.append(f"  📖 {topic}")
        lines.append("\n💡 أرسل اسم الموضوع للحصول على التفاصيل.")
        return "\n".join(lines)

    async def lookup(self, topic: str):
        for key, value in self.KNOWLEDGE.items():
            if key in topic or topic in key:
                return value
        # محاولة ذكية
        suggestions = [k for k in self.KNOWLEDGE if any(c in k for c in topic)]
        if suggestions:
            return f"لم يتم العثور على '{topic}'. هل تقصد:\n" + "\n".join(f"  • {s}" for s in suggestions)
        return f"لم يتم العثور على '{topic}'. المواضيع المتاحة: {', '.join(self.KNOWLEDGE.keys())}"


# ═══════════════════════════════════════════════════
#  6. 💡 وكيل المستشار (Consultant Agent)
# ═══════════════════════════════════════════════════
class ConsultantAgent:
    """يحلل البيانات ويقدم توصيات استراتيجية"""
    name = "consultant"
    emoji = "💡"
    label = "المستشار"

    async def run(self):
        stats = await db.get_farm_stats()
        lines = [f"💡 **تحليل المستشار — {datetime.now().strftime('%Y-%m-%d')}**\n"]

        # تحليل الحرارة
        if stats["avg_temp"] != "—":
            t = float(stats["avg_temp"])
            if t < 32:
                lines.append("🔴 الحرارة تحت المعدل — رفع التدفئة فوراً")
            elif t > 36:
                lines.append("🔴 الحرارة فوق المعدل — تهوية وتخفيض الكثافة")
            else:
                lines.append("🟢 الحرارة ضمن المعدل المثالي")

        # تحليل الوفيات
        if stats["daily_mortality"] > 0:
            limit = int(await db.get_setting("daily_mortality_limit", "5"))
            if stats["daily_mortality"] > limit:
                lines.append(f"🔴 وفيات مرتفعة ({stats['daily_mortality']}) — فحص صحي عاجل!")
            else:
                lines.append(f"🟢 وفيات ضمن المعدل ({stats['daily_mortality']})")

        # توصيات
        lines.append("\n📊 **توصيات:**")
        flocks = await db.get_flocks()
        for f in flocks:
            age = f["age_days"]
            if age >= 42:
                lines.append(f"  💰 {f['name']}: جاهزة للتسويق ({age} يوم) — الوقت المثالي للبيع!")
            elif age >= 35:
                lines.append(f"  📢 {f['name']}: ابدأ البحث عن مشترين ({age} يوم)")
            if f["count"] < 50:
                lines.append(f"  ⚠️ {f['name']}: عدد الطيور منخفض ({f['count']}) — فحص سبب الوفيات")

        return "\n".join(lines)

    async def analyze_trend(self, flock_id: int):
        records = await db.get_growth_records(flock_id, 14)
        if len(records) < 3:
            return "بيانات غير كافية للتحليل (يجب 3 قراءات على الأقل)"

        weights = [r["avg_weight"] for r in records]
        feeds = [r["feed_consumed"] for r in records]
        mortalities = [r["mortality"] for r in records]

        # حساب معدل النمو
        growth_rate = (weights[0] - weights[-1]) / len(weights) if weights[-1] else 0
        feed_ratio = sum(feeds) / (weights[0] - weights[-1]) if weights[-1] and (weights[0] - weights[-1]) > 0 else 0
        total_mort = sum(mortalities)

        lines = [
            f"📊 **تحليل الاتجاه** ({len(records)} يوم):\n",
            f"📈 متوسط النمو اليومي: {growth_rate:.1f}غ/يوم",
            f"🌾 معدل تحويل العلف: {feed_ratio:.2f}" if feed_ratio else "",
            f"💀 إجمالي الوفيات: {total_mort}",
        ]

        if growth_rate < 30:
            lines.append("\n⚠️ النمو بطيء — فحص التغذية والحرارة")
        if feed_ratio > 2.0:
            lines.append("⚠️ معدل تحويل العلف مرتفع — مراجعة جودة العلف")

        return "\n".join(filter(None, lines))


# ═══════════════════════════════════════════════════
#  7. 🔄 وكيل المزامنة (Sync Agent)
# ═══════════════════════════════════════════════════
class SyncAgent:
    """يجمع البيانات من الوكلاء ويولّد التقارير"""
    name = "sync"
    emoji = "🔄"
    label = "المزامنة"

    async def run(self):
        """تقرير يومي شامل"""
        stats = await db.get_farm_stats()
        now = datetime.now()

        lines = [
            f"{'═' * 30}",
            f"  🐔 {await db.get_setting('farm_name', 'مزرعة الدواجن')}",
            f"  📅 التقرير اليومي",
            f"  {now.strftime('%Y-%m-%d %H:%M')}",
            f"{'═' * 30}\n",
            "📊 **الإحصائيات:**",
            f"  🐔 القطعان النشطة: {stats['flocks']}",
            f"  👥 إجمالي الطيور: {stats['total_birds']}",
            f"  🥚 دفعات تفريخ: {stats['hatching_batches']} ({stats['incubating_eggs']} بيضة)",
            f"  🌡️ متوسط الحرارة: {stats['avg_temp']}°م",
            f"  💧 متوسط الرطوبة: {stats['avg_humidity']}%",
            f"  💀 وفيات آخر 24 ساعة: {stats['daily_mortality']}",
            f"  🔔 تنبيهات: {stats['unread_alerts']}",
            f"  👤 المستخدمون: {stats['users']}",
        ]

        # تقارير الوكلاء
        lines.append("\n" + "─" * 30)
        for agent in [CoordinatorAgent(), HealthAgent(), GrowthAgent()]:
            report = await agent.run()
            lines.append(f"\n{report}")

        # حفظ التقرير
        content = "\n".join(lines)
        await db.add_report("daily", content)
        return content

    async def emergency_report(self):
        """تقرير طوارئ"""
        alerts = await db.get_alerts(unread_only=True)
        critical_alerts = [a for a in alerts if a["severity"] in ("high", "critical")]

        if not critical_alerts:
            return "✅ لا توجد طوارئ حالياً."

        lines = ["🚨 **تقرير طوارئ** 🚨\n"]
        for a in critical_alerts:
            lines.append(f"🔴 [{a['severity'].upper()}] {a['message']}")
            lines.append(f"   📅 {a['timestamp']}")

        lines.append("\n⚡ إجراءات فورية مطلوبة!")
        return "\n".join(lines)
