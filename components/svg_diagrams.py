"""
Module tạo sơ đồ khối vector SVG trực quan cho Bảng Trợ giúp Ngữ cảnh (Right Side Pane)
và minh họa mô hình trong các phân hệ:
- Sơ đồ mô hình dược động học 1 ngăn, 2 ngăn, 3 ngăn (IV & Đường uống)
- Sơ đồ hệ thống tuyến tính bất biến theo thời gian (LTI System) cho Giải chập & Phép chập
- Sơ đồ quy trình thiết lập và thẩm định IVIVC (In Vitro -> Levy Plot -> In Vivo -> Phép chập -> C_plasma)
"""


def _compact_svg(raw_html: str) -> str:
    """Loại bỏ khoảng trắng đầu dòng để trình phân tích Markdown không hiểu nhầm thẻ SVG là khối code."""
    return "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())


def get_compartment_svg(n_comp: int = 2, is_oral: bool = False) -> str:
    """Tạo mã HTML/SVG hiển thị sơ đồ mô hình 1, 2 hoặc 3 ngăn."""
    shift_x = 110 if is_oral else 20
    width = 520 if is_oral else 430

    if is_oral:
        oral_block = f"""
<rect x="12" y="88" width="76" height="54" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="50" y="110" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">Ống tiêu hóa</text>
<text x="50" y="126" text-anchor="middle" font-size="10" fill="#92400e">D_oral, F</text>
<line x1="88" y1="115" x2="{shift_x + 25}" y2="115" stroke="#d97706" stroke-width="2.2" marker-end="url(#arrow-orange)"/>
<text x="{(88 + shift_x + 25)//2}" y="106" text-anchor="middle" font-size="11" font-weight="bold" fill="#b45309">k_a</text>
"""
    else:
        oral_block = f"""
<line x1="{shift_x + 75}" y1="28" x2="{shift_x + 75}" y2="75" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arrow-blue)"/>
<text x="{shift_x + 75}" y="20" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">Liều IV / R_0</text>
"""

    central_x = shift_x + 25
    central_box = f"""
<rect x="{central_x}" y="78" width="105" height="74" rx="10" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2.4"/>
<text x="{central_x + 52}" y="104" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e3a8a">Ngăn Trung tâm</text>
<text x="{central_x + 52}" y="122" text-anchor="middle" font-size="11" fill="#1e40af">(Ngăn 1: V_c, C_c)</text>
<text x="{central_x + 52}" y="140" text-anchor="middle" font-size="10" fill="#1d4ed8">Huyết tương</text>
<line x1="{central_x + 52}" y1="152" x2="{central_x + 52}" y2="205" stroke="#dc2626" stroke-width="2.2" marker-end="url(#arrow-red)"/>
<text x="{central_x + 84}" y="185" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">k_10 (CL)</text>
"""

    periph1_box = ""
    if n_comp >= 2:
        p1_x = central_x + 175
        periph1_box = f"""
<rect x="{p1_x}" y="78" width="105" height="74" rx="10" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
<text x="{p1_x + 52}" y="104" text-anchor="middle" font-size="12" font-weight="bold" fill="#0c4a6e">Ngăn Ngoại vi 1</text>
<text x="{p1_x + 52}" y="122" text-anchor="middle" font-size="11" fill="#0369a1">(Ngăn 2: V_p1, C_p1)</text>
<text x="{p1_x + 52}" y="140" text-anchor="middle" font-size="10" fill="#0284c7">Mô phân bố nhanh</text>
<line x1="{central_x + 130}" y1="102" x2="{p1_x - 3}" y2="102" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow-teal)"/>
<text x="{central_x + 152}" y="94" text-anchor="middle" font-size="11" font-weight="bold" fill="#0369a1">k_12</text>
<line x1="{p1_x}" y1="128" x2="{central_x + 133}" y2="128" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow-teal)"/>
<text x="{central_x + 152}" y="144" text-anchor="middle" font-size="11" font-weight="bold" fill="#0369a1">k_21</text>
"""

    periph2_box = ""
    height = 225
    if n_comp == 3:
        height = 290
        p2_x = central_x + 175
        periph2_box = f"""
<rect x="{p2_x}" y="190" width="105" height="74" rx="10" fill="#f3e8ff" stroke="#7e22ce" stroke-width="2"/>
<text x="{p2_x + 52}" y="216" text-anchor="middle" font-size="12" font-weight="bold" fill="#581c87">Ngăn Ngoại vi 2</text>
<text x="{p2_x + 52}" y="234" text-anchor="middle" font-size="11" fill="#6b21a8">(Ngăn 3: V_p2, C_p2)</text>
<text x="{p2_x + 52}" y="252" text-anchor="middle" font-size="10" fill="#7e22ce">Mô phân bố sâu</text>
<line x1="{central_x + 125}" y1="145" x2="{p2_x - 3}" y2="210" stroke="#7e22ce" stroke-width="1.8" marker-end="url(#arrow-purple)"/>
<text x="{central_x + 156}" y="172" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#6b21a8">k_13</text>
<line x1="{p2_x}" y1="232" x2="{central_x + 120}" y2="155" stroke="#7e22ce" stroke-width="1.8" marker-end="url(#arrow-purple)"/>
<text x="{central_x + 142}" y="212" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#6b21a8">k_31</text>
"""

    svg = f"""
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:6px;">
<svg viewBox="0 0 {width} {height}" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
<defs>
<marker id="arrow-blue" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#2563eb"/></marker>
<marker id="arrow-red" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#dc2626"/></marker>
<marker id="arrow-teal" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#0284c7"/></marker>
<marker id="arrow-orange" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#d97706"/></marker>
<marker id="arrow-purple" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#7e22ce"/></marker>
</defs>
{oral_block}
{central_box}
{periph1_box}
{periph2_box}
</svg>
</div>
"""
    return _compact_svg(svg)


def get_lti_deconvolution_svg() -> str:
    """Sơ đồ khối hệ thống tuyến tính bất biến theo thời gian (LTI System) cho Giải chập & Phép chập."""
    svg = """
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:6px;">
<svg viewBox="0 0 460 155" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
<defs>
<marker id="arr-lti" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#1e40af"/></marker>
<marker id="arr-deconv" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#047857"/></marker>
</defs>
<rect x="10" y="25" width="115" height="58" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="67" y="48" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">Đầu vào In Vivo</text>
<text x="67" y="66" text-anchor="middle" font-size="10.5" fill="#b45309">R_in(t), %F_abs(t)</text>
<line x1="125" y1="54" x2="168" y2="54" stroke="#1e40af" stroke-width="2" marker-end="url(#arr-lti)"/>
<text x="147" y="44" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e40af">*</text>
<rect x="172" y="25" width="115" height="58" rx="8" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2"/>
<text x="229" y="48" text-anchor="middle" font-size="11" font-weight="bold" fill="#1e3a8a">Hệ thống PK (LTI)</text>
<text x="229" y="66" text-anchor="middle" font-size="10.5" fill="#1d4ed8">UIR: c_δ(t) [Tab 1]</text>
<line x1="287" y1="54" x2="330" y2="54" stroke="#1e40af" stroke-width="2" marker-end="url(#arr-lti)"/>
<rect x="334" y="25" width="115" height="58" rx="8" fill="#dcfce7" stroke="#15803d" stroke-width="2"/>
<text x="391" y="48" text-anchor="middle" font-size="11" font-weight="bold" fill="#14532d">Đầu ra Huyết tương</text>
<text x="391" y="66" text-anchor="middle" font-size="10.5" fill="#166534">C_oral(t) [mg/L]</text>
<path d="M 391 90 Q 230 142 67 90" fill="none" stroke="#047857" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arr-deconv)"/>
<text x="230" y="135" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#047857">Giải chập (Deconvolution): Khôi phục %F_abs(t) từ C_oral(t) &amp; c_δ(t)</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_ivivc_pipeline_svg() -> str:
    """Sơ đồ quy trình kết nối Hòa tan In Vitro -> IVIVC (Levy Plot) -> Phép chập -> C_plasma dự đoán."""
    svg = """
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:6px;">
<svg viewBox="0 0 460 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
<defs>
<marker id="arr-ivivc" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#4338ca"/></marker>
</defs>
<rect x="12" y="18" width="125" height="56" rx="8" fill="#e0e7ff" stroke="#4338ca" stroke-width="2"/>
<text x="74" y="40" text-anchor="middle" font-size="11" font-weight="bold" fill="#312e81">1. Hòa tan In Vitro</text>
<text x="74" y="58" text-anchor="middle" font-size="10" fill="#3730a3">%F_diss(t_vitro) [Tab 3]</text>
<line x1="137" y1="46" x2="168" y2="46" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="172" y="18" width="130" height="56" rx="8" fill="#fae8ff" stroke="#9333ea" stroke-width="2"/>
<text x="237" y="38" text-anchor="middle" font-size="11" font-weight="bold" fill="#581c87">2. Mô hình IVIVC</text>
<text x="237" y="53" text-anchor="middle" font-size="9.5" fill="#6b21a8">t_vivo = a + b·t_vitro</text>
<text x="237" y="66" text-anchor="middle" font-size="9.5" fill="#6b21a8">%F_abs = Slope·%F_diss + Int</text>
<line x1="302" y1="46" x2="332" y2="46" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="336" y="18" width="112" height="56" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="392" y="40" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">3. Tốc độ Hấp thu</text>
<text x="392" y="58" text-anchor="middle" font-size="10" fill="#b45309">R_in,pred(t) = dA/dt</text>
<line x1="392" y1="74" x2="392" y2="108" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="245" y="112" width="203" height="60" rx="8" fill="#dcfce7" stroke="#15803d" stroke-width="2"/>
<text x="346" y="135" text-anchor="middle" font-size="11" font-weight="bold" fill="#14532d">4. Tích chập (Convolution)</text>
<text x="346" y="152" text-anchor="middle" font-size="10" fill="#166534">C_pred(t) = R_in,pred(t) * c_δ(t)</text>
<text x="346" y="165" text-anchor="middle" font-size="9.5" fill="#15803d">Dự đoán C_max,pred &amp; AUC_pred</text>
<line x1="245" y1="142" x2="205" y2="142" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="12" y="112" width="188" height="60" rx="8" fill="#fee2e2" stroke="#b91c1c" stroke-width="2"/>
<text x="106" y="135" text-anchor="middle" font-size="11" font-weight="bold" fill="#7f1d1d">5. Thẩm định FDA &amp; BE</text>
<text x="106" y="152" text-anchor="middle" font-size="10" fill="#991b1b">%PE = |Obs - Pred|/Obs × 100%</text>
<text x="106" y="165" text-anchor="middle" font-size="9.5" fill="#b91c1c">Nội ≤ 10% (Đơn ≤ 15%) | Ngoại ≤ 10%</text>
</svg>
</div>
"""
    return _compact_svg(svg)
