#!/usr/bin/env python3
import sys
import os
import ROOT

from ROOT import RooFit
import uproot

import ROOT

file_path = "./Merged_Jpsi_Skimmed_2022_rapidity0.6_0.9_pT10.0_10.5.root"
tree_name = "ReducedTree"

data_file = ROOT.TFile.Open(file_path)
input_tree = data_file.Get(tree_name)

mMin, mMax = 2.5, 3.5
Jmass = ROOT.RooRealVar("mass", "M(J/psi)", mMin, mMax)

ctMin, ctMax = -0.03, 0.12
Jctau = ROOT.RooRealVar("ctau", "c#tau(J/#psi) [cm]", ctMin, ctMax)

print(">>> 正在加载精简后的数据集...")
data = ROOT.RooDataSet(
    "data", 
    "data", 
    ROOT.RooArgSet(Jmass, Jctau),   # <-- 这里把Jctau添加进数据集
    ROOT.RooFit.Import(input_tree)
)

print(f">>> 成功导入数据！总事件数: {data.numEntries()}")


c1 = ROOT.TCanvas("c1", "Jmass Distribution", 800, 600)

xframe = Jmass.frame(ROOT.RooFit.Bins(100))
xframe.SetTitle("J/psi Mass Distribution;M(J/#psi) [GeV];Events")
data.plotOn(xframe)
xframe.Draw()
c1.SaveAs("Jmass_dist.png")

# 画一下 Jctau 的分布
c2 = ROOT.TCanvas("c2", "Jctau Distribution", 800, 600)
ctau_frame = Jctau.frame(ROOT.RooFit.Bins(100))
ctau_frame.SetTitle("J/psi ctau Distribution;c#tau(J/#psi) [cm];Events")
data.plotOn(ctau_frame)
ctau_frame.Draw()
c2.SaveAs("Jctau_dist.png")


# ================================================================
#  Mass PDF: Signal = f_G * DoubleGauss + (1-f_G) * DoubleCB
# ================================================================
mean = ROOT.RooRealVar("mean", "m_{J/\psi}", 3.0964, 3.08, 3.11)

# 1. 双高斯组分
gSigma1 = ROOT.RooRealVar("gSigma1", "gSigma1", 0.015, 0.010, 0.040)
gSigma2 = ROOT.RooRealVar("gSigma2", "gSigma2", 0.023, 0.013, 0.050)
pdf_gauss1 = ROOT.RooGaussian("pdf_gauss1", "pdf_gauss1", Jmass, mean, gSigma1)
pdf_gauss2 = ROOT.RooGaussian("pdf_gauss2", "pdf_gauss2", Jmass, mean, gSigma2)

# 2. 左侧单尾 CB（只管左边）
cbSigmaL = ROOT.RooRealVar("cbSigmaL", "sigma Left", 0.016, 0.001, 0.035)
cbAlphaL = ROOT.RooRealVar("cbAlphaL", "alpha Left", 1.5, 0., 10.0)  # 正数代表左尾
# cbAlphaL = ROOT.RooRealVar("cbAlphaL", "alpha Left", 1.5, -5.0, 5.0)  # 正数代表左尾
cbNL     = ROOT.RooRealVar("cbNL",     "n Left",     3.5, 1.1, 50.0)
pdf_cb_left = ROOT.RooCBShape("pdf_cb_left", "Left Tail CB", Jmass, mean, cbSigmaL, cbAlphaL, cbNL)

# 3. 左侧单尾 CB（只管左边）
cbSigmaR = ROOT.RooRealVar("cbSigmaR", "sigma Right", 0.016, 0.01, 0.05)
cbAlphaR = ROOT.RooRealVar("cbAlphaR", "alpha Right", 1.5, 0., 5.0)  # 正数代表左尾
cbNR     = ROOT.RooRealVar("cbNR",     "n Right",     3.5, 1.1, 50.0)
pdf_cb_right = ROOT.RooCBShape("pdf_cb_right", "Right Tail CB", Jmass, mean, cbSigmaR, cbAlphaR, cbNR)


# 4. 组合它们
# fracG1: Gauss1 在双高斯中的占比
fracG1 = ROOT.RooRealVar("fracG1", "f_{G,1}", 0.6, 0.0, 1.0)
pdf_doubleGauss = ROOT.RooAddPdf("pdf_doubleGauss", "pdf_doubleGauss", 
                                 ROOT.RooArgList(pdf_gauss1, pdf_gauss2), ROOT.RooArgList(fracG1))
# fracCB1: CBleft 在双CB的占比
# fracCB1: CBleft 在双CB的占比
fracCB1 = ROOT.RooRealVar("fracCB1", "fracCB1", 0.5, 0.0, 1.0)
pdf_doubleCB = ROOT.RooAddPdf("pdf_doubleCB", "pdf_doubleCB", 
                              ROOT.RooArgList(pdf_cb_left, pdf_cb_right), ROOT.RooArgList(fracCB1))

# fracGaussInSig: 总双高斯成分在全部信号中的占比（余下的是 CB 尾巴）
fracGaussInSig = ROOT.RooRealVar("fracGaussInSig", "fracGaussInSig", 0.8, 0.0, 1.0)
pdf_sigMass = ROOT.RooAddPdf("pdf_sigMass", "pdf_sigMass", 
                             ROOT.RooArgList(pdf_doubleGauss, pdf_doubleCB), ROOT.RooArgList(fracGaussInSig))
                             
# Background mass PDF
chebP1 = ROOT.RooRealVar("chebP1", "chebP1", -0.66076225, -2.0, 2.0)
chebP2 = ROOT.RooRealVar("chebP2", "chebP2", 0.030170337 , -2.0, 2.0)
chebP3 = ROOT.RooRealVar("chebP3", "chebP3", 0.053274777, -2.0, 2.0)
pdf_bkgMass = ROOT.RooChebychev("pdf_bkgMass", "pdf_bkgMass", Jmass, ROOT.RooArgList(chebP1, chebP2, chebP3))




# ================================================================
#  Ctau PDF
# ================================================================
# --- Prompt J/psi: Double Gaussian
ctRes_mean = ROOT.RooRealVar("ctRes_mean", "ctRes_mean", 0.0, -0.0001, 0.0001)
ctRes_sig1 = ROOT.RooRealVar("ctRes_sig1", "ctRes_sig1", 2.20688e-03, 0.0005, 0.050)
ctRes_sig2 = ROOT.RooRealVar("ctRes_sig2", "ctRes_sig2", 1.53310e-03, 0.0005, 0.010)
ctRes_sig3 = ROOT.RooRealVar("ctRes_sig3", "ctRes_sig3", 1.53310e-03, 0.0005, 0.010)
ctRes_frac1 = ROOT.RooRealVar("ctRes_frac1", "ctRes_frac1", 8.98616e-01, 0.0, 1.0)
ctRes_frac2 = ROOT.RooRealVar("ctRes_frac2", "ctRes_frac2", 8.98616e-01, 0.0, 1.0)

pdf_ctPrompt_g1 = ROOT.RooGaussian("pdf_ctPrompt_g1", "pdf_ctPrompt_g1", Jctau, ctRes_mean, ctRes_sig1)
pdf_ctPrompt_g2 = ROOT.RooGaussian("pdf_ctPrompt_g2", "pdf_ctPrompt_g2", Jctau, ctRes_mean, ctRes_sig2)
pdf_ctPrompt_g3 = ROOT.RooGaussian("pdf_ctPrompt_g3", "pdf_ctPrompt_g3", Jctau, ctRes_mean, ctRes_sig3)
pdf_ctPrompt_g12 = ROOT.RooAddPdf("pdf_ctPrompt_g12", "pdf_ctPrompt_g12", ROOT.RooArgList(pdf_ctPrompt_g1, pdf_ctPrompt_g2), ROOT.RooArgList(ctRes_frac1))
pdf_ctPrompt = ROOT.RooAddPdf("pdf_ctPrompt", "pdf_ctPrompt", ROOT.RooArgList(pdf_ctPrompt_g12, pdf_ctPrompt_g3), ROOT.RooArgList(ctRes_frac2))



# --- Non-prompt J/psi: 
ctRes_frac3 = ROOT.RooRealVar("ctRes_frac3", "ctRes_frac3", 8.98616e-01, 0.0, 1.0)
ctNonPrompt_tau = ROOT.RooRealVar("ctNonPrompt_tau", "ctNonPrompt_tau", 3.53161e-02, 0.005, 0.15)
resModel_g1 = ROOT.RooGaussModel("resModel_g1", "resModel_g1", Jctau, ctRes_mean, ctRes_sig1)
resModel_g2 = ROOT.RooGaussModel("resModel_g2", "resModel_g2", Jctau, ctRes_mean, ctRes_sig2)
resModel_sum = ROOT.RooAddModel("resModel_sum", "resModel_sum", ROOT.RooArgList(resModel_g1, resModel_g2), ROOT.RooArgList(ctRes_frac3))
pdf_ctNonPrompt = ROOT.RooDecay("pdf_ctNonPrompt", "pdf_ctNonPrompt", Jctau, ctNonPrompt_tau, resModel_sum, ROOT.RooDecay.SingleSided)

# --- Background ctau
# ================================================================
#  Background ctau (终极双高斯解析卷积版本)
# ================================================================
ctBkg_mean = ROOT.RooRealVar("ctBkg_mean", "ctBkg_mean", 0.0, -0.002, 0.002)

# --- 1. 定义两个独立的高斯分辨率模型 ---
# 严格限制宽度范围，防止参数交叉，确保一个负责窄核心，一个负责宽底座
ctBkg_sig1 = ROOT.RooRealVar("ctBkg_sig1", "ctBkg_sig1", 0.0015, 0.0005, 0.0035)
ctBkg_sig2 = ROOT.RooRealVar("ctBkg_sig2", "ctBkg_sig2", 0.0050, 0.0036, 0.0200)
ctBkg_frac1 = ROOT.RooRealVar("ctBkg_frac1", "ctBkg_frac1", 0.75, 0.0, 1.0)

resModelBkg_g1 = ROOT.RooGaussModel("resModelBkg_g1", "Bkg Gauss Model 1", Jctau, ctBkg_mean, ctBkg_sig1)
resModelBkg_g2 = ROOT.RooGaussModel("resModelBkg_g2", "Bkg Gauss Model 2", Jctau, ctBkg_mean, ctBkg_sig2)

# --- 2. 组装成双高斯分辨率模型 (RooAddModel) ---
resModelBkg_sum = ROOT.RooAddModel(
    "resModelBkg_sum", "Bkg Combined Res Model", 
    ROOT.RooArgList(resModelBkg_g1, resModelBkg_g2), 
    ROOT.RooArgList(ctBkg_frac1)
)

# --- 3. Prompt Background 组分 ---
# 直接复用组装好的双高斯分辨率模型作为 Prompt PDF
pdf_ctBkg_prompt = resModelBkg_sum

# --- 4. Right Lifetime Tail (双高斯模型卷积正向指数) ---
ctBkg_tau_right = ROOT.RooRealVar("ctBkg_tau_right", "Bkg Tau Right", 0.03, 0.005, 0.2)
pdf_ctBkg_tailRight = ROOT.RooDecay(
    "pdf_ctBkg_tailRight", "Bkg Right Tail", 
    Jctau, ctBkg_tau_right, resModelBkg_sum, # 传入双高斯模型
    ROOT.RooDecay.SingleSided
)

# --- 5. Left Lifetime Tail (双高斯模型卷积反向指数) ---
decay_Inverted = 1 
ctBkg_tau_left = ROOT.RooRealVar("ctBkg_tau_left", "Bkg Tau Left", 0.005, 0.0001, 0.02)
pdf_ctBkg_tailLeft = ROOT.RooDecay(
    "pdf_ctBkg_tailLeft", "Bkg Left Tail", 
    Jctau, ctBkg_tau_left, resModelBkg_sum, # 传入双高斯模型
    decay_Inverted
)

# --- 6. 组合最终的本底总 PDF ---
ctBkg_f_prompt = ROOT.RooRealVar("ctBkg_f_prompt", "Bkg fraction of Prompt", 0.4, 0.0, 1.0)
ctBkg_f_right  = ROOT.RooRealVar("ctBkg_f_right",  "Bkg fraction of Right Tail", 0.5, 0.0, 1.0)

pdf_ctBkg = ROOT.RooAddPdf(
    "pdf_ctBkg", "Final Background ctau PDF", 
    ROOT.RooArgList(pdf_ctBkg_prompt, pdf_ctBkg_tailRight, pdf_ctBkg_tailLeft), 
    ROOT.RooArgList(ctBkg_f_prompt, ctBkg_f_right)
)
# ctBkg_mean = ROOT.RooRealVar("ctBkg_mean", "ctBkg_mean", 0.00000, -0.1, 0.1)
# ctBkg_sig1 = ROOT.RooRealVar("ctBkg_sig1", "ctBkg_sig1", 1.26525e-03, 1e-5, 0.010)
# ctBkg_sig2 = ROOT.RooRealVar("ctBkg_sig2", "ctBkg_sig2", 4.49349e-03, 1e-5, 0.100)
# ctBkg_frac1 = ROOT.RooRealVar("ctBkg_frac1", "ctBkg_frac1", 8.00939e-01, 0.0, 1.0)

# pdf_ctBkg_g1 = ROOT.RooGaussian("pdf_ctBkg_g1", "pdf_ctBkg_g1", Jctau, ctBkg_mean, ctBkg_sig1)
# pdf_ctBkg_g2 = ROOT.RooGaussian("pdf_ctBkg_g2", "pdf_ctBkg_g2", Jctau, ctBkg_mean, ctBkg_sig2)
# pdf_ctBkg_prompt = ROOT.RooAddPdf("pdf_ctBkg_prompt", "pdf_ctBkg_prompt", ROOT.RooArgList(pdf_ctBkg_g1, pdf_ctBkg_g2), ROOT.RooArgList(ctBkg_frac1))

# ctBkg_tau = ROOT.RooRealVar("ctBkg_tau", "ctBkg_tau", 0.01, 1e-5, 1.0)
# resModelBkg_g1 = ROOT.RooGaussModel("resModelBkg_g1", "resModelBkg_g1", Jctau, ctBkg_mean, ctBkg_sig1)
# resModelBkg_g2 = ROOT.RooGaussModel("resModelBkg_g2", "resModelBkg_g2", Jctau, ctBkg_mean, ctBkg_sig2)
# resModelBkg_sum = ROOT.RooAddModel("resModelBkg_sum", "resModelBkg_sum", ROOT.RooArgList(resModelBkg_g1, resModelBkg_g2), ROOT.RooArgList(ctBkg_frac1))
# pdf_ctBkg_tail = ROOT.RooDecay("pdf_ctBkg_tail", "pdf_ctBkg_tail", Jctau, ctBkg_tau, resModelBkg_sum, ROOT.RooDecay.SingleSided)

# ctBkg_fracPrompt = ROOT.RooRealVar("ctBkg_fracPrompt", "ctBkg_fracPrompt", 1.76983e-02, 0.0, 1.0)
# pdf_ctBkg = ROOT.RooAddPdf("pdf_ctBkg", "pdf_ctBkg", ROOT.RooArgList(pdf_ctBkg_prompt, pdf_ctBkg_tail), ROOT.RooArgList(ctBkg_fracPrompt))

# ================================================================
#  2D total PDF: 3 components
# ================================================================
pdf_promptJpsi = ROOT.RooProdPdf("pdf_promptJpsi", "Prompt J/#psi (mass x ctau)", ROOT.RooArgList(pdf_sigMass, pdf_ctPrompt))
pdf_nonPromptJpsi = ROOT.RooProdPdf("pdf_nonPromptJpsi", "Non-prompt J/#psi (mass x ctau)", ROOT.RooArgList(pdf_sigMass, pdf_ctNonPrompt))
pdf_bkg = ROOT.RooProdPdf("pdf_bkg", "Combinatorial bkg (mass x ctau)", ROOT.RooArgList(pdf_bkgMass, pdf_ctBkg))

# 总数、信号、背景 yield
# totalEntries = len(mass)
totalEntries = data.numEntries()
nPrompt = ROOT.RooRealVar("nPrompt", "nPrompt", totalEntries * 0.5, 0, totalEntries)
nNonPrompt = ROOT.RooRealVar("nNonPrompt", "nNonPrompt", totalEntries * 0.3, 0,  totalEntries)
nBkg = ROOT.RooRealVar("nBkg", "nBkg", totalEntries * 0.2, 0,  totalEntries)

# 总PDF（1D）
pdf_total = ROOT.RooAddPdf("pdf_total", "Total 2D PDF", 
                            ROOT.RooArgList(pdf_promptJpsi, pdf_nonPromptJpsi, pdf_bkg), 
                            ROOT.RooArgList(nPrompt, nNonPrompt, nBkg))

JOBNUM = 0
myseed = JOBNUM
myseed_R = ROOT.TRandom3(myseed)   

cbAlphaL.setVal(4.9770999 + myseed_R.Uniform(-1,1))
cbAlphaR.setVal(0.32946295 + myseed_R.Uniform(-1,1))
cbNL.setVal(1.1001213 + myseed_R.Uniform(-0.1,0.1))
cbNR.setVal(1.1001162 + myseed_R.Uniform(-0.1,0.1))
cbSigmaL.setVal(0.0050181123 + myseed_R.Uniform(-0.001,0.001))
cbSigmaR.setVal(0.040315067  + myseed_R.Uniform(-0.001,0.001))
chebP1.setVal(-0.1210705 + myseed_R.Uniform(-0.1,0.1))
chebP2.setVal(-0.098898918 + myseed_R.Uniform(-0.1,0.1))
chebP3.setVal(-0.27450534 + myseed_R.Uniform(-0.1,0.1))
ctBkg_f_prompt.setVal(0.1497091 + myseed_R.Uniform(-0.1,0.1))
ctBkg_f_right.setVal(0.73010626 + myseed_R.Uniform(-0.1,0.1))
ctBkg_frac1.setVal(0.39952204 + myseed_R.Uniform(-0.1,0.1))
ctBkg_mean.setVal(6.5587646e-05 + myseed_R.Uniform(-0.001,0.001))
ctBkg_sig1.setVal(0.0018069213 + myseed_R.Uniform(-0.0001,0.0001))
ctBkg_sig2.setVal(0.0036045979 + myseed_R.Uniform(-0.0001,0.0001))
ctBkg_tau_left.setVal(0.012588601 + myseed_R.Uniform(-0.001,0.001))
ctBkg_tau_right.setVal(0.065129147 + myseed_R.Uniform(-0.001,0.001))
ctNonPrompt_tau.setVal(0.037107806 + myseed_R.Uniform(-0.001,0.001))
ctRes_frac1.setVal(0.60460739 + myseed_R.Uniform(-0.1,0.1))
ctRes_frac2.setVal(0.9411862 + myseed_R.Uniform(-0.1,0.1))
ctRes_frac3.setVal(0.34224434 + myseed_R.Uniform(-0.1,0.1))
ctRes_mean.setVal(4.5059156e-05)
ctRes_sig1.setVal(0.00080095692 + myseed_R.Uniform(-0.001,0.001))
ctRes_sig2.setVal(0.001773384 + myseed_R.Uniform(-0.001,0.001))
ctRes_sig3.setVal(0.00052525272 + myseed_R.Uniform(-0.001,0.001))
fracCB1.setVal(0.034625593 + myseed_R.Uniform(-0.1,0.1))
fracG1.setVal(0.68873064 + myseed_R.Uniform(-0.1,0.1))
fracGaussInSig.setVal(0.78135502 + myseed_R.Uniform(-0.1,0.1))
gSigma1.setVal(0.039894428 + myseed_R.Uniform(-0.001,0.001))
gSigma2.setVal(0.025570624 + myseed_R.Uniform(-0.001,0.001))
mean.setVal(3.0945947 + myseed_R.Uniform(-0.01,0.01))




# cbAlphaL.setConstant(True)
# cbAlphaR.setConstant(True)
# cbNL.setConstant(True)
# # cbNR.setConstant(True)
# cbSigmaL.setConstant(True)
# cbSigmaR.setConstant(True)
# chebP1.setConstant(True)
# chebP2.setConstant(True)
# chebP3.setConstant(True)

# ctBkg_frac1.setConstant(True)
# ctBkg_fracPrompt.setConstant(True)
# ctBkg_mean.setConstant(True)
# ctBkg_sig1.setConstant(True)
# ctBkg_sig2.setConstant(True)
# ctBkg_tau.setConstant(True)
# ctNonPrompt_tau.setConstant(True)

# ctRes_frac1.setConstant(True)
# ctRes_mean.setConstant(True)
# ctRes_sig1.setConstant(True)
# ctRes_sig2.setConstant(True)

# fracL.setConstant(True)
# fracG.setConstant(True)
# fracGaussInSig.setConstant(True)
# gSigma1.setConstant(True)
# gSigma2.setConstant(True)
# mean.setConstant(True)
# nBkg.setConstant(True)
# nNonPrompt.setConstant(True)
# nPrompt.setConstant(True)



# cbAlphaL.setVal(0.70709599 + myseed_R.Uniform(-0.01,0.01))
# cbAlphaR.setVal(-2.9125026 + myseed_R.Uniform(-0.01,0.01))
# cbNL.setVal(2.1619891 + myseed_R.Uniform(-0.01,0.01))
# cbNR.setVal(0.010000477 + myseed_R.Uniform(-0.01,0.01))
# cbSigmaL.setVal(0.015840115 + myseed_R.Uniform(-0.01,0.01))
# cbSigmaR.setVal(0.017158087 + myseed_R.Uniform(-0.01,0.01))
# chebP1.setVal(-0.64952708 + myseed_R.Uniform(-0.01,0.01))
# chebP2.setVal(0.026988037 + myseed_R.Uniform(-0.01,0.01))
# chebP3.setVal(0.064034943 + myseed_R.Uniform(-0.01,0.01))

# ctBkg_frac1.setVal(0.59939888 + myseed_R.Uniform(-0.0005,0.0005))
# ctBkg_fracPrompt.setVal(0.26593453 + myseed_R.Uniform(-0.0005,0.0005))
# ctBkg_mean.setVal(9.9989384e-06 + myseed_R.Uniform(-0.01,0.01))
# ctBkg_sig1.setVal(0.0029977182 + myseed_R.Uniform(-0.0005,0.0005))
# ctBkg_sig2.setVal(0.0098377881 + myseed_R.Uniform(-0.0005,0.0005))
# ctBkg_tau.setVal(0.037924782 + myseed_R.Uniform(-0.0005,0.0005))
# ctNonPrompt_tau.setVal(0.037369346 + myseed_R.Uniform(-500,500))

# ctRes_frac1.setVal(0.26598022 + myseed_R.Uniform(-0.01,0.01))
# ctRes_mean.setVal(7.5366251e-07 + myseed_R.Uniform(-0.01,0.01))
# ctRes_sig1.setVal(0.0033654143 + myseed_R.Uniform(-0.01,0.01))
# ctRes_sig2.setVal(0.0016979098 + myseed_R.Uniform(-0.01,0.01))

# fracL.setVal(0.66795766 + myseed_R.Uniform(-0.01,0.01))
# fracG.setVal(0.61092989 + myseed_R.Uniform(-0.01,0.01))
# fracGaussInSig.setVal(0.73983818 + myseed_R.Uniform(-0.01,0.01))
# gSigma1.setVal(0.015572954 + myseed_R.Uniform(-0.01,0.01))
# gSigma2.setVal(0.022607961 + myseed_R.Uniform(-0.01,0.01))
# mean.setVal(3.0943642 + myseed_R.Uniform(-0.01,0.01))
# nBkg.setVal(148240.51 + myseed_R.Uniform(-500,500))
# nNonPrompt.setVal(327139.31 + myseed_R.Uniform(-500,500))
# nPrompt.setVal(675141.53 + myseed_R.Uniform(-500,500))



# 拟合
fitResult = pdf_total.fitTo(data,
                            RooFit.Extended(ROOT.kTRUE),
                            RooFit.Save(ROOT.kTRUE),
                            RooFit.Minimizer("Minuit2", "Migrad"),
                            RooFit.Strategy(0),
                            RooFit.NumCPU(4))

fitEDM = fitResult.edm()
fitStatus = fitResult.status()
fitCovQ = fitResult.covQual()

# 打印拟合的主要结果
print("==== 拟合结果 ====")
print(f"EDM: {fitEDM}")
print(f"Fit status: {fitStatus}")
print(f"Covariance quality: {fitCovQ}")
print("详细参数结果：")
fitResult.Print()

print("\n# ====== 直接可用的参数赋值（可复制粘贴） ======")
for par in fitResult.floatParsFinal():
    print(f"{par.GetName()}.setVal({par.getVal():.8g} )")
print("# ====== End of parameter assignment ======\n")


# 只有当拟合成功（fitStatus == 0 且 fitCovQ == 3）时，才进行后续绘图等操作
if fitStatus == 0 and fitCovQ == 3:
# if fitStatus == 0:

    # =================== Mass Plot ===========================
    nBinsM = 100
    mBinWidth = (mMax - mMin) / nBinsM

    # 设置画图的范围和分bin
    frameMass = Jmass.frame(RooFit.Range(mMin, mMax), RooFit.Bins(nBinsM))
    data.plotOn(frameMass, RooFit.Name("dataPoints"))
    pdf_total.plotOn(frameMass, RooFit.Name("totalFit"))
    pdf_total.plotOn(frameMass, RooFit.Name("sigFit"), RooFit.Components("pdf_sigMass"), RooFit.LineColor(ROOT.kRed))
    pdf_total.plotOn(frameMass, RooFit.Name("bkgFit"), RooFit.Components("pdf_bkgMass"), RooFit.LineColor(ROOT.kGreen))

    frameMass.SetTitle("")
    frameMass.GetXaxis().SetTitle("")
    frameMass.GetXaxis().SetTitleSize(0.034)
    frameMass.GetXaxis().SetLabelSize(0)
    frameMass.GetXaxis().SetTickLength(0)
    frameMass.GetYaxis().SetTitle(f"Events / ( {mBinWidth:.3f} GeV )")
    frameMass.GetYaxis().SetTitleSize(0.040)
    frameMass.GetYaxis().SetTitleOffset(1.36)
    frameMass.GetYaxis().SetLabelSize(0.045)

    # ==== 计算并打印chi2 ====
    # RooFit的RooPlot自带chi2方法
    chi2_mass = frameMass.chiSquare("totalFit", "dataPoints", fitResult.floatParsFinal().getSize())
    print(f"Chi2/Ndof (Mass totalFit): {chi2_mass:.3f}")

    pullHistMass = frameMass.pullHist("dataPoints", "totalFit")
    frameMassPull = Jmass.frame(RooFit.Range(mMin, mMax), RooFit.Bins(nBinsM))
    frameMassPull.addPlotable(pullHistMass, "p")
    frameMassPull.SetTitle("")
    frameMassPull.GetXaxis().SetTitle("m(#mu^{+}#mu^{-}) [GeV]")
    frameMassPull.GetXaxis().SetTitleSize(0.13)
    frameMassPull.GetXaxis().SetLabelSize(0.10)
    frameMassPull.GetXaxis().SetTitleOffset(1.0)
    frameMassPull.GetYaxis().SetTitle("Pull")
    frameMassPull.GetYaxis().SetTitleSize(0.13)
    frameMassPull.GetYaxis().SetLabelSize(0.10)
    frameMassPull.GetYaxis().SetTitleOffset(0.35)
    frameMassPull.GetYaxis().SetNdivisions(305)

    canvMass = ROOT.TCanvas("canvMass", "canvMass", 800, 700)
    canvMass.cd()

    padMassMain = ROOT.TPad("padMassMain", "padMassMain", 0, 0.25, 1, 1.0)
    padMassMain.SetTopMargin(0.08)
    padMassMain.SetBottomMargin(0.01)
    padMassMain.SetLeftMargin(0.12)
    padMassMain.SetRightMargin(0.05)
    padMassMain.Draw()
    padMassMain.cd()

    # 设置Log Y坐标以更明显看出拟合不好之处
    padMassMain.SetLogy()
    frameMass.Draw()

    legMass = ROOT.TLegend(0.62, 0.55, 0.93, 0.88)
    legMass.SetTextSize(0.042)
    legMass.SetBorderSize(0)
    legMass.SetFillStyle(0)
    legMass.AddEntry(frameMass.findObject("dataPoints"), "Data", "lpe")
    legMass.AddEntry(frameMass.findObject("totalFit"), "Total fit", "l")
    legMass.AddEntry(frameMass.findObject("sigFit"), "Signal", "l")
    legMass.AddEntry(frameMass.findObject("bkgFit"), "Background", "l")
    legMass.Draw()

    canvMass.cd()
    padMassPull = ROOT.TPad("padMassPull", "padMassPull", 0, 0.0, 1, 0.25)
    padMassPull.SetTopMargin(0.01)
    padMassPull.SetBottomMargin(0.35)
    padMassPull.SetLeftMargin(0.12)
    padMassPull.SetRightMargin(0.05)
    padMassPull.Draw()
    padMassPull.cd()
    frameMassPull.Draw()

    canvMass.SaveAs(f"JpsiMass_{JOBNUM}.png")

    # ----------- 细节（如3.14-3.2）的小区间绘图 ----------
    detail_mMin = 3.14
    detail_mMax = 3.2
    detail_nBinsM = int((detail_mMax - detail_mMin) / mBinWidth)

    frameMassDetail = Jmass.frame(RooFit.Range(detail_mMin, detail_mMax), RooFit.Bins(detail_nBinsM))
    data.plotOn(frameMassDetail, RooFit.Name("dataPoints"))
    pdf_total.plotOn(frameMassDetail, RooFit.Name("totalFit"))
    pdf_total.plotOn(frameMassDetail, RooFit.Name("sigFit"), RooFit.Components("pdf_sigMass"), RooFit.LineColor(ROOT.kRed))
    pdf_total.plotOn(frameMassDetail, RooFit.Name("bkgFit"), RooFit.Components("pdf_bkgMass"), RooFit.LineColor(ROOT.kGreen))

    frameMassDetail.SetTitle("")
    frameMassDetail.GetXaxis().SetTitle("")

    frameMassDetail.GetXaxis().SetTitleSize(0.034)
    frameMassDetail.GetXaxis().SetLabelSize(0)
    frameMassDetail.GetXaxis().SetTickLength(0)
    frameMassDetail.GetYaxis().SetTitle(f"Events / ({mBinWidth:.3f} GeV)")
    frameMassDetail.GetYaxis().SetTitleSize(0.040)
    frameMassDetail.GetYaxis().SetTitleOffset(1.36)
    frameMassDetail.GetYaxis().SetLabelSize(0.045)

    # ==== 计算并打印chi2（细节区间）====
    chi2_mass_detail = frameMassDetail.chiSquare("totalFit", "dataPoints", fitResult.floatParsFinal().getSize())
    print(f"Chi2/Ndof (Detail window): {chi2_mass_detail:.3f}")

    pullHistMassDetail = frameMassDetail.pullHist("dataPoints", "totalFit")
    frameMassPullDetail = Jmass.frame(RooFit.Range(detail_mMin, detail_mMax), RooFit.Bins(detail_nBinsM))
    frameMassPullDetail.addPlotable(pullHistMassDetail, "p")
    frameMassPullDetail.SetTitle("")
    frameMassPullDetail.GetXaxis().SetTitle("m(#mu^{+}#mu^{-}) [GeV]")
    frameMassPullDetail.GetXaxis().SetTitleSize(0.13)
    frameMassPullDetail.GetXaxis().SetLabelSize(0.10)
    frameMassPullDetail.GetXaxis().SetTitleOffset(1.0)
    frameMassPullDetail.GetYaxis().SetTitle("Pull")
    frameMassPullDetail.GetYaxis().SetTitleSize(0.13)
    frameMassPullDetail.GetYaxis().SetLabelSize(0.10)
    frameMassPullDetail.GetYaxis().SetTitleOffset(0.35)
    frameMassPullDetail.GetYaxis().SetNdivisions(305)

    canvMassDetail = ROOT.TCanvas("canvMassDetail", "canvMassDetail", 800, 700)
    canvMassDetail.cd()

    padMassMainDetail = ROOT.TPad("padMassMainDetail", "padMassMainDetail", 0, 0.25, 1, 1.0)
    padMassMainDetail.SetTopMargin(0.08)
    padMassMainDetail.SetBottomMargin(0.01)
    padMassMainDetail.SetLeftMargin(0.12)
    padMassMainDetail.SetRightMargin(0.05)
    padMassMainDetail.Draw()
    padMassMainDetail.cd()

    # 设置Log Y坐标以更明显看出细节区拟合不好之处
    padMassMainDetail.SetLogy()
    frameMassDetail.Draw()

    legMassDetail = ROOT.TLegend(0.62, 0.55, 0.93, 0.88)
    legMassDetail.SetTextSize(0.042)
    legMassDetail.SetBorderSize(0)
    legMassDetail.SetFillStyle(0)
    legMassDetail.AddEntry(frameMassDetail.findObject("dataPoints"), "Data", "lpe")
    legMassDetail.AddEntry(frameMassDetail.findObject("totalFit"), "Total fit", "l")
    legMassDetail.AddEntry(frameMassDetail.findObject("sigFit"), "Signal", "l")
    legMassDetail.AddEntry(frameMassDetail.findObject("bkgFit"), "Background", "l")
    legMassDetail.Draw()

    canvMassDetail.cd()
    padMassPullDetail = ROOT.TPad("padMassPullDetail", "padMassPullDetail", 0, 0.0, 1, 0.25)
    padMassPullDetail.SetTopMargin(0.01)
    padMassPullDetail.SetBottomMargin(0.35)
    padMassPullDetail.SetLeftMargin(0.12)
    padMassPullDetail.SetRightMargin(0.05)
    padMassPullDetail.Draw()
    padMassPullDetail.cd()
    frameMassPullDetail.Draw()

    canvMassDetail.SaveAs(f"JpsiMassDetail_{JOBNUM}.png")


    # ================================================================
    #  Plot 2: Pseudo-proper decay length (ctau) distribution
    # ================================================================
    nBinsCt = 50
    ctBinWidth = (ctMax - ctMin) / nBinsCt

    frameCtau = Jctau.frame()
    data.plotOn(frameCtau, RooFit.Name("dataPoints"))
    pdf_total.plotOn(frameCtau, RooFit.Name("totalFit"))
    pdf_total.plotOn(frameCtau, RooFit.Name("promptFit"), RooFit.Components("pdf_ctPrompt"), RooFit.LineColor(ROOT.kRed))
    pdf_total.plotOn(frameCtau, RooFit.Name("nonPromptFit"), RooFit.Components("pdf_ctNonPrompt"), RooFit.LineColor(ROOT.kBlack))
    pdf_total.plotOn(frameCtau, RooFit.Name("bkgFit"), RooFit.Components("pdf_ctBkg"), RooFit.LineColor(ROOT.kGreen))

    frameCtau.SetTitle("")
    frameCtau.GetXaxis().SetTitle("")
    frameCtau.GetXaxis().SetLabelSize(0)
    frameCtau.GetXaxis().SetTickLength(0)
    frameCtau.GetYaxis().SetTitle(f"Events / ( {ctBinWidth:.4f} cm )")
    frameCtau.GetYaxis().SetTitleSize(0.045)
    frameCtau.GetYaxis().SetTitleOffset(1.15)
    frameCtau.GetYaxis().SetLabelSize(0.045)
    frameCtau.SetMinimum(1e-3)
    frameCtau.SetStats(0)

    # ==== Chi2 calculation for ctau full range plot ====
    # ==== 计算并打印chi2 ====
    # RooFit的RooPlot自带chi2方法
    chi2_ctau = frameCtau.chiSquare("totalFit", "dataPoints", fitResult.floatParsFinal().getSize())
    print(f"Chi2/Ndof (Ctau totalFit): {chi2_ctau:.3f}")

    pullHistCtau = frameCtau.pullHist("dataPoints", "totalFit")
    frameCtauPull = Jctau.frame(RooFit.Range(ctMin, ctMax), RooFit.Bins(nBinsCt))
    frameCtauPull.addPlotable(pullHistCtau, "P")
    frameCtauPull.SetTitle("")
    frameCtauPull.GetXaxis().SetTitle("c#tau(#mu^{+}#mu^{-}) [cm]")
    frameCtauPull.GetXaxis().SetTitleSize(0.15)
    frameCtauPull.GetXaxis().SetLabelSize(0.10)
    frameCtauPull.GetXaxis().SetTitleOffset(1.0)
    frameCtauPull.GetYaxis().SetTitle("Pull")
    frameCtauPull.GetYaxis().SetTitleSize(0.13)
    frameCtauPull.GetYaxis().SetLabelSize(0.10)
    frameCtauPull.GetYaxis().SetTitleOffset(0.35)
    frameCtauPull.GetYaxis().SetNdivisions(305)

    canvCtau = ROOT.TCanvas("canvCtau", "canvCtau", 800, 700)
    canvCtau.cd()

    padCtauMain = ROOT.TPad("padCtauMain", "padCtauMain", 0, 0.25, 1, 1.0)
    padCtauMain.SetTopMargin(0.08)
    padCtauMain.SetBottomMargin(0.01)
    padCtauMain.SetLeftMargin(0.14)
    padCtauMain.SetRightMargin(0.05)
    padCtauMain.SetLogy(ROOT.kTRUE)
    padCtauMain.Draw()
    padCtauMain.cd()
    frameCtau.Draw()

    legCtau = ROOT.TLegend(0.55, 0.15, 0.92, 0.48)
    legCtau.SetTextSize(0.042)
    legCtau.SetBorderSize(0)
    legCtau.SetFillStyle(0)
    legCtau.AddEntry(frameCtau.findObject("dataPoints"), "Data", "lpe")
    legCtau.AddEntry(frameCtau.findObject("totalFit"), "Total fit", "l")
    legCtau.AddEntry(frameCtau.findObject("promptFit"), "Prompt J/#psi", "l")
    legCtau.AddEntry(frameCtau.findObject("nonPromptFit"), "Non-prompt J/#psi", "l")
    legCtau.AddEntry(frameCtau.findObject("bkgFit"), "Background", "l")
    legCtau.Draw()

    canvCtau.cd()
    padCtauPull = ROOT.TPad("padCtauPull", "padCtauPull", 0, 0.0, 1, 0.25)
    padCtauPull.SetTopMargin(0.01)
    padCtauPull.SetBottomMargin(0.35)
    padCtauPull.SetLeftMargin(0.14)
    padCtauPull.SetRightMargin(0.05)
    padCtauPull.Draw()
    padCtauPull.cd()
    frameCtauPull.Draw()

    canvCtau.SaveAs(f"JpsiCtau_{JOBNUM}.png")


    # ======================
    #  Zoom-in: -0.02 < ctau < 0.02
    # ======================
    zoomMin = -0.005
    zoomMax = 0.005
    nBinsCtZoom = 50  # You can adjust the binning if needed
    ctBinWidthZoom = (zoomMax - zoomMin) / nBinsCtZoom

    frameCtauZoom = Jctau.frame(RooFit.Range(zoomMin, zoomMax), RooFit.Bins(nBinsCtZoom))
    data.plotOn(frameCtauZoom, RooFit.Name("dataPoints"))
    pdf_total.plotOn(frameCtauZoom, RooFit.Name("totalFit"))
    pdf_total.plotOn(frameCtauZoom, RooFit.Name("promptFit"), RooFit.Components("pdf_ctPrompt"), RooFit.LineColor(ROOT.kRed))
    pdf_total.plotOn(frameCtauZoom, RooFit.Name("nonPromptFit"), RooFit.Components("pdf_ctNonPrompt"), RooFit.LineColor(ROOT.kBlack))
    pdf_total.plotOn(frameCtauZoom, RooFit.Name("bkgFit"), RooFit.Components("pdf_ctBkg"), RooFit.LineColor(ROOT.kGreen))

    frameCtauZoom.SetTitle("")
    frameCtauZoom.GetXaxis().SetTitle("")
    frameCtauZoom.GetXaxis().SetLabelSize(0)
    frameCtauZoom.GetXaxis().SetTickLength(0)
    frameCtauZoom.GetYaxis().SetTitle(f"Events / ( {ctBinWidthZoom:.4f} cm )")
    frameCtauZoom.GetYaxis().SetTitleSize(0.045)
    frameCtauZoom.GetYaxis().SetTitleOffset(1.15)
    frameCtauZoom.GetYaxis().SetLabelSize(0.045)
    # Set Y axis range to 10^2 (100) to 10^5 (100000) as requested
    frameCtauZoom.SetMinimum(1e3)
    frameCtauZoom.SetMaximum(5e4)
    frameCtauZoom.SetStats(0)

    # ==== Chi2 calculation for ctau zoom-in plot ====
    chi2_ctau_detail = frameCtauZoom.chiSquare("totalFit", "dataPoints", fitResult.floatParsFinal().getSize())
    print(f"Chi2/Ndof (ctau detail totalFit): {chi2_ctau_detail:.3f}")

    pullHistCtauZoom = frameCtauZoom.pullHist("dataPoints", "totalFit")
    frameCtauPullZoom = Jctau.frame(RooFit.Range(zoomMin, zoomMax), RooFit.Bins(nBinsCtZoom))
    frameCtauPullZoom.addPlotable(pullHistCtauZoom, "P")
    frameCtauPullZoom.SetTitle("")
    frameCtauPullZoom.GetXaxis().SetTitle("c#tau(#mu^{+}#mu^{-}) [cm]")
    frameCtauPullZoom.GetXaxis().SetTitleSize(0.15)
    frameCtauPullZoom.GetXaxis().SetLabelSize(0.10)
    frameCtauPullZoom.GetXaxis().SetTitleOffset(1.0)
    frameCtauPullZoom.GetYaxis().SetTitle("Pull")
    frameCtauPullZoom.GetYaxis().SetTitleSize(0.13)
    frameCtauPullZoom.GetYaxis().SetLabelSize(0.10)
    frameCtauPullZoom.GetYaxis().SetTitleOffset(0.35)
    frameCtauPullZoom.GetYaxis().SetNdivisions(305)

    canvCtauZoom = ROOT.TCanvas("canvCtauZoom", "canvCtauZoom", 800, 700)
    canvCtauZoom.cd()

    padCtauMainZoom = ROOT.TPad("padCtauMainZoom", "padCtauMainZoom", 0, 0.25, 1, 1.0)
    padCtauMainZoom.SetTopMargin(0.08)
    padCtauMainZoom.SetBottomMargin(0.01)
    padCtauMainZoom.SetLeftMargin(0.14)
    padCtauMainZoom.SetRightMargin(0.05)
    padCtauMainZoom.SetLogy(ROOT.kTRUE)
    padCtauMainZoom.Draw()
    padCtauMainZoom.cd()
    frameCtauZoom.Draw()

    legCtauZoom = ROOT.TLegend(0.55, 0.15, 0.92, 0.48)
    legCtauZoom.SetTextSize(0.042)
    legCtauZoom.SetBorderSize(0)
    legCtauZoom.SetFillStyle(0)
    legCtauZoom.AddEntry(frameCtauZoom.findObject("dataPoints"), "Data", "lpe")
    legCtauZoom.AddEntry(frameCtauZoom.findObject("totalFit"), "Total fit", "l")
    legCtauZoom.AddEntry(frameCtauZoom.findObject("promptFit"), "Prompt J/#psi", "l")
    legCtauZoom.AddEntry(frameCtauZoom.findObject("nonPromptFit"), "Non-prompt J/#psi", "l")
    legCtauZoom.AddEntry(frameCtauZoom.findObject("bkgFit"), "Background", "l")
    legCtauZoom.Draw()

    canvCtauZoom.cd()
    padCtauPullZoom = ROOT.TPad("padCtauPullZoom", "padCtauPullZoom", 0, 0.0, 1, 0.25)
    padCtauPullZoom.SetTopMargin(0.01)
    padCtauPullZoom.SetBottomMargin(0.35)
    padCtauPullZoom.SetLeftMargin(0.14)
    padCtauPullZoom.SetRightMargin(0.05)
    padCtauPullZoom.Draw()
    padCtauPullZoom.cd()
    frameCtauPullZoom.Draw()

    canvCtauZoom.SaveAs(f"JpsiCtau_{JOBNUM}_ctauzoom.png")