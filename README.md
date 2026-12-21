# SimSathi — COMSOL Companion Toolkit

An original Python desktop app by **Aiman Naveed** that helps with the
everyday calculations around COMSOL Multiphysics work: material values,
unit conversions, dimensionless numbers, mesh sizing, parametric sweep
planning, plotting exported results, and generating Java snippets.

> **Honest note:** SimSathi is a *companion* toolkit **for** COMSOL
> Multiphysics users. It is **not COMSOL itself**, does not run
> simulations, and is **not affiliated with, endorsed by, or produced
> by COMSOL AB**. COMSOL Multiphysics is a trademark of COMSOL AB.
> You still need your own COMSOL installation/license to build and run
> models. Material values in the app are typical room-temperature
> estimates — always verify against your COMSOL material library or a
> datasheet before final runs.

## Features

1. **Materials** — searchable built-in database (water, air, copper,
   aluminium, silicon, steel, glass, PDMS, tissues, …) with density,
   Cp, k, viscosity, permittivity and conductivity; copy values as
   COMSOL-ready parameter lines like `rho = 998[kg/m^3]`.
2. **Unit Converter** — length, pressure, heat flux (W/cm² ↔ W/m²),
   frequency, power density, flow rate, and more, with COMSOL
   `value[unit]` formatting.
3. **Dimensionless Numbers** — Reynolds, Prandtl, Peclet, Biot and a
   Nusselt correlation estimate, with plain-language interpretation
   (laminar vs turbulent, lumped capacitance, advection vs conduction).
4. **Mesh Estimator** — from domain size, smallest feature and/or
   wavelength to a recommended maximum element size and rough 2D/3D
   element counts.
5. **Sweep Planner** — start/stop/step or a value list → COMSOL
   parametric-sweep value list to paste, plus CSV export.
6. **CSV Plotter** — load a COMSOL-exported results CSV ( `%` comment
   lines are handled), pick X/Y columns, save a matplotlib PNG plot.
   A sample file is in `sample_data/sample_results.csv`.
7. **Java Snippets** — generate paste-ready COMSOL Java code:
   parameter-sweep loop, export plot data to CSV, save model with
   timestamp, set-parameters block. (Check tags like `std1`/`pg1`
   match your model.)

## Run it

Requirements: Python 3.10+ (tkinter is included with standard Python)
and matplotlib for the plotter.

```bash
cd simsathi-comsol-toolkit
pip install -r requirements.txt
python app.py
```

Core logic can also be used without the GUI:

```bash
python core.py          # prints a smoke-test summary
python -m pytest tests/ -q
```

## Project structure

```
simsathi-comsol-toolkit/
├── app.py                  # tkinter GUI (7 tabs)
├── core.py                 # all logic, pure Python, no GUI imports
├── tests/test_core.py      # pytest suite for core.py
├── sample_data/            # sample COMSOL-style results CSV
├── requirements.txt        # matplotlib
└── LICENSE                 # MIT
```

## License

MIT © 2026 Aiman Naveed — see [LICENSE](LICENSE).
