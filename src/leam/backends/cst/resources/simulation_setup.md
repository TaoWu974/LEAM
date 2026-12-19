# CST Port & Simulation Setup Reference

All blocks below are plain CST history-list VBA. Expressions may use project parameters (for example `"-Ls/2"`).

## Units
```vba
With Units
    .Geometry "mm"
    .Frequency "GHz"
    .Time "ns"
End With
```

## Frequency Range
```vba
Solver.FrequencyRange "2", "3"
```

## Background
```vba
With Background
    .ResetBackground
    .Type "Normal"
End With
```

## Open Boundaries
```vba
With Boundary
    .Xmin "expanded open"
    .Xmax "expanded open"
    .Ymin "expanded open"
    .Ymax "expanded open"
    .Zmin "expanded open"
    .Zmax "expanded open"
    .Xsymmetry "none"
    .Ysymmetry "none"
    .Zsymmetry "none"
End With
```

## Waveguide Port (edge-fed microstrip / CPW)
The port is a rectangle on one bounding face of the feed line. For a port on the `ymin` face, `Yrange` collapses to one value and `Xrange`/`Zrange` span the cross-section.
```vba
With Port
    .Reset
    .PortNumber "1"
    .Label ""
    .NumberOfModes "1"
    .AdjustPolarization "False"
    .PolarizationAngle "0.0"
    .ReferencePlaneDistance "0"
    .TextSize "50"
    .Coordinates "Free"
    .Orientation "ymin"
    .PortOnBound "False"
    .ClipPickedPortToBound "False"
    .Xrange "-3*Wf", "3*Wf"
    .Yrange "-Ls/2", "-Ls/2"
    .Zrange "-hc", "hs+5*hs"
    .XrangeAdd "0.0", "0.0"
    .YrangeAdd "0.0", "0.0"
    .ZrangeAdd "0.0", "0.0"
    .SingleEnded "False"
    .Create
End With
```

## Discrete Port (probe / gap / monopole feed)
`SetP1` and `SetP2` take `"False"` (not picked) and the x, y, z expressions of the two terminals. P1 is on the reference (ground) side and P2 on the fed conductor.
```vba
With DiscretePort
    .Reset
    .PortNumber "1"
    .Type "SParameter"
    .Label ""
    .Impedance "50.0"
    .Voltage "1.0"
    .Current "1.0"
    .Radius "0.0"
    .SetP1 "False", "0", "0", "0"
    .SetP2 "False", "0", "0", "gap"
    .InvertDirection "False"
    .LocalCoordinates "False"
    .Monitor "True"
    .Create
End With
```

## Farfield Monitor
```vba
With Monitor
    .Reset
    .Name "farfield (f=2.45)"
    .Domain "Frequency"
    .FieldType "Farfield"
    .MonitorValue "2.45"
    .ExportFarfieldSource "False"
    .Create
End With
```

### Farfield monitors for gain versus frequency
Create one monitor per frequency step. Keep the `farfield (f=<value>)` name with a plain number; the post-processing macro reads the frequency from it.
```vba
With Monitor
    .Reset
    .Name "farfield (f=2.35)"
    .Domain "Frequency"
    .FieldType "Farfield"
    .MonitorValue "2.35"
    .ExportFarfieldSource "False"
    .Create
End With
With Monitor
    .Reset
    .Name "farfield (f=2.4)"
    .Domain "Frequency"
    .FieldType "Farfield"
    .MonitorValue "2.4"
    .ExportFarfieldSource "False"
    .Create
End With
```

## E-Field / Surface Current Monitor (only if requested)
```vba
With Monitor
    .Reset
    .Name "e-field (f=2.45)"
    .Domain "Frequency"
    .FieldType "Efield"
    .MonitorValue "2.45"
    .Create
End With
```
Use `.FieldType "Surfacecurrent"` for surface currents.

## Time-Domain Solver
```vba
ChangeSolverType "HF Time Domain"
With Solver
    .Method "Hexahedral"
    .CalculationType "TD-S"
    .StimulationPort "All"
    .StimulationMode "All"
    .SteadyStateLimit "-40"
    .MeshAdaption "False"
    .AutoNormImpedance "False"
    .NormingImpedance "50"
End With
```

## Frequency-Domain Solver (only if requested)
```vba
ChangeSolverType "HF Frequency Domain"
```

## Results
Do not write result templates. CST stores template-based post-processing in project files and adds nothing to the History List, so there is no VBA to reproduce. LEAM supplies `result_templates.bas`, which runs after the solver has finished.
