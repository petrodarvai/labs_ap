set -eo pipefail

export DISPLAY=:99
export QT_X11_NO_MITSHM=1
export LIBGL_ALWAYS_SOFTWARE=1
export XDG_RUNTIME_DIR=/tmp/runtime-root

mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

rm -f /tmp/.X99-lock /tmp/.X11-unix/X99

Xvfb "$DISPLAY" \
  -screen 0 1024x756x24 \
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
  -rfbport 5900 \
  -noxdamage \
  -wait 50 \
  -defer 50 \
  >/tmp/x11vnc.log 2>&1 &

websockify \
  --web=/usr/share/novnc \
  6081 \
  localhost:5900 \
  >/tmp/novnc.log 2>&1 &

source /opt/ros/humble/setup.bash
source /opt/ardu_ws/install/setup.bash

export PATH="/opt/ardu_ws/install/ardupilot_sitl/bin:$PATH"

GIMBAL=/opt/ardu_ws/install/ardupilot_gazebo/share/ardupilot_gazebo/models/gimbal_small_3d/model.sdf
sed -i '/<sensor name="camera" type="camera">/,/<\/sensor>/d' "$GIMBAL"

gz sim -g \
  --gui-config /lab/simulation/gazebo_gui.config \
  >/tmp/gazebo-gui.log 2>&1 &

(
  until wmctrl -l 2>/dev/null | grep -q "Gazebo"; do
    sleep 1
  done

  WINDOW_ID="$(
    wmctrl -l |
    awk '/Gazebo/ {print $1; exit}'
  )"

  wmctrl \
    -i \
    -r "$WINDOW_ID" \
    -b add,maximized_vert,maximized_horz

  TRACK='track_mode: FOLLOW_LOOK_AT,
    follow_target: {name: "iris_with_gimbal"},
    track_target: {name: "iris_with_gimbal"},
    follow_offset: {x: -4, y: 0, z: 2},
    follow_pgain: 1.0,
    track_pgain: 1.0'

  until timeout 5 gz topic -e -n 1 -t /gui/currently_tracked 2>/dev/null | grep -q LOOK_AT; do
    gz topic \
      -t /gui/track \
      -m gz.msgs.CameraTrack \
      -p "$TRACK" \
      >/dev/null 2>&1 || true
    sleep 2
  done
) &

ARDU=/opt/ardu_ws/src

DEFAULTS="$ARDU/ardupilot/Tools/autotest/default_params/copter.parm"
DEFAULTS="$DEFAULTS,$ARDU/ardupilot_gazebo/config/gazebo-iris-gimbal.parm"
DEFAULTS="$DEFAULTS,/lab/simulation/sitl.parm"

mkdir -p /sitl
cd /sitl

echo "0 200" > message-intervals-chan0.txt

arducopter \
  --model JSON \
  --speedup 1 \
  --slave 0 \
  --sim-address=127.0.0.1 \
  -I0 \
  --defaults "$DEFAULTS" \
  >/tmp/arducopter.log 2>&1 &

mavproxy.py \
  --master tcp:127.0.0.1:5760 \
  --out 127.0.0.1:14550 \
  --non-interactive \
  --daemon \
  >/tmp/mavproxy.log 2>&1 &

exec gz sim -s -r "$ARDU/ardupilot_gazebo/worlds/iris_runway.sdf"
