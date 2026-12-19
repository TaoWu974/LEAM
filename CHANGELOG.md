# Changelog

## 0.4.0

### Skill

The `llm-enabled-antenna-modeling` skill now covers the full path from geometry
to results:

- feed ports, boundaries, monitors, and solver settings for CST and HFSS
- gain versus frequency in both tools
- a ready-to-use CST post-processing macro and complete HFSS report examples
- which results must be created after the solve

Install it from `llm_enabled_antenna_modeling.skill`.

### Added

- **Port & Result Setup** step after `Boolean Operations`. It generates the feed
  port, frequency range, boundaries, field monitors or far-field setup, and
  solver settings as `simulation_setup.bas` or `simulation_setup.py`.
- Gain versus frequency: CST gets one farfield monitor per frequency step, and
  HFSS gets a discrete sweep that saves radiated fields.
- CST post-processing macro `result_templates.bas`: S11, VSWR, Z11, -10 dB
  bandwidth, gain, realized gain, and efficiency.
- HFSS reports: S11, VSWR, and input impedance in the setup script; radiation
  pattern, gain, peak gain, and efficiency in `result_templates.py`.
- `CstRunner.run_post_processing(path)` (experimental; uses a private CST
  interface).

Run `result_templates` after the solver has finished. LEAM does not start the
solver.

### Changed

- HFSS scripts can now set a short list of PyAEDT properties, such as
  `model_units`, `material_name`, and a report's `variations`. These assignments
  were silently ignored before. Assigning any other property is now an error.
- HFSS scripts can no longer reach the unwrapped PyAEDT objects through
  `raw_target`.

### Tested With

One small 2.45 GHz patch on Linux, with CST Studio Suite 2025.5 and with AEDT
2023 R1 and PyAEDT 0.25.1. This release has not been tested with the simulators
on Windows, and the new prompts have not been tested with a live model.

### Known Limits

- The CST macro covers port 1 only.
- Waveguide ports (CST) and wave ports (HFSS) have not been tested in a solver.
- The script checks are not a security sandbox. Review generated code before you
  run it.
