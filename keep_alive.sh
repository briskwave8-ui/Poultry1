#!/data/data/com.termux/files/usr/bin/bash
# 🐔 keep_alive.sh — يحافظ على البوت يعمل 24/7
# يُشغّل البوت تلقائياً إذا توقف لأي سبب

BOT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$BOT_DIR/alive.log"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 🔁 keep_alive started" >> "$LOG"

while true; do
    if ! pgrep -f "python.*main.py" > /dev/null 2>&1; then
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] ⚠️  Bot stopped — restarting..." >> "$LOG"
        cd "$BOT_DIR"
        nohup python main.py >> "$LOG" 2>&1 &
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] ✅ Bot restarted (PID: $!)" >> "$LOG"
    fi
    sleep 30
done
