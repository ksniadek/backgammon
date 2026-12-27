#!/bin/zsh
# Share the Backgammon iPad app over Wi-Fi.
# On the iPad: open the address in Safari, then Share → Add to Home Screen
# to install it as a standalone app (own icon, full screen, offline-ready).
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/BackgammonApp"
[ -d "$APP" ] || APP="$HERE"
cd "$APP" || exit 1
IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "localhost")
PORT=8080
echo ""
echo "  Starting Backgammon server (serving: $APP)"
echo ""
echo "  On your iPad (same Wi-Fi), open in Safari:"
echo ""
echo "      http://$IP:$PORT/backgammon_gui.html"
echo ""
echo "  Install as a standalone app on the iPad:"
echo "      Safari Share button → Add to Home Screen"
echo ""
echo "  Press Ctrl+C in this window to stop the server."
echo ""
if [ -f serve.py ]; then
  exec python3 serve.py $PORT
else
  exec python3 -m http.server $PORT --bind 0.0.0.0
fi