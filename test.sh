#!/bin/bash
set -e

if [ -f install/setup.bash ]; then source install/setup.bash; fi
colcon test --packages-select race_robot_nav race_track_world race_robot_description --merge-install
colcon test-result --all --verbose
