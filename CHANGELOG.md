# Changelog

## 2026-12-11
- Feeds: new `devlog` format (seq, logtime, level, event + every key=value as a field).
- Feeds: each pipe line is also appended as JSON Lines to `feeds/<pipe>.jsonl` (`occore/feeds.py`), with a per-pipe "feed:" format menu in every pipe window (raw / json / sshd / off, remembered in `feeds.json`). For LogWindowViewer; the pipe stays the only live input. Each feed rotates at 5 MiB (one `.jsonl.1` backup kept).

## 2026-12-06
- Tray icon fixed on X11: pystray's xorg backend never selected mouse events and has no menu. Patched subclass in `occore/tray.py` adds the button-press mask; left click shows and focuses the control window, right click opens a Tk menu (Show / focus, Hide to tray, Quit). Tested with synthetic clicks only.

## 2026-11-06
- Docked grid: dragging the centre crossing of the row and column dividers now resizes all four panes at once (`occore/dock.py`); cursor becomes a four-way arrow there; position saved in `state.json`.

## 2026-10-13
- One taskbar entry: all windows are transient children of the control window (skip taskbar/pager). Optional system-tray icon (`occore/tray.py`, pystray): minimize or "Hide to tray" hides everything, click the icon to restore, menu has Show/hide and Quit.
- Windows now remember their virtual desktop (X11, via xprop/xwininfo/wmctrl; skipped if unavailable) and are moved back to it on start.
- Renamed the default fifth pipe `echo` -> `epsilon` (avoids clashing with the shell builtin). User guide: added remote-output (SSH pull) section.
- User guide: documented the docked grid and `setup-access.sh`. Commits now use the GitHub noreply address.
- First four pipes (alpha..delta) now snap into one resizable 2x2 grid window (`occore/dock.py`); column dividers move together, row/column ratios saved in `state.json`. Further pipes stay floating windows.
- Added `setup-access.sh`: menu to make the pipes reachable from anywhere (~/oc symlink, $OC variable, per-pipe shell functions, per-directory symlinks, SSH / socat instructions); can reload ~/.bashrc when sourced.

## 2026-10-12 (docs)
- Added `USERGUIDE.html`: self-contained user's guide covering pipes, seen/new text, memory survey, root helper, I/O capture, config, troubleshooting, glossary.

## 2026-10-12 (step 4)
- I/O tab in the Memory window. Stage A: per-second deltas of interrupt / disk / network counters (`memsurvey/iocapture.py`), optionally mirrored to a pipe window.
- Stage B (root): mmiotrace via helper ops `mmio_start/poll/stop` (writes only tracefs `current_tracer`/`tracing_on`, always restores `nop`, refuses if another tracer is active); trace lines decoded and annotated with the owning PCI device/BAR.

## 2026-10-12 (step 3)
- Privileged read-only helper (`memsurvey/helper.py`, launched via pkexec by `memsurvey/elevate.py`) with a fixed op whitelist over JSON lines; Elevate / Drop root button in the Memory window.
- Elevated mode re-reads all tabs as root; new Privileged tab: /proc/kcore virtual map, vmallocinfo, kallsyms search, process memory hexdump, pagemap virtual->physical, /dev/mem hexdump.

## 2026-10-12
- Initial version: multi-window Tk GUI with 5 named pipes (`pipes/alpha`..`echo` (renamed `epsilon` 2026-10-13), plain POSIX FIFOs), window geometry/visibility/pane-ratio persistence (`state.json`), seen/new text coloring with divider.
- Memory survey window (unprivileged, read-only): summary + access report, physical map (e820, buddyinfo, memory blocks), kernel symbols/modules, per-process address-space categories and PID inspector, PCI/ioports/interrupts hardware view; any tab can be sent to a pipe window.
- Deferred: offline file logging, privileged (root) helper, I/O capture.
