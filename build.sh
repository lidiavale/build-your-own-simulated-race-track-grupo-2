#!/bin/bash
set -e

# Set the default build type
BUILD_TYPE=RelWithDebInfo

# Limit parallel workers to avoid OOM or CPU starvation in Docker
# You can increase this if your machine has more resources
MAX_WORKERS=2

colcon build \
        --parallel-workers $MAX_WORKERS \
        --merge-install \
        --symlink-install \
        --cmake-args "-DCMAKE_BUILD_TYPE=$BUILD_TYPE" "-DCMAKE_EXPORT_COMPILE_COMMANDS=On" \
        -Wall -Wextra -Wpedantic
