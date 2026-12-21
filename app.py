"""SimSathi — COMSOL Companion Toolkit (tkinter GUI).

Original companion tool by Aiman Naveed. Not COMSOL itself and not
affiliated with COMSOL AB. Run:  python app.py
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import core

TITLE = "SimSathi — COMSOL Companion Toolkit"
DISCLAIMER = ("Original companion toolkit for COMSOL Multiphysics users. "
              "Not COMSOL itself; not affiliated with COMSOL AB.")


def _entry(parent, row, label, default=""):
    ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=6, pady=3)
    var = tk.StringVar(value=default)
    ttk.Entry(parent, textvariable=var, width=22).grid(row=row, column=1, padx=6, pady=3)
    return var


def _output(parent, row=99):
    txt = tk.Text(parent, height=10, wrap="word")
    txt.grid(row=row, column=0, columnspan=4, sticky="nsew", padx=6, pady=6)
    parent.rowconfigure(row, weight=1)
    parent.columnconfigure(0, weight=1)
    return txt


def _show(txt, text):
    txt.delete("1.0", "end")
    txt.insert("1.0", text)


def _copy(root, text):
    root.clipboard_clear()
    root.clipboard_append(text)


def _float(var, name):
    try:
        return float(var.get())
    except ValueError:
        raise ValueError(f"{name} must be a number")


class SimSathiApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(TITLE)
        self.geometry("860x620")
        ttk.Label(self, text=DISCLAIMER, wraplength=840).pack(padx=8, pady=6)
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=8, pady=4)
        self._materials_tab(tabs)
        self._units_tab(tabs)
        self._dimensionless_tab(tabs)
        self._mesh_tab(tabs)
        self._sweep_tab(tabs)
        self._plot_tab(tabs)
        self._java_tab(tabs)

    # ---------------------------------------------------------- materials
    def _materials_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="Materials")
        self.mat_query = _entry(f, 0, "Search:")
        ttk.Label(f, text="Category:").grid(row=0, column=2, padx=6)
        self.mat_cat = tk.StringVar(value="")
        ttk.Combobox(f, textvariable=self.mat_cat, state="readonly",
                     values=[""] + core.material_categories()).grid(row=0, column=3)
        self.mat_list = tk.Listbox(f, height=10)
        self.mat_list.grid(row=1, column=0, columnspan=4, sticky="nsew", padx=6)
        self.mat_out = _output(f, row=2)
        ttk.Button(f, text="Search", command=self._mat_search).grid(row=3, column=0, padx=6, pady=4)
        ttk.Button(f, text="Copy COMSOL parameters",
                   command=lambda: _copy(self, self.mat_out.get("1.0", "end").strip())
                   ).grid(row=3, column=1, padx=6, pady=4)
        self.mat_list.bind("<<ListboxSelect>>", self._mat_select)
        self._mat_results = []
        self._mat_search()

    def _mat_search(self):
        self._mat_results = core.search_materials(self.mat_query.get(), self.mat_cat.get())
        self.mat_list.delete(0, "end")
        for m in self._mat_results:
            self.mat_list.insert("end", f"{m.name}  [{m.category}]")
        if self._mat_results:
            self.mat_list.selection_set(0)
            self._mat_select()

    def _mat_select(self, _event=None):
        sel = self.mat_list.curselection()
        if sel:
            _show(self.mat_out, core.format_material_for_comsol(self._mat_results[sel[0]]))

    # ---------------------------------------------------------- units
    def _units_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="Unit Converter")
        self.u_value = _entry(f, 0, "Value:", "50")
        ttk.Label(f, text="Category:").grid(row=1, column=0, sticky="w", padx=6)
        self.u_cat = tk.StringVar(value="Heat flux")
        cat_box = ttk.Combobox(f, textvariable=self.u_cat, state="readonly",
                               values=list(core.UNITS))
        cat_box.grid(row=1, column=1, padx=6)
        self.u_from, self.u_to = tk.StringVar(), tk.StringVar()
        ttk.Label(f, text="From:").grid(row=2, column=0, sticky="w", padx=6)
        self.u_from_box = ttk.Combobox(f, textvariable=self.u_from, state="readonly")
        self.u_from_box.grid(row=2, column=1, padx=6)
        ttk.Label(f, text="To:").grid(row=3, column=0, sticky="w", padx=6)
        self.u_to_box = ttk.Combobox(f, textvariable=self.u_to, state="readonly")
        self.u_to_box.grid(row=3, column=1, padx=6)
        self.u_out = _output(f, row=5)
        ttk.Button(f, text="Convert", command=self._convert).grid(row=4, column=0, padx=6, pady=4)
        cat_box.bind("<<ComboboxSelected>>", lambda _e: self._unit_choices())
        self._unit_choices()

    def _unit_choices(self):
        units = list(core.UNITS[self.u_cat.get()])
        self.u_from_box["values"] = units
        self.u_to_box["values"] = units
        self.u_from.set(units[0]); self.u_to.set(units[min(1, len(units) - 1)])

    def _convert(self):
        try:
            v = _float(self.u_value, "Value")
            r = core.convert_unit(v, self.u_cat.get(), self.u_from.get(), self.u_to.get())
            _show(self.u_out, f"{v:g} {self.u_from.get()} = {r:g} {self.u_to.get()}\n"
                              f"COMSOL entry: {core.format_comsol_value(r, self.u_to.get())}")
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))

    # ---------------------------------------------------------- dimensionless
    def _dimensionless_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="Dimensionless Nos.")
        self.d_rho = _entry(f, 0, "Density rho [kg/m^3]:", "998")
        self.d_vel = _entry(f, 1, "Velocity U [m/s]:", "0.5")
        self.d_len = _entry(f, 2, "Length L / Dh [m]:", "0.001")
        self.d_mu = _entry(f, 3, "Viscosity mu [Pa*s]:", "0.001002")
        self.d_cp = _entry(f, 4, "Cp [J/(kg*K)]:", "4182")
        self.d_k = _entry(f, 5, "k fluid [W/(m*K)]:", "0.598")
        self.d_h = _entry(f, 6, "h [W/(m^2*K)] (for Biot):", "1000")
        self.d_ks = _entry(f, 7, "k solid [W/(m*K)] (for Biot):", "237")
        self.d_out = _output(f, row=9)
        ttk.Button(f, text="Calculate", command=self._dimless).grid(row=8, column=0, padx=6, pady=4)

    def _dimless(self):
        try:
            rho, u, length = _float(self.d_rho, "rho"), _float(self.d_vel, "U"), _float(self.d_len, "L")
            mu, cp, k = _float(self.d_mu, "mu"), _float(self.d_cp, "Cp"), _float(self.d_k, "k")
            re = core.reynolds(rho, u, length, mu)
            pr = core.prandtl(mu, cp, k)
            pe = core.peclet(rho, u, length, cp, k)
            bi = core.biot(_float(self.d_h, "h"), length, _float(self.d_ks, "k solid"))
            nu, nu_note = core.nusselt_estimate(re, pr)
            lines = [f"Reynolds  Re = {re:.4g}", f"Prandtl   Pr = {pr:.4g}",
                     f"Peclet    Pe = {pe:.4g}", f"Biot      Bi = {bi:.4g}",
                     f"Nusselt   Nu ~ {nu:.4g}  ({nu_note})", ""]
            lines += core.interpret_dimensionless(re, pr, pe, bi)
            _show(self.d_out, "\n".join(lines))
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))

    # ---------------------------------------------------------- mesh
    def _mesh_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="Mesh Estimator")
        self.m_domain = _entry(f, 0, "Domain size (e.g. mm):", "10")
        self.m_feature = _entry(f, 1, "Smallest feature / gap:", "0.5")
        self.m_per = _entry(f, 2, "Elements across feature:", "6")
        self.m_wave = _entry(f, 3, "Wavelength (optional, blank = none):", "")
        self.m_per_wave = _entry(f, 4, "Elements per wavelength:", "6")
        self.m_out = _output(f, row=6)
        ttk.Button(f, text="Estimate", command=self._mesh).grid(row=5, column=0, padx=6, pady=4)

    def _mesh(self):
        try:
            wave = float(self.m_wave.get()) if self.m_wave.get().strip() else None
            est = core.mesh_estimate(_float(self.m_domain, "Domain"),
                                     _float(self.m_feature, "Feature"),
                                     _float(self.m_per, "Elements/feature"),
                                     wave, _float(self.m_per_wave, "Elements/wavelength"))
            _show(self.m_out,
                  f"Recommended max element size h_max = {est.max_element_size:.4g} "
                  f"(same unit as inputs)\n"
                  f"Rough uniform-mesh elements: 2D ~ {est.elements_2d:,.0f}, "
                  f"3D ~ {est.elements_3d:,.0f}\n\n{est.note}")
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))

    # ---------------------------------------------------------- sweep
    def _sweep_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="Sweep Planner")
        self.s_param = _entry(f, 0, "Parameter name:", "U_in")
        self.s_unit = _entry(f, 1, "Unit (optional):", "m/s")
        self.s_start = _entry(f, 2, "Start:", "0.1")
        self.s_stop = _entry(f, 3, "Stop:", "0.5")
        self.s_step = _entry(f, 4, "Step:", "0.1")
        self.s_list = _entry(f, 5, "OR value list (comma separated):", "")
        self.s_out = _output(f, row=7)
        self._sweep_values = []
        ttk.Button(f, text="Generate", command=self._sweep).grid(row=6, column=0, padx=6, pady=4)
        ttk.Button(f, text="Copy", command=lambda: _copy(
            self, self.s_out.get("1.0", "end").strip())).grid(row=6, column=1, padx=6, pady=4)
        ttk.Button(f, text="Export CSV", command=self._sweep_csv).grid(row=6, column=2, padx=6, pady=4)

    def _sweep(self):
        try:
            if self.s_list.get().strip():
                self._sweep_values = core.parse_value_list(self.s_list.get())
            else:
                self._sweep_values = core.sweep_values(
                    _float(self.s_start, "Start"), _float(self.s_stop, "Stop"),
                    _float(self.s_step, "Step"))
            _show(self.s_out, core.sweep_table_text(
                self.s_param.get(), self._sweep_values, self.s_unit.get()))
        except ValueError as e:
            messagebox.showerror(TITLE, str(e))

    def _sweep_csv(self):
        if not self._sweep_values:
            self._sweep()
        if not self._sweep_values:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV", "*.csv")])
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(core.sweep_csv(self.s_param.get(), self._sweep_values))
            messagebox.showinfo(TITLE, f"Saved {path}")

    # ---------------------------------------------------------- plot
    def _plot_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="CSV Plotter")
        ttk.Button(f, text="Open results CSV...", command=self._open_csv).grid(
            row=0, column=0, padx=6, pady=4)
        self.p_file = tk.StringVar(value="No file loaded")
        ttk.Label(f, textvariable=self.p_file).grid(row=0, column=1, columnspan=3, sticky="w")
        ttk.Label(f, text="X column:").grid(row=1, column=0, sticky="w", padx=6)
        self.p_x = tk.StringVar()
        self.p_x_box = ttk.Combobox(f, textvariable=self.p_x, state="readonly", width=28)
        self.p_x_box.grid(row=1, column=1, padx=6)
        ttk.Label(f, text="Y column:").grid(row=2, column=0, sticky="w", padx=6)
        self.p_y = tk.StringVar()
        self.p_y_box = ttk.Combobox(f, textvariable=self.p_y, state="readonly", width=28)
        self.p_y_box.grid(row=2, column=1, padx=6)
        self.p_title = _entry(f, 3, "Plot title (optional):", "")
        self.p_out = _output(f, row=5)
        ttk.Button(f, text="Plot && Save PNG...", command=self._plot).grid(
            row=4, column=0, padx=6, pady=4)
        self._csv = None

    def _open_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv"), ("All", "*.*")])
        if not path:
            return
        try:
            self._csv = core.load_csv_file(path)
        except (OSError, ValueError) as e:
            messagebox.showerror(TITLE, str(e)); return
        self.p_file.set(path)
        self.p_x_box["values"] = self._csv.columns
        self.p_y_box["values"] = self._csv.columns
        if self._csv.columns:
            self.p_x.set(self._csv.columns[0])
            self.p_y.set(self._csv.columns[min(1, len(self._csv.columns) - 1)])
        _show(self.p_out, f"Loaded {len(self._csv.rows)} rows. Columns: "
                          + ", ".join(self._csv.columns))

    def _plot(self):
        if self._csv is None:
            messagebox.showerror(TITLE, "Open a CSV file first."); return
        try:
            xs, ys = self._csv.xy_pairs(self.p_x.get(), self.p_y.get())
        except ValueError as e:
            messagebox.showerror(TITLE, str(e)); return
        path = filedialog.asksaveasfilename(defaultextension=".png",
                                            filetypes=[("PNG", "*.png")])
        if not path:
            return
        core.plot_xy_to_png(xs, ys, self.p_x.get(), self.p_y.get(),
                            self.p_title.get(), path)
        _show(self.p_out, f"Plotted {len(xs)} points.\nSaved: {path}")

    # ---------------------------------------------------------- java
    def _java_tab(self, tabs):
        f = ttk.Frame(tabs); tabs.add(f, text="Java Snippets")
        ttk.Label(f, text="Template:").grid(row=0, column=0, sticky="w", padx=6)
        self.j_template = tk.StringVar(value=list(core.JAVA_TEMPLATES)[0])
        ttk.Combobox(f, textvariable=self.j_template, state="readonly", width=32,
                     values=list(core.JAVA_TEMPLATES)).grid(row=0, column=1, padx=6)
        self.j_param = _entry(f, 1, "Parameter name:", "U_in")
        self.j_values = _entry(f, 2, "Sweep values:", "0.1, 0.2, 0.3")
        self.j_model = _entry(f, 3, "Model name:", "MyModel")
        self.j_file = _entry(f, 4, "Export filename:", "results.csv")
        self.j_out = _output(f, row=6)
        ttk.Button(f, text="Generate code", command=self._java).grid(row=5, column=0, padx=6, pady=4)
        ttk.Button(f, text="Copy code", command=lambda: _copy(
            self, self.j_out.get("1.0", "end").strip())).grid(row=5, column=1, padx=6, pady=4)
        ttk.Label(f, text="Note: tags like std1/pg1 must match your model — check before running.",
                  wraplength=700).grid(row=7, column=0, columnspan=4, sticky="w", padx=6)

    def _java(self):
        _show(self.j_out, core.java_snippet(
            self.j_template.get(), param=self.j_param.get(), values=self.j_values.get(),
            model_name=self.j_model.get(), filename=self.j_file.get()))


def main():
    SimSathiApp().mainloop()


if __name__ == "__main__":
    main()
