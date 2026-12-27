#!/usr/bin/env python3
"""Columba — a reduced, runnable brain for a virtual homing pigeon.

The atlas (atlas.json) is the anatomy. This file is the physiology we are
willing to stand behind at that resolution: a ring of heading-tuned units,
two maps, one compass, and an arbiter. It is not a synapse-level connectome.
Three hundred ten million neurons are not integrated. Each unit stands in
for a population.

    python columba.py bench
    python columba.py release --bearing 0 --clock-shift 6
    python columba.py release --bearing 40 --familiar --lesion hippocampus
    python columba.py atlas
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

ATLAS_PATH = Path(__file__).with_name("atlas.json")

CARDS = (
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
)
BARS = "▁▂▃▄▅▆▇█"


@dataclass
class World:
    bearing: float = 0.0
    familiar: bool = False
    sky: str = "sun"          # sun | overcast
    clock_shift_h: float = 0.0
    hemisphere: str = "north"
    lesions: tuple[str, ...] = ()
    magnets: bool = False
    seed: str = "loft"

    def lesioned(self, *ids: str) -> bool:
        have = {x.lower() for x in self.lesions}
        return any(i.lower() in have for i in ids)


@dataclass
class Heading:
    degrees: float | None
    resultant: float
    activity: list[float]
    strategy: str
    error_deg: float | None
    notes: list[str] = field(default_factory=list)


def load_atlas(path: Path = ATLAS_PATH) -> dict:
    with path.open(encoding="utf-8") as fh:
        atlas = json.load(fh)
    ids = {r["id"] for r in atlas["regions"]}
    for edge in atlas["model"]["edges"]:
        for end in ("pre", "post"):
            if edge[end] not in ids:
                raise SystemExit(f"atlas edge {edge['pre']}→{edge['post']} cites unknown region {edge[end]}")
    for path_ in atlas["pathways"]:
        for end in ("pre", "post"):
            if path_[end] not in ids:
                raise SystemExit(f"pathway {path_['id']} cites unknown region {path_[end]}")
    return atlas


def wrap(deg: float) -> float:
    return deg % 360.0


def signed_delta(a: float, b: float) -> float:
    """Smallest signed angle from b to a, in degrees, clockwise positive."""
    return (a - b + 180.0) % 360.0 - 180.0


def cardinal(deg: float) -> str:
    return CARDS[int((wrap(deg) + 11.25) // 22.5) % 16]


def von_mises(center_deg: float, kappa: float, bins: int) -> list[float]:
    out = []
    for i in range(bins):
        th = 2.0 * math.pi * i / bins
        mu = math.radians(center_deg)
        out.append(math.exp(kappa * math.cos(th - mu)))
    scale = sum(out) or 1.0
    return [v / scale for v in out]


def unit_noise(seed: str, bins: int, kappa: float) -> list[float]:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    center = (int(digest[:8], 16) % 10000) / 10000.0 * 360.0
    return von_mises(center, kappa, bins)


def population_vector(activity: list[float]) -> tuple[float | None, float]:
    bins = len(activity)
    total = sum(activity)
    if total <= 1e-12:
        return None, 0.0
    sx = sy = 0.0
    for i, a in enumerate(activity):
        th = 2.0 * math.pi * i / bins
        sx += a * math.cos(th)
        sy += a * math.sin(th)
    resultant = math.hypot(sx, sy) / total
    heading = wrap(math.degrees(math.atan2(sy, sx)))
    return heading, resultant


def compass_error(world: World, atlas: dict) -> tuple[float, str]:
    """Degrees to rotate a geographic bearing into a flight heading.

    Northern hemisphere, clock advanced: counterclockwise, matching
    Schmidt-Koenig. The sun is the compass. The magnetic sense stands in
    only when the sun is hidden, and attached magnets break that backup
    (Keeton) without touching a sunny release.
    """
    model = atlas["model"]
    per_hour = float(model["sun_degrees_per_hour"])
    sign = int(model["clock_advance_sign_northern"])
    if world.hemisphere.lower().startswith("s"):
        sign = -sign
    if world.sky == "sun":
        delta = sign * per_hour * world.clock_shift_h
        return delta, "sun"
    if world.magnets:
        return 0.0, "magnetic-disrupted"
    return 0.0, "magnetic"


def cue_gains(world: World, atlas: dict) -> dict[str, float]:
    """NCL weights. A dead landmark pathway lets the olfactory map take the release."""
    key = "familiar" if world.familiar else "unfamiliar"
    gains = {k: float(v) for k, v in atlas["model"]["gains"][key].items()}
    smell_cut = world.lesioned("olfactory", "olfactory_bulb", "olfactory_piriform", "anosmia")
    place_cut = world.lesioned("hippocampus", "hippocampal_formation", "hf")
    if smell_cut:
        gains["olfactory"] = 0.0
    if place_cut or not world.familiar:
        gains["landmark"] = 0.0
    if gains["landmark"] <= 0.0 and not smell_cut and world.familiar:
        gains["olfactory"] = max(gains["olfactory"], 1.0)
    return gains


def assemble(world: World, atlas: dict) -> Heading:
    model = atlas["model"]
    bins = int(model["ring_bins"])
    kappa = float(model["kappa_oriented"])
    gains = cue_gains(world, atlas)
    delta, compass = compass_error(world, atlas)
    pilot = float(model["familiar_pilot_clock_fraction"])
    notes: list[str] = []

    frames = {
        "map_then_compass": delta,
        "map_then_partial_compass": delta * pilot,
        "copy": 0.0,
    }
    activity = [0.0] * bins
    used = []
    for edge in model["edges"]:
        if edge["frame"] == "copy":
            continue
        gain = gains[edge["gain_key"]]
        if gain <= 0.0:
            continue
        if compass == "magnetic-disrupted":
            gain *= float(model["magnet_disruption_gain"])
        shift = frames[edge["frame"]]
        bump = von_mises(wrap(world.bearing + shift), kappa, bins)
        for i in range(bins):
            activity[i] += gain * bump[i]
        used.append((edge["pre"], gain, shift))

    reliable = compass != "magnetic-disrupted" and any(g > 0.1 for _, g, _ in used)
    if not reliable:
        activity = unit_noise(
            f"{world.seed}|{world.bearing}|{world.sky}|{world.clock_shift_h}|{world.lesions}|{world.magnets}",
            bins,
            float(model["kappa_disoriented"]),
        )
        # Keep a ruined compass from accidentally looking oriented.
        heading, resultant = population_vector(activity)
        if heading is not None and abs(signed_delta(heading, world.bearing)) < 40:
            activity = von_mises(wrap(world.bearing + 137.0), float(model["kappa_disoriented"]), bins)
        notes.append("no reliable map, or the only compass was broken")

    heading, resultant = population_vector(activity)
    strategy = describe(gains, compass, world)
    error = None if heading is None else signed_delta(heading, world.bearing)
    if world.clock_shift_h and compass == "sun" and gains["landmark"] > gains["olfactory"]:
        notes.append("familiar landscape absorbs most of the clock-shift; the bird is piloting")
    elif world.clock_shift_h and compass == "sun" and gains["olfactory"] > 0:
        notes.append("clock-shift rotates the compass, not the map")
    return Heading(heading, resultant, activity, strategy, error, notes)


def describe(gains: dict[str, float], compass: str, world: World) -> str:
    maps = []
    if gains["olfactory"] > 0:
        maps.append("olfactory map")
    if gains["landmark"] > 0:
        maps.append("hippocampal landmarks")
    if not maps:
        return "no map — disoriented"
    if compass == "sun":
        which = "sun compass"
    elif compass == "magnetic":
        which = "magnetic inclination compass"
    else:
        return "map present, magnetic compass disrupted — disoriented"
    if world.familiar and gains["landmark"] <= 0 and gains["olfactory"] > 0:
        return f"{' + '.join(maps)}, read by {which} (landmarks unavailable, odor map restored)"
    return f"{' + '.join(maps)}, read by {which}"


def sparkline(activity: list[float], width: int = 36, peak: float | None = None) -> str:
    peak = peak if peak else (max(activity) or 1.0)
    chars = []
    bins = len(activity)
    for i in range(width):
        j = min(bins - 1, int(i * bins / width))
        level = 0 if peak <= 0 else activity[j] / peak
        chars.append(BARS[min(len(BARS) - 1, int(level * (len(BARS) - 1)))])
    return "".join(chars)


def settle(target: list[float], steps: int = 8) -> list[list[float]]:
    """Cosmetic approach onto the closed-form bump, for the trace view.

    This is not a fitted membrane time constant. The bench uses `assemble`.
    """
    state = [0.0] * len(target)
    frames = []
    for _ in range(steps):
        state = [s + 0.38 * (t - s) for s, t in zip(state, target)]
        frames.append(state)
    return frames


def fmt_deg(deg: float | None) -> str:
    if deg is None:
        return "—"
    return f"{wrap(deg):6.1f}° {cardinal(deg)}"


def fmt_err(err: float | None) -> str:
    if err is None:
        return "—"
    side = "clockwise" if err > 0.5 else "counterclockwise" if err < -0.5 else "on the home bearing"
    return f"{err:+6.1f}°  {side}"


def report(world: World, head: Heading) -> str:
    lesion = ", ".join(world.lesions) if world.lesions else "none"
    site = "familiar landscape" if world.familiar else "unfamiliar release"
    sky = "sun visible" if world.sky == "sun" else "overcast"
    magnets = ", bar magnet" if world.magnets else ""
    lines = [
        "┌ columba  ·  virtual release",
        f"│ site       {site}, home bears {wrap(world.bearing):.0f}° ({cardinal(world.bearing)})",
        f"│ sky        {sky}, clock shift {world.clock_shift_h:+.0f} h{magnets}",
        f"│ lesions    {lesion}",
        "│",
        f"│ heading    {fmt_deg(head.degrees)}",
        f"│ vs home    {fmt_err(head.error_deg)}",
        f"│ resultant  R = {head.resultant:.2f}   (1 = one heading, 0 = a confused ring)",
        f"│ strategy   {head.strategy}",
        f"│ arcopallium {sparkline(head.activity)}",
    ]
    for note in head.notes:
        lines.append(f"│            {note}")
    lines.append("└")
    return "\n".join(lines)


def parse_lesions(raw: list[str] | None) -> tuple[str, ...]:
    if not raw:
        return ()
    out = []
    for item in raw:
        out.extend(part.strip() for part in item.split(",") if part.strip())
    return tuple(out)


def world_from_args(ns: argparse.Namespace) -> World:
    sky = "overcast" if ns.overcast else "sun"
    return World(
        bearing=ns.bearing,
        familiar=ns.familiar,
        sky=sky,
        clock_shift_h=ns.clock_shift,
        hemisphere=ns.hemisphere,
        lesions=parse_lesions(ns.lesion),
        magnets=ns.magnets,
    )


def cmd_release(ns: argparse.Namespace, atlas: dict) -> int:
    world = world_from_args(ns)
    head = assemble(world, atlas)
    if ns.trace:
        print("settling onto the arcopallial heading")
        frames = settle(head.activity)
        peak = max(head.activity) or 1.0
        for i, frame in enumerate(frames, start=1):
            deg, r = population_vector(frame)
            label = "  ·  " if deg is None else f"{wrap(deg):6.1f}°"
            print(f"  t{i}  {sparkline(frame, peak=peak)}  {label}  R={r:.2f}")
        print()
    print(report(world, head))
    if ns.json:
        payload = {
            "heading_deg": None if head.degrees is None else round(wrap(head.degrees), 2),
            "error_deg": None if head.error_deg is None else round(head.error_deg, 2),
            "resultant": round(head.resultant, 3),
            "strategy": head.strategy,
        }
        print(json.dumps(payload))
    return 0


def cmd_atlas(ns: argparse.Namespace, atlas: dict) -> int:
    print(f"{atlas['atlas']} {atlas['version']}  ·  {atlas['species']['scientific']}")
    print(atlas["disclaimer"])
    print()
    brain = atlas["scale"]["whole_brain"]
    pallium = atlas["scale"]["whole_pallium"]
    print(
        f"whole brain   {brain['neurons_mean']/1e6:.0f} million neurons"
        f"  ± {brain['neurons_sd']/1e6:.0f}   ({brain['mass_g']:.2f} g)"
    )
    print(
        f"whole pallium {pallium['neurons_mean']/1e6:.1f} million neurons"
        f"  ± {pallium['neurons_sem']/1e6:.1f} SEM   ({pallium['mass_mg']:.0f} mg)"
    )
    print()
    print(f"{'region':<28} {'neurons':>14}  role")
    print("—" * 78)
    for region in atlas["regions"]:
        neurons = region.get("neurons")
        count = "—" if not neurons else f"{neurons['mean']:,}"
        role = region["role"].split(".")[0]
        if len(role) > 42:
            role = role[:41] + "…"
        mark = "●" if region.get("simulated") else "·"
        print(f"{mark} {region['name']:<26} {count:>14}  {role}")
    print()
    print("● stepped as a heading population    · documented, not stepped")
    print()
    print("pathways")
    for path_ in atlas["pathways"]:
        print(f"  {path_['pre']} → {path_['post']}   [{path_['kind']}]")
    return 0


@dataclass
class Expect:
    name: str
    world: World
    min_r: float
    max_r: float
    error: float | None  # None means "must not be oriented"
    tol: float = 8.0


def expectations(atlas: dict) -> list[Expect]:
    per = float(atlas["model"]["sun_degrees_per_hour"])
    sign = int(atlas["model"]["clock_advance_sign_northern"])
    shift = sign * per * 6.0
    return [
        Expect("unfamiliar, sun, intact", World(bearing=0), 0.8, 1.01, 0.0),
        Expect("unfamiliar, sun, clock +6 h", World(bearing=0, clock_shift_h=6), 0.8, 1.01, shift),
        Expect("unfamiliar, overcast", World(bearing=20, sky="overcast"), 0.8, 1.01, 0.0),
        Expect(
            "unfamiliar, overcast, magnet",
            World(bearing=20, sky="overcast", magnets=True),
            0.0, 0.45, None,
        ),
        Expect(
            "unfamiliar, anosmic, sun",
            World(bearing=0, lesions=("anosmia",)),
            0.0, 0.45, None,
        ),
        Expect(
            "unfamiliar, no hippocampus",
            World(bearing=15, lesions=("hippocampus",)),
            0.8, 1.01, 0.0,
        ),
        Expect(
            "familiar, sun, intact",
            World(bearing=0, familiar=True),
            0.75, 1.01, 0.0, tol=12,
        ),
        Expect(
            "familiar, clock +6 h",
            World(bearing=0, familiar=True, clock_shift_h=6),
            0.7, 1.01, None,  # partial deflection, checked below
        ),
        Expect(
            "familiar, no hippocampus",
            World(bearing=0, familiar=True, lesions=("hippocampus",), clock_shift_h=6),
            0.8, 1.01, shift,
        ),
        Expect(
            "familiar, no hippocampus, anosmic",
            World(bearing=0, familiar=True, lesions=("hippocampus", "anosmia")),
            0.0, 0.45, None,
        ),
        Expect(
            "sunny magnet does nothing",
            World(bearing=90, magnets=True),
            0.8, 1.01, 0.0,
        ),
    ]


def cmd_bench(_: argparse.Namespace, atlas: dict) -> int:
    print(f"{'release':<36} {'heading':>8} {'vs home':>8} {'R':>5}  ")
    print("—" * 72)
    failed = 0
    pilot = float(atlas["model"]["familiar_pilot_clock_fraction"])
    full = int(atlas["model"]["clock_advance_sign_northern"]) * float(atlas["model"]["sun_degrees_per_hour"]) * 6
    for exp in expectations(atlas):
        head = assemble(exp.world, atlas)
        heading = "—" if head.degrees is None else f"{wrap(head.degrees):.0f}°"
        error = "—" if head.error_deg is None else f"{head.error_deg:+.0f}°"
        ok = exp.min_r - 1e-9 <= head.resultant <= exp.max_r + 1e-9
        if exp.name == "familiar, clock +6 h":
            # Piloting: deflection strictly between the pilot fraction and half the full shift.
            if head.error_deg is None:
                ok = False
            else:
                lo = abs(full) * pilot
                hi = abs(full) * 0.55
                ok = ok and lo <= abs(head.error_deg) <= hi
                ok = ok and (head.error_deg * full) > 0
        elif exp.error is not None:
            if head.error_deg is None or abs(signed_delta(head.error_deg, exp.error)) > exp.tol:
                ok = False
        else:
            # Disoriented cases must not look like a confident homeward bird.
            if head.resultant >= 0.45:
                ok = False
        mark = "ok" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"{exp.name:<36} {heading:>8} {error:>8} {head.resultant:5.2f}  {mark}")
    print("—" * 72)
    if failed:
        print(f"{failed} release(s) missed the literature pattern.")
        return 1
    print("every release matched the map-and-compass pattern.")
    print("clock-shift rotates the sun compass. overcast hands the compass to the lagena.")
    print("anosmia blinds an unfamiliar site. hippocampus is for the landscape you already know.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="columba",
        description="Release a virtual homing pigeon. Anatomy lives in atlas.json.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    release = sub.add_parser("release", help="one bird, one vanishing bearing")
    release.add_argument("--bearing", type=float, default=0.0, help="true direction home, degrees clockwise from north")
    release.add_argument("--clock-shift", type=float, default=0.0, help="hours the internal clock was advanced")
    release.add_argument("--familiar", action="store_true", help="bird knows this landscape")
    release.add_argument("--overcast", action="store_true", help="no sun; magnetic compass is used")
    release.add_argument("--magnets", action="store_true", help="bar magnet, as in Keeton 1971")
    release.add_argument("--hemisphere", choices=("north", "south"), default="north")
    release.add_argument("--lesion", action="append", default=[], help="hippocampus, anosmia (repeatable)")
    release.add_argument("--trace", action="store_true", help="print the population settling")
    release.add_argument("--json", action="store_true")
    release.set_defaults(func=cmd_release)

    bench = sub.add_parser("bench", help="the classic homing dissociations")
    bench.set_defaults(func=cmd_bench)

    atlas = sub.add_parser("atlas", help="print the regions and pathways")
    atlas.set_defaults(func=cmd_atlas)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    ns = parser.parse_args(argv)
    atlas = load_atlas()
    return ns.func(ns, atlas)


if __name__ == "__main__":
    sys.exit(main())
