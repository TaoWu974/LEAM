' LEAM post-processing macro. Run it after the solver has finished.
' Writes S11, VSWR, Z11, gain, realized gain and efficiency to "1D Results\LEAM"
' and reports the resonance and the -10 dB bandwidth in the message window.
' Covers port 1 excitation. Verified with CST Studio Suite 2025.5.
Sub Main
    PortResults
    FarfieldResults
End Sub

Sub PortResults
    Dim s As Object, z As Object, cDb As Object, cVswr As Object, cRe As Object, cIm As Object
    Dim i As Long, n As Long, iMin As Long, iLo As Long, iHi As Long
    Dim f As Double, a As Double, b As Double, m As Double, d As Double
    Dim fLo As Double, fHi As Double, zRef As Double
    Set s = Resulttree.GetResultFromTreeItem("1D Results\S-Parameters\S1,1", "3D:RunID:0")
    zRef = 50
    If Resulttree.DoesTreeItemExist("1D Results\Reference Impedance\ZRef 1(1)") Then
        Set z = Resulttree.GetResultFromTreeItem("1D Results\Reference Impedance\ZRef 1(1)", "3D:RunID:0")
        zRef = z.GetYRe(0)
    End If
    n = s.GetN
    Set cDb = Result1D("")
    Set cVswr = Result1D("")
    Set cRe = Result1D("")
    Set cIm = Result1D("")
    iMin = 0
    For i = 0 To n - 1
        f = s.GetX(i)
        a = s.GetYRe(i)
        b = s.GetYIm(i)
        m = Sqr(a * a + b * b)
        If m < 0.000001 Then m = 0.000001
        If m > 0.999999 Then m = 0.999999
        d = (1 - a) * (1 - a) + b * b
        If d < 0.000000000001 Then d = 0.000000000001
        cDb.AppendXY f, 20 * Log(m) / Log(10)
        cVswr.AppendXY f, (1 + m) / (1 - m)
        cRe.AppendXY f, zRef * (1 - a * a - b * b) / d
        cIm.AppendXY f, zRef * 2 * b / d
        If cDb.GetY(i) < cDb.GetY(iMin) Then iMin = i
    Next i
    SaveCurve cDb, "S11", "dB"
    SaveCurve cVswr, "VSWR", "1"
    SaveCurve cRe, "Z11 real", "Ohm"
    SaveCurve cIm, "Z11 imag", "Ohm"
    ReportInformationToWindow "LEAM resonance / GHz: " & CStr(cDb.GetX(iMin))
    If cDb.GetY(iMin) > -10 Then
        ReportInformationToWindow "LEAM -10 dB bandwidth / GHz: 0"
        Exit Sub
    End If
    iLo = iMin
    Do While iLo > 0
        If cDb.GetY(iLo - 1) > -10 Then Exit Do
        iLo = iLo - 1
    Loop
    iHi = iMin
    Do While iHi < n - 1
        If cDb.GetY(iHi + 1) > -10 Then Exit Do
        iHi = iHi + 1
    Loop
    fLo = cDb.GetX(iLo)
    If iLo > 0 Then fLo = CrossX(cDb, iLo - 1, iLo)
    fHi = cDb.GetX(iHi)
    If iHi < n - 1 Then fHi = CrossX(cDb, iHi, iHi + 1)
    ReportInformationToWindow "LEAM -10 dB bandwidth / GHz: " & CStr(fHi - fLo) & " (" & CStr(fLo) & " to " & CStr(fHi) & ")"
End Sub

Function CrossX(c As Object, i As Long, j As Long) As Double
    CrossX = c.GetX(i) + (-10 - c.GetY(i)) * (c.GetX(j) - c.GetX(i)) / (c.GetY(j) - c.GetY(i))
End Function

Sub FarfieldResults
    Dim item As String, n As Long, f As Double
    Dim cGain As Object, cReal As Object, cRad As Object, cTot As Object
    Set cGain = Result1D("")
    Set cReal = Result1D("")
    Set cRad = Result1D("")
    Set cTot = Result1D("")
    item = Resulttree.GetFirstChildName("Farfields")
    Do While item <> ""
        If InStr(item, "farfield (f=") > 0 And Right(item, 3) = "[1]" Then
            SelectTreeItem item
            f = Val(Mid(item, InStr(item, "(f=") + 3))
            FarfieldPlot.Plottype "3d"
            FarfieldPlot.Step 5
            FarfieldPlot.Step2 5
            FarfieldPlot.SetScaleLinear "False"
            FarfieldPlot.SetPlotMode "gain"
            FarfieldPlot.Plot
            cGain.AppendXY f, FarfieldPlot.GetMax
            cRad.AppendXY f, 10 ^ (FarfieldPlot.GetRadiationEfficiency / 10)
            cTot.AppendXY f, 10 ^ (FarfieldPlot.GetTotalEfficiency / 10)
            FarfieldPlot.SetPlotMode "realized gain"
            FarfieldPlot.Plot
            cReal.AppendXY f, FarfieldPlot.GetMax
            n = n + 1
        End If
        item = Resulttree.GetNextItemName(item)
    Loop
    If n = 0 Then
        ReportWarningToWindow "LEAM: no farfield results found. Run the solver first."
        Exit Sub
    End If
    SaveCurve cGain, "Max Gain", "dB"
    SaveCurve cReal, "Max Realized Gain", "dB"
    SaveCurve cRad, "Radiation Efficiency", "1"
    SaveCurve cTot, "Total Efficiency", "1"
End Sub

Sub SaveCurve(c As Object, sName As String, sUnit As String)
    c.SortByX
    c.Title sName
    c.Xlabel "Frequency / GHz"
    c.Ylabel sName & " / " & sUnit
    c.Save "leam_" & Replace(sName, " ", "_") & ".sig"
    c.AddToTree "1D Results\LEAM\" & sName
End Sub
