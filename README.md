<h1 align="center">columba</h1>
<p align="center">
  A homing pigeon's brain, mapped into three files.<br>
  <em>FlyWire counted every synapse in a fly. Nobody has done that for a pigeon.<br>
  This is the atlas you can actually run.</em>
</p>

<p align="center">
  <img alt="species" src="https://img.shields.io/badge/species-Columba_livia-5c6b3a">
  <img alt="python" src="https://img.shields.io/badge/python-3.9%2B-2f4a3c">
  <img alt="dependencies" src="https://img.shields.io/badge/dependencies-none-8a8f7a">
  <img alt="scale" src="https://img.shields.io/badge/scale-310_million_neurons-a65d3f">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-cfcabb">
</p>

<p align="center"><code>python columba.py bench</code></p>

---

A rock dove packs about **310 million neurons** into a **2.1 gram** brain. Release one far from the loft and it leaves on a bearing: an odor map says where home is, a sun compass turns that into a direction to fly, and a known landscape can override both.

`columba` is that circuit. Nineteen regions, sixteen pathways, and a ring of thirty-six heading populations you can lesion, clock-shift, and fly under overcast. The anatomy is literature. The dynamics are a model, and the model is labeled as one.

> **Not a connectome.** There is no public electron-microscopy volume of a pigeon brain. FlyWire's adult fly brain is on the order of 1.4×10⁵ neurons with reconstructed synapses. A pigeon has roughly two thousand times as many neurons, and most of them have never been counted inside a named nucleus. Empty cells in [`atlas.json`](atlas.json) are empty on purpose.

## The repository

```
columba/
├── README.md      what this is, and what it refuses to invent
├── atlas.json     regions, pathways, neuron counts, model gains
└── columba.py     the virtual bird (Python standard library only)
```

Nothing else. No package, no weights file, no network.

## What a release is

Kramer’s map-and-compass, as a population vector.

```
 odor ratios ─▶ piriform ──────── rotate by the compass ─────┐
                                                               ├─▶  NCL  ─▶  arcopallium  ─▶  heading
 known landscape ─▶ hippocampus ── rotate a little ──────────┘
                         ▲
        sun azimuth + circadian clock
        magnetic inclination, only if the sun is gone
```

1. **Map.** Piriform cortex holds a geographic bearing home, built from atmospheric odors. At a familiar site the hippocampal formation holds another, built from the landscape.
2. **Compass.** The visual Wulst compares the sun’s azimuth with the bird’s clock. Advance the clock six hours and the *readout* swings ~90° counterclockwise in the northern hemisphere. The map does not move. Under cloud, the lagena’s inclination compass stands in. A bar magnet ruins that backup and leaves a sunny bird alone.
3. **Arbiter.** Nidopallium caudolaterale weights the two maps. Arcopallium reads the winning bump as a heading.

Each population is a von Mises bump on a 10° ring. Gains, the 15°/hour rule, and which edge rotates live in `atlas.json`. Change them and the bird changes. `columba.py bench` tells you if the classic pattern still holds.

```mermaid
flowchart LR
  RET[Retina] --> TEO[Optic tectum]
  TEO --> ROT[N. rotundus]
  ROT --> ENT[Entopallium]
  RET --> OPT[OPT complex]
  OPT --> WU[Visual Wulst]
  SUN[Sun + clock] --> WU
  NOSE[Olfactory epithelium] --> OB[Olfactory bulb]
  OB --> PIR[Piriform]
  LAG[Lagena] --> VN[Vestibular nuclei]
  VN --> DTH[Dorsal thalamus]
  DTH --> WU
  DTH --> HF[Hippocampus]
  PIR --> NCL[NCL]
  HF --> NCL
  WU --> NCL
  NCL --> AR[Arcopallium]
  AR --> HDG[Vanishing bearing]
```

Solid arrows in the figure are the biological pathways in the atlas. Only the piriform → NCL, hippocampus → NCL, and NCL → arcopallium edges are integrated. The optic tectum, entopallium, mesopallium, cerebellum, and basal ganglia are documented and not stepped. A heading is not a wingbeat.

## The numbers that exist

Whole brain, rock pigeon, isotropic fractionator, n = 3. Olkowicz et al. 2016.

| | mean | spread |
|---|---:|---:|
| Brain mass | 2.095 g | ± 0.123 SD |
| Neurons | 3.10 × 10⁸ | ± 0.33 × 10⁸ SD |
| Non-neurons | 2.62 × 10⁸ | ± 0.19 × 10⁸ SD |

Pallium only, different birds. Ströckens et al. 2022. These are **neurons**, not all cells. The nidopallium’s cell count is 33.2 million; its neuron count is 20.8 million.

| Territory | Neurons |
|---|---:|
| Whole pallium | 4.01 × 10⁷ ± 0.40 × 10⁷ SEM |
| Hyperpallium, visual Wulst included | 4.68 × 10⁶ |
| Mesopallium | 1.03 × 10⁷ |
| Nidopallium, NCL included, not extra | 2.08 × 10⁷ |
| Arcopallium / amygdala complex | 8.75 × 10⁵ |

Those four subdivisions sum to 36.7 million of the 40.1 million pallial neurons. The gap is bookkeeping (hippocampal borders among it). It is not filled in with a guessed count.

Two hippocampal facts that are not a whole-formation total:

- The **triangular area alone** holds about 7.4 × 10⁵ neurons at one month of age, and reached 1.9 × 10⁶ in one fourteen-year-old bird. Meskenaite, Krackow & Lipp 2016.
- **Homing stock has nearly twice** the hippocampal neurons of feral pigeons, at higher density, without a clean volume story. Brain Structure and Function, 2025.

Do not subtract the pallial total from the whole-brain total. Different animals, different labs. What is safe to say: in a pigeon, as in other birds, most neurons are not in the pallium.

## Fly it

```bash
python columba.py bench
python columba.py release --bearing 0 --clock-shift 6
python columba.py release --bearing 40 --familiar --lesion hippocampus --clock-shift 6
python columba.py release --bearing 20 --overcast --magnets
python columba.py atlas
```

`--bearing` is the true direction home, degrees clockwise from north. `--clock-shift` is hours the internal clock was advanced. `--familiar` means the bird has seen this landscape. `--lesion` accepts `hippocampus` or `anosmia`. `--hemisphere south` flips the clock-shift sign. `--trace` prints the ring filling in. `--json` prints the heading for anything that wants to wrap the bird.

A six-hour shift, unfamiliar site, sun out:

```
┌ columba  ·  virtual release
│ site       unfamiliar release, home bears 0° (N)
│ sky        sun visible, clock shift +6 h
│ lesions    none
│
│ heading     270.0° W
│ vs home     -90.0°  counterclockwise
│ resultant  R = 0.94   (1 = one heading, 0 = a confused ring)
│ strategy   olfactory map, read by sun compass
│ arcopallium ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂▃▅▇█▇▅▃▂▁▁▁▁
│            clock-shift rotates the compass, not the map
└
```

The sparkline is the ring, left to right: north, then clockwise. That peak is west.

The bump sits in the west bin of the ring. The loft is north. That is the entire trick of the sun compass: right map, wrong north.

### The bench

`python columba.py bench` replays the dissociations the field actually argues about. This is the output the file in this repo produces:

```
release                               heading  vs home     R
unfamiliar, sun, intact                    0°      +0°  0.94  ok
unfamiliar, sun, clock +6 h              270°     -90°  0.94  ok
unfamiliar, overcast                      20°      +0°  0.94  ok
unfamiliar, overcast, magnet             157°    +137°  0.17  ok
unfamiliar, anosmic, sun                  90°     +90°  0.17  ok
unfamiliar, no hippocampus                15°      +0°  0.94  ok
familiar, sun, intact                      0°      +0°  0.94  ok
familiar, clock +6 h                     332°     -28°  0.80  ok
familiar, no hippocampus                 270°     -90°  0.94  ok
familiar, no hippocampus, anosmic         55°     +55°  0.17  ok
sunny magnet does nothing                 90°      +0°  0.94  ok
```

How to read it:

| If you… | The bird… | Because… |
|---|---|---|
| Advances the clock 6 h at a strange site | Leaves 90° counterclockwise | Schmidt-Koenig. Compass error, map intact. |
| Waits for cloud | Still leaves on the home bearing | Keeton. Inclination compass replaces the sun. |
| Adds a bar magnet under cloud | Scatters, R = 0.17 | The backup compass is the one magnets break. |
| Adds a bar magnet in sun | Ignores it | Same paper. The sun is enough. |
| Cuts smell at a strange site | Has no map | Papi, Wallraff, Gagliardo. |
| Removes the hippocampus at a strange site | Homes anyway | Bingman. The odor map does not live there. |
| Removes the hippocampus on a known route, clock shifted | Swings the full 90° | Landmarks were doing the piloting. Odor map comes back, and it uses the sun. |
| Removes hippocampus and smell on a known route | Is lost | Both maps are gone. |
| Knows the landscape, clock shifted 6 h | Deflects only ~28° | Familiar birds pilot. A fraction of the shift leaks through. |

The 28° is not a fitted vanishing bearing from a particular release site. It falls out of the two gains in the atlas (`landmark` 1.0, `olfactory` 0.28 on familiar sites) and a pilot fraction of 0.15 on the clock rotation. Edit those numbers. Re-run the bench. The familiar clock-shift row is required to land strictly between a small deflection and half of 90°, same sign as the full shift.

R is the length of the population vector. Near 1, the ring agrees. Near 0, it does not have a heading, and the printed angle is a low, deterministic noise bump so the demo doesn’t flicker. It is not a preferred compass direction. The seed is the release, not the clock on the wall.

## What is real, and what is a knob

| Real, and cited in the atlas | A modeling choice |
|---|---|
| Neuron counts where a mean is filled in | 36 bins, von Mises κ = 8 |
| Tectofugal vision dominates; thalamofugal vision carries the sun | Compass rotation applied when the map enters NCL |
| Olfactory map for unfamiliar sites | Exact familiar-site gains |
| Hippocampus for familiar landmarks, not for the odor map | 15% of the clock-shift leaks into piloting |
| ~15° per hour of clock-shift, counterclockwise in the north | One ring for both hemispheres |
| Inclination compass, used when the sun is hidden | Magnetic input does not also rewrite the map |
| Lagena → vestibular nuclei → dorsal thalamus → hippocampus and Wulst | Cerebellum, tectum, and basal ganglia are not integrated |
| Beak iron-rich cells are macrophages, not a compass | No left/right olfactory asymmetry, though the bird has one |

Things this atlas will not grow just to look complete:

- **Cluster N.** Night-migratory songbirds. A homing pigeon is not navigating by starlight with that circuit.
- **A trigeminal magnetite compass.** The cells that were supposed to be the sensors did not survive Treiber et al. 2012.
- **Synapse counts, transmitters, conduction delays.** Unknown at this resolution. Inventing them would make the file look like FlyWire and be false.
- **310 million compartments.** The ring is a population code. Each bin stands in for a heading preference shared by many cells, not for one reconstructed neuron.

## Regions the simulator actually steps

| Population | Stands in for | Writes |
|---|---|---|
| Piriform | Olfactory map | A geographic bearing, if the nose works |
| Hippocampus | Familiar landscape | The same bearing, only if the site is known and the formation is intact |
| NCL | Cue competition | The weighted sum |
| Arcopallium | Pallial motor output | The heading you see |

The visual Wulst and the lagena path are in the atlas as the compass, and they show up as the rotation applied to those bumps rather than as a third activity vector. `python columba.py atlas` prints every region, with a mark on the ones that carry activity.

## Putting it on GitHub

These three files are the whole project. Create an empty repository, add them at the root, and the README above is the front page. No build step, no `requirements.txt`. The bench is the test suite:

```bash
python columba.py bench
```

It exits 0 when the dissociations hold and 1 when an edit breaks them.

## References

The short list. Identifiers inside `atlas.json` point back here.

- Olkowicz S, Kocourek M, Lučan RK, Porteš M, Fitch WT, Herculano-Houzel S, Němec P. Birds have primate-like numbers of neurons in the forebrain. *PNAS*, 2016. [10.1073/pnas.1517131113](https://doi.org/10.1073/pnas.1517131113)
- Ströckens F, Neves K, Kirchem S, Schwab C, Herculano-Houzel S, Güntürkün O. High associative neuron numbers could drive cognitive performance in corvid species. *J Comp Neurol*, 2022. [10.1002/cne.25298](https://doi.org/10.1002/cne.25298)
- Meskenaite V, Krackow S, Lipp HP. Age-dependent neurogenesis and neuron numbers within the olfactory bulb and hippocampus of homing pigeons. *Front Behav Neurosci*, 2016. [10.3389/fnbeh.2016.00126](https://doi.org/10.3389/fnbeh.2016.00126)
- Quantitative anatomy of the hippocampal formation in homing pigeons and other pigeon breeds. *Brain Struct Funct*, 2025. [10.1007/s00429-024-02882-5](https://doi.org/10.1007/s00429-024-02882-5)
- Kramer G. Map and compass. 1953.
- Schmidt-Koenig K. Clock-shift and the sun compass. 1961.
- Keeton WT. Magnets interfere with pigeon homing. *PNAS*, 1971.
- Wiltschko W, Wiltschko R. The avian inclination compass.
- Wu LQ, Dickman JD. Magnetoreception in an avian brain in part mediated by inner ear lagena. *Science*, 2011.
- Treiber CD et al. Iron-rich cells in the upper beak are macrophages, not magnetoreceptors. *Nature*, 2012.
- Papi F; Wallraff HG; Gagliardo A. The olfactory map.
- Bingman VP, Gagliardo A, and colleagues. Hippocampus and familiar landmarks.

## License

MIT. Copyright (c) 2026 columba contributors.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
