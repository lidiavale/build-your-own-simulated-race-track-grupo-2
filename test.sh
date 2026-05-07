#!/bin/bash
set -e

colcon test \
        --merge-install \
        --symlink-install \
        --return-code-on-test-failure
