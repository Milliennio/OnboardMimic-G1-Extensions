#!/usr/bin/env bash
# Source from a dedicated OnboardMimic shell to keep writes under this project.
OM_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
export OM_ROOT
export HOME="$OM_ROOT"
export TMPDIR="$OM_ROOT/tmp"
export XDG_CONFIG_HOME="$OM_ROOT/config"
export XDG_CACHE_HOME="$OM_ROOT/cache"
export XDG_DATA_HOME="$OM_ROOT/data"
export ROS_HOME="$OM_ROOT/data/ros"
export ROS_LOG_DIR="$OM_ROOT/logs/ros"
export CUDA_CACHE_PATH="$OM_ROOT/cache/cuda"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1

# Read the existing Python 3.8 ROS and Unitree type libraries in place.
ros_prefix=/home/unitree/unitree_converse/.runtime/ros2/ros2-linux
unitree_prefix=/home/unitree/unitree_converse/install
export AMENT_PREFIX_PATH="$unitree_prefix/unitree_hg:$unitree_prefix/unitree_api:$ros_prefix"
export PYTHONPATH="$ros_prefix/lib/python3.8/site-packages:$unitree_prefix/unitree_hg/lib/python3.8/site-packages:$unitree_prefix/unitree_api/lib/python3.8/site-packages"
export LD_LIBRARY_PATH="$unitree_prefix/unitree_hg/lib:$unitree_prefix/unitree_api/lib:$ros_prefix/lib"
unset ros_prefix unitree_prefix
