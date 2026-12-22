#!/usr/bin/env bash
set -euo pipefail
# Build only inside the newly staged tree. No system installation.
root=$(realpath "${1:?staged directory}")
cd "$root"
test -f vr3pt-retest/onboardmimic/core/radio.py
deploy=$root/vr3pt-retest/onboardmimic/backends/sonic/deploy
sdk=$deploy/thirdparty/unitree_sdk2
test "$(uname -m)" = aarch64
test -f "$sdk/lib/aarch64/libunitree_sdk2.a" || { echo 'Install SONIC thirdparty dependencies first'; exit 1; }
shift
cmake -S "$deploy" -B "$root/native-build" -DCMAKE_BUILD_TYPE=Release -DBUILD_SRCS=ON "$@"
cmake --build "$root/native-build" --target g1_deploy_onnx_ref -j2
test ! -e "$deploy/target/carry/g1_deploy_onnx_ref"
install -Dm755 "$deploy/target/release/g1_deploy_onnx_ref_carry" "$deploy/target/carry/g1_deploy_onnx_ref"
lib=$sdk/thirdparty/lib/aarch64
g++ -std=c++17 -I"$sdk/include" -I"$sdk/thirdparty/include" -I"$sdk/thirdparty/include/ddscxx" quick-g1/link-ee4d1e3b/radio.cpp "$sdk/lib/aarch64/libunitree_sdk2.a" -L"$lib" -Wl,-rpath,"$lib" -lddscxx -lddsc -lpthread -o quick-g1/link-ee4d1e3b/radio
