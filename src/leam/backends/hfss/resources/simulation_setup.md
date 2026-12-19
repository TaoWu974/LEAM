# HFSS Port & Simulation Setup Reference (PyAEDT 0.25)

Use the shared PyAEDT `hfss` object. Geometry already exists; only port sheets and the air region are new objects.

## Port Sheet
`orientation` is one of `"XY"`, `"YZ"`, `"ZX"`. `sizes` follows that plane's axis order.
```python
port_sheet = hfss.modeler.create_rectangle(
    orientation="ZX",
    origin=["-3*$Wf", "-$Ls/2", "0mm"],
    sizes=["$hs*6", "6*$Wf"],
    name="PortSheet1",
)
if port_sheet is False:
    raise RuntimeError("Failed to create PortSheet1.")
```

## Lumped Port (probe / gap / internal feed)
`integration_line` is an axis direction pointing from the reference conductor to the fed conductor, or a list of two points.
```python
port = hfss.lumped_port(
    assignment="PortSheet1",
    reference=["GroundPlane"],
    create_port_sheet=False,
    integration_line=hfss.axis_directions.ZPos,
    impedance=50,
    name="1",
    renormalize=True,
)
if port is False:
    raise RuntimeError("Failed to create lumped port 1.")
```

## Wave Port (edge-fed microstrip / CPW)
```python
port = hfss.wave_port(
    assignment="PortSheet1",
    reference=["GroundPlane"],
    create_port_sheet=False,
    integration_line=hfss.axis_directions.ZPos,
    modes=1,
    impedance=50,
    name="1",
    renormalize=True,
)
if port is False:
    raise RuntimeError("Failed to create wave port 1.")
```

## Air Region + Radiation Boundary
Padding values are absolute model-unit distances when `is_percentage=False`.
```python
region = hfss.modeler.create_air_region(
    x_pos=30, y_pos=30, z_pos=30,
    x_neg=30, y_neg=30, z_neg=30,
    is_percentage=False,
)
if region is False:
    raise RuntimeError("Failed to create the air region.")
rad = hfss.assign_radiation_boundary_to_objects(assignment=region.name, name="Rad1")
if rad is False:
    raise RuntimeError("Failed to assign the radiation boundary.")
```

## Solution Setup
```python
setup = hfss.create_setup(
    name="Setup1",
    Frequency="2.45GHz",
    MaximumPasses=15,
    MaxDeltaS=0.02,
)
if setup is False:
    raise RuntimeError("Failed to create Setup1.")
```

## Frequency Sweep
```python
sweep = hfss.create_linear_count_sweep(
    setup="Setup1",
    unit="GHz",
    start_frequency=2.0,
    stop_frequency=3.0,
    num_of_freq_points=401,
    name="Sweep1",
    save_fields=False,
    sweep_type="Interpolating",
)
if sweep is False:
    raise RuntimeError("Failed to create Sweep1.")
```

## Gain Sweep (only for gain or efficiency versus frequency)
Far fields exist only at solved points, so use a short discrete sweep that saves radiated fields, next to the interpolating S-parameter sweep. `sweep_type="Fast"` also works with the same arguments.
```python
gain_sweep = hfss.create_linear_count_sweep(
    setup="Setup1",
    unit="GHz",
    start_frequency=2.35,
    stop_frequency=2.55,
    num_of_freq_points=5,
    name="GainSweep",
    save_fields=True,
    save_rad_fields=True,
    sweep_type="Discrete",
)
if gain_sweep is False:
    raise RuntimeError("Failed to create GainSweep.")
```

## Infinite Sphere
```python
sphere = hfss.insert_infinite_sphere(
    phi_start=0, phi_stop=360, phi_step=5,
    theta_start=0, theta_stop=180, theta_step=5,
    units="deg",
    name="Infinite Sphere1",
)
if sphere is False:
    raise RuntimeError("Failed to insert the infinite sphere.")
```

## Port Reports (setup code)
These need no fields and may be created before the solve.
```python
report = hfss.post.create_report(
    expressions=["dB(S(1,1))"],
    setup_sweep_name="Setup1 : Sweep1",
    domain="Sweep",
    primary_sweep_variable="Freq",
    plot_name="S11 (dB)",
)
if report is False:
    raise RuntimeError("Failed to create the S11 report.")

report = hfss.post.create_report(
    expressions=["VSWR(1)"],
    setup_sweep_name="Setup1 : Sweep1",
    domain="Sweep",
    primary_sweep_variable="Freq",
    plot_name="VSWR",
)
if report is False:
    raise RuntimeError("Failed to create the VSWR report.")

report = hfss.post.create_report(
    expressions=["re(Z(1,1))", "im(Z(1,1))"],
    setup_sweep_name="Setup1 : Sweep1",
    domain="Sweep",
    primary_sweep_variable="Freq",
    plot_name="Input Impedance",
)
if report is False:
    raise RuntimeError("Failed to create the input impedance report.")
```

## Result Templates (far-field reports, run after the solve)
Place these after a line containing exactly `# === RESULT TEMPLATES ===`. LEAM stores that part as `result_templates.py`. Run it on a solved project: with AEDT 2023 R1 in non-graphical mode, a far-field report that exists before the solve ends the AEDT session when the solve finishes.

### Realized gain pattern at one frequency
```python
report = hfss.post.create_report(
    expressions=["dB(RealizedGainTotal)"],
    setup_sweep_name="Setup1 : LastAdaptive",
    domain="Sweep",
    variations={"Freq": ["2.45GHz"], "Phi": ["0deg", "90deg"], "Theta": ["All"]},
    primary_sweep_variable="Theta",
    secondary_sweep_variable="Phi",
    report_category="Far Fields",
    plot_type="Radiation Pattern",
    context="Infinite Sphere1",
    plot_name="Realized Gain Pattern",
)
if report is False:
    raise RuntimeError("Failed to create the realized gain report.")
```

### Gain versus frequency in one direction
```python
report = hfss.post.create_report(
    expressions=["dB(GainTotal)", "dB(RealizedGainTotal)"],
    setup_sweep_name="Setup1 : GainSweep",
    domain="Sweep",
    variations={"Freq": ["All"], "Theta": ["0deg"], "Phi": ["0deg"]},
    primary_sweep_variable="Freq",
    report_category="Far Fields",
    context="Infinite Sphere1",
    plot_name="Boresight Gain vs Frequency",
)
if report is False:
    raise RuntimeError("Failed to create the boresight gain report.")
```

### Peak gain and efficiency versus frequency
`create_report(...)` fails for antenna parameters in PyAEDT 0.25.1 because it does not pass the infinite sphere. Use the report object:
```python
gain_report = hfss.post.reports_by_category.antenna_parameters(
    expressions=["dB(PeakRealizedGain)", "dB(PeakGain)"],
    setup="Setup1 : GainSweep",
    infinite_sphere="Infinite Sphere1",
)
gain_report.variations = {"Freq": ["All"]}
gain_report.primary_sweep = "Freq"
created = gain_report.create("Peak Realized Gain vs Frequency")
if created is False or not gain_report.traces:
    raise RuntimeError("Failed to create the peak gain report.")

efficiency_report = hfss.post.reports_by_category.antenna_parameters(
    expressions=["RadiationEfficiency", "TotalEfficiency"],
    setup="Setup1 : GainSweep",
    infinite_sphere="Infinite Sphere1",
)
efficiency_report.variations = {"Freq": ["All"]}
efficiency_report.primary_sweep = "Freq"
created = efficiency_report.create("Efficiency vs Frequency")
if created is False or not efficiency_report.traces:
    raise RuntimeError("Failed to create the efficiency report.")
```
Other antenna parameters: `PeakDirectivity`, `SystemEfficiency`, `FrontToBackRatio`. Other port expressions: `dB(S(2,1))`.
