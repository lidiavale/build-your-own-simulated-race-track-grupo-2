#!/bin/bash
# Start Gazebo simulation with virtual display + web-based VNC viewer
# Access the GUI at: http://localhost:6080/vnc.html

set -e

echo "=== Cleaning up previous instances ==="
pkill -9 -f wall_follower 2>/dev/null || true
pkill -9 -f "ros2 launch" 2>/dev/null || true
pkill -9 -f "ros2 run" 2>/dev/null || true
pkill -9 -f "gz sim" 2>/dev/null || true
pkill -9 -f "ruby.*gz" 2>/dev/null || true
pkill -9 -f parameter_bridge 2>/dev/null || true
pkill -9 -f robot_state_publisher 2>/dev/null || true
pkill -9 -f spawn_entity 2>/dev/null || true
pkill -f "Xvfb :1" 2>/dev/null || true
pkill -f x11vnc 2>/dev/null || true
pkill -f websockify 2>/dev/null || true
sleep 4

# Clear Gazebo transport partition so this session uses the default
unset GZ_PARTITION
# Clear any stale Gazebo socket files
rm -f /tmp/gz*.sock 2>/dev/null || true

# Remove stale X lock
rm -f /tmp/.X1-lock 2>/dev/null || true

# Unset Wayland vars that confuse x11vnc
unset WAYLAND_DISPLAY
unset XDG_SESSION_TYPE

echo "=== Setting up virtual display ==="

# Start Xvfb (virtual framebuffer) on display :1
Xvfb :1 -screen 0 1280x720x24 +extension GLX +render -noreset &
XVFB_PID=$!
sleep 2

# Verify Xvfb is running
if ! kill -0 $XVFB_PID 2>/dev/null; then
    echo "ERROR: Xvfb failed to start"
    exit 1
fi
echo "✓ Xvfb started on :1 (PID: $XVFB_PID)"

export DISPLAY=:1

# Start x11vnc (unset WAYLAND to prevent detection issues)
x11vnc -display :1 -forever -nopw -shared -rfbport 5900 \
    -noxdamage -bg -o /tmp/x11vnc.log
sleep 2

# Verify x11vnc is running
if pgrep -f "x11vnc.*:1" > /dev/null; then
    echo "✓ x11vnc started on port 5900"
else
    echo "ERROR: x11vnc failed to start. Log:"
    cat /tmp/x11vnc.log 2>/dev/null
    exit 1
fi

# Start noVNC (web-based VNC client)
websockify --web=/usr/share/novnc/ 6080 localhost:5900 &
NOVNC_PID=$!
sleep 1
echo "✓ noVNC started on port 6080 (PID: $NOVNC_PID)"

echo ""
echo "============================================="
echo "  ✅ Open in your browser:"
echo "  http://localhost:6080/vnc.html"
echo "============================================="
echo ""

# Cleanup on exit
cleanup() {
    echo ""
    echo "Shutting down..."
    pkill -f "Xvfb :1" 2>/dev/null || true
    pkill -f x11vnc 2>/dev/null || true
    kill $NOVNC_PID 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Source ROS workspace and launch
source /opt/ros/jazzy/setup.bash
source /workspaces/build-your-own-simulated-race-track-grupo-2/install/setup.bash

echo "=== Launching Gazebo simulation ==="
export DISPLAY=:1
export LIBGL_ALWAYS_SOFTWARE=1
export MESA_GL_VERSION_OVERRIDE=4.5
export MESA_GLSL_VERSION_OVERRIDE=450
unset GZ_PARTITION
ros2 launch race_track_world full_race.launch.py
