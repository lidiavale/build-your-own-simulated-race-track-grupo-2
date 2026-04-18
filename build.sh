#!/bin/bash
set -e

# Set the default build type
BUILD_TYPE=RelWithDebInfo

# Limita o número de jobs em baixo nível para as ferramentas de build (Make/Ninja/CMake)
export MAKEFLAGS="-j1"
export NINJA_ARGS="-j1"
export CMAKE_BUILD_PARALLEL_LEVEL=1

colcon build \
        --executor sequential \
        --parallel-workers 1 \
        --merge-install \
        --symlink-install \
        --cmake-args "-DCMAKE_BUILD_TYPE=$BUILD_TYPE" "-DCMAKE_EXPORT_COMPILE_COMMANDS=On"
