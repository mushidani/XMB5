"""Execute the production GUI visibility functions against fake GUI objects.

No console, native module, hook setup, or injection code is executed. The
message branches and GUI functions are extracted unchanged from production.
Needs a C++17 compiler; Windows can use the existing WSL g++ installation.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src/source/shellui/src/homeui_js_inject.cpp"


def function(source, signature):
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]


PRELUDE = r'''
#include <atomic>
#include <cassert>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>
struct MonoObject {
  MonoObject *line = nullptr, *area = nullptr;
  bool visible = true, fail = false;
};
struct Widget {
  MonoObject line, area, object;
  Widget() { object.line = &line; object.area = &area; }
  bool shown() const { return line.visible && area.visible; }
  bool hidden() const { return !line.visible && !area.visible; }
};
std::vector<MonoObject *> widgets;
std::vector<std::string> logs;
int g_focus_hidden = -1, g_xmb_hiding = -1;
bool g_theme_hides_focus = false, g_qr_hides_focus = false;
bool g_xmb_focus = true, g_xmb_shown = true;
MonoObject *g_home_widget = nullptr, *g_bind_texture[2] = {nullptr, nullptr};
float g_bind_thickness = -1, g_bind_offset = 0, g_bind_shift = 0;
std::atomic<bool> g_xmb_learn{false};
std::atomic<long> g_focus_moved_ms{0};
int home = -1;
MonoObject *field_object(MonoObject *w, const char *name) {
  if (!w) return nullptr;
  return std::strcmp(name, "lineFocusElement") == 0 ? w->line : w->area;
}
MonoObject *call(MonoObject *el, const char *name, int, void **args,
                 const char *, bool *ok = nullptr) {
  if (ok) *ok = false;
  if (!el || el->fail) return nullptr;
  if (std::strcmp(name, "set_Visible") == 0) {
    el->visible = *static_cast<bool *>(args[0]);
    if (ok) *ok = true;
  }
  return nullptr;
}
void *mono_object_unbox(MonoObject *) { return nullptr; }
std::vector<MonoObject *> focus_widgets() { return widgets; }
void zt_log(const char *format, ...) {
  char text[512]; va_list args; va_start(args, format);
  std::vsnprintf(text, sizeof(text), format, args); va_end(args);
  logs.emplace_back(text);
}
long zt_now_ms() { return 123; }
void zt_focus_learn_home() {}
void learn_home_widget() {}
int zt_focus_on_home() { return home; }
double theme_value(const std::string &script, const char *key, int) {
  return script.find(std::strcmp(key, "hideFocus") == 0 ? 'H' : 'X') != std::string::npos;
}
'''

CASES = r'''
void reset() {
  widgets.clear(); logs.clear(); g_focus_hidden = -1; g_xmb_hiding = -1;
  g_theme_hides_focus = g_qr_hides_focus = false;
  g_xmb_focus = g_xmb_shown = true; g_home_widget = nullptr;
  g_xmb_learn = false; home = -1;
}
int main() {
  int passed = 0;
  // No focus_xmb_tick is called in the first ten scenarios.
  reset(); Widget a; widgets = {&a.object};
  message("THEME-XMBFOCUS 1"); assert(a.hidden());
  assert(logs.back().find("2 successful set_Visible calls, 1 widgets") != std::string::npos);
  message("THEME-XMBFOCUS 0"); assert(a.shown()); ++passed;

  reset(); widgets = {&a.object}; g_home_widget = &a.object;
  message("THEME-XMBFOCUS 1"); g_xmb_focus = false;
  message("THEME-XMBFOCUS 0"); assert(a.shown()); ++passed;

  reset(); message("THEME-XMBFOCUS 1");
  assert(logs.back().find("0 successful set_Visible calls, 0 widgets") != std::string::npos);
  Widget late; widgets = {&late.object}; message("THEME-XMBHOME");
  assert(late.hidden()); ++passed;

  Widget replacement; widgets = {&replacement.object}; message("THEME-XMBHOME");
  assert(replacement.hidden()); ++passed;

  reset(); message("THEME-XMBFOCUS 1"); Widget bound;
  theme_widget(&bound.object); assert(bound.hidden()); ++passed;

  reset(); widgets = {&a.object}; message("THEME-QRFOCUS 1");
  message("THEME-XMBFOCUS 1"); message("THEME-XMBFOCUS 0");
  assert(a.hidden()); message("THEME-QRFOCUS 0"); assert(a.shown()); ++passed;

  reset(); widgets = {&a.object}; message("THEME-XMBFOCUS 1");
  message("THEME-QRFOCUS 1"); message("THEME-QRFOCUS 0");
  assert(a.hidden()); message("THEME-XMBFOCUS 0"); assert(a.shown()); ++passed;

  reset(); widgets = {&a.object}; preferences("HX");
  message("THEME-XMBFOCUS 1"); message("THEME-QRFOCUS 1");
  message("THEME-XMBFOCUS 0"); message("THEME-QRFOCUS 0");
  assert(a.hidden()); preferences(""); assert(a.shown()); ++passed;

  reset(); widgets = {&a.object}; message("THEME-XMBFOCUS 1");
  preferences("X"); assert(a.hidden()); preferences(""); assert(a.shown());
  message("THEME-QRFOCUS 1"); preferences(""); assert(a.hidden());
  message("THEME-QRFOCUS 0"); assert(a.shown()); ++passed;

  reset(); Widget partial; partial.object.area = nullptr; partial.line.fail = true;
  widgets = {&partial.object}; message("THEME-XMBFOCUS 1");
  assert(partial.line.visible);
  assert(logs.back().find("0 successful set_Visible calls, 1 widgets") != std::string::npos);
  partial.line.fail = false; message("THEME-XMBHOME"); assert(!partial.line.visible);
  assert(logs.back().find("1 successful set_Visible calls, 1 widgets") != std::string::npos);
  ++passed;

  reset(); widgets = {&a.object}; message("THEME-XMBFOCUS 1");
  message("THEME-QRFOCUS 1"); home = 0;
  for (int i = 0; i < 6; ++i) focus_xmb_tick();
  assert(a.hidden()); message("THEME-QRFOCUS 0"); assert(a.shown()); ++passed;

  reset(); widgets = {&a.object}; message("THEME-XMBFOCUS 0");
  message("THEME-XMBHOME"); assert(a.shown());
  assert(g_focus_moved_ms == 123); ++passed;
  std::cout << passed << " GUI visibility scenarios passed\n";
}
'''


def harness(source):
    signatures = [
        "int focus_hidden_reason()", "int focus_widget_visibility(",
        "void theme_widget(", "void focus_apply_visibility(",
        "void focus_hide_for_qr(", "void focus_xmb_shown(",
        "void focus_xmb_context()", "void focus_xmb_tick()",
    ]
    functions = "\n\n".join(function(source, name) for name in signatures)
    start = source.index('    if (text.rfind("THEME-QRFOCUS ", 0) == 0)')
    end = source.index('    /* Options menu > ZhiThemes > Tools:', start)
    messages = "void message(const std::string &text) {\n" + source[start:end] + "\n}"
    start = source.index('  const bool hide = theme_value(script, "hideFocus", 0) != 0;')
    end = source.index('  const bool line_on', start)
    prefs = source[start:end]
    start = source.index('  if (focus_hidden_reason() == 1 ||')
    end = source.index('  set_animation_speed(', start)
    prefs += '  const double thickness = 0;\n' + source[start:end]
    return PRELUDE + functions + messages + "\nvoid preferences(const std::string &script) {\n" + prefs + "\n}\n" + CASES


def run(source, output, name):
    cpp = output / (name + ".cpp")
    exe = output / (name + (".exe" if os.name == "nt" and shutil.which("g++") else ""))
    cpp.write_text(harness(source), encoding="utf-8")
    compiler = shutil.which("g++") or shutil.which("clang++")
    if compiler:
        compile_cmd = [compiler, "-std=c++17", "-Wall", "-Wextra", str(cpp), "-o", str(exe)]
        run_cmd = [str(exe)]
    elif os.name == "nt" and shutil.which("wsl.exe"):
        def wsl_path(path):
            return subprocess.check_output(["wsl.exe", "--exec", "wslpath", "-a", str(path)], text=True).strip()
        compile_cmd = ["wsl.exe", "--exec", "g++", "-std=c++17", "-Wall", "-Wextra", wsl_path(cpp), "-o", wsl_path(exe)]
        run_cmd = ["wsl.exe", "--exec", str(wsl_path(exe))]
    else:
        raise RuntimeError("C++17 compiler required (native g++/clang++, or WSL g++)")
    subprocess.run(compile_cmd, check=True, capture_output=True, text=True)
    return subprocess.run(run_cmd, capture_output=True, text=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "work/focus-visibility-host")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    result = run(source, output, "production")
    if result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    mutations = {
        "missing_immediate_apply": ('  focus_apply_visibility("XMB request");', '  /* missing immediate apply */'),
        "lost_qr_reason": ('g_theme_hides_focus || g_qr_hides_focus ||', 'g_theme_hides_focus || false ||'),
        "stale_shown_state": ('  g_xmb_shown = on;', '  if (on) g_xmb_shown = true;'),
    }
    for name, (old, new) in mutations.items():
        assert source.count(old) == 1, name
        mutant = run(source.replace(old, new), output, name)
        assert mutant.returncode != 0, f"Mutation was not detected: {name}"
    report = {
        "source": str(SOURCE), "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "scenarios_passed": 12, "negative_mutations_rejected": list(mutations),
        "scope": "Exact production GUI functions and message branches, fake GUI objects; no console or native module executed",
        "result": "PASS", "output": result.stdout.strip(),
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
