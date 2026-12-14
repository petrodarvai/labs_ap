FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl dbus dbus-x11 file fluxbox novnc websockify x11vnc xvfb \
    x11-utils xdotool scrot wmctrl fonts-dejavu-core locales \
    libgl1 libegl1 libglx-mesa0 libgl1-mesa-dri libopengl0 libglu1-mesa \
    libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 \
    libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxkbcommon-x11-0 libxkbcommon0 \
    libfontconfig1 libfreetype6 libnss3 libpulse0 libasound2t64 libusb-1.0-0 libudev1 libfuse2t64 \
    gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-gl \
    python3 tzdata \
&& rm -rf /var/lib/apt/lists/*

ARG QGC_VERSION=v5.1.5
ARG QGC_SHA256=9a47e4cf269d9e4f897f582f6b19aa7ebf1e9e67c9d68a532a45b541354bc344

RUN curl -fsSL -o /tmp/qgc.AppImage \
      "https://github.com/mavlink/qgroundcontrol/releases/download/${QGC_VERSION}/QGroundControl-x86_64.AppImage" \
&& echo "${QGC_SHA256}  /tmp/qgc.AppImage" | sha256sum -c - \
&& chmod +x /tmp/qgc.AppImage \
&& cd /opt && /tmp/qgc.AppImage --appimage-extract >/dev/null \
&& mv squashfs-root qgc && chmod -R a+rX qgc && rm /tmp/qgc.AppImage

RUN apt-get update && apt-get install -y --no-install-recommends python3-pip \
&& pip install --no-cache-dir --break-system-packages pymavlink==2.4.50 openpyxl==3.1.5 \
&& rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash qgc && mkdir -p /logs && chown qgc /logs

USER qgc
WORKDIR /home/qgc

CMD ["bash", "/lab/qgc/start-qgc.sh"]
