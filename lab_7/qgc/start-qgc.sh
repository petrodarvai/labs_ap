set -eo pipefail

export DISPLAY=:98
export LANG=C.UTF-8
export LIBGL_ALWAYS_SOFTWARE=1
export XDG_RUNTIME_DIR=/tmp/runtime-qgc

mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

rm -f /tmp/.X98-lock /tmp/.X11-unix/X98

Xvfb "$DISPLAY" \
  -screen 0 1280x800x24 \
  -ac \
  +extension GLX \
  +render \
  -noreset &

until xdpyinfo -display "$DISPLAY" >/dev/null 2>&1; do
  sleep 0.2
done

fluxbox >/tmp/fluxbox.log 2>&1 &

x11vnc \
  -display "$DISPLAY" \
  -forever \
  -shared \
  -nopw \
  -localhost \
  -rfbport 5901 \
  -noxdamage \
  -wait 50 \
  -defer 50 \
  >/tmp/x11vnc.log 2>&1 &

websockify \
  --web=/usr/share/novnc \
  6082 \
  localhost:5901 \
  >/tmp/novnc.log 2>&1 &

CONFIG="$HOME/.config/QGroundControl/QGroundControl.ini"

if [ ! -f "$CONFIG" ]; then
  mkdir -p "$(dirname "$CONFIG")"
  cp /lab/qgc/QGroundControl.ini "$CONFIG"
fi

mkdir -p /logs/Missions
cp -n /lab/missions/*.plan /logs/Missions/ || true

python3 /lab/qgc/wait_for_vehicle.py

while true; do
  /opt/qgc/AppRun || true
  sleep 2
done
