"""SimSathi core logic — pure Python, no GUI imports.

SimSathi is an original companion toolkit for people who use COMSOL
Multiphysics. It is NOT COMSOL itself and is not affiliated with,
endorsed by, or produced by COMSOL AB. COMSOL Multiphysics is a
trademark of COMSOL AB.
"""
from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass, field


# ---------------------------------------------------------------- materials
@dataclass(frozen=True)
class Material:
    name: str
    category: str
    density: float | None = None          # kg/m^3
    cp: float | None = None               # J/(kg*K)
    k: float | None = None                # W/(m*K)
    viscosity: float | None = None        # Pa*s (fluids)
    permittivity: float | None = None     # relative permittivity
    conductivity: float | None = None     # S/m
    note: str = ""


# Typical room-temperature values for quick estimates. Always confirm
# against your COMSOL material library / datasheet before final runs.
MATERIALS: tuple[Material, ...] = (
    Material("Water (liquid, 20C)", "Fluid", 998, 4182, 0.598, 1.002e-3, 80.1, 5.5e-6),
    Material("Air (dry, 20C, 1 atm)", "Fluid", 1.204, 1005, 0.0257, 1.825e-5, 1.0006, 0),
    Material("Ethanol", "Fluid", 789, 2440, 0.171, 1.2e-3, 24.5, None),
    Material("Glycerol", "Fluid", 1260, 2430, 0.285, 1.41, 42.5, None),
    Material("Blood (whole, approx)", "Fluid", 1060, 3770, 0.52, 3.5e-3, None, 0.7,
             "Non-Newtonian in reality; value is a rough high-shear estimate."),
    Material("Copper", "Metal", 8960, 385, 401, None, None, 5.96e7),
    Material("Aluminium", "Metal", 2700, 897, 237, None, None, 3.5e7),
    Material("Stainless steel 316", "Metal", 8000, 500, 16.2, None, None, 1.35e6),
    Material("Carbon steel", "Metal", 7850, 490, 50, None, None, 6e6),
    Material("Titanium (Ti-6Al-4V)", "Metal", 4430, 526, 6.7, None, None, 5.8e5),
    Material("Silicon (crystalline)", "Semiconductor", 2330, 705, 130, None, 11.7, 1e-3,
             "Conductivity depends strongly on doping."),
    Material("Germanium", "Semiconductor", 5323, 322, 60, None, 16.2, 2.2),
    Material("Glass (soda-lime)", "Insulator", 2500, 840, 1.05, None, 7.2, 1e-12),
    Material("Fused silica / quartz", "Insulator", 2200, 740, 1.4, None, 3.8, 1e-16),
    Material("PDMS (Sylgard 184)", "Polymer", 970, 1460, 0.15, None, 2.7, 1e-14,
             "Common microfluidics material."),
    Material("PMMA (acrylic)", "Polymer", 1180, 1470, 0.19, None, 3.0, 1e-14),
    Material("FR4 (PCB substrate)", "Insulator", 1850, 1100, 0.3, None, 4.4, 1e-12,
             "k is through-plane estimate; in-plane is higher."),
    Material("Lung tissue (inflated, approx)", "Tissue", 400, 3800, 0.35, None, None, 0.2,
             "Rough literature-style estimate; verify for your study."),
    Material("Lung tissue (deflated, approx)", "Tissue", 1000, 3800, 0.50, None, None, 0.4,
             "Rough literature-style estimate; verify for your study."),
    Material("Muscle tissue (approx)", "Tissue", 1090, 3421, 0.49, None, None, 0.5),
    Material("Fat tissue (approx)", "Tissue", 911, 2348, 0.21, None, None, 0.04),
)


def search_materials(query: str = "", category: str = "") -> list[Material]:
    q = query.strip().lower()
    out = []
    for m in MATERIALS:
        if category and m.category.lower() != category.lower():
            continue
        if q and q not in m.name.lower() and q not in m.category.lower():
            continue
        out.append(m)
    return out


def material_categories() -> list[str]:
    return sorted({m.category for m in MATERIALS})


def format_material_for_comsol(m: Material) -> str:
    """Parameter-style lines ready to paste into COMSOL Parameters."""
    lines = [f"# {m.name} ({m.category}) — typical values, verify before final run"]
    fields = [
        ("rho", m.density, "kg/m^3"),
        ("Cp", m.cp, "J/(kg*K)"),
        ("k", m.k, "W/(m*K)"),
        ("mu", m.viscosity, "Pa*s"),
        ("epsr", m.permittivity, "1"),
        ("sigma", m.conductivity, "S/m"),
    ]
    for name, value, unit in fields:
        if value is not None:
            lines.append(f"{name} = {value:g}[{unit}]")
    if m.note:
        lines.append(f"# Note: {m.note}")
    return "\n".join(lines)


# ---------------------------------------------------------------- units
# category -> unit -> factor to SI base unit of that category
UNITS: dict[str, dict[str, float]] = {
    "Length": {"m": 1.0, "mm": 1e-3, "um": 1e-6, "nm": 1e-9, "cm": 1e-2, "inch": 0.0254},
    "Pressure": {"Pa": 1.0, "kPa": 1e3, "MPa": 1e6, "bar": 1e5, "atm": 101325.0, "mmHg": 133.322},
    "Heat flux": {"W/m^2": 1.0, "W/cm^2": 1e4, "kW/m^2": 1e3, "MW/m^2": 1e6},
    "Frequency": {"Hz": 1.0, "kHz": 1e3, "MHz": 1e6, "GHz": 1e9, "rad/s": 1 / (2 * math.pi)},
    "Power density": {"W/m^3": 1.0, "W/cm^3": 1e6, "kW/m^3": 1e3, "MW/m^3": 1e6},
    "Flow rate": {"m^3/s": 1.0, "L/min": 1e-3 / 60, "mL/min": 1e-6 / 60,
                  "uL/min": 1e-9 / 60, "L/s": 1e-3},
    "Temperature difference": {"K": 1.0, "degC": 1.0},
    "Thermal conductivity": {"W/(m*K)": 1.0, "W/(cm*K)": 100.0},
}


def convert_unit(value: float, category: str, from_unit: str, to_unit: str) -> float:
    try:
        table = UNITS[category]
        return value * table[from_unit] / table[to_unit]
    except KeyError as exc:
        raise ValueError(f"Unknown unit/category: {category}/{from_unit}/{to_unit}") from exc


def format_comsol_value(value: float, unit: str) -> str:
    return f"{value:g}[{unit}]"


# ---------------------------------------------------------------- dimensionless
def _positive(**kw: float) -> None:
    for name, v in kw.items():
        if v is None or v <= 0:
            raise ValueError(f"{name} must be > 0 (got {v})")


def reynolds(rho: float, velocity: float, length: float, mu: float) -> float:
    _positive(rho=rho, velocity=velocity, length=length, mu=mu)
    return rho * velocity * length / mu


def prandtl(mu: float, cp: float, k: float) -> float:
    _positive(mu=mu, cp=cp, k=k)
    return mu * cp / k


def peclet(rho: float, velocity: float, length: float, cp: float, k: float) -> float:
    _positive(rho=rho, velocity=velocity, length=length, cp=cp, k=k)
    return rho * cp * velocity * length / k


def biot(h: float, length: float, k_solid: float) -> float:
    _positive(h=h, length=length, k_solid=k_solid)
    return h * length / k_solid


def nusselt_estimate(re: float, pr: float, internal: bool = True) -> tuple[float, str]:
    """Rough correlation estimate — for sanity checks, not design."""
    _positive(re=re, pr=pr)
    if internal:
        if re < 2300:
            return 3.66, "Laminar internal flow, constant wall temperature (Nu = 3.66)."
        if re < 10000:
            return 0.023 * re ** 0.8 * pr ** 0.4, "Transitional: Dittus-Boelter used as rough estimate."
        return 0.023 * re ** 0.8 * pr ** 0.4, "Turbulent internal flow: Dittus-Boelter correlation."
    return 0.664 * math.sqrt(re) * pr ** (1 / 3), "Laminar flat-plate average (Churchill-style estimate)."


def interpret_dimensionless(re: float | None = None, pr: float | None = None,
                            pe: float | None = None, bi: float | None = None) -> list[str]:
    notes = []
    if re is not None:
        if re < 1:
            notes.append(f"Re = {re:g}: creeping/Stokes flow — inertia negligible.")
        elif re < 2300:
            notes.append(f"Re = {re:g}: laminar regime (internal flow) — use Laminar Flow interface.")
        elif re < 10000:
            notes.append(f"Re = {re:g}: transitional — results are sensitive; consider turbulence model.")
        else:
            notes.append(f"Re = {re:g}: turbulent — use a turbulence model (e.g. k-epsilon / SST).")
    if pr is not None:
        notes.append(f"Pr = {pr:g}: " + ("momentum diffuses faster than heat (oils)."
                                         if pr > 10 else
                                         "heat and momentum diffuse comparably (water/gases)."
                                         if pr > 0.1 else
                                         "heat diffuses much faster than momentum (liquid metals)."))
    if pe is not None:
        notes.append(f"Pe = {pe:g}: " + ("advection dominates — refine mesh along flow, watch stabilization."
                                         if pe > 10 else
                                         "conduction and advection comparable."
                                         if pe > 0.1 else "conduction dominates."))
    if bi is not None:
        notes.append(f"Bi = {bi:g}: " + ("lumped capacitance is reasonable (Bi < 0.1)."
                                         if bi < 0.1 else
                                         "internal temperature gradients matter — solve full conduction."))
    return notes


# ---------------------------------------------------------------- mesh
@dataclass
class MeshEstimate:
    max_element_size: float
    elements_2d: float
    elements_3d: float
    note: str


def mesh_estimate(domain_size: float, feature_size: float,
                  elements_per_feature: float = 6.0,
                  wavelength: float | None = None,
                  elements_per_wavelength: float = 6.0) -> MeshEstimate:
    """Recommend max element size from smallest feature / wavelength.

    domain_size and feature_size in the same unit (e.g. metres or mm).
    Counts are order-of-magnitude (uniform mesh assumption).
    """
    _positive(domain_size=domain_size, feature_size=feature_size,
              elements_per_feature=elements_per_feature)
    h = feature_size / elements_per_feature
    basis = f"feature/{elements_per_feature:g}"
    if wavelength:
        _positive(wavelength=wavelength, elements_per_wavelength=elements_per_wavelength)
        h_wave = wavelength / elements_per_wavelength
        if h_wave < h:
            h, basis = h_wave, f"wavelength/{elements_per_wavelength:g}"
    n = domain_size / h
    return MeshEstimate(
        max_element_size=h,
        elements_2d=n ** 2,
        elements_3d=n ** 3,
        note=(f"h_max set by {basis}. Counts assume a uniform mesh over a square/cube "
              "domain — graded meshes need far fewer elements. Always run a "
              "mesh-independence study (refine until key results change < ~1-2%)."),
    )


# ---------------------------------------------------------------- sweep planner
def sweep_values(start: float, stop: float, step: float) -> list[float]:
    if step == 0:
        raise ValueError("step must not be 0")
    if (stop - start) * step < 0:
        raise ValueError("step sign does not move from start toward stop")
    values, v, guard = [], start, 0
    while (v <= stop + 1e-12 if step > 0 else v >= stop - 1e-12) and guard < 100000:
        values.append(round(v, 12))
        v += step
        guard += 1
    return values


def parse_value_list(text: str) -> list[float]:
    parts = [p for p in text.replace(";", ",").replace(" ", ",").split(",") if p]
    if not parts:
        raise ValueError("No values found")
    return [float(p) for p in parts]


def sweep_table_text(param_name: str, values: list[float], unit: str = "") -> str:
    if not param_name.strip():
        raise ValueError("Parameter name is empty")
    joined = " ".join(f"{v:g}" for v in values)
    lines = [
        f"# Parametric sweep for '{param_name}' — {len(values)} values",
        f"# COMSOL: Study > Parametric Sweep > Parameter name: {param_name}",
        f"# Parameter value list (paste):",
        joined,
    ]
    if unit:
        lines.append(f"# Unit: {unit} (set the parameter unit in COMSOL accordingly)")
    return "\n".join(lines)


def sweep_csv(param_name: str, values: list[float]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["case", param_name])
    for i, v in enumerate(values, 1):
        w.writerow([i, f"{v:g}"])
    return buf.getvalue()


# ---------------------------------------------------------------- CSV data
@dataclass
class CsvData:
    columns: list[str]
    rows: list[dict[str, str]] = field(default_factory=list)

    def numeric_series(self, column: str) -> list[float | None]:
        out: list[float | None] = []
        for r in self.rows:
            try:
                out.append(float(r[column]))
            except (KeyError, TypeError, ValueError):
                out.append(None)
        return out

    def xy_pairs(self, x_col: str, y_col: str) -> tuple[list[float], list[float]]:
        xs, ys = [], []
        for x, y in zip(self.numeric_series(x_col), self.numeric_series(y_col)):
            if x is not None and y is not None:
                xs.append(x)
                ys.append(y)
        if not xs:
            raise ValueError(f"No numeric pairs found for {x_col!r} vs {y_col!r}")
        return xs, ys


def load_csv_text(text: str) -> CsvData:
    # COMSOL exports often start with % comment lines.
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("%")]
    if not lines:
        raise ValueError("CSV is empty")
    reader = csv.DictReader(io.StringIO("\n".join(lines)))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    columns = [c.strip() for c in reader.fieldnames if c and c.strip()]
    rows = [{(k.strip() if k else k): v for k, v in row.items() if k} for row in reader]
    if not rows:
        raise ValueError("CSV has a header but no data rows")
    return CsvData(columns=columns, rows=rows)


def load_csv_file(path: str) -> CsvData:
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return load_csv_text(fh.read())


def plot_xy_to_png(xs: list[float], ys: list[float], x_label: str, y_label: str,
                   title: str, out_path: str) -> str:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    ax.plot(xs, ys, marker="o", markersize=3, linewidth=1.5)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_title(title or f"{y_label} vs {x_label}")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------- Java snippets
JAVA_TEMPLATES: dict[str, str] = {
    "Parameter sweep loop": """// SimSathi snippet: run a parameter sweep from Java
// Paste into your COMSOL Java file (model must already be built).
String[] sweepValues = {{ {values} }};
for (int i = 0; i < sweepValues.length; i++) {{
  model.param().set("{param}", sweepValues[i]);
  model.study("std1").run();
  System.out.println("Done {param} = " + sweepValues[i]);
  model.save("{model_name}_" + sweepValues[i] + ".mph");
}}
""",
    "Export plot data to CSV": """// SimSathi snippet: export a plot group's data to CSV
// Replace pg1 / plot1 with your plot group and plot tags.
model.result().export().create("data1", "Plot");
model.result().export("data1").set("plotgroup", "pg1");
model.result().export("data1").set("filename", "{filename}");
model.result().export("data1").run();
System.out.println("Exported {filename}");
""",
    "Save model with timestamp": """// SimSathi snippet: save a timestamped copy of the model
String stamp = new java.text.SimpleDateFormat("yyyyMMdd_HHmmss")
    .format(new java.util.Date());
String out = "{model_name}_" + stamp + ".mph";
model.save(out);
System.out.println("Saved " + out);
""",
    "Set parameters block": """// SimSathi snippet: set several parameters at once
{param_lines}
System.out.println("Parameters updated.");
""",
}


def java_snippet(template: str, param: str = "U_in", values: str = "0.1, 0.2, 0.3",
                 model_name: str = "MyModel", filename: str = "results.csv",
                 param_lines: str = 'model.param().set("U_in", "0.5[m/s]");') -> str:
    if template not in JAVA_TEMPLATES:
        raise ValueError(f"Unknown template: {template}. Choose from {list(JAVA_TEMPLATES)}")
    value_list = ", ".join(f'"{v.strip()}"' for v in values.split(",") if v.strip())
    return JAVA_TEMPLATES[template].format(
        param=param, values=value_list, model_name=model_name,
        filename=filename, param_lines=param_lines)


def smoke_test() -> dict:
    """Exercise every core feature with sample inputs; return a summary."""
    water = search_materials("water")[0]
    re = reynolds(water.density, 0.5, 0.001, water.viscosity)
    pr = prandtl(water.viscosity, water.cp, water.k)
    mesh = mesh_estimate(0.01, 0.0005, 5)
    vals = sweep_values(0.1, 0.5, 0.1)
    data = load_csv_text("% COMSOL export\nU_in,T_max\n0.1,340\n0.2,330\n")
    xs, ys = data.xy_pairs("U_in", "T_max")
    return {
        "material": water.name,
        "reynolds": round(re, 1),
        "prandtl": round(pr, 2),
        "heat_flux_W_m2": convert_unit(50, "Heat flux", "W/cm^2", "W/m^2"),
        "mesh_h": mesh.max_element_size,
        "sweep": vals,
        "csv_points": list(zip(xs, ys)),
        "snippet_lines": len(java_snippet("Parameter sweep loop").splitlines()),
    }


if __name__ == "__main__":
    for key, value in smoke_test().items():
        print(f"{key}: {value}")
