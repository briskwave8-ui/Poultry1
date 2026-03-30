#!/data/data/com.termux/files/usr/bin/bash
# 🐔 start.sh — تشغيل بوت مزرعة الدواجن على Termux
# الاستخدام: bash start.sh

set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "╔══════════════════════════════════════════╗"
echo "║  🐔 بوت مزرعة الدواجن الذكي            ║"
echo "║  Smart Poultry Farm Bot                  ║"
echo "║  يعمل على Termux 24/7                   ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# تثبيت المتطلبات
echo "📦 جاري تثبيت المتطلبات..."
pip install -r requirements.txt -q

# تشغيل keep_alive في الخلفية
echo "🔁 تشغيل نظام الاستمرار التلقائي..."
bash keep_alive.sh &
KEEP_PID=$!
echo "   keep_alive PID: $KEEP_PID"

# تشغيل البوت
echo "🚀 جاري تشغيل البوت..."
echo "   اضغط Ctrl+C للإيقاف المؤقت"
echo "   البوت سيعمل في الخلفية تلقائياً"
echo ""
python main.py
