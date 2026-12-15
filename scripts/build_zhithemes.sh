#!/usr/bin/env bash
# Builds XMB5.elf -> release/XMB5.elf
#
# Needs (see docs/BUILDING.md): the PS5 payload SDK (PS5_PAYLOAD_SDK,
# default /opt/ps5-payload-sdk), LLVM/clang 18, cmake, ninja, python3.
#
#   ./scripts/build_zhithemes.sh            configure once, then build
#   ./scripts/build_zhithemes.sh --clean    start from an empty build folder
#   ./scripts/build_zhithemes.sh --external-waves-only  use separately supplied wave videos
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="${ROOT}/src"
THEME="${ROOT}/theme"
export PS5_PAYLOAD_SDK="${PS5_PAYLOAD_SDK:-/opt/ps5-payload-sdk}"
export PATH="${PS5_PAYLOAD_SDK}/bin:/usr/lib/llvm-18/bin:${PATH}"
export LLVM_CONFIG="${LLVM_CONFIG:-/usr/lib/llvm-18/bin/llvm-config}"

CLEAN=0
MEDIA_ARGS=()
while (( $# )); do
  case "$1" in
    --clean) CLEAN=1 ;;
    --external-waves-only) MEDIA_ARGS+=(--external-waves-only) ;;
    --help|-h)
      echo "Usage: $0 [--clean] [--external-waves-only]"
      exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
[[ "${CLEAN}" == 1 ]] && rm -rf "${SRC}/build"

# Validate every required local asset and keep the assembler/header mode paired.
python3 "${ROOT}/xmb_patch/embed_media.py" "${MEDIA_ARGS[@]}"
python3 "${ROOT}/xmb_patch/embed_media.py" "${MEDIA_ARGS[@]}" --verify-only

# 1) the stock theme (every field at its PS5 value), the editor page and the
#    particle textures,
#    built into the module as C++ byte arrays
python3 "${THEME}/make_factory.py" "${THEME}/theme.js" "${THEME}/theme_factory.js"
python3 "${THEME}/gen_theme_header.py" "${THEME}/theme_factory.js" \
  "${SRC}/source/shellui/include/theme_default_js.hpp" kThemeDefaultJs
python3 "${THEME}/gen_theme_header.py" "${THEME}/editor.html" \
  "${SRC}/source/shellui/include/theme_web_page.hpp" kThemeWebPage
# the textures of the built-in particle styles (theme/particles, from AniketosHEN)
# and the white controller buttons btn_*.png (theme/make_button_icons.py)
python3 "${THEME}/gen_particles_header.py" "${THEME}/particles"   "${SRC}/source/shellui/include/zt_particle_textures.hpp"

# 2) configure once (OnionHEN's pipeline), 3) build only the ZhiThemes payload
cd "${SRC}"
if [[ ! -f build/build.ninja ]]; then
  ./scripts/build.sh --release --configure-only
fi
cmake --build build --target zhithemes

mkdir -p "${ROOT}/release"
cp build/bin/XMB5.elf "${ROOT}/release/XMB5.elf"
ls -la "${ROOT}/release/XMB5.elf"
