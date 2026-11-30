#!/usr/bin/env bash
# ساخت فایل نصبی اندروید گره‌گشا — برای استفاده محلی و GitHub Actions
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

if ! command -v flutter >/dev/null 2>&1; then
  echo "[خطا] فلاتر نصب نیست: https://docs.flutter.dev/get-started/install" >&2
  exit 1
fi

# پوشه‌ی پلتفرم در مخزن نگهداری نمی‌شود؛ در اولین اجرا تولیدش کن.
if [ ! -d android ]; then
  echo "[۱/۶] ساخت اسکلت اندروید..."
  flutter create --platforms=android --org ir.bakhtiari --project-name gereh_gosha .
fi

# پیکربندی مجوزهای برنامه و core library desugaring برای نوتیفیکیشن‌ها.
python3 ci/configure_android.py

echo "[۲/۶] دریافت وابستگی‌ها..."
flutter pub get

echo "[۳/۶] اجرای تست شروع برنامه..."
flutter test --reporter expanded

echo "[۴/۶] ساخت آیکون برنامه..."
dart run flutter_launcher_icons

echo "[۵/۶] ساخت APK انتشار..."
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  BUILD_LOG="$(mktemp)"
  set +e
  flutter build apk --release --verbose >"$BUILD_LOG" 2>&1
  BUILD_STATUS=$?
  set -e

  if [ "$BUILD_STATUS" -ne 0 ]; then
    DIAGNOSTICS="$(grep -A 24 -B 2 -F 'An issue was found when checking AAR metadata' "$BUILD_LOG" | head -n 35 || true)"
    if [ -z "$DIAGNOSTICS" ]; then
      DIAGNOSTICS="$(grep -A 20 -B 2 -F 'What went wrong:' "$BUILD_LOG" | head -n 30 || true)"
    fi
    if [ -z "$DIAGNOSTICS" ]; then
      DIAGNOSTICS="$(grep -E 'FAILURE: Build failed|What went wrong|Execution failed for task|Caused by:|Gradle task .* failed|Error:|error:' "$BUILD_LOG" | grep -v ' at ' | tail -n 40 || true)"
    fi
    if [ -z "$DIAGNOSTICS" ]; then
      DIAGNOSTICS="$(tail -n 60 "$BUILD_LOG" | grep -v ' at ' | tail -n 35)"
    fi
    printf '%s\n' "$DIAGNOSTICS"
    {
      echo '## Android APK build failure'
      echo '```text'
      printf '%s\n' "$DIAGNOSTICS"
      echo '```'
    } >> "$GITHUB_STEP_SUMMARY"
    ERROR_MESSAGE="$(printf '%s' "$DIAGNOSTICS" | sed 's/%/%25/g' | tr '\n' ' ')"
    echo "::error title=APK build failed::$ERROR_MESSAGE"
    exit "$BUILD_STATUS"
  fi

  grep -E 'Built .*app-release.apk|Built build/app/outputs/flutter-apk/app-release.apk' "$BUILD_LOG" | tail -n 3 || true
else
  flutter build apk --release
fi

mkdir -p dist
cp build/app/outputs/flutter-apk/app-release.apk dist/GerehGosha-1.0.0.apk
if command -v sha256sum >/dev/null 2>&1; then
  sha256sum dist/GerehGosha-1.0.0.apk | tee dist/SHA256SUMS.txt
else
  shasum -a 256 dist/GerehGosha-1.0.0.apk | tee dist/SHA256SUMS.txt
fi

echo "[۶/۶] فایل نصبی آماده شد: dist/GerehGosha-1.0.0.apk"
