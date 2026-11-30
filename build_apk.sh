#!/usr/bin/env bash
# ساخت فایل نصبی گره‌گشا با یک کلیک
set -euo pipefail
cd "$(dirname "$0")"
bash ci/build_android.sh
