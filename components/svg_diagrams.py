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


def get_compartment_svg(n_comp: int = 2, is_oral: bool = False, route: str = "bolus") -> str:
    """Tạo mã HTML/SVG hiển thị sơ đồ mô hình 1, 2 hoặc 3 ngăn cho IV Bolus, IV Infusion và Oral."""
    is_oral_mode = is_oral or ("oral" in str(route).lower()) or ("uống" in str(route).lower())
    is_infusion_mode = ("infusion" in str(route).lower()) or ("truyền" in str(route).lower())
    shift_x = 110 if is_oral_mode else 20
    width = 520 if is_oral_mode else 430

    if is_oral_mode:
        oral_block = f"""
<rect x="12" y="88" width="76" height="54" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="50" y="110" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">Ống tiêu hóa</text>
<text x="50" y="126" text-anchor="middle" font-size="10" fill="#92400e">D_oral, F</text>
<line x1="88" y1="115" x2="{shift_x + 25}" y2="115" stroke="#d97706" stroke-width="2.2" marker-end="url(#arrow-orange)"/>
<text x="{(88 + shift_x + 25)//2}" y="106" text-anchor="middle" font-size="11" font-weight="bold" fill="#b45309">k_a</text>
"""
    elif is_infusion_mode:
        oral_block = f"""
<line x1="{shift_x + 75}" y1="28" x2="{shift_x + 75}" y2="75" stroke="#0284c7" stroke-width="2.4" marker-end="url(#arrow-teal)"/>
<text x="{shift_x + 75}" y="20" text-anchor="middle" font-size="11" font-weight="bold" fill="#0369a1">Truyền IV (R_0, T_inf)</text>
"""
    else:
        oral_block = f"""
<line x1="{shift_x + 75}" y1="28" x2="{shift_x + 75}" y2="75" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arrow-blue)"/>
<text x="{shift_x + 75}" y="20" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">Liều IV Bolus (D_0)</text>
"""

    central_x = shift_x + 25
    central_box = f"""
<rect x="{central_x}" y="78" width="105" height="74" rx="10" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2.4"/>
<text x="{central_x + 52}" y="104" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e3a8a">Ngăn Trung tâm</text>
<text x="{central_x + 52}" y="122" text-anchor="middle" font-size="11" fill="#1e40af">(Ngăn 1: V_c, C_c)</text>
<text x="{central_x + 52}" y="140" text-anchor="middle" font-size="10" fill="#1d4ed8">Huyết tương & Mô giàu mạch</text>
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
<text x="{p1_x + 52}" y="140" text-anchor="middle" font-size="10" fill="#0284c7">Mô phân bố nông</text>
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
<text x="{p2_x + 52}" y="252" text-anchor="middle" font-size="10" fill="#7e22ce">Mô phân bố sâu (mỡ/xương)</text>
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


def get_pk_curve_svg(route: str = "bolus", n_comp: int = 1) -> str:
    """Tạo đồ thị nồng độ thuốc - thời gian vector SVG đặc trưng (Linear + Semi-log) cho 9 mô hình ngăn."""
    import numpy as np

    t = np.linspace(0.0, 24.0, 80)
    route_lower = str(route).lower()
    is_oral = "oral" in route_lower or "uống" in route_lower
    is_inf = "infusion" in route_lower or "truyền" in route_lower

    if is_oral:
        tlag = 0.5
        ka = 1.2
        if n_comp == 1:
            k10 = 0.15
            c = np.zeros_like(t)
            act = t >= tlag
            dt = t[act] - tlag
            c[act] = (20.0 * ka / (ka - k10)) * (np.exp(-k10 * dt) - np.exp(-ka * dt))
            label = f"Đường uống 1 Ngăn (Bateman, ka={ka} h⁻¹, Tlag={tlag} h)"
            tmax = tlag + np.log(ka / k10) / (ka - k10)
            cmax = float(np.max(c))
            phases = [
                ("Tlag trễ", tlag, 0.0),
                (f"Cmax (Tmax={tmax:.1f}h)", tmax, cmax),
                ("Thải trừ k10", 11.0, float(c[np.abs(t - 11.0).argmin()])),
            ]
        elif n_comp == 2:
            pairs = [(15.0, 1.0), (5.0, 0.10)]
            c = np.zeros_like(t)
            act = t >= tlag
            dt = t[act] - tlag
            for A_i, L_i in pairs:
                c[act] += A_i * (ka / (ka - L_i)) * (np.exp(-L_i * dt) - np.exp(-ka * dt))
            label = f"Đường uống 2 Ngăn (ka={ka} h⁻¹, Phân bố α & Thải trừ β)"
            tmax = float(t[c.argmax()])
            cmax = float(np.max(c))
            phases = [
                ("Tlag", tlag, 0.0),
                (f"Cmax ({tmax:.1f}h)", tmax, cmax),
                ("Phân bố α", 4.5, float(c[np.abs(t - 4.5).argmin()])),
                ("Thải trừ β", 13.0, float(c[np.abs(t - 13.0).argmin()])),
            ]
        else:
            pairs = [(10.0, 2.5), (6.0, 0.35), (3.0, 0.03)]
            c = np.zeros_like(t)
            act = t >= tlag
            dt = t[act] - tlag
            for A_i, L_i in pairs:
                c[act] += A_i * (ka / (ka - L_i)) * (np.exp(-L_i * dt) - np.exp(-ka * dt))
            label = f"Đường uống 3 Ngăn (ka={ka} h⁻¹, 3 pha α, β, γ)"
            tmax = float(t[c.argmax()])
            cmax = float(np.max(c))
            phases = [
                ("Tlag", tlag, 0.0),
                (f"Cmax ({tmax:.1f}h)", tmax, cmax),
                ("Phân bố α+β", 4.0, float(c[np.abs(t - 4.0).argmin()])),
                ("Đuôi γ dài ngày", 14.0, float(c[np.abs(t - 14.0).argmin()])),
            ]
    elif is_inf:
        t_inf = 2.0
        if n_comp == 1:
            k10 = 0.15
            coeff = 25.0 / (k10 * t_inf)
            during = t <= t_inf
            after = t > t_inf
            c = np.zeros_like(t)
            c[during] = coeff * (1.0 - np.exp(-k10 * t[during]))
            c[after] = coeff * (1.0 - np.exp(-k10 * t_inf)) * np.exp(-k10 * (t[after] - t_inf))
            label = f"Truyền IV 1 Ngăn (Tinf = {t_inf} h, k10 = {k10} h⁻¹)"
            phases = [
                ("Đang truyền", 1.0, float(c[np.abs(t - 1.0).argmin()])),
                ("Cmax tại Tinf", t_inf, float(c[np.abs(t - t_inf).argmin()])),
                ("Sau truyền (k10)", 8.5, float(c[np.abs(t - 8.5).argmin()])),
            ]
        elif n_comp == 2:
            pairs = [(15.0, 1.2), (5.0, 0.10)]
            c = np.zeros_like(t)
            for A_i, L_i in pairs:
                cf = A_i / (L_i * t_inf)
                dur = t <= t_inf
                aft = t > t_inf
                c[dur] += cf * (1.0 - np.exp(-L_i * t[dur]))
                c[aft] += cf * (1.0 - np.exp(-L_i * t_inf)) * np.exp(-L_i * (t[aft] - t_inf))
            label = f"Truyền IV 2 Ngăn (Tinf = {t_inf} h, Pha α & β)"
            phases = [
                ("Cmax tại Tinf", t_inf, float(c[np.abs(t - t_inf).argmin()])),
                ("Phân bố α", 3.8, float(c[np.abs(t - 3.8).argmin()])),
                ("Thải trừ β", 12.5, float(c[np.abs(t - 12.5).argmin()])),
            ]
        else:
            pairs = [(12.0, 3.0), (5.0, 0.40), (3.0, 0.03)]
            c = np.zeros_like(t)
            for A_i, L_i in pairs:
                cf = A_i / (L_i * t_inf)
                dur = t <= t_inf
                aft = t > t_inf
                c[dur] += cf * (1.0 - np.exp(-L_i * t[dur]))
                c[aft] += cf * (1.0 - np.exp(-L_i * t_inf)) * np.exp(-L_i * (t[aft] - t_inf))
            label = f"Truyền IV 3 Ngăn (Tinf = {t_inf} h, 3 pha α, β, γ)"
            phases = [
                ("Cmax tại Tinf", t_inf, float(c[np.abs(t - t_inf).argmin()])),
                ("Phân bố α+β", 4.0, float(c[np.abs(t - 4.0).argmin()])),
                ("Pha γ cuối chậm", 14.5, float(c[np.abs(t - 14.5).argmin()])),
            ]
    else:  # Bolus
        if n_comp == 1:
            c = 20.0 * np.exp(-0.15 * t)
            label = "IV Bolus 1 Ngăn: Đơn mũ C(t) = C0·e^(-k10·t)"
            phases = [("Thải trừ k10", 6.5, float(20.0 * np.exp(-0.15 * 6.5)))]
        elif n_comp == 2:
            c = 15.0 * np.exp(-1.2 * t) + 5.0 * np.exp(-0.10 * t)
            label = "IV Bolus 2 Ngăn: C(t) = A·e^(-αt) + B·e^(-βt)"
            phases = [
                ("Pha α (Phân bố)", 1.2, float(15 * np.exp(-1.2 * 1.2) + 5 * np.exp(-0.1 * 1.2))),
                ("Pha β (Thải trừ)", 10.5, float(15 * np.exp(-1.2 * 10.5) + 5 * np.exp(-0.1 * 10.5))),
            ]
        else:
            c = 12.0 * np.exp(-3.0 * t) + 5.0 * np.exp(-0.40 * t) + 3.0 * np.exp(-0.03 * t)
            label = "IV Bolus 3 Ngăn: C(t) = A·e^(-αt) + B·e^(-βt) + C·e^(-γt)"
            phases = [
                ("Pha α (Nhanh)", 0.6, float(12 * np.exp(-1.8) + 5 * np.exp(-0.24) + 3 * np.exp(-0.018))),
                ("Pha β (Trung gian)", 4.0, float(5 * np.exp(-1.6) + 3 * np.exp(-0.12))),
                ("Pha γ (Pha cuối kéo dài)", 14.0, float(3 * np.exp(-0.42))),
            ]

    c_max = max(float(np.max(c)), 1e-3)
    t_max = 24.0

    def map_lin(ti, ci):
        x = 45 + (ti / t_max) * (275 - 45)
        y = 165 - (ci / (c_max * 1.15)) * (165 - 25)
        return round(x, 1), round(y, 1)

    d_lin = []
    for i, (ti, ci) in enumerate(zip(t, c)):
        x, y = map_lin(ti, ci)
        cmd = "M" if i == 0 else "L"
        d_lin.append(f"{cmd} {x} {y}")
    path_lin = " ".join(d_lin)

    min_log_c = max(0.02, c_max * 0.005)
    ln_min = np.log(min_log_c)
    ln_max = np.log(c_max * 1.25)

    def map_log(ti, ci):
        x = 325 + (ti / t_max) * (540 - 325)
        c_clamped = max(ci, min_log_c)
        ratio = (np.log(c_clamped) - ln_min) / (ln_max - ln_min)
        ratio = max(0.0, min(1.0, ratio))
        y = 165 - ratio * (165 - 25)
        return round(x, 1), round(y, 1)

    valid_mask = c >= min_log_c
    t_valid = t[valid_mask]
    c_valid = c[valid_mask]
    d_log = []
    for i, (ti, ci) in enumerate(zip(t_valid, c_valid)):
        x, y = map_log(ti, ci)
        cmd = "M" if i == 0 else "L"
        d_log.append(f"{cmd} {x} {y}")
    path_log = " ".join(d_log)

    phase_svg = []
    for pname, ptime, pconc in phases:
        px, py = map_lin(ptime, pconc)
        phase_svg.append(f'<circle cx="{px}" cy="{py}" r="3.5" fill="#dc2626" stroke="#ffffff" stroke-width="1.5"/>')
        phase_svg.append(f'<text x="{px+4}" y="{py-4}" font-size="8.5" fill="#b91c1c" font-weight="bold">{pname}</text>')
    phases_str = "\n".join(phase_svg)

    svg = f"""
<div style="text-align:center; background:#ffffff; padding:6px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 555 195" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <text x="277" y="14" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">Đồ thị Nồng độ - Thời gian Đặc trưng: {label}</text>
  <rect x="45" y="25" width="230" height="140" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
  <line x1="45" y1="95" x2="275" y2="95" stroke="#f1f5f9" stroke-width="1"/>
  <line x1="160" y1="25" x2="160" y2="165" stroke="#f1f5f9" stroke-width="1"/>
  <line x1="45" y1="165" x2="275" y2="165" stroke="#64748b" stroke-width="1.2"/>
  <line x1="45" y1="25" x2="45" y2="165" stroke="#64748b" stroke-width="1.2"/>
  <text x="160" y="180" text-anchor="middle" font-size="9" fill="#475569">Thời gian t (h) [Thang Tuyến tính]</text>
  <text x="18" y="95" text-anchor="middle" font-size="9" fill="#475569" transform="rotate(-90 18 95)">C(t) (mg/L)</text>
  <text x="40" y="168" text-anchor="end" font-size="8" fill="#64748b">0</text>
  <text x="40" y="32" text-anchor="end" font-size="8" fill="#64748b">{c_max:.1f}</text>
  <text x="275" y="176" text-anchor="middle" font-size="8" fill="#64748b">24</text>
  <path d="{path_lin}" fill="none" stroke="#2563eb" stroke-width="2.2"/>
  {phases_str}
  <rect x="325" y="25" width="215" height="140" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
  <line x1="325" y1="95" x2="540" y2="95" stroke="#f1f5f9" stroke-width="1"/>
  <line x1="432" y1="25" x2="432" y2="165" stroke="#f1f5f9" stroke-width="1"/>
  <line x1="325" y1="165" x2="540" y2="165" stroke="#64748b" stroke-width="1.2"/>
  <line x1="325" y1="25" x2="325" y2="165" stroke="#64748b" stroke-width="1.2"/>
  <text x="432" y="180" text-anchor="middle" font-size="9" fill="#475569">Thời gian t (h) [Thang Bán Lôgarit]</text>
  <text x="298" y="95" text-anchor="middle" font-size="9" fill="#475569" transform="rotate(-90 298 95)">ln C(t)</text>
  <text x="320" y="32" text-anchor="end" font-size="8" fill="#64748b">ln(C0)</text>
  <text x="540" y="176" text-anchor="middle" font-size="8" fill="#64748b">24</text>
  <path d="{path_log}" fill="none" stroke="#7c3aed" stroke-width="2.2"/>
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
