Attribute VB_Name = "modALM"
Option Explicit

Public Function DeltaCap(F As Double, K As Double, vol As Double, mois As Long, shift As Double) As Double
    Dim T As Double
    Dim d1 As Double

    If (F + shift) <= 0 Or (K + shift) <= 0 Or vol <= 0 Or mois <= 0 Then
        DeltaCap = 0
        Exit Function
    End If

    T = mois / 12#
    d1 = (Log((F + shift) / (K + shift)) + 0.5 * vol * vol * T) / (vol * Sqr(T))
    DeltaCap = Application.WorksheetFunction.Norm_S_Dist(d1, True)
End Function

Public Function DeltaFloor(F As Double, K As Double, vol As Double, mois As Long, shift As Double) As Double
    DeltaFloor = 1# - DeltaCap(F, K, vol, mois, shift)
End Function

Public Sub ImporterDonneesCSV()
    Dim chemin As Variant
    Dim lignes() As String
    Dim contenu As String
    Dim fNum As Integer
    Dim entete As String
    Dim vals() As String
    Dim ws As Worksheet
    Dim wsParam As Worksheet
    Dim i As Long, j As Long, nbLignes As Long
    Dim debutHist As Long, rDst As Long

    chemin = Application.GetOpenFilename("Fichiers CSV (*.csv), *.csv", , "Choisir un fichier CSV BCE")
    If chemin = False Then Exit Sub

    fNum = FreeFile
    Open chemin For Input As #fNum
    contenu = Input$(LOF(fNum), fNum)
    Close #fNum

    contenu = Replace(contenu, vbCrLf, vbLf)
    lignes = Split(contenu, vbLf)
    nbLignes = UBound(lignes)
    Do While nbLignes > 0 And Trim(lignes(nbLignes)) = ""
        nbLignes = nbLignes - 1
    Loop
    If nbLignes < 1 Then
        MsgBox "Fichier CSV vide.", vbExclamation
        Exit Sub
    End If

    Set ws = ThisWorkbook.Worksheets("1_Donnees_BCE")
    Set wsParam = ThisWorkbook.Worksheets("0_Parametres")
    entete = lignes(0)

    Application.ScreenUpdating = False

    If InStr(1, entete, "BETA0", vbTextCompare) > 0 Then
        vals = Split(lignes(nbLignes), ";")
        If UBound(vals) >= 6 Then
            wsParam.Range("C7").Value = vals(0)
            For i = 1 To 6
                ws.Cells(23 + i, 2).Value = Val(Replace(vals(i), ",", "."))
            Next i
            MsgBox "Paramètres Svensson mis à jour (arrêté " & vals(0) & ").", vbInformation
        End If
    ElseIf InStr(1, entete, "FWD_3M", vbTextCompare) > 0 Then
        debutHist = nbLignes - 60
        If debutHist < 1 Then debutHist = 1
        ws.Range("F4:W64").ClearContents
        rDst = 4
        For i = debutHist To nbLignes
            If Trim(lignes(i)) <> "" And rDst <= 64 Then
                vals = Split(lignes(i), ";")
                ws.Cells(rDst, 6).Value = vals(0)
                For j = 1 To 17
                    If j <= UBound(vals) Then
                        ws.Cells(rDst, 6 + j).Value = Val(Replace(vals(j), ",", ".")) / 100#
                    End If
                Next j
                rDst = rDst + 1
            End If
        Next i
        vals = Split(lignes(nbLignes), ";")
        wsParam.Range("C7").Value = vals(0)
        MsgBox "Historique forwards 5 ans mis à jour (" & vals(0) & ").", vbInformation
    Else
        MsgBox "Format CSV non reconnu (attendu : bce_svensson_params_mensuel.csv ou bce_forwards_3m_mensuel_5ans.csv).", vbExclamation
    End If

    Application.Calculate
    Application.ScreenUpdating = True
End Sub

Public Sub GenererMatriceDelta(Optional colScenario As Long = 5)
    Dim wsParam As Worksheet
    Dim wsFwd As Worksheet
    Dim wsDelta As Worksheet
    Dim shiftVal As Double, kMin As Double, pasK As Double, kMax As Double
    Dim nbK As Long, i As Long, m As Long
    Dim fwdArr As Variant, volArr As Variant
    Dim matOut() As Variant, kOut() As Variant
    Dim K As Double

    Set wsParam = ThisWorkbook.Worksheets("0_Parametres")
    Set wsFwd = ThisWorkbook.Worksheets("2_Courbe_Forward")
    Set wsDelta = ThisWorkbook.Worksheets("3_Matrice_Delta")

    shiftVal = wsParam.Range("C9").Value
    kMin = wsParam.Range("C10").Value
    pasK = wsParam.Range("C11").Value
    kMax = wsParam.Range("C12").Value
    nbK = CLng(Round((kMax - kMin) / pasK, 0)) + 1

    fwdArr = wsFwd.Range(wsFwd.Cells(4, colScenario), wsFwd.Cells(171, colScenario)).Value
    volArr = wsFwd.Range("L4:L171").Value

    ReDim kOut(1 To nbK, 1 To 1)
    ReDim matOut(1 To nbK, 1 To 168)

    For i = 1 To nbK
        K = kMin + (i - 1) * pasK
        kOut(i, 1) = K
        For m = 1 To 168
            matOut(i, m) = DeltaCap(CDbl(fwdArr(m, 1)), K, CDbl(volArr(m, 1)), m, shiftVal)
        Next m
    Next i

    Application.ScreenUpdating = False
    wsDelta.Range("A11:FM35").ClearContents
    wsDelta.Range("A1").Value = "Matrice Delta Caplet - Scénario : " & wsFwd.Cells(3, colScenario).Value
    wsDelta.Range("A11").Resize(nbK, 1).Value = kOut
    wsDelta.Range("A11").Resize(nbK, 1).NumberFormat = "0.00%"
    wsDelta.Range("B11").Resize(nbK, 168).Value = matOut
    wsDelta.Range("B11").Resize(nbK, 168).NumberFormat = "0.0%"
    Application.ScreenUpdating = True

    MsgBox "Matrice mise à jour (" & wsFwd.Cells(3, colScenario).Value & ").", vbInformation
End Sub

Public Sub BtnScenarioCentral()
    GenererMatriceDelta 5
End Sub

Public Sub BtnScenarioPlus50()
    GenererMatriceDelta 6
End Sub

Public Sub BtnScenarioMoins50()
    GenererMatriceDelta 7
End Sub

Public Sub BtnScenarioPentification()
    GenererMatriceDelta 10
End Sub

Public Sub BtnScenarioAplatissement()
    GenererMatriceDelta 11
End Sub
