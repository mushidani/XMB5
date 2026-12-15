"""Host tests for asset generation and the ordinary wallpaper installer.

Run with Python 3 and g++/clang++ (WSL is supported). Requires the ten real
owner-supplied non-video assets. Tests copy those assets into local scratch;
they do not fabricate media, run a native module, or contact a console.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("embed_media", ROOT / "xmb_patch/embed_media.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class ExternalWavesTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "work/media-mode-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.root = Path(self.temp.name)
        inputs = [Path("ps3_assets") / name for _, name in media.ASSETS if not name.endswith(".mp4")]
        inputs += [Path("xmb_patch/native_assets") / name for _, name in media.DEFAULTS]
        for relative in inputs:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_videos_require_explicit_external_mode(self):
        with self.assertRaisesRegex(SystemExit, "Wave_Day.mp4"):
            media.generate(self.root)
        outputs, report = media.generate(self.root, True)
        self.assertEqual(report["_build"]["wave_mode"], "external-waves-only")
        self.assertEqual(len(report) - 1, 10)
        assembly = outputs[self.root / "src/source/shellui/src/zt_xmb_embedded_media.s"]
        self.assertNotIn("zt_xmb_wave_", assembly)
        self.assertNotIn(".mp4", assembly)
        for key, name in media.ASSETS:
            if not name.endswith(".mp4"):
                self.assertIn("zt_xmb_" + key + "_start:", assembly)
                self.assertEqual(report[key]["sha256"], hashlib.sha256((ROOT / "ps3_assets" / name).read_bytes()).hexdigest())
        # An unavailable audio asset is still an error, even in external mode.
        (self.root / "ps3_assets" / media.ASSETS[0][1]).unlink()
        with self.assertRaisesRegex(SystemExit, "Missing required media asset"):
            media.generate(self.root, True)

    def test_verification_covers_all_outputs_and_asset_changes(self):
        outputs, _ = media.generate(self.root, True)
        for path, text in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        media.verify(outputs)
        for path, text in outputs.items():
            path.write_text(text + "stale", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "stale generated media file"):
                media.verify(outputs)
            path.write_text(text, encoding="utf-8", newline="\n")
        asset = self.root / "ps3_assets" / media.ASSETS[0][1]
        changed = bytearray(asset.read_bytes())
        changed[-1] ^= 1
        asset.write_bytes(changed)
        updated, _ = media.generate(self.root, True)
        with self.assertRaisesRegex(SystemExit, "embedded_media_manifest.json"):
            media.verify(updated)

    def test_installer_modes_and_mismatched_link_guard(self):
        compiler = shutil.which("g++") or shutil.which("clang++")
        self.assertIsNotNone(compiler, "g++/clang++ is required; run this test in WSL if needed")
        source = (ROOT / "src/source/shellui/src/zt_xmb_media.cpp").read_text(encoding="utf-8")
        start = source.index("void zt_xmb_media_install() {")
        installer = source[start:source.index("\n}\n", start) + 3]
        start = source.index("#if ZT_XMB_EMBED_LEGACY_WAVES")
        declarations = source[start:source.index("#endif", start) + len("#endif")]
        names = [name for _, name in media.ASSETS if name.endswith(".mp4")]
        prefix = r'''
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include "zt_xmb_media_config.hpp"
int directory_queries = 0, mkdir_calls = 0;
std::vector<std::string> installed;
std::string zt_theme_dir(const char *) { ++directory_queries; return "existing-wallpapers"; }
void zt_mkdirs(const std::string &) { ++mkdir_calls; }
void zt_log(const char *, ...) {}
bool xmb_install_file(const std::string &, const char *name, const unsigned char *, const unsigned char *) {
  installed.emplace_back(name); return true;
}
extern "C" {
extern const unsigned char ZT_XMB_MEDIA_MODE_SYMBOL;
'''
        for external in (True, False):
            embedded, _, symbol, header = media.configuration(external)
            (self.root / "zt_xmb_media_config.hpp").write_text(header, encoding="utf-8")
            expected = "{" + ",".join(json.dumps(name) for name in names) + "}"
            main = ("int main() { zt_xmb_media_install(); zt_xmb_media_install(); "
                    + ("assert(installed.empty() && directory_queries == 0 && mkdir_calls == 0);" if external else
                       "const std::vector<std::string> once = " + expected + "; auto expected = once; expected.insert(expected.end(), once.begin(), once.end()); assert(installed == expected); assert(directory_queries == 2 && mkdir_calls == 2);")
                    + 'std::cout << "installer mode passed\\n"; }')
            cpp = self.root / "installer.cpp"
            cpp.write_text(prefix + declarations + "\n}\n" + installer + main, encoding="utf-8")
            # Link-only symbol stubs; no media is fabricated or written by this host test.
            definitions = ""
            if not external:
                for key, _ in media.ASSETS:
                    if key.startswith("wave_"):
                        definitions += f'extern const unsigned char zt_xmb_{key}_start[] = {{1}}, zt_xmb_{key}_end[] = {{1}};\n'
            assets = self.root / "symbols.cpp"
            exe = self.root / "installer"
            for mismatch in (False, True):
                actual_symbol = symbol + "_wrong" if mismatch else symbol
                assets.write_text('extern "C" {\n' + definitions + f'extern const unsigned char {actual_symbol} = {embedded};\n}}\n', encoding="utf-8")
                built = subprocess.run([compiler, "-std=c++17", str(cpp), str(assets), "-o", str(exe)], capture_output=True, text=True)
                if mismatch:
                    self.assertNotEqual(built.returncode, 0)
                    self.assertIn(symbol, built.stderr)
                else:
                    self.assertEqual(built.returncode, 0, built.stderr)
                    ran = subprocess.run([str(exe)], capture_output=True, text=True)
                    self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
