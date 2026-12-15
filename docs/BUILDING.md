# Building XMB5.elf

## Layout of the repository

```
theme/                 the theme engine (theme.js) and the web editor (editor.html)
  theme.js             runs inside the PS5 Home; the THEME block = every field with
                       its stock value "(…)" at the end of the comment
  editor.html          the editor served on port 4444
  make_factory.py      theme.js -> theme_factory.js (every field at its stock value)
  gen_theme_header.py  embeds a file in a C++ header
  gen_particles_header.py  embeds theme/particles/*.png (particle style textures)
  particles/           textures of the built-in particle styles (AniketosHEN, GPL-3.0)
  theme_harness.js     runs theme.js in Node with a fake React Native (tests)
  editor_mock_server.py  serves the editor on the PC without a PS5 (tests)
src/                   OnionHEN's source tree with ZhiThemes added
  source/zhithemes/    the ZhiThemes.elf payload (injector + watcher)
  source/shellui/src/  the module injected into ShellUI; ZhiThemes files:
                       homeui_js_inject.cpp, theme_web.cpp, zt_*.cpp, prx.cpp (ZHITHEMES=1 path)
  ZHITHEMES_CHANGES.md what was changed in OnionHEN's files
scripts/build_zhithemes.sh
docs/
```

## Requirements

Linux (or WSL2 on Windows), with:

- the **PS5 payload SDK** in `/opt/ps5-payload-sdk` (or set `PS5_PAYLOAD_SDK`), including its homebrew libraries (libcurl, OpenSSL, zlib),
- **LLVM/clang 18** (`clang-18`, `lld-18`, `llvm-18`), **cmake**, **ninja**, **python3** (with `pyelftools`),
- **Node.js**, only for the tests.

`src/Dockerfile` (from OnionHEN) installs the same toolchain in a container.

## Build

```bash
./scripts/build_zhithemes.sh
```

The output is `release/XMB5.elf`. The first run configures the CMake tree with OnionHEN's `scripts/build.sh --release --configure-only` and then builds only the `zhithemes` target. The script also regenerates the three embedded files from `theme/`:

- `theme_default_js.hpp` (the stock theme),
- `theme_web_page.hpp` (the editor),
- `zt_particle_textures.hpp` (the particle style textures).

Run it again after every change to `theme/`.

### Separately supplied wave pack

The default build embeds all four legacy `PS5XMB_XMBWEB_Wave_*.mp4` files.
When the external `xmbwaves` pack is supplied separately, use
`./scripts/build_zhithemes.sh --external-waves-only` (also accepts `--clean`).
This mode excludes those four MP4s and makes the legacy wallpaper installer
do nothing. It does not create, overwrite or remove existing waves, wallpaper
files, or saved settings, and it does not install or validate the external pack.
The six owner-supplied navigation PCM files, Rodin Regular font and three glow
PNGs are still required; missing assets remain build errors.

For an already configured local build, generate with
`python3 xmb_patch/embed_media.py --external-waves-only`, then verify with the
same command plus `--verify-only` before compiling. The generated assembly,
`zt_xmb_media_config.hpp` and manifest must agree; mode-specific linker symbols
also reject a stale assembly/header pairing. Omit the option to restore the
default embedded-wave build. Generated media files are not committed.

## Tests (no PS5 needed)

```bash
cd theme
node --check theme.js
THEME_APP=home node theme_harness.js theme.js     # also: hub, settings, trophy
python3 editor_mock_server.py editor.html theme.js 4444   # then open http://localhost:4444
```

The harness prints what the theme applied and `"errors": 0` when nothing failed.

From the repository root, `python3 xmb_patch/tests/test_external_waves_only.py`
checks both asset-installation modes and stale-output detection using a host
C++ compiler and the ten required local non-video assets. It performs no device
operations and writes no replacement media.

## Versions

Name, author, version and build number are in `src/source/shellui/include/zt_brand.hpp`. They are used by the payload's notification, the editor and the log header.
