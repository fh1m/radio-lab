from __future__ import annotations

import curses
import time
from pathlib import Path
from queue import Empty, Queue
from threading import Event

import numpy as np

from .allocations import label_at, nearby
from .device import CaptureWorker
from .formatting import frequency, rate, signed_db
from .models import AnalyzerState, DeviceConfig, Frame


def _draw_text(stdscr, y: int, x: int, text: str, width: int, attr: int = 0) -> None:
    if y < 0 or x < 0:
        return
    try:
        stdscr.addnstr(y, x, text.ljust(width)[:width], width, attr)
    except curses.error:
        pass


def _plot(values: list[float], width: int, height: int, low: float = -80, high: float = 0) -> list[str]:
    if not values or width <= 0 or height <= 0:
        return [" " * max(width, 0)] * max(height, 0)
    data = np.asarray(values, dtype=np.float32)
    indexes = np.linspace(0, len(data) - 1, width).astype(int)
    data = np.clip(data[indexes], low, high)
    levels = " ▁▂▃▄▅▆▇█"
    rows = [[" "] * width for _ in range(height)]
    for x, value in enumerate(data):
        scaled = (float(value) - low) / max(high - low, 1e-9)
        y = min(height - 1, max(0, height - 1 - int(scaled * height)))
        rows[y][x] = levels[-1]
    return ["".join(row) for row in rows]


def _waterfall(values: list[list[float]], width: int, height: int) -> list[str]:
    if not values:
        return [" " * max(width, 0)] * max(height, 0)
    chars = " .:-=+*#%@"
    rows: list[str] = []
    for row in values[-height:]:
        data = np.asarray(row, dtype=np.float32)
        indexes = np.linspace(0, len(data) - 1, width).astype(int)
        data = np.clip(data[indexes], -80, 0)
        scaled = ((data + 80) / 80 * (len(chars) - 1)).astype(int)
        rows.append("".join(chars[int(item)] for item in scaled))
    return [" " * width] * (height - len(rows)) + rows


def _render(stdscr, state: AnalyzerState, region: str) -> None:
    height, width = stdscr.getmaxyx()
    stdscr.erase()
    if height < 20 or width < 80:
        _draw_text(stdscr, 0, 0, "rtl-rnd-analyzer needs at least 80x20 terminal cells", width)
        stdscr.refresh()
        return
    frame = state.last_frame
    title = " RTL-RND ANALYZER  |  receive-only  |  q:quit  ?:help "
    _draw_text(stdscr, 0, 0, title, width, curses.A_BOLD | curses.color_pair(2))
    if frame is None:
        _draw_text(stdscr, 2, 2, "Waiting for replay/live frames...", width - 4)
        stdscr.refresh()
        return
    left = width // 2
    top_height = max(7, (height - 8) // 2)
    spectrum = _plot(frame.power_dbfs, left - 4, top_height - 2)
    waterfall = _waterfall(state.waterfall, left - 4, top_height - 2)
    _draw_text(stdscr, 1, 1, " SPECTRUM  [live power] ", left - 2, curses.A_BOLD)
    for index, row in enumerate(spectrum):
        _draw_text(stdscr, 2 + index, 2, row, left - 4, curses.color_pair(3))
    _draw_text(stdscr, 1, left + 1, " WATERFALL  [newest at bottom] ", left - 2, curses.A_BOLD)
    for index, row in enumerate(waterfall):
        _draw_text(stdscr, 2 + index, left + 2, row, left - 4, curses.color_pair(4))
    base = 2 + top_height
    _draw_text(stdscr, base, 1, " DEVICE / SIGNAL METRICS ", width - 2, curses.A_BOLD)
    metrics = frame.metrics
    info = [
        f"center {frequency(frame.center_hz)}  span {rate(frame.sample_rate)}  mode {state.mode}",
        f"RMS {metrics.rms:.3f}  noise {signed_db(metrics.noise_floor_dbfs)}  DC {metrics.dc_fraction:.4f}",
        f"I/Q {metrics.iq_balance:.3f}  clip {metrics.clipping_fraction * 100:.3f}%  proc {metrics.process_ms:.2f} ms",
        f"input {rate(metrics.input_rate)}  dropped {metrics.dropped_blocks}  queue {metrics.queue_depth}",
    ]
    for index, line in enumerate(info):
        _draw_text(stdscr, base + 1 + index, 2, line, width - 4)
    labels = ", ".join(item.name for item in nearby(frame.center_hz, frame.sample_rate, region))
    _draw_text(stdscr, base + 5, 2, f"allocation context: {labels or 'none in local table'}", width - 4)
    peak_index = int(np.argmax(frame.power_dbfs))
    peak_hz = frame.frequencies_hz[peak_index]
    _draw_text(
        stdscr,
        base + 6,
        2,
        f"strongest bin: {frequency(peak_hz)}  ({label_at(peak_hz, region)})",
        width - 4,
    )
    event_line = " | ".join(state.events[-2:]) if state.events else "ready"
    _draw_text(stdscr, height - 2, 1, f"events: {event_line}", width - 2, curses.color_pair(5))
    _draw_text(stdscr, height - 1, 1, "keys: q quit | p pause | h peak hold | +/- gain | arrows tune | r record later | ? help", width - 2)
    if state.show_help:
        box_width = min(width - 6, 72)
        box_height = min(height - 6, 12)
        top = max(2, (height - box_height) // 2)
        left_box = max(2, (width - box_width) // 2)
        for row in range(box_height):
            _draw_text(stdscr, top + row, left_box, " " * box_width, box_width, curses.color_pair(2))
        help_lines = [
            "RTL-RND ANALYZER HELP",
            "q/Esc quit    p pause    ? close help",
            "h toggles peak-hold state (display integration pending)",
            "Live values are relative dBFS-like power, not calibrated dBm.",
            "Labels indicate allocation context, not decoded identity.",
            "Capture/replay must be explicit and receive-only.",
        ]
        for row, line in enumerate(help_lines[:box_height]):
            _draw_text(stdscr, top + row, left_box + 1, line, box_width - 2, curses.A_BOLD if row == 0 else 0)
    stdscr.refresh()


def run(
    stdscr,
    live: bool,
    capture_path: str | None = None,
    record_path: str | None = None,
    region: str = "generic",
) -> None:
    curses.curs_set(0)
    stdscr.nodelay(True)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(2, curses.COLOR_CYAN, -1)
    curses.init_pair(3, curses.COLOR_GREEN, -1)
    curses.init_pair(4, curses.COLOR_BLUE, -1)
    curses.init_pair(5, curses.COLOR_YELLOW, -1)
    state = AnalyzerState(mode="live" if live else "replay")
    frames: Queue[Frame] = Queue(maxsize=3)
    stop = Event()
    worker = None
    replay_samples = None
    replay_offset = 0
    if live:
        worker = CaptureWorker(
            state.config,
            frames,
            stop,
            record_path=Path(record_path) if record_path else None,
        )
        try:
            worker.start()
            state.add_event("target verified; live capture started")
        except Exception as exc:
            state.add_event(f"capture refused: {exc}")
    else:
        from .dsp import iq_from_bytes, process_block
        path = Path(capture_path or "data/raw/initial-100mhz.i8")
        raw = path.read_bytes()
        state.add_event(f"replay: {path.name}")
        replay_samples = iq_from_bytes(raw)
    try:
        last_render = 0.0
        while True:
            key = stdscr.getch()
            if key in (ord("q"), 27):
                break
            if key == ord("p"):
                state.paused = not state.paused
            elif key == ord("h"):
                state.show_peak_hold = not state.show_peak_hold
            elif key == ord("?"):
                state.show_help = not state.show_help
            if not state.paused:
                if not live and frames.empty() and replay_samples is not None:
                    if replay_offset + state.config.block_samples <= len(replay_samples):
                        frames.put(
                            process_block(
                                replay_samples[
                                    replay_offset : replay_offset + state.config.block_samples
                                ],
                                state.config,
                            )
                        )
                        replay_offset += state.config.block_samples
                    else:
                        replay_offset = 0
                try:
                    frame = frames.get_nowait()
                    frame.metrics.queue_depth = frames.qsize()
                    frame.metrics.frame_age_ms = 0.0
                    state.last_frame = frame
                    state.waterfall.append(frame.power_dbfs)
                    del state.waterfall[:-max(5, stdscr.getmaxyx()[0] // 3)]
                    if not state.average:
                        state.average = frame.power_dbfs.copy()
                        state.peak = frame.power_dbfs.copy()
                    else:
                        state.average = (0.9 * np.asarray(state.average) + 0.1 * np.asarray(frame.power_dbfs)).tolist()
                        state.peak = np.maximum(state.peak, frame.power_dbfs).tolist()
                except Empty:
                    pass
            now = time.monotonic()
            if now - last_render >= 1 / 30:
                _render(stdscr, state, region)
                last_render = now
            time.sleep(0.001)
    finally:
        stop.set()
        if worker:
            worker.join(2)
