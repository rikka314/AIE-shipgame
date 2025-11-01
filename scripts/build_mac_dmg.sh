#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="${ROOT_DIR}/dist/mac"
BUILD_DIR="${ROOT_DIR}/build/mac"
APP_NAME="ShipGame.app"
DMG_NAME="ShipGame-mac.dmg"

mkdir -p "${DIST_DIR}" "${BUILD_DIR}"
rm -rf "${DIST_DIR:?}/"*
rm -rf "${BUILD_DIR:?}/"*

python -m PyInstaller \
  --clean \
  --noconfirm \
  --distpath "${DIST_DIR}" \
  --workpath "${BUILD_DIR}" \
  "${ROOT_DIR}/ShipGame_mac.spec"

APP_PATH="${DIST_DIR}/${APP_NAME}"
if [[ ! -d "${APP_PATH}" ]]; then
  echo "打包失败：未找到 ${APP_PATH}" >&2
  exit 1
fi

DMG_PATH="${ROOT_DIR}/dist/${DMG_NAME}"
rm -f "${DMG_PATH}"

hdiutil create \
  -volname "ShipGame" \
  -srcfolder "${APP_PATH}" \
  -ov \
  -format UDZO \
  "${DMG_PATH}"

echo "已生成 DMG：${DMG_PATH}"
