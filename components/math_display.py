# -*- coding: utf-8 -*-
r"""
Tiện ích định dạng ký hiệu Toán học / Dược động học trên giao diện UI và Trợ giúp.
Chỉ phục vụ hiển thị (HTML sub/sup, KaTeX $...$, Unicode Canvas, chuẩn hóa tìm kiếm);
không làm thay đổi khóa DataFrame, khóa session_state hay thuật toán tính toán.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Tuple


# Bảng quy đổi đồng bộ cho HTML (<table>, <div>, Plotly) và KaTeX ($...$).
# Sắp xếp từ chuỗi dài/cụ thể đến ngắn trong regex một lượt để không bị lồng thẻ.
_SYMBOL_SPEC: List[Tuple[str, str, str]] = [
    # Thời gian bán thải & hằng số pha cuối
    (r"%F_abs,pred\b", r"%F<sub>abs,pred</sub>", r"$\%F_{\text{abs,pred}}$"),
    (r"%F_abs,end\b", r"%F<sub>abs,end</sub>", r"$\%F_{\text{abs,end}}$"),
    (r"%F_diss,min\b", r"%F<sub>diss,min</sub>", r"$\%F_{\text{diss,min}}$"),
    (r"%F_diss,max\b", r"%F<sub>diss,max</sub>", r"$\%F_{\text{diss,max}}$"),
    (r"F_diss,min\b", r"F<sub>diss,min</sub>", r"$F_{\text{diss,min}}$"),
    (r"F_diss,max\b", r"F<sub>diss,max</sub>", r"$F_{\text{diss,max}}$"),
    (r"t_vitro,max\b", r"t<sub>vitro,max</sub>", r"$t_{\text{vitro,max}}$"),
    (r"t_?1/2,\s*(?:λ_?z|lambda_z)", r"t<sub>1/2,λ<sub>z</sub></sub>", r"$t_{1/2,\lambda_z}$"),
    (r"t_?1/2,α|t_?1/2,\\alpha", r"t<sub>1/2,α</sub>", r"$t_{1/2,\alpha}$"),
    (r"t_?1/2,β|t_?1/2,\\beta", r"t<sub>1/2,β</sub>", r"$t_{1/2,\beta}$"),
    (r"t_?1/2\b", r"t<sub>1/2</sub>", r"$t_{1/2}$"),
    (r"t₁/₂,λz", r"t<sub>1/2,λ<sub>z</sub></sub>", r"$t_{1/2,\lambda_z}$"),
    (r"t₁/₂", r"t<sub>1/2</sub>", r"$t_{1/2}$"),
    (r"λ_?z\b|lambda_z\b", r"λ<sub>z</sub>", r"$\lambda_z$"),

    # Thể tích phân bố
    (r"V_?d,β\b|V_?d,beta\b", r"V<sub>d,β</sub>", r"$V_{d,\beta}$"),
    (r"V_?dss\b", r"V<sub>dss</sub>", r"$V_{dss}$"),
    (r"V_?p1\b", r"V<sub>p1</sub>", r"$V_{p1}$"),
    (r"V_?p2\b", r"V<sub>p2</sub>", r"$V_{p2}$"),
    (r"V_?c\b", r"V<sub>c</sub>", r"$V_c$"),
    (r"V_?p\b", r"V<sub>p</sub>", r"$V_p$"),
    (r"V_?d\b", r"V<sub>d</sub>", r"$V_d$"),

    # Hằng số tốc độ
    (r"k_?(?:10|₁₀)\b", r"k<sub>10</sub>", r"$k_{10}$"),
    (r"k_?(?:12|₁₂)\b", r"k<sub>12</sub>", r"$k_{12}$"),
    (r"k_?(?:21|₂₁)\b", r"k<sub>21</sub>", r"$k_{21}$"),
    (r"k_?(?:13|₁₃)\b", r"k<sub>13</sub>", r"$k_{13}$"),
    (r"k_?(?:31|₃₁)\b", r"k<sub>31</sub>", r"$k_{31}$"),
    (r"k_ij\b", r"k<sub>ij</sub>", r"$k_{ij}$"),
    (r"k_release\b", r"k<sub>release</sub>", r"$k_{\text{release}}$"),
    (r"k_el\b", r"k<sub>el</sub>", r"$k_{\text{el}}$"),
    (r"k_KP\b", r"k<sub>KP</sub>", r"$k_{\text{KP}}$"),
    (r"k_a\b", r"k<sub>a</sub>", r"$k_a$"),
    (r"k_d\b", r"k<sub>d</sub>", r"$k_d$"),

    # Diện tích dưới đường cong AUC / AUMC
    (r"%AUC_extrap\b", r"%AUC<sub>extrap</sub>", r"$\%AUC_{\text{extrap}}$"),
    (r"AUMC_?0[-–]∞|AUMC_?0[-–]inf\b", r"AUMC<sub>0-∞</sub>", r"$AUMC_{0-\infty}$"),
    (r"AUMC_?0[-–]t\b", r"AUMC<sub>0-t</sub>", r"$AUMC_{0-t}$"),
    (r"AUMC_oral\b", r"AUMC<sub>oral</sub>", r"$AUMC_{\text{oral}}$"),
    (r"AUC_?0[-–](?:∞|inf)(?:,|_)obs\b", r"AUC<sub>0-∞,obs</sub>", r"$AUC_{0-\infty,\text{obs}}$"),
    (r"AUC_?0[-–](?:∞|inf)(?:,|_)pred\b", r"AUC<sub>0-∞,pred</sub>", r"$AUC_{0-\infty,\text{pred}}$"),
    (r"AUC_?0[-–](?:∞|inf)(?:,|_)R\b", r"AUC<sub>0-∞,R</sub>", r"$AUC_{0-\infty,R}$"),
    (r"AUC_?0[-–](?:∞|inf)(?:,|_)T\b", r"AUC<sub>0-∞,T</sub>", r"$AUC_{0-\infty,T}$"),
    (r"AUC_?0[-–]∞/D\b", r"AUC<sub>0-∞</sub>/D", r"$AUC_{0-\infty}/D$"),
    (r"AUC_?0[-–]∞|AUC_?0[-–]inf\b", r"AUC<sub>0-∞</sub>", r"$AUC_{0-\infty}$"),
    (r"AUC_?0[-–]τ\b", r"AUC<sub>0-τ</sub>", r"$AUC_{0-\tau}$"),
    (r"AUC_?0[-–]t(?:,|_)obs\b", r"AUC<sub>0-t,obs</sub>", r"$AUC_{0-t,\text{obs}}$"),
    (r"AUC_?0[-–]t(?:,|_)pred\b", r"AUC<sub>0-t,pred</sub>", r"$AUC_{0-t,\text{pred}}$"),
    (r"AUC_?0[-–]t(?:,|_)R\b", r"AUC<sub>0-t,R</sub>", r"$AUC_{0-t,R}$"),
    (r"AUC_?0[-–]t(?:,|_)T\b", r"AUC<sub>0-t,T</sub>", r"$AUC_{0-t,T}$"),
    (r"AUC_?0[-–]t\b", r"AUC<sub>0-t</sub>", r"$AUC_{0-t}$"),
    (r"AUC_oral\b", r"AUC<sub>oral</sub>", r"$AUC_{\text{oral}}$"),
    (r"AUC_IV\b", r"AUC<sub>IV</sub>", r"$AUC_{\text{IV}}$"),
    (r"AUC_pred\b", r"AUC<sub>pred</sub>", r"$AUC_{\text{pred}}$"),
    (r"AUC_obs\b", r"AUC<sub>obs</sub>", r"$AUC_{\text{obs}}$"),

    # Nồng độ & chỉ số đa liều / đơn liều
    (r"C_?max,ss\b", r"C<sub>max,ss</sub>", r"$C_{\max,\text{ss}}$"),
    (r"C_?min,ss\b", r"C<sub>min,ss</sub>", r"$C_{\min,\text{ss}}$"),
    (r"C_?avg,ss\b", r"C<sub>avg,ss</sub>", r"$C_{\text{avg},\text{ss}}$"),
    (r"C_?max,last\b", r"C<sub>max,last</sub>", r"$C_{\max,\text{last}}$"),
    (r"C_?min,last\b", r"C<sub>min,last</sub>", r"$C_{\min,\text{last}}$"),
    (r"C_?(?:avg,last|avg_last)\b", r"C<sub>avg,last</sub>", r"$C_{\text{avg,last}}$"),
    (r"C_?max,obs\b|Cmax_obs\b", r"C<sub>max,obs</sub>", r"$C_{\max,\text{obs}}$"),
    (r"C_?max,pred\b|Cmax_pred\b", r"C<sub>max,pred</sub>", r"$C_{\max,\text{pred}}$"),
    (r"C_?max,R\b|Cmax_R\b", r"C<sub>max,R</sub>", r"$C_{\max,R}$"),
    (r"C_?max,T\b|Cmax_T\b", r"C<sub>max,T</sub>", r"$C_{\max,T}$"),
    (r"C_?max\b", r"C<sub>max</sub>", r"$C_{\max}$"),
    (r"C_?min\b", r"C<sub>min</sub>", r"$C_{\min}$"),
    (r"C_?avg\b", r"C<sub>avg</sub>", r"$C_{\text{avg}}$"),
    (r"C_?ss\b", r"C<sub>ss</sub>", r"$C_{\text{ss}}$"),
    (r"C_?plasma\b|Cplasma\b", r"C<sub>plasma</sub>", r"$C_{\text{plasma}}$"),
    (r"C_obs\b", r"C<sub>obs</sub>", r"$C_{\text{obs}}$"),
    (r"C_pred\b", r"C<sub>pred</sub>", r"$C_{\text{pred}}$"),
    (r"C_last\b", r"C<sub>last</sub>", r"$C_{\text{last}}$"),
    (r"C_multi\b", r"C<sub>multi</sub>", r"$C_{\text{multi}}$"),
    (r"C_bolus\b", r"C<sub>bolus</sub>", r"$C_{\text{bolus}}$"),
    (r"C_p1\b", r"C<sub>p1</sub>", r"$C_{p1}$"),
    (r"C_p2\b", r"C<sub>p2</sub>", r"$C_{p2}$"),
    (r"C_c\b", r"C<sub>c</sub>", r"$C_c$"),
    (r"C_0\b|C0\b", r"C<sub>0</sub>", r"$C_0$"),

    # Thời gian & liều
    (r"T_?max\b", r"T<sub>max</sub>", r"$T_{\max}$"),
    (r"T_?lag\b", r"T<sub>lag</sub>", r"$T_{\text{lag}}$"),
    (r"t_lag\b", r"t<sub>lag</sub>", r"$t_{\text{lag}}$"),
    (r"T_?inf\b", r"T<sub>inf</sub>", r"$T_{\text{inf}}$"),
    (r"t_inf\b", r"t<sub>inf</sub>", r"$t_{\text{inf}}$"),
    (r"t_last\b", r"t<sub>last</sub>", r"$t_{\text{last}}$"),
    (r"t_vitro\*", r"t<sub>vitro</sub><sup>*</sup>", r"$t_{\text{vitro}}^*$"),
    (r"t_vitro\b", r"t<sub>vitro</sub>", r"$t_{\text{vitro}}$"),
    (r"t_vivo\b", r"t<sub>vivo</sub>", r"$t_{\text{vivo}}$"),
    (r"t_tb\b", r"t<sub>tb</sub>", r"$t_{\text{tb}}$"),
    (r"t_mid\b", r"t<sub>mid</sub>", r"$t_{\text{mid}}$"),
    (r"t_63\.2%", r"t<sub>63.2%</sub>", r"$t_{63.2\%}$"),
    (r"t_50\b|t50\b", r"t<sub>50</sub>", r"$t_{50}$"),
    (r"D_ref\b", r"D<sub>ref</sub>", r"$D_{\text{ref}}$"),
    (r"D_oral\b", r"D<sub>oral</sub>", r"$D_{\text{oral}}$"),
    (r"D_load\b", r"D<sub>load</sub>", r"$D_{\text{load}}$"),
    (r"D_test\b", r"D<sub>test</sub>", r"$D_{\text{test}}$"),
    (r"D_m\b", r"D<sub>m</sub>", r"$D_m$"),
    (r"D_0\b", r"D<sub>0</sub>", r"$D_0$"),

    # Thời gian lưu / hòa tan / hấp thu & Giải chập / Hòa tan / IVIVC
    (r"MRT_IV\b", r"MRT<sub>IV</sub>", r"$MRT_{\text{IV}}$"),
    (r"MRT_oral\b", r"MRT<sub>oral</sub>", r"$MRT_{\text{oral}}$"),
    (r"MAT_vivo\b", r"MAT<sub>vivo</sub>", r"$MAT_{\text{vivo}}$"),
    (r"MDT_vitro\b", r"MDT<sub>vitro</sub>", r"$MDT_{\text{vitro}}$"),
    (r"c_δ\b|c_delta\b", r"c<sub>δ</sub>", r"$c_{\delta}$"),
    (r"%F_abs,norm\b", r"%F<sub>abs,norm</sub>", r"$\%F_{\text{abs,norm}}$"),
    (r"%F_abs,obs\b", r"%F<sub>abs,obs</sub>", r"$\%F_{\text{abs,obs}}$"),
    (r"%F_abs,fit\b", r"%F<sub>abs,fit</sub>", r"$\%F_{\text{abs,fit}}$"),
    (r"%F_abs\b", r"%F<sub>abs</sub>", r"$\%F_{\text{abs}}$"),
    (r"F_abs\b", r"F<sub>abs</sub>", r"$F_{\text{abs}}$"),
    (r"%F_diss\b", r"%F<sub>diss</sub>", r"$\%F_{\text{diss}}$"),
    (r"F_diss\b", r"F<sub>diss</sub>", r"$F_{\text{diss}}$"),
    (r"F_?max\b", r"F<sub>max</sub>", r"$F_{\max}$"),
    (r"F_∞", r"F<sub>∞</sub>", r"$F_{\infty}$"),
    (r"F_tb\b", r"F<sub>tb</sub>", r"$F_{\text{tb}}$"),
    (r"F_sol\b", r"F<sub>sol</sub>", r"$F_{\text{sol}}$"),
    (r"F_last\b", r"F<sub>last</sub>", r"$F_{\text{last}}$"),
    (r"A_abs,pred\b", r"A<sub>abs,pred</sub>", r"$A_{\text{abs,pred}}$"),
    (r"A_abs,∞|A_abs,inf\b", r"A<sub>abs,∞</sub>", r"$A_{\text{abs},\infty}$"),
    (r"A_abs\b", r"A<sub>abs</sub>", r"$A_{\text{abs}}$"),
    (r"R_in,pred\b", r"R<sub>in,pred</sub>", r"$R_{\text{in,pred}}$"),
    (r"R_in\b", r"R<sub>in</sub>", r"$R_{\text{in}}$"),
    (r"R_ac\b", r"R<sub>ac</sub>", r"$R_{\text{ac}}$"),
    (r"R_0\b", r"R<sub>0</sub>", r"$R_0$"),

    # Thống kê, tương đồng hòa tan, BE & đơn vị mũ
    (r"%PE_Cmax\b", r"%PE<sub>C<sub>max</sub></sub>", r"$\%PE_{C_{\max}}$"),
    (r"%PE_AUC\b", r"%PE<sub>AUC</sub>", r"$\%PE_{\text{AUC}}$"),
    (r"%PE\b", r"%PE", r"$\%PE$"),
    (r"CV_intra\b", r"CV<sub>intra</sub>", r"$CV_{\text{intra}}$"),
    (r"CV_inter\b", r"CV<sub>inter</sub>", r"$CV_{\text{inter}}$"),
    (r"CV_diss\b", r"CV<sub>diss</sub>", r"$CV_{\text{diss}}$"),
    (r"CV_wR\b", r"CV<sub>wR</sub>", r"$CV_{wR}$"),
    (r"CI90_low\b", r"CI<sub>90%,low</sub>", r"$CI_{90\%,\text{low}}$"),
    (r"R²_adj\b|R2_adj\b", r"R<sup>2</sup><sub>adj</sub>", r"$R^2_{\text{adj}}$"),
    (r"R²|R2\b", r"R<sup>2</sup>", r"$R^2$"),
    (r"f1\b", r"f<sub>1</sub>", r"$f_1$"),
    (r"f2\b", r"f<sub>2</sub>", r"$f_2$"),
    (r"ρ_s\b", r"ρ<sub>s</sub>", r"$\rho_s$"),
    (r"τ_k\b", r"τ<sub>k</sub>", r"$\tau_k$"),
    (r"P\(BE\)", r"P(BE)", r"$P(\text{BE})$"),
    (r"AICc\b", r"AIC<sub>c</sub>", r"$AIC_c$"),
    (r"h⁻⁰·⁵|h\^\(-0\.5\)", r"h<sup>-0.5</sup>", r"$\text{h}^{-0.5}$"),
    (r"h⁻¹|h\^-1", r"h<sup>-1</sup>", r"$\text{h}^{-1}$"),
    (r"L⁻¹|L\^-1", r"L<sup>-1</sup>", r"$\text{L}^{-1}$"),
    (r"h²", r"h<sup>2</sup>", r"$\text{h}^2$"),
    (r"log10\b", r"log<sub>10</sub>", r"$\log_{10}$"),

    # Biến thể có dấu ngoặc nhọn & chỉ số bước i (tính tích phân, f1/f2, NCA, deconvolution)
    (r"AUMC_\{0[-–](?:∞|inf)\}", r"AUMC<sub>0-∞</sub>", r"$AUMC_{0-\infty}$"),
    (r"AUMC_\{0[-–]t\}", r"AUMC<sub>0-t</sub>", r"$AUMC_{0-t}$"),
    (r"AUC_\{0[-–](?:∞|inf)\}", r"AUC<sub>0-∞</sub>", r"$AUC_{0-\infty}$"),
    (r"AUC_\{0[-–]t\}", r"AUC<sub>0-t</sub>", r"$AUC_{0-t}$"),
    (r"t_\{i-1\}", r"t<sub>i-1</sub>", r"$t_{i-1}$"),
    (r"t_\{i\+1\}", r"t<sub>i+1</sub>", r"$t_{i+1}$"),
    (r"C_\{i-1\}", r"C<sub>i-1</sub>", r"$C_{i-1}$"),
    (r"C_\{i\+1\}", r"C<sub>i+1</sub>", r"$C_{i+1}$"),
    (r"F_\{i-1\}", r"F<sub>i-1</sub>", r"$F_{i-1}$"),
    (r"F_\{i\+1\}", r"F<sub>i+1</sub>", r"$F_{i+1}$"),
    (r"Δt_i\b", r"Δt<sub>i</sub>", r"$\Delta t_i$"),
    (r"t_i\b", r"t<sub>i</sub>", r"$t_i$"),
    (r"C_i\b", r"C<sub>i</sub>", r"$C_i$"),
    (r"F_i\b", r"F<sub>i</sub>", r"$F_i$"),
    (r"R_t\b", r"R<sub>t</sub>", r"$R_t$"),
    (r"T_t\b", r"T<sub>t</sub>", r"$T_t$"),
    (r"V_?d,ss\b", r"V<sub>d,ss</sub>", r"$V_{d,\text{ss}}$"),
    (r"k_p\b", r"k<sub>p</sub>", r"$k_p$"),
    (r"C_u\b", r"C<sub>u</sub>", r"$C_u$"),
    (r"F_min\b", r"F<sub>min</sub>", r"$F_{\min}$"),
    (r"X_?c\b", r"X<sub>c</sub>", r"$X_c$"),
    (r"X_?p\b", r"X<sub>p</sub>", r"$X_p$"),
    (r"CV_wR\b", r"CV<sub>wR</sub>", r"$CV_{\text{wR}}$"),
    (r"CV_R\b", r"CV<sub>R</sub>", r"$CV_R$"),
    (r"s_wR\b", r"s<sub>wR</sub>", r"$s_{\text{wR}}$"),
    (r"s_wT\b", r"s<sub>wT</sub>", r"$s_{\text{wT}}$"),
    (r"F_last\b", r"F<sub>last</sub>", r"$F_{\text{last}}$"),
    (r"h⁻¹|h\^-1", r"h<sup>-1</sup>", r"$\text{h}^{-1}$"),
    (r"L⁻¹|L\^-1", r"L<sup>-1</sup>", r"$\text{L}^{-1}$"),
    (r"MR_vivo\b", r"MR<sub>vivo</sub>", r"$MR_{\text{vivo}}$"),
    (r"MR_vitro\b", r"MR<sub>vitro</sub>", r"$MR_{\text{vitro}}$"),
]


def _build_combined_pattern() -> Tuple[re.Pattern, Dict[int, str], Dict[int, str]]:
    group_html: Dict[int, str] = {}
    group_katex: Dict[int, str] = {}
    parts: List[str] = []
    for idx, (pat, html_rep, katex_rep) in enumerate(_SYMBOL_SPEC):
        gname = f"G{idx}"
        parts.append(f"(?P<{gname}>{pat})")
        # Lưu idx theo tên nhóm
        group_html[idx] = html_rep
        group_katex[idx] = katex_rep
    combined = re.compile(
        r"(?<![A-Za-z0-9_#\\])(?:" + "|".join(parts) + r")(?![A-Za-z0-9_])"
    )
    return combined, group_html, group_katex


_COMBINED_SYM_RE, _HTML_MAP, _KATEX_MAP = _build_combined_pattern()

_HTML_TAG_OR_URL_RE = re.compile(
    r"(</?[A-Za-z][A-Za-z0-9:-]*(?:\s[^>]*|/)?>|<!--[\s\S]*?-->|https?://\S+)"
)
_PROTECTED_MD_RE = re.compile(
    r"(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|`[^`]+`|</?[A-Za-z][A-Za-z0-9:-]*(?:\s[^>]*|/)?>|<!--[\s\S]*?-->|https?://\S+)"
)


def format_html_math_symbols(html_text: str) -> str:
    """
    Chuyển các ký hiệu PK/IVIVC sang thẻ HTML <sub>/<sup> an toàn bên ngoài thẻ HTML và URL.
    Dùng cho bảng chú thích popover, HTML card và tiêu đề/nhãn Plotly.
    """
    if not html_text:
        return ""
    chunks = _HTML_TAG_OR_URL_RE.split(str(html_text))

    def _repl(m: re.Match) -> str:
        gname = m.lastgroup
        if not gname:
            return m.group(0)
        return _HTML_MAP[int(gname[1:])]

    out: List[str] = []
    for chunk in chunks:
        if not chunk:
            continue
        if chunk.startswith("<") or chunk.startswith("http://") or chunk.startswith("https://"):
            out.append(chunk)
        else:
            out.append(_COMBINED_SYM_RE.sub(_repl, chunk))
    return "".join(out)


_HTML_ENTITY_TO_UTF8 = (
    ("&lambda;", "λ"),
    ("&alpha;", "α"),
    ("&beta;", "β"),
    ("&gamma;", "γ"),
    ("&delta;", "δ"),
    ("&infin;", "∞"),
    ("&tau;", "τ"),
    ("&Delta;", "Δ"),
    ("&rho;", "ρ"),
)

_SVG_EXTRA_SPEC: List[Tuple[str, str]] = [
    # Số mũ & bình phương chuyên biệt trong SVG
    (r"e\^\(-k10·t\)", r'e<tspan baseline-shift="super" font-size="75%">-k<tspan baseline-shift="sub" font-size="75%">10</tspan>·t</tspan>'),
    (r"e\^\(-λ_i·t\)", r'e<tspan baseline-shift="super" font-size="75%">-λ<tspan baseline-shift="sub" font-size="75%">i</tspan>·t</tspan>'),
    (r"e\^\(−α_i·t\)", r'e<tspan baseline-shift="super" font-size="75%">−α<tspan baseline-shift="sub" font-size="75%">i</tspan>·t</tspan>'),
    (r"e\^\(-k_a·t\)", r'e<tspan baseline-shift="super" font-size="75%">-k<tspan baseline-shift="sub" font-size="75%">a</tspan>·t</tspan>'),
    (r"e\^\(-αt\)", r'e<tspan baseline-shift="super" font-size="75%">-αt</tspan>'),
    (r"e\^\(-βt\)", r'e<tspan baseline-shift="super" font-size="75%">-βt</tspan>'),
    (r"e\^\(-γt\)", r'e<tspan baseline-shift="super" font-size="75%">-γt</tspan>'),
    (r"e\^\(−ct\)", r'e<tspan baseline-shift="super" font-size="75%">−ct</tspan>'),
    (r"\^β(?![A-Za-z0-9_])", r'<tspan baseline-shift="super" font-size="75%">β</tspan>'),
    (r"X\^β(?![A-Za-z0-9_])", r'X<tspan baseline-shift="super" font-size="75%">β</tspan>'),
    (r"\^n(?![A-Za-z0-9_])", r'<tspan baseline-shift="super" font-size="75%">n</tspan>'),
    (r"f⁻¹", r'f<tspan baseline-shift="super" font-size="75%">-1</tspan>'),
    (r"₂²", r'<tspan baseline-shift="sub" font-size="75%">2</tspan><tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"s²_wR\b", r's<tspan baseline-shift="sub" font-size="75%">wR</tspan><tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"s²_WR\b", r's<tspan baseline-shift="sub" font-size="75%">WR</tspan><tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"σ²_intra,sys\b", r'σ<tspan baseline-shift="sub" font-size="75%">intra,sys</tspan><tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"σ²_intra,tot\b", r'σ<tspan baseline-shift="sub" font-size="75%">intra,tot</tspan><tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"σ²_PK,from_diss\b", r'σ<tspan baseline-shift="sub" font-size="75%">PK,from_diss</tspan><tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"\)²", r')<tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"D·r\|\|²", r'D·r||<tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"\|\|²", r'||<tspan baseline-shift="super" font-size="75%">2</tspan>'),
    (r"1/Y²", r'1/Y<tspan baseline-shift="super" font-size="75%">2</tspan>'),
    # Ký hiệu có dấu ngoặc nhọn, chỉ số kép & mở rộng SVG
    (r"t_?1/2,\s*(?:λ_?z|lambda_z)\b", r't<tspan baseline-shift="sub" font-size="75%">1/2,λz</tspan>'),
    (r"%PE_Cmax\b", r'%PE<tspan baseline-shift="sub" font-size="75%">Cmax</tspan>'),
    (r"min_\{r ≥ 0\}", r'min<tspan baseline-shift="sub" font-size="75%">r ≥ 0</tspan>'),
    (r"t_\{i−1\}", r't<tspan baseline-shift="sub" font-size="75%">i−1</tspan>'),
    (r"C_\{i−1\}", r'C<tspan baseline-shift="sub" font-size="75%">i−1</tspan>'),
    (r"t_\{k-1\}", r't<tspan baseline-shift="sub" font-size="75%">k-1</tspan>'),
    (r"r_\{j\+1\}", r'r<tspan baseline-shift="sub" font-size="75%">j+1</tspan>'),
    (r"AUC_0-t,ij\b", r'AUC<tspan baseline-shift="sub" font-size="75%">0-t,ij</tspan>'),
    (r"AUC_inf,ij\b", r'AUC<tspan baseline-shift="sub" font-size="75%">inf,ij</tspan>'),
    (r"AUC_τ,ss\b", r'AUC<tspan baseline-shift="sub" font-size="75%">τ,ss</tspan>'),
    (r"AUC_0-∞,IV\b", r'AUC<tspan baseline-shift="sub" font-size="75%">0-∞,IV</tspan>'),
    (r"AUC_0-∞,oral\b", r'AUC<tspan baseline-shift="sub" font-size="75%">0-∞,oral</tspan>'),
    (r"AUC_diss\b", r'AUC<tspan baseline-shift="sub" font-size="75%">diss</tspan>'),
    (r"AUC_extrap\b", r'AUC<tspan baseline-shift="sub" font-size="75%">extrap</tspan>'),
    (r"AUC_∞", r'AUC<tspan baseline-shift="sub" font-size="75%">∞</tspan>'),
    (r"C_max,ij\b", r'C<tspan baseline-shift="sub" font-size="75%">max,ij</tspan>'),
    (r"T_max,ij\b", r'T<tspan baseline-shift="sub" font-size="75%">max,ij</tspan>'),
    (r"C_av,ss\b", r'C<tspan baseline-shift="sub" font-size="75%">av,ss</tspan>'),
    (r"C_ss,avg\b", r'C<tspan baseline-shift="sub" font-size="75%">ss,avg</tspan>'),
    (r"C_ss,max\b", r'C<tspan baseline-shift="sub" font-size="75%">ss,max</tspan>'),
    (r"C_ss,min\b", r'C<tspan baseline-shift="sub" font-size="75%">ss,min</tspan>'),
    (r"C_obs,i\b", r'C<tspan baseline-shift="sub" font-size="75%">obs,i</tspan>'),
    (r"C_pred,i\b", r'C<tspan baseline-shift="sub" font-size="75%">pred,i</tspan>'),
    (r"C_cuối(?![A-Za-z])", r'C<tspan baseline-shift="sub" font-size="75%">cuối</tspan>'),
    (r"C_tái tạo", r'C<tspan baseline-shift="sub" font-size="75%">tái tạo</tspan>'),
    (r"C_oral\b", r'C<tspan baseline-shift="sub" font-size="75%">oral</tspan>'),
    (r"C_t\b", r'C<tspan baseline-shift="sub" font-size="75%">t</tspan>'),
    (r"C_1\b", r'C<tspan baseline-shift="sub" font-size="75%">1</tspan>'),
    (r"c_δ,IV\b", r'c<tspan baseline-shift="sub" font-size="75%">δ,IV</tspan>'),
    (r"CV_WR\b", r'CV<tspan baseline-shift="sub" font-size="75%">WR</tspan>'),
    (r"CV_WT\b", r'CV<tspan baseline-shift="sub" font-size="75%">WT</tspan>'),
    (r"s_WR\b", r's<tspan baseline-shift="sub" font-size="75%">WR</tspan>'),
    (r"s_WT\b", r's<tspan baseline-shift="sub" font-size="75%">WT</tspan>'),
    (r"ΔF_diss,i\b", r'ΔF<tspan baseline-shift="sub" font-size="75%">diss,i</tspan>'),
    (r"ΔF_diss\b", r'ΔF<tspan baseline-shift="sub" font-size="75%">diss</tspan>'),
    (r"ΔAUC_i\b", r'ΔAUC<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"ΔAUMC_i\b", r'ΔAUMC<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"ΔABC_i\b", r'ΔABC<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"Δt_k\b", r'Δt<tspan baseline-shift="sub" font-size="75%">k</tspan>'),
    (r"ΔC_max\b", r'ΔC<tspan baseline-shift="sub" font-size="75%">max</tspan>'),
    (r"dF_abs/dt\b", r'dF<tspan baseline-shift="sub" font-size="75%">abs</tspan>/dt'),
    (r"CL_i\b", r'CL<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"V_i\b", r'V<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"V_z\b", r'V<tspan baseline-shift="sub" font-size="75%">z</tspan>'),
    (r"V_pi\b", r'V<tspan baseline-shift="sub" font-size="75%">pi</tspan>'),
    (r"Q_i\b", r'Q<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"Q_t\b", r'Q<tspan baseline-shift="sub" font-size="75%">t</tspan>'),
    (r"k_1i\b", r'k<tspan baseline-shift="sub" font-size="75%">1i</tspan>'),
    (r"k_i1\b", r'k<tspan baseline-shift="sub" font-size="75%">i1</tspan>'),
    (r"A_z\b", r'A<tspan baseline-shift="sub" font-size="75%">z</tspan>'),
    (r"A_i\b", r'A<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"R_?1\b", r'R<tspan baseline-shift="sub" font-size="75%">1</tspan>'),
    (r"R_?2\b", r'R<tspan baseline-shift="sub" font-size="75%">2</tspan>'),
    (r"p_0\b", r'p<tspan baseline-shift="sub" font-size="75%">0</tspan>'),
    (r"C_ij\b", r'C<tspan baseline-shift="sub" font-size="75%">ij</tspan>'),
    (r"WSV_sys\b", r'WSV<tspan baseline-shift="sub" font-size="75%">sys</tspan>'),
    (r"R_in,k\b", r'R<tspan baseline-shift="sub" font-size="75%">in,k</tspan>'),
    (r"K_ij\b", r'K<tspan baseline-shift="sub" font-size="75%">ij</tspan>'),
    (r"K_m\b", r'K<tspan baseline-shift="sub" font-size="75%">m</tspan>'),
    (r"V_max\b", r'V<tspan baseline-shift="sub" font-size="75%">max</tspan>'),
    (r"S_load\b", r'S<tspan baseline-shift="sub" font-size="75%">load</tspan>'),
    (r"N_doses\b", r'N<tspan baseline-shift="sub" font-size="75%">doses</tspan>'),
    (r"N_form\b", r'N<tspan baseline-shift="sub" font-size="75%">form</tspan>'),
    (r"N_trials\b", r'N<tspan baseline-shift="sub" font-size="75%">trials</tspan>'),
    (r"r_j\b", r'r<tspan baseline-shift="sub" font-size="75%">j</tspan>'),
    (r"c_i\b", r'c<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"w_i\b", r'w<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"ε_ij\b", r'ε<tspan baseline-shift="sub" font-size="75%">ij</tspan>'),
    (r"T_span\b", r'T<tspan baseline-shift="sub" font-size="75%">span</tspan>'),
    (r"T_?1/2\b", r'T<tspan baseline-shift="sub" font-size="75%">1/2</tspan>'),
    (r"t_50%", r't<tspan baseline-shift="sub" font-size="75%">50%</tspan>'),
    (r"t_0\b", r't<tspan baseline-shift="sub" font-size="75%">0</tspan>'),
    (r"t_k\b", r't<tspan baseline-shift="sub" font-size="75%">k</tspan>'),
    (r"t_n\b", r't<tspan baseline-shift="sub" font-size="75%">n</tspan>'),
    (r"t_end\b", r't<tspan baseline-shift="sub" font-size="75%">end</tspan>'),
    (r"t_peak\b", r't<tspan baseline-shift="sub" font-size="75%">peak</tspan>'),
    (r"t_tb,i\b", r't<tspan baseline-shift="sub" font-size="75%">tb,i</tspan>'),
    (r"t_vit\*", r't<tspan baseline-shift="sub" font-size="75%">vit</tspan><tspan baseline-shift="super" font-size="75%">*</tspan>'),
    (r"t_vit,max\b", r't<tspan baseline-shift="sub" font-size="75%">vit,max</tspan>'),
    (r"t_vit\b", r't<tspan baseline-shift="sub" font-size="75%">vit</tspan>'),
    (r"t_viv\b", r't<tspan baseline-shift="sub" font-size="75%">viv</tspan>'),
    (r"F_end\b", r'F<tspan baseline-shift="sub" font-size="75%">end</tspan>'),
    (r"F_total\b", r'F<tspan baseline-shift="sub" font-size="75%">total</tspan>'),
    (r"f2_boot\b", r'f<tspan baseline-shift="sub" font-size="75%">2,boot</tspan>'),
    (r"λ_z,IV\b", r'λ<tspan baseline-shift="sub" font-size="75%">z,IV</tspan>'),
    (r"λ_z,oral\b", r'λ<tspan baseline-shift="sub" font-size="75%">z,oral</tspan>'),
    (r"λ_i\b", r'λ<tspan baseline-shift="sub" font-size="75%">i</tspan>'),
    (r"λ₁\b", r'λ<tspan baseline-shift="sub" font-size="75%">1</tspan>'),
    (r"λ₂\b", r'λ<tspan baseline-shift="sub" font-size="75%">2</tspan>'),
    (r"λ₃\b", r'λ<tspan baseline-shift="sub" font-size="75%">3</tspan>'),
    (r"α₀\b", r'α<tspan baseline-shift="sub" font-size="75%">0</tspan>'),
    (r"α₁\b", r'α<tspan baseline-shift="sub" font-size="75%">1</tspan>'),
    (r"R₁\b", r'R<tspan baseline-shift="sub" font-size="75%">1</tspan>'),
    (r"p₀\b", r'p<tspan baseline-shift="sub" font-size="75%">0</tspan>'),
    (r"t₀\b", r't<tspan baseline-shift="sub" font-size="75%">0</tspan>'),
    (r"f₁\b", r'f<tspan baseline-shift="sub" font-size="75%">1</tspan>'),
    (r"f₂\b", r'f<tspan baseline-shift="sub" font-size="75%">2</tspan>'),
]


def _html_to_svg_tspan(html_rep: str) -> str:
    s = html_rep
    for ent, ch in _HTML_ENTITY_TO_UTF8:
        s = s.replace(ent, ch)
    s = (
        s.replace("<sub>", '<tspan baseline-shift="sub" font-size="75%">')
        .replace("</sub>", "</tspan>")
        .replace("<sup>", '<tspan baseline-shift="super" font-size="75%">')
        .replace("</sup>", "</tspan>")
    )
    return s


def _build_svg_pattern() -> Tuple[re.Pattern, Dict[int, str]]:
    group_svg: Dict[int, str] = {}
    parts: List[str] = []
    specs: List[Tuple[str, str]] = list(_SVG_EXTRA_SPEC) + [
        (pat, _html_to_svg_tspan(html_rep)) for pat, html_rep, _ in _SYMBOL_SPEC
    ]
    for idx, (pat, svg_rep) in enumerate(specs):
        gname = f"S{idx}"
        parts.append(f"(?P<{gname}>{pat})")
        group_svg[idx] = svg_rep
    combined = re.compile(
        r"(?<![A-Za-z0-9_#\\])(?:" + "|".join(parts) + r")(?![A-Za-z0-9_])"
    )
    return combined, group_svg


_SVG_COMBINED_RE, _SVG_MAP = _build_svg_pattern()
_SVG_TEXT_ELEM_RE = re.compile(r"(<text\b[^>]*>)([\s\S]*?)(</text>)")
_SVG_TAG_RE = re.compile(r"(</?[A-Za-z][A-Za-z0-9:-]*(?:\s[^>]*|/)?>|<!--[\s\S]*?-->)")
_SVG_CODE_PROTECT_RE = re.compile(
    r"('[^'\n]*'"
    r'|"[^"\n]*"'
    r"|\b(?:core|tabs|components)/[A-Za-z0-9_./]+"
    r"|\b[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_./]*\b"
    r"|\b[a-z]{2,}(?:_[a-z0-9]+){2,}\b"
    r"|\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+){2,}\b"
    r"|\b(?:curve_fit|overall_pass|fda_pass|n_boot|diff_Cmax_pct|target_pct|vbe_engine)\b)"
)


def format_svg_math_symbols(svg_text: str) -> str:
    """
    Chuyển ký hiệu toán học/dược động học bên trong nội dung thẻ <text> của SVG
    sang thẻ <tspan baseline-shift="sub"/"super" font-size="75%"> thuần UTF-8 XML.
    Bỏ qua toàn bộ tên hàm, khóa session_state, đường dẫn mã nguồn và thẻ XML.
    """
    if not svg_text:
        return ""

    def _svg_repl(m: re.Match) -> str:
        gname = m.lastgroup
        if not gname:
            return m.group(0)
        return _SVG_MAP[int(gname[1:])]

    def _format_plain_segment(seg: str) -> str:
        pieces = _SVG_CODE_PROTECT_RE.split(seg)
        out_pieces: List[str] = []
        for idx, piece in enumerate(pieces):
            if not piece:
                continue
            if idx % 2 == 1:
                out_pieces.append(piece)
            else:
                out_pieces.append(_SVG_COMBINED_RE.sub(_svg_repl, piece))
        return "".join(out_pieces)

    def _replace_text_elem(m: re.Match) -> str:
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        chunks = _SVG_TAG_RE.split(inner)
        formatted = [
            ch if (not ch or ch.startswith("<")) else _format_plain_segment(ch)
            for ch in chunks
        ]
        return f"{open_tag}{''.join(formatted)}{close_tag}"

    return _SVG_TEXT_ELEM_RE.sub(_replace_text_elem, str(svg_text))


def format_katex_math_symbols(md_text: str) -> str:
    r"""
    Chuyển các ký hiệu PK/IVIVC ngoài khối code (`...`) và ngoài khối toán học ($...$)
    sang biểu thức KaTeX ($...$) phục vụ st.markdown, st.metric, widget label và tooltip.
    """
    if not md_text:
        return ""
    chunks = _PROTECTED_MD_RE.split(str(md_text))

    def _repl(m: re.Match) -> str:
        gname = m.lastgroup
        if not gname:
            return m.group(0)
        return _KATEX_MAP[int(gname[1:])]

    out: List[str] = []
    for chunk in chunks:
        if not chunk:
            continue
        if (
            chunk.startswith("$")
            or chunk.startswith("`")
            or chunk.startswith("<")
            or chunk.startswith("http://")
            or chunk.startswith("https://")
        ):
            out.append(chunk)
        else:
            out.append(_COMBINED_SYM_RE.sub(_repl, chunk))
    return "".join(out)


_BACKTICK_SPAN_RE = re.compile(r"`([^`\n]+)`")
_VI_ACCENT_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐ]"
)
_CODE_BACKTICK_SKIP_RE = re.compile(
    r"""['"{}]|\[\s*[0ijk]\s*\]|\.py\b|\b(?:np|pd|st|scipy|core|tabs|data|components)\."""
    r"|pct_|t_half|AUC_0_t|AUC_0_inf|\bui_|\bobs_"
)


def format_help_markdown(md_text: str) -> str:
    r"""
    Định dạng Markdown trợ giúp: gỡ backtick bao quanh ký hiệu/biểu thức toán học thuần túy
    (giữ nguyên tên biến Python, khóa từ điển, đường dẫn file và nhãn cột giao diện)
    rồi chuyển sang KaTeX ($...$).
    """
    if not md_text:
        return ""

    def _unwrap_math_backtick(m: re.Match) -> str:
        inner = m.group(1)
        if (
            not _COMBINED_SYM_RE.search(inner)
            or _VI_ACCENT_RE.search(inner)
            or _CODE_BACKTICK_SKIP_RE.search(inner)
        ):
            return m.group(0)
        return inner

    unwrapped = _BACKTICK_SPAN_RE.sub(_unwrap_math_backtick, str(md_text))
    return format_katex_math_symbols(unwrapped)


# Ánh xạ nhãn hiển thị sạch, thẳng hàng cho giao diện thuần văn bản (st.dataframe / st.data_editor / st.selectbox)
# Chỉ dùng các ký tự chỉ số Unicode đồng nhất (chữ số ₀–₉, ² và ⁻¹) có cùng baseline trong Source Sans;
# tránh dùng chỉ số chữ cái Unicode (ₘₐₓ, ᵢ, ₙ, ₒ, ᵣ, ᵥ, ₜ...) và chỉ số ghép với ∞ vốn bị lệch hàng giữa các font.
# Tuyệt đối chỉ áp dụng cho chuỗi label hiển thị của column_config/widget, KHÔNG sửa key DataFrame.columns.
_CANVAS_TOKEN_REPL: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:AUMC_?0[-–](?:∞|inf)|AUMC₀₋∞)(?![A-Za-z0-9_])"), "AUMC0-∞"),
    (re.compile(r"\b(?:AUMC_?0[-–]t|AUMC₀₋ₜ)(?![A-Za-z0-9_])"), "AUMC0-t"),
    (re.compile(r"\b(?:AUC_?0[-–](?:∞|inf)|AUC₀₋∞)/D\b"), "AUC0-∞/D"),
    (re.compile(r"\b(?:AUC_?0[-–](?:∞|inf)|AUC₀₋∞)(?![A-Za-z0-9_])"), "AUC0-∞"),
    (re.compile(r"\b(?:AUC_?0[-–]t|AUC₀₋ₜ)(?![A-Za-z0-9_])"), "AUC0-t"),
    (re.compile(r"\b(?:t_?1/2,λz|t₁/₂,λz)(?![A-Za-z0-9_])"), "t1/2,λz"),
    (re.compile(r"\b(?:t_?1/2|t₁/₂)(?![A-Za-z0-9_])"), "t1/2"),
    (re.compile(r"\bk10\b"), "k₁₀"),
    (re.compile(r"\bk12\b"), "k₁₂"),
    (re.compile(r"\bk21\b"), "k₂₁"),
    (re.compile(r"\bk13\b"), "k₁₃"),
    (re.compile(r"\bk31\b"), "k₃₁"),
    (re.compile(r"\b(?:Cmax|Cₘₐₓ)(?![A-Za-z0-9_])"), "Cmax"),
    (re.compile(r"\b(?:Tmax|Tₘₐₓ)(?![A-Za-z0-9_])"), "Tmax"),
    (re.compile(r"\bD_0\b"), "D₀"),
    (re.compile(r"\bf1\b"), "f₁"),
    (re.compile(r"\bf2\b"), "f₂"),
    (re.compile(r"\bR2_adj\b|R²_adj\b"), "R² hiệu chỉnh"),
    (re.compile(r"\bR2\b"), "R²"),
    (re.compile(r"\bAICc\b"), "AICc"),
    (re.compile(r"t_\{i-1\}→t_i"), "t_(i-1)→t_i"),
]


def format_canvas_column_label(col_name: str) -> str:
    """
    Chuyển nhãn tiêu đề cột hiển thị trong st.dataframe / st.data_editor sang chỉ số dưới/trên Unicode
    khả đọc trong Canvas Glide Data Grid (giữ nguyên tên cột gốc làm key DataFrame).
    """
    s = str(col_name)
    for pat, rep in _CANVAS_TOKEN_REPL:
        s = pat.sub(rep, s)
    return s


_UNICODE_SUB_MAP = str.maketrans(
    "₀₁₂₃₄₅₆₇₈₉₋⁺⁽⁾⁰¹²³⁴⁵⁶⁷⁸⁹⁻¹ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ",
    "0123456789-+()0123456789-1aehijklmnoprstuvx",
)


def normalize_math_for_search(text: str) -> str:
    """
    Chuẩn hóa văn bản có chứa LaTeX ($...$), thẻ HTML (<sub>/<sup>) hoặc Unicode sub/sup
    về dạng chữ thường không dấu để bộ tìm kiếm trợ giúp luôn khớp với truy vấn ASCII (VD: 'Vdss', 'Cmax', 'AUC0').
    """
    if not text:
        return ""
    s = str(text)
    s = s.replace(r"\infty", "inf").replace("∞", "inf")
    for greek, latin in (("α", "alpha"), ("β", "beta"), ("γ", "gamma"), ("δ", "delta"), ("λ", "lambda"), ("τ", "tau")):
        s = s.replace(greek, latin)
    s = re.sub(r"\\(?:text|mathrm|mathbf|mathit)\{([^}]*)\}", r"\1", s)
    s = s.replace(r"\%", "%")
    for tok in ("\\", "$", "{", "}", "_", "^", "<sub>", "</sub>", "<sup>", "</sup>", "<i>", "</i>"):
        s = s.replace(tok, "")
    s = s.translate(_UNICODE_SUB_MAP)
    s = unicodedata.normalize("NFD", s.casefold().replace("đ", "d"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s).strip()
