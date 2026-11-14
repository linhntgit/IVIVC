"""
Module tạo sơ đồ khối vector SVG trực quan cho Bảng Trợ giúp Ngữ cảnh (Right Side Pane)
và minh họa mô hình trong các phân hệ:
- Sơ đồ mô hình dược động học 1 ngăn, 2 ngăn, 3 ngăn (IV & Đường uống)
- Sơ đồ hệ thống tuyến tính bất biến theo thời gian (LTI System) cho Giải chập & Phép chập
- Sơ đồ quy trình thiết lập và thẩm định IVIVC (In Vitro -> Levy Plot -> In Vivo -> Phép chập -> C_plasma)
"""


from components.math_display import format_svg_math_symbols


def _compact_svg(raw_html: str) -> str:
    """Loại bỏ khoảng trắng đầu dòng để trình phân tích Markdown không hiểu nhầm thẻ SVG là khối code."""
    compacted = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    return format_svg_math_symbols(compacted)


def get_compartment_svg(n_comp: int = 2, is_oral: bool = False, route: str = "bolus") -> str:
    """Tạo mã HTML/SVG hiển thị sơ đồ mô hình 1, 2 hoặc 3 ngăn cho IV Bolus, IV Infusion và Oral."""
    is_oral_mode = is_oral or ("oral" in str(route).lower()) or ("uống" in str(route).lower())
    is_infusion_mode = ("infusion" in str(route).lower()) or ("truyền" in str(route).lower())
    shift_x = 135 if is_oral_mode else 10
    width = 575 if is_oral_mode else 450

    central_x = shift_x + 20
    central_w = 160
    central_cx = central_x + central_w // 2

    if is_oral_mode:
        oral_block = f"""
<rect x="12" y="84" width="104" height="62" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="64" y="110" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">Ống tiêu hóa</text>
<text x="64" y="128" text-anchor="middle" font-size="10" fill="#92400e">D_oral, F</text>
<line x1="116" y1="115" x2="{central_x - 3}" y2="115" stroke="#d97706" stroke-width="2.2" marker-end="url(#arrow-orange)"/>
<text x="{(116 + central_x)//2}" y="106" text-anchor="middle" font-size="11" font-weight="bold" fill="#b45309">k_a</text>
"""
    elif is_infusion_mode:
        oral_block = f"""
<line x1="{central_cx}" y1="28" x2="{central_cx}" y2="74" stroke="#0284c7" stroke-width="2.4" marker-end="url(#arrow-teal)"/>
<text x="{central_cx}" y="20" text-anchor="middle" font-size="11" font-weight="bold" fill="#0369a1">Truyền IV (R_0, T_inf)</text>
"""
    else:
        oral_block = f"""
<line x1="{central_cx}" y1="28" x2="{central_cx}" y2="74" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arrow-blue)"/>
<text x="{central_cx}" y="20" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">Liều IV Bolus (D_0)</text>
"""

    central_box = f"""
<rect x="{central_x}" y="76" width="{central_w}" height="78" rx="10" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2.4"/>
<text x="{central_cx}" y="102" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e3a8a">Ngăn Trung tâm</text>
<text x="{central_cx}" y="121" text-anchor="middle" font-size="10.5" fill="#1e40af">(Ngăn 1: V_c, C_c)</text>
<text x="{central_cx}" y="140" text-anchor="middle" font-size="9.5" fill="#1d4ed8">Huyết tương &amp; Mô giàu mạch</text>
<line x1="{central_cx}" y1="154" x2="{central_cx}" y2="207" stroke="#dc2626" stroke-width="2.2" marker-end="url(#arrow-red)"/>
<text x="{central_cx + 34}" y="187" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">k_10 (CL)</text>
"""

    periph1_box = ""
    if n_comp >= 2:
        p1_x = central_x + central_w + 60
        p1_w = 160
        p1_cx = p1_x + p1_w // 2
        mid_x = central_x + central_w + 30
        periph1_box = f"""
<rect x="{p1_x}" y="76" width="{p1_w}" height="78" rx="10" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
<text x="{p1_cx}" y="102" text-anchor="middle" font-size="12" font-weight="bold" fill="#0c4a6e">Ngăn Ngoại vi 1</text>
<text x="{p1_cx}" y="121" text-anchor="middle" font-size="10.5" fill="#0369a1">(Ngăn 2: V_p1, C_p1)</text>
<text x="{p1_cx}" y="140" text-anchor="middle" font-size="9.5" fill="#0284c7">Mô phân bố nông</text>
<line x1="{central_x + central_w}" y1="102" x2="{p1_x - 3}" y2="102" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow-teal)"/>
<text x="{mid_x}" y="94" text-anchor="middle" font-size="11" font-weight="bold" fill="#0369a1">k_12</text>
<line x1="{p1_x}" y1="128" x2="{central_x + central_w + 3}" y2="128" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow-teal)"/>
<text x="{mid_x}" y="144" text-anchor="middle" font-size="11" font-weight="bold" fill="#0369a1">k_21</text>
"""

    periph2_box = ""
    height = 225
    if n_comp == 3:
        height = 295
        p2_x = central_x + central_w + 60
        p2_w = 160
        p2_cx = p2_x + p2_w // 2
        periph2_box = f"""
<rect x="{p2_x}" y="190" width="{p2_w}" height="78" rx="10" fill="#f3e8ff" stroke="#7e22ce" stroke-width="2"/>
<text x="{p2_cx}" y="216" text-anchor="middle" font-size="12" font-weight="bold" fill="#581c87">Ngăn Ngoại vi 2</text>
<text x="{p2_cx}" y="235" text-anchor="middle" font-size="10.5" fill="#6b21a8">(Ngăn 3: V_p2, C_p2)</text>
<text x="{p2_cx}" y="254" text-anchor="middle" font-size="9.5" fill="#7e22ce">Mô phân bố sâu (mỡ/xương)</text>
<line x1="{central_x + central_w - 4}" y1="146" x2="{p2_x - 3}" y2="210" stroke="#7e22ce" stroke-width="1.8" marker-end="url(#arrow-purple)"/>
<text x="{central_x + central_w + 34}" y="172" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#6b21a8">k_13</text>
<line x1="{p2_x}" y1="234" x2="{central_x + central_w - 8}" y2="155" stroke="#7e22ce" stroke-width="1.8" marker-end="url(#arrow-purple)"/>
<text x="{central_x + central_w + 18}" y="212" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#6b21a8">k_31</text>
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
            label = f"Đường uống 2 Ngăn (ka={ka} h⁻¹, Phân bố α &amp; Thải trừ β)"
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
            label = f"Truyền IV 2 Ngăn (Tinf = {t_inf} h, Pha α &amp; β)"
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
  <text x="277" y="192" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Đồ thị mô phỏng minh họa lý thuyết (giả định động học bậc 1 tuyến tính, thông số chuẩn hóa phục vụ đào tạo)</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_lti_deconvolution_svg() -> str:
    """Sơ đồ khối hệ thống tuyến tính bất biến theo thời gian (LTI System) cho Giải chập & Phép chập."""
    svg = """
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:6px;">
<svg viewBox="0 0 510 155" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
<defs>
<marker id="arr-lti" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#1e40af"/></marker>
<marker id="arr-deconv" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#047857"/></marker>
</defs>
<rect x="12" y="25" width="138" height="58" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="81" y="48" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">Đầu vào In Vivo</text>
<text x="81" y="66" text-anchor="middle" font-size="10.2" fill="#b45309">R_in(t), %F_abs(t)</text>
<line x1="150" y1="54" x2="182" y2="54" stroke="#1e40af" stroke-width="2" marker-end="url(#arr-lti)"/>
<text x="166" y="44" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e40af">*</text>
<rect x="186" y="25" width="138" height="58" rx="8" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2"/>
<text x="255" y="48" text-anchor="middle" font-size="11" font-weight="bold" fill="#1e3a8a">Hệ thống PK (LTI)</text>
<text x="255" y="66" text-anchor="middle" font-size="10.2" fill="#1d4ed8">UIR: c_δ(t) [Tab 1]</text>
<line x1="324" y1="54" x2="356" y2="54" stroke="#1e40af" stroke-width="2" marker-end="url(#arr-lti)"/>
<rect x="360" y="25" width="138" height="58" rx="8" fill="#dcfce7" stroke="#15803d" stroke-width="2"/>
<text x="429" y="48" text-anchor="middle" font-size="11" font-weight="bold" fill="#14532d">Đầu ra Huyết tương</text>
<text x="429" y="66" text-anchor="middle" font-size="10.2" fill="#166534">C_oral(t) [mg/L]</text>
<path d="M 429 90 Q 255 142 81 90" fill="none" stroke="#047857" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arr-deconv)"/>
<text x="255" y="135" text-anchor="middle" font-size="10.2" font-weight="bold" fill="#047857">Giải chập (Deconvolution): Khôi phục %F_abs(t) từ C_oral(t) &amp; c_δ(t)</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_ivivc_pipeline_svg() -> str:
    """Sơ đồ quy trình kết nối Hòa tan In Vitro -> IVIVC (Levy Plot) -> Phép chập -> C_plasma dự đoán."""
    svg = """
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:6px;">
<svg viewBox="0 0 535 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
<defs>
<marker id="arr-ivivc" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#4338ca"/></marker>
</defs>
<rect x="10" y="18" width="150" height="56" rx="8" fill="#e0e7ff" stroke="#4338ca" stroke-width="2"/>
<text x="85" y="40" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#312e81">1. Hòa tan In Vitro</text>
<text x="85" y="58" text-anchor="middle" font-size="9.5" fill="#3730a3">%F_diss(t_vitro) [Tab 3]</text>
<line x1="160" y1="46" x2="184" y2="46" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="188" y="18" width="166" height="56" rx="8" fill="#fae8ff" stroke="#9333ea" stroke-width="2"/>
<text x="271" y="38" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#581c87">2. Mô hình IVIVC</text>
<text x="271" y="53" text-anchor="middle" font-size="9.2" fill="#6b21a8">t_vivo = a + b·t_vitro</text>
<text x="271" y="66" text-anchor="middle" font-size="9.2" fill="#6b21a8">%F_abs = Slope·%F_diss + Int</text>
<line x1="354" y1="46" x2="378" y2="46" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="382" y="18" width="142" height="56" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
<text x="453" y="40" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#92400e">3. Tốc độ Hấp thu</text>
<text x="453" y="58" text-anchor="middle" font-size="9.5" fill="#b45309">R_in,pred(t) = dA/dt</text>
<line x1="453" y1="74" x2="453" y2="108" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="284" y="112" width="240" height="60" rx="8" fill="#dcfce7" stroke="#15803d" stroke-width="2"/>
<text x="404" y="135" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#14532d">4. Tích chập (Convolution)</text>
<text x="404" y="152" text-anchor="middle" font-size="9.5" fill="#166534">C_pred(t) = R_in,pred(t) * c_δ(t)</text>
<text x="404" y="165" text-anchor="middle" font-size="9.2" fill="#15803d">Dự đoán C_max,pred &amp; AUC_pred</text>
<line x1="284" y1="142" x2="240" y2="142" stroke="#4338ca" stroke-width="2" marker-end="url(#arr-ivivc)"/>
<rect x="10" y="112" width="226" height="60" rx="8" fill="#fee2e2" stroke="#b91c1c" stroke-width="2"/>
<text x="123" y="135" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#7f1d1d">5. Thẩm định FDA &amp; BE</text>
<text x="123" y="152" text-anchor="middle" font-size="9.5" fill="#991b1b">%PE = |Obs - Pred|/Obs × 100%</text>
<text x="123" y="165" text-anchor="middle" font-size="9.2" fill="#b91c1c">Nội ≤ 10% (Đơn ≤ 15%) | Ngoại ≤ 10%</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab1_workflow_svg() -> str:
    """Sơ đồ quy trình xử lý dữ liệu và lưu đồ thuật toán của Phân hệ 1 (từ nhập liệu đến khóa UIR)."""
    svg = """
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 650 215" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <defs>
    <marker id="arr-wf" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#1e40af"/></marker>
    <marker id="arr-wf-green" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#15803d"/></marker>
  </defs>
  <text x="325" y="16" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">Lưu đồ Thuật toán &amp; Quy trình Xử lý Dữ liệu Phân hệ 1 (UIR Modeling Pipeline)</text>

  <!-- Bước 1 -->
  <rect x="10" y="28" width="192" height="64" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.8"/>
  <text x="106" y="45" text-anchor="middle" font-size="10" font-weight="bold" fill="#1e3a8a">1. Chuẩn hóa Thứ nguyên</text>
  <text x="106" y="60" text-anchor="middle" font-size="8.8" fill="#1e40af">Đầu vào: (t_i, C_obs,i), D_ref</text>
  <text x="106" y="74" text-anchor="middle" font-size="8.6" fill="#3b82f6">Quy đổi nội bộ: [mg, mg/L, h]</text>
  <text x="106" y="86" text-anchor="middle" font-size="8.1" fill="#475569">Lọc điểm hợp lệ: t &gt; 0, C &gt; 0 (N ≥ 3)</text>

  <line x1="202" y1="60" x2="225" y2="60" stroke="#1e40af" stroke-width="1.8" marker-end="url(#arr-wf)"/>

  <!-- Bước 2 -->
  <rect x="229" y="28" width="192" height="64" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="1.8"/>
  <text x="325" y="45" text-anchor="middle" font-size="10" font-weight="bold" fill="#92400e">2. Tách phần dư (Feathering)</text>
  <text x="325" y="60" text-anchor="middle" font-size="8.8" fill="#b45309">Hồi quy OLS ln(C_cuối) → A_z, λ_z</text>
  <text x="325" y="74" text-anchor="middle" font-size="8.6" fill="#b45309">Tách R_1(t), R_2(t) → Vector p_0</text>
  <text x="325" y="86" text-anchor="middle" font-size="8.1" fill="#78350f">Xuất Bảng Hộp trắng Toán học</text>

  <line x1="421" y1="60" x2="444" y2="60" stroke="#1e40af" stroke-width="1.8" marker-end="url(#arr-wf)"/>

  <!-- Bước 3 -->
  <rect x="448" y="28" width="192" height="64" rx="8" fill="#f3e8ff" stroke="#7e22ce" stroke-width="1.8"/>
  <text x="544" y="45" text-anchor="middle" font-size="10" font-weight="bold" fill="#581c87">3. Tối ưu WNLS (1, 2, 3 Ngăn)</text>
  <text x="544" y="60" text-anchor="middle" font-size="8.8" fill="#6b21a8">Trust-Region Reflective (curve_fit)</text>
  <text x="544" y="74" text-anchor="middle" font-size="8.6" fill="#7e22ce">Trọng số w_i: 1 | 1/Y | 1/Y²</text>
  <text x="544" y="86" text-anchor="middle" font-size="8.1" fill="#4c1d95">Khử T_inf (Infusion) / k_a (Oral Sol)</text>

  <line x1="544" y1="92" x2="544" y2="118" stroke="#1e40af" stroke-width="1.8" marker-end="url(#arr-wf)"/>

  <!-- Bước 4 -->
  <rect x="360" y="122" width="280" height="68" rx="8" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.8"/>
  <text x="500" y="139" text-anchor="middle" font-size="10" font-weight="bold" fill="#0c4a6e">4. Quy đổi Viète &amp; Đánh giá GOF</text>
  <text x="500" y="154" text-anchor="middle" font-size="8.5" fill="#0369a1">Macro (A_i, λ_i) → Micro (k_10, k_12, k_21, k_13, k_31)</text>
  <text x="500" y="168" text-anchor="middle" font-size="8.5" fill="#0369a1">Tính V_c, V_dss, CL, t_1/2, AUC_0-∞, MRT_IV</text>
  <text x="500" y="181" text-anchor="middle" font-size="8.2" fill="#075985">Xếp hạng AIC = N·ln(WSS)+2p, BIC, R²_adj, WRES</text>

  <line x1="360" y1="156" x2="334" y2="156" stroke="#15803d" stroke-width="2" marker-end="url(#arr-wf-green)"/>

  <!-- Bước 5 -->
  <rect x="10" y="122" width="320" height="68" rx="8" fill="#dcfce7" stroke="#15803d" stroke-width="2.2"/>
  <text x="170" y="139" text-anchor="middle" font-size="10" font-weight="bold" fill="#14532d">5. Khóa Hàm Đáp ứng Xung Đơn vị UIR c_δ(t)</text>
  <text x="170" y="155" text-anchor="middle" font-size="9" font-weight="bold" fill="#166534">c_δ(t) = ∑ (A_i / D_ref) · exp(-λ_i · t) [Đơn vị: L⁻¹]</text>
  <text x="170" y="170" text-anchor="middle" font-size="8.3" fill="#15803d">→ Truyền sang Phân hệ 2: Giải chập (Loo-Riegelman / Volterra)</text>
  <text x="170" y="182" text-anchor="middle" font-size="8.3" fill="#15803d">→ Truyền sang Phân hệ 5, 6, 7: Tích chập dự đoán C_pred(t) &amp; VBE</text>

  <text x="325" y="207" text-anchor="middle" font-size="8" font-style="italic" fill="#64748b">Ký hiệu: WSS = Tổng bình phương sai số có trọng số; AIC/BIC = Tiêu chuẩn thông tin Akaike/Bayes; WRES = Phần dư có trọng số.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_feathering_method_svg() -> str:
    """Sơ đồ minh họa trực quan phương pháp Tách phần dư (Method of Residuals / Feathering) trên đồ thị bán lôgarit."""
    svg = """
<div style="text-align:center; background:#ffffff; padding:8px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 580 225" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <text x="290" y="15" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">Nguyên lý Tách phần dư (Method of Residuals / Feathering) trên Thang Bán Lôgarit</text>

  <!-- Khung đồ thị -->
  <rect x="48" y="26" width="290" height="162" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <line x1="48" y1="188" x2="338" y2="188" stroke="#475569" stroke-width="1.3"/>
  <line x1="48" y1="26" x2="48" y2="188" stroke="#475569" stroke-width="1.3"/>
  <text x="193" y="203" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#334155">Thời gian t (h)</text>
  <text x="18" y="107" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#334155" transform="rotate(-90 18 107)">ln C(t)</text>

  <!-- Đường ngoại suy pha cuối: ln C_cuoi(t) = ln(A_z) - lambda_z * t -->
  <line x1="48" y1="88" x2="325" y2="174" stroke="#dc2626" stroke-width="2" stroke-dasharray="6,4"/>
  <text x="44" y="91" text-anchor="end" font-size="8.5" font-weight="bold" fill="#dc2626">ln(B)</text>
  <text x="225" y="138" font-size="8.5" font-weight="bold" fill="#dc2626">Độ dốc = -β (-λ_z)</text>

  <!-- Đường cong thực nghiệm tổng: C(t) = A*e^(-alpha*t) + B*e^(-beta*t) -->
  <path d="M 48 38 Q 88 92 155 121 L 325 174" fill="none" stroke="#1e293b" stroke-width="2.5"/>
  <circle cx="58" cy="48" r="3.5" fill="#1e293b"/>
  <circle cx="78" cy="68" r="3.5" fill="#1e293b"/>
  <circle cx="105" cy="91" r="3.5" fill="#1e293b"/>
  <circle cx="145" cy="115" r="3.5" fill="#1e293b"/>
  <circle cx="195" cy="134" r="3.5" fill="#dc2626"/>
  <circle cx="250" cy="151" r="3.5" fill="#dc2626"/>
  <circle cx="305" cy="168" r="3.5" fill="#dc2626"/>

  <!-- Đường phần dư bậc 1: ln R_1(t) = ln(A) - alpha * t -->
  <line x1="48" y1="52" x2="155" y2="176" stroke="#2563eb" stroke-width="2" stroke-dasharray="3,3"/>
  <text x="44" y="55" text-anchor="end" font-size="8.5" font-weight="bold" fill="#2563eb">ln(A)</text>
  <circle cx="58" cy="64" r="3.2" fill="#2563eb"/>
  <circle cx="78" cy="87" r="3.2" fill="#2563eb"/>
  <circle cx="105" cy="118" r="3.2" fill="#2563eb"/>
  <text x="112" y="164" font-size="8.5" font-weight="bold" fill="#2563eb">ln R₁(t): Độ dốc = -α (-λ₁)</text>

  <!-- Mũi tên hiệu số R1 = C_obs - C_cuoi -->
  <line x1="78" y1="68" x2="78" y2="97" stroke="#059669" stroke-width="1.8"/>
  <text x="83" y="83" font-size="8.2" font-weight="bold" fill="#059669">R₁(t) = C_obs - C_cuối</text>

  <!-- Khung chú giải quy trình bên phải -->
  <rect x="348" y="26" width="222" height="162" rx="6" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.2"/>
  <text x="459" y="42" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#0f172a">Các bước Bóc tách (Stripping)</text>
  <text x="356" y="59" font-size="8.2" fill="#1e293b">● <tspan font-weight="bold" fill="#dc2626">Bước 1 (Pha cuối β):</tspan> Lấy 3–4 điểm</text>
  <text x="364" y="71" font-size="8" fill="#475569">cuối (khi e^(-αt) ≈ 0), hồi quy tuyến</text>
  <text x="364" y="83" font-size="8" fill="#475569">tính ln(C) theo t → tìm B (A_z) và β (λ_z).</text>
  <text x="356" y="100" font-size="8.2" fill="#1e293b">● <tspan font-weight="bold" fill="#059669">Bước 2 (Tính phần dư R₁):</tspan> Ngoại suy</text>
  <text x="364" y="112" font-size="8" fill="#475569">C_cuối(t) = B·e^(-βt) về đầu kỳ, trừ</text>
  <text x="364" y="124" font-size="8" fill="#475569">khỏi C_obs: R₁(t) = C_obs(t) - C_cuối(t).</text>
  <text x="356" y="141" font-size="8.2" fill="#1e293b">● <tspan font-weight="bold" fill="#2563eb">Bước 3 (Pha phân bố α):</tspan> Hồi quy</text>
  <text x="364" y="153" font-size="8" fill="#475569">ln R₁(t) theo t (với R₁ &gt; 0) → tìm A, α.</text>
  <text x="356" y="170" font-size="8" font-style="italic" fill="#6b21a8">*Dùng làm giá trị khởi tạo p₀ cho WNLS.</text>

  <text x="290" y="218" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Đồ thị minh họa mô phỏng mô hình 2 ngăn IV Bolus (giả định tách biệt tốc độ α ≫ β, chưa tính nhiễu đo lường).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_wres_diagnostic_svg() -> str:
    """Sơ đồ so sánh 3 mẫu hình đồ thị Phần dư có Trọng số (WRES) phục vụ chẩn đoán mô hình và trọng số."""
    svg = """
<div style="text-align:center; background:#ffffff; padding:8px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 620 195" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <text x="310" y="15" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">Chẩn đoán Đồ thị Phần dư Có Trọng số WRES = √w_i · (C_obs,i - C_pred,i) theo Thời gian</text>

  <!-- Panel A: Lý tưởng -->
  <rect x="14" y="26" width="188" height="125" rx="4" fill="#f0fdf4" stroke="#86efac" stroke-width="1.2"/>
  <text x="108" y="40" text-anchor="middle" font-size="9" font-weight="bold" fill="#14532d">A. Phân bố Ngẫu nhiên (Đạt)</text>
  <line x1="26" y1="90" x2="190" y2="90" stroke="#15803d" stroke-width="1.3" stroke-dasharray="4,3"/>
  <text x="23" y="93" text-anchor="end" font-size="7.5" fill="#15803d">0</text>
  <circle cx="38" cy="76" r="3" fill="#16a34a"/>
  <circle cx="60" cy="102" r="3" fill="#16a34a"/>
  <circle cx="82" cy="81" r="3" fill="#16a34a"/>
  <circle cx="106" cy="98" r="3" fill="#16a34a"/>
  <circle cx="130" cy="79" r="3" fill="#16a34a"/>
  <circle cx="154" cy="96" r="3" fill="#16a34a"/>
  <circle cx="178" cy="84" r="3" fill="#16a34a"/>
  <text x="108" y="132" text-anchor="middle" font-size="8" fill="#166534">Đúng số ngăn &amp; đúng trọng số</text>
  <text x="108" y="144" text-anchor="middle" font-size="7.8" fill="#15803d">(Dao động độc lập quanh WRES = 0)</text>

  <!-- Panel B: Hình chữ U (Thiếu ngăn) -->
  <rect x="216" y="26" width="188" height="125" rx="4" fill="#fef2f2" stroke="#fca5a5" stroke-width="1.2"/>
  <text x="310" y="40" text-anchor="middle" font-size="9" font-weight="bold" fill="#7f1d1d">B. Hình Chữ U / Vòm (Thiếu ngăn)</text>
  <line x1="228" y1="90" x2="392" y2="90" stroke="#64748b" stroke-width="1.3" stroke-dasharray="4,3"/>
  <path d="M 238 56 Q 310 138 382 58" fill="none" stroke="#dc2626" stroke-width="1.8"/>
  <circle cx="238" cy="56" r="3" fill="#dc2626"/>
  <circle cx="264" cy="88" r="3" fill="#dc2626"/>
  <circle cx="292" cy="112" r="3" fill="#dc2626"/>
  <circle cx="322" cy="114" r="3" fill="#dc2626"/>
  <circle cx="352" cy="92" r="3" fill="#dc2626"/>
  <circle cx="382" cy="58" r="3" fill="#dc2626"/>
  <text x="310" y="132" text-anchor="middle" font-size="8" fill="#991b1b">Sai lệch cấu trúc (Underfitting)</text>
  <text x="310" y="144" text-anchor="middle" font-size="7.8" fill="#b91c1c">(VD: Dùng 1 ngăn cho dữ liệu 2 ngăn)</text>

  <!-- Panel C: Hình cái phễu (Sai trọng số) -->
  <rect x="418" y="26" width="188" height="125" rx="4" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2"/>
  <text x="512" y="40" text-anchor="middle" font-size="9" font-weight="bold" fill="#78350f">C. Hình Phễu / Lệch Đuôi (Sai w_i)</text>
  <line x1="430" y1="90" x2="594" y2="90" stroke="#64748b" stroke-width="1.3" stroke-dasharray="4,3"/>
  <line x1="436" y1="50" x2="588" y2="85" stroke="#d97706" stroke-width="1.2" stroke-dasharray="2,2"/>
  <line x1="436" y1="122" x2="588" y2="108" stroke="#d97706" stroke-width="1.2" stroke-dasharray="2,2"/>
  <circle cx="442" cy="54" r="3" fill="#d97706"/>
  <circle cx="464" cy="118" r="3" fill="#d97706"/>
  <circle cx="490" cy="68" r="3" fill="#d97706"/>
  <circle cx="520" cy="105" r="3" fill="#d97706"/>
  <circle cx="552" cy="102" r="3" fill="#d97706"/>
  <circle cx="580" cy="104" r="3" fill="#d97706"/>
  <text x="512" y="132" text-anchor="middle" font-size="8" fill="#92400e">Phương sai không đồng nhất</text>
  <text x="512" y="144" text-anchor="middle" font-size="7.8" fill="#b45309">(Cần chuyển từ w=1 sang w=1/Y²)</text>

  <text x="310" y="170" text-anchor="middle" font-size="8.3" fill="#334155">Quy tắc chẩn đoán: Một mô hình đạt chuẩn phải đồng thời có <tspan font-weight="bold">AIC thấp nhất</tspan> VÀ <tspan font-weight="bold">đồ thị WRES dạng A (ngẫu nhiên quanh 0)</tspan>.</text>
  <text x="310" y="185" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Hình minh họa mô phỏng các dạng sai số điển hình trong phân tích hồi quy phi tuyến dược động học.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_route_uir_normalization_svg() -> str:
    """Sơ đồ giải thích cách khử động học đầu vào từ 3 đường dùng tham chiếu về cùng hàm đáp ứng xung đơn vị UIR c_delta(t)."""
    svg = """
<div style="text-align:center; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 650 205" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <defs>
    <marker id="arr-uir" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#047857"/></marker>
  </defs>
  <text x="325" y="16" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">Nguyên lý Quy đổi 3 Đường dùng Tham chiếu về Hàm Đáp ứng Xung Đơn vị c_δ(t)</text>

  <!-- Đường dùng 1: IV Bolus -->
  <rect x="10" y="28" width="236" height="46" rx="6" fill="#dbeafe" stroke="#2563eb" stroke-width="1.6"/>
  <text x="128" y="44" text-anchor="middle" font-size="9.2" font-weight="bold" fill="#1e3a8a">1. IV Bolus (Xung Dirac δ(t))</text>
  <text x="128" y="62" text-anchor="middle" font-size="8.2" fill="#1d4ed8">C(t) = ∑ A_i · e^(-λ_i·t)</text>

  <!-- Đường dùng 2: IV Infusion -->
  <rect x="10" y="84" width="236" height="46" rx="6" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.6"/>
  <text x="128" y="100" text-anchor="middle" font-size="9.2" font-weight="bold" fill="#0c4a6e">2. IV Infusion (Truyền bậc 0: T_inf)</text>
  <text x="128" y="118" text-anchor="middle" font-size="8" fill="#0369a1">C(t) = ∑ [A_i/(λ_i·T_inf)]·(1-e^(-λ_i·t))...</text>

  <!-- Đường dùng 3: Oral Solution -->
  <rect x="10" y="140" width="236" height="46" rx="6" fill="#fef3c7" stroke="#d97706" stroke-width="1.6"/>
  <text x="128" y="156" text-anchor="middle" font-size="9.2" font-weight="bold" fill="#92400e">3. Oral Solution (Hấp thu bậc 1: k_a)</text>
  <text x="128" y="174" text-anchor="middle" font-size="7.8" fill="#b45309">C(t) = ∑ A_i·[k_a/(k_a-λ_i)]·(e^(-λ_i·t)-e^(-k_a·t))</text>

  <!-- Phép khử toán học ở giữa -->
  <rect x="272" y="28" width="164" height="46" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="1.2"/>
  <text x="354" y="47" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#334155">Chuẩn hóa theo liều D_ref</text>
  <text x="354" y="62" text-anchor="middle" font-size="8" fill="#475569">c_i = A_i / D_ref</text>

  <rect x="272" y="84" width="164" height="46" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="1.2"/>
  <text x="354" y="103" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#334155">Khử thời gian truyền T_inf</text>
  <text x="354" y="118" text-anchor="middle" font-size="8" fill="#475569">Tách riêng biên độ Bolus A_i</text>

  <rect x="272" y="140" width="164" height="46" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="1.2"/>
  <text x="354" y="159" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#334155">Khử hằng số hấp thu k_a</text>
  <text x="354" y="174" text-anchor="middle" font-size="8" fill="#475569">Tách A_i (tỷ lệ với F_sol·D_ref)</text>

  <line x1="246" y1="51" x2="269" y2="51" stroke="#047857" stroke-width="1.6" marker-end="url(#arr-uir)"/>
  <line x1="246" y1="107" x2="269" y2="107" stroke="#047857" stroke-width="1.6" marker-end="url(#arr-uir)"/>
  <line x1="246" y1="163" x2="269" y2="163" stroke="#047857" stroke-width="1.6" marker-end="url(#arr-uir)"/>

  <line x1="436" y1="51" x2="465" y2="95" stroke="#047857" stroke-width="1.8" marker-end="url(#arr-uir)"/>
  <line x1="436" y1="107" x2="465" y2="107" stroke="#047857" stroke-width="1.8" marker-end="url(#arr-uir)"/>
  <line x1="436" y1="163" x2="465" y2="119" stroke="#047857" stroke-width="1.8" marker-end="url(#arr-uir)"/>

  <!-- Khối UIR hội tụ bên phải -->
  <rect x="468" y="56" width="172" height="102" rx="10" fill="#dcfce7" stroke="#15803d" stroke-width="2.2"/>
  <text x="554" y="78" text-anchor="middle" font-size="10" font-weight="bold" fill="#14532d">Hàm Đáp ứng Xung Đơn vị</text>
  <text x="554" y="95" text-anchor="middle" font-size="9.8" font-weight="bold" fill="#166534">UIR(t) = c_δ(t)</text>
  <text x="554" y="114" text-anchor="middle" font-size="8.8" fill="#15803d">∑ (A_i / D_ref) · e^(-λ_i·t)</text>
  <text x="554" y="132" text-anchor="middle" font-size="8" fill="#166534">Đặc trưng phân bố &amp; thải trừ</text>
  <text x="554" y="146" text-anchor="middle" font-size="8" fill="#166534">nội tại của dược chất [L⁻¹]</text>

  <text x="325" y="199" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Lưu ý: Với Dung dịch uống (Oral Solution), UIR thu được là F_sol·c_δ,IV(t) (xem F_sol = 1 khi tính sinh khả dụng tương đối).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_volumes_clearance_diagram_svg() -> str:
    """Sơ đồ giải thích ý nghĩa sinh lý và thứ bậc của các thể tích phân bố (Vc, Vp1, Vp2, Vdss, Vd_beta) và độ thanh thải."""
    svg = """
<div style="text-align:center; background:#ffffff; padding:8px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 620 185" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <text x="310" y="16" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">Ý nghĩa Sinh lý &amp; Quan hệ Thứ bậc giữa các Thể tích Phân bố (V_c &lt; V_dss &lt; V_d,β)</text>

  <!-- Vc -->
  <rect x="14" y="34" width="130" height="96" rx="8" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2"/>
  <text x="79" y="54" text-anchor="middle" font-size="9.8" font-weight="bold" fill="#1e3a8a">Ngăn Trung tâm V_c</text>
  <text x="79" y="70" text-anchor="middle" font-size="8.4" fill="#1e40af">V_c = D_0 / ∑ A_i</text>
  <text x="79" y="86" text-anchor="middle" font-size="8" fill="#1d4ed8">Huyết tương &amp; các tạng</text>
  <text x="79" y="99" text-anchor="middle" font-size="8" fill="#1d4ed8">tưới máu giàu (tim, gan,</text>
  <text x="79" y="112" text-anchor="middle" font-size="8" fill="#1d4ed8">thận, não, phổi)</text>

  <text x="155" y="86" text-anchor="middle" font-size="15" font-weight="bold" fill="#0284c7">+</text>

  <!-- Vp1 + Vp2 -->
  <rect x="166" y="34" width="164" height="96" rx="8" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
  <text x="248" y="54" text-anchor="middle" font-size="9.8" font-weight="bold" fill="#0c4a6e">Ngăn Ngoại vi V_p1 + V_p2</text>
  <text x="248" y="70" text-anchor="middle" font-size="8.4" fill="#0369a1">V_pi = V_c · (k_1i / k_i1)</text>
  <text x="248" y="86" text-anchor="middle" font-size="8" fill="#0284c7">V_p1: Cơ vân, da (nông)</text>
  <text x="248" y="99" text-anchor="middle" font-size="8" fill="#6b21a8">V_p2: Mô mỡ, xương (sâu)</text>
  <text x="248" y="112" text-anchor="middle" font-size="8" fill="#0369a1">Q_i = k_1i·V_c = k_i1·V_pi</text>

  <text x="342" y="86" text-anchor="middle" font-size="15" font-weight="bold" fill="#15803d">=</text>

  <!-- Vdss -->
  <rect x="354" y="34" width="128" height="96" rx="8" fill="#dcfce7" stroke="#15803d" stroke-width="2.2"/>
  <text x="418" y="54" text-anchor="middle" font-size="9.8" font-weight="bold" fill="#14532d">Cân bằng V_dss</text>
  <text x="418" y="70" text-anchor="middle" font-size="8.4" font-weight="bold" fill="#166534">V_dss = CL × MRT_IV</text>
  <text x="418" y="86" text-anchor="middle" font-size="8" fill="#15803d">Độc lập với tốc độ</text>
  <text x="418" y="99" text-anchor="middle" font-size="8" fill="#15803d">thải trừ k_10; phản ánh</text>
  <text x="418" y="112" text-anchor="middle" font-size="8" fill="#15803d">phân bố mô thuần túy</text>

  <text x="493" y="86" text-anchor="middle" font-size="15" font-weight="bold" fill="#dc2626">&lt;</text>

  <!-- Vd_beta -->
  <rect x="504" y="34" width="102" height="96" rx="8" fill="#fef2f2" stroke="#dc2626" stroke-width="1.6" stroke-dasharray="4,2"/>
  <text x="555" y="54" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#7f1d1d">V_d,β (V_z)</text>
  <text x="555" y="70" text-anchor="middle" font-size="8.4" fill="#991b1b">CL / λ_z</text>
  <text x="555" y="86" text-anchor="middle" font-size="7.8" fill="#b91c1c">Phụ thuộc thải</text>
  <text x="555" y="99" text-anchor="middle" font-size="7.8" fill="#b91c1c">trừ ở pha cuối</text>
  <text x="555" y="112" text-anchor="middle" font-size="7.6" fill="#b91c1c">(Pseudo-equilibrium)</text>

  <!-- Chú thích dưới -->
  <rect x="14" y="138" width="592" height="36" rx="6" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
  <text x="310" y="153" text-anchor="middle" font-size="8.4" fill="#1e293b"><tspan font-weight="bold">Độ thanh thải toàn thân (Systemic Clearance):</tspan> CL = D_0 / AUC_0-∞ = k_10 × V_c  (L/h)</text>
  <text x="310" y="167" text-anchor="middle" font-size="7.8" fill="#475569">Lưu ý: Trong mô hình đa ngăn (n ≥ 2), luôn có k_10 &gt; λ_z nên V_d,β = CL/λ_z &gt; V_dss &gt; V_c (chỉ khi 1 ngăn thì V_c = V_dss = V_d,β).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_model_selection_parsimony_svg() -> str:
    """Sơ đồ minh họa Nguyên lý Tiết kiệm Tham số (Parsimony: Đánh đổi giữa Sai số WSS và Hình phạt 2p trong AIC)."""
    svg = """
<div style="text-align:center; background:#ffffff; padding:8px; border-radius:8px; border:1px solid #cbd5e1; margin-bottom:8px;">
<svg viewBox="0 0 575 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Roboto, sans-serif;">
  <text x="287" y="15" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">Nguyên lý Tiết kiệm Tham số (Parsimony): Đánh đổi giữa Độ khớp (WSS) và Hình phạt (2p) trong AIC</text>

  <rect x="48" y="26" width="275" height="135" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <line x1="48" y1="161" x2="323" y2="161" stroke="#475569" stroke-width="1.2"/>
  <line x1="48" y1="26" x2="48" y2="161" stroke="#475569" stroke-width="1.2"/>

  <text x="95" y="175" text-anchor="middle" font-size="9" font-weight="bold" fill="#334155">1 Ngăn (p=2)</text>
  <text x="185" y="175" text-anchor="middle" font-size="9" font-weight="bold" fill="#15803d">2 Ngăn (p=4) ★</text>
  <text x="275" y="175" text-anchor="middle" font-size="9" font-weight="bold" fill="#334155">3 Ngăn (p=6)</text>

  <!-- Đường sai số N*ln(WSS) giảm dần -->
  <path d="M 95 52 L 185 118 L 275 121" fill="none" stroke="#2563eb" stroke-width="2" stroke-dasharray="5,3"/>
  <circle cx="95" cy="52" r="3.5" fill="#2563eb"/>
  <circle cx="185" cy="118" r="3.5" fill="#2563eb"/>
  <circle cx="275" cy="121" r="3.5" fill="#2563eb"/>
  <text x="270" y="135" text-anchor="middle" font-size="8" font-weight="bold" fill="#2563eb">Sai số N·ln(WSS)</text>

  <!-- Đường hình phạt 2p tăng tuyến tính -->
  <path d="M 95 142 L 185 120 L 275 98" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="3,3"/>
  <text x="270" y="90" text-anchor="middle" font-size="8" font-weight="bold" fill="#d97706">Hình phạt +2p</text>

  <!-- Đường tổng AIC đạt cực tiểu ở 2 ngăn -->
  <path d="M 95 42 L 185 96 L 275 78" fill="none" stroke="#15803d" stroke-width="2.6"/>
  <circle cx="95" cy="42" r="4" fill="#dc2626"/>
  <circle cx="185" cy="96" r="5" fill="#15803d" stroke="#ffffff" stroke-width="1.5"/>
  <circle cx="275" cy="78" r="4" fill="#7e22ce"/>
  <text x="185" y="84" text-anchor="middle" font-size="8.8" font-weight="bold" fill="#15803d">AIC Min (Tối ưu)</text>

  <!-- Khung giải thích bên phải -->
  <rect x="335" y="26" width="228" height="135" rx="6" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.2"/>
  <text x="343" y="43" font-size="8.3" fill="#991b1b">● <tspan font-weight="bold">1 Ngăn (Underfitting):</tspan> Quá ít tham</text>
  <text x="351" y="55" font-size="8" fill="#475569">số, bỏ sót pha phân bố → WSS và AIC cao.</text>
  <text x="343" y="75" font-size="8.3" fill="#14532d">● <tspan font-weight="bold">2 Ngăn (Optimal ★):</tspan> Khớp sát cả</text>
  <text x="351" y="87" font-size="8" fill="#475569">pha α và β; WSS giảm mạnh, AIC nhỏ nhất.</text>
  <text x="343" y="107" font-size="8.3" fill="#581c87">● <tspan font-weight="bold">3 Ngăn (Overfitting):</tspan> WSS giảm</text>
  <text x="351" y="119" font-size="8" fill="#475569">không đáng kể nhưng bị phạt +2p nặng;</text>
  <text x="351" y="131" font-size="8" fill="#475569">dễ gây đa cộng tuyến (λ₂ ≈ λ₃) &amp; suy biến.</text>
  <text x="343" y="150" font-size="8" font-style="italic" fill="#334155">Công thức app: AIC = N·ln(WSS) + 2p</text>

  <text x="287" y="186" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Đồ thị minh họa quy luật lựa chọn mô hình trên dữ liệu 2 ngăn chuẩn (Ground-Truth IV Bolus của Phân hệ 1).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab2_deconv_comparison_svg() -> str:
    """
    Sơ đồ so sánh trực quan 4 trường phái Giải chập (Deconvolution) tại Phân hệ 2:
    Wagner-Nelson cổ điển (1 ngăn), Wagner-Nelson hiệu chỉnh (F.A.T. / 2 ngăn / MM),
    Loo-Riegelman (2 ngăn - Proost 1985) và Volterra - Tikhonov (1/2/3 ngăn).
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="19" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">SO SÁNH 4 TRƯỜNG PHÁI GIẢI CHẬP IN VIVO TẠI PHÂN HỆ 2 (THUỐC ĐA NGĂN)</text>

  <!-- Khung đồ thị %F_abs(t) bên trái -->
  <rect x="38" y="30" width="290" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <line x1="38" y1="175" x2="328" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="38" y1="30" x2="38" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="102" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#334155" transform="rotate(-90 16,102)">%F_abs(t) (%)</text>
  <text x="183" y="191" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#334155">Thời gian t (h) — Ngưỡng bình nguyên F.A.T.</text>

  <!-- Đường chuẩn 100% -->
  <line x1="38" y1="48" x2="328" y2="48" stroke="#94a3b8" stroke-width="1" stroke-dasharray="4,3"/>
  <text x="31" y="51" text-anchor="end" font-size="7.5" fill="#475569">100%</text>

  <!-- Đường Wagner-Nelson cổ điển (vọt lố giả tạo đầu kỳ do bỏ sót Xp/Vc) -->
  <path d="M 38 175 Q 75 55, 130 38 Q 185 33, 315 48" fill="none" stroke="#dc2626" stroke-width="2" stroke-dasharray="5,3"/>
  <text x="132" y="34" font-size="7.8" font-weight="bold" fill="#dc2626">Wagner-Nelson 1 ngăn (Vọt lố đầu kỳ)</text>

  <!-- Đường Volterra không điều chuẩn lambda = 0 (dao động răng cưa) -->
  <path d="M 38 175 L 58 140 L 76 148 L 96 98 L 116 112 L 140 66 L 165 75 L 195 45 L 230 54 L 275 46 L 315 48" fill="none" stroke="#9333ea" stroke-width="1.3" stroke-dasharray="2,2"/>

  <!-- Đường chuẩn Loo-Riegelman / Volterra-Tikhonov / Mod W-N -->
  <path d="M 38 175 C 78 155, 125 78, 195 52 C 235 48, 275 48, 315 48" fill="none" stroke="#15803d" stroke-width="2.6"/>
  <text x="210" y="65" font-size="8" font-weight="bold" fill="#15803d">Chuẩn: Loo-Riegelman / Volterra (λ&gt;0)</text>

  <!-- Khung 4 phương pháp bên phải -->
  <rect x="342" y="30" width="324" height="33" rx="5" fill="#fef2f2" stroke="#f87171" stroke-width="1.1"/>
  <text x="350" y="43" font-size="8.2" font-weight="bold" fill="#991b1b">1. Wagner-Nelson Cổ điển (1963 — 1 Ngăn):</text>
  <text x="350" y="55" font-size="7.8" fill="#7f1d1d">Bỏ qua ngăn ngoại vi X_p(t)/V_c → Ước lượng vọt tốc độ hấp thu đầu kỳ.</text>

  <rect x="342" y="68" width="324" height="33" rx="5" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.1"/>
  <text x="350" y="81" font-size="8.2" font-weight="bold" fill="#1e40af">2. Wagner-Nelson Hiệu chỉnh (F.A.T. / 2 Ngăn / MM):</text>
  <text x="350" y="93" font-size="7.8" fill="#1e3a8a">Khóa bình nguyên F.A.T., bù X_p(t)/V_c hoặc tích phân bão hòa V_max, K_m.</text>

  <rect x="342" y="106" width="324" height="33" rx="5" fill="#f0fdf4" stroke="#4ade80" stroke-width="1.1"/>
  <text x="350" y="119" font-size="8.2" font-weight="bold" fill="#166534">3. Loo-Riegelman (1968 — Công thức Chính xác Proost 1985):</text>
  <text x="350" y="131" font-size="7.8" fill="#14532d">Dùng k₁₀, k₁₂, k₂₁ từ Phân hệ 1; tính chính xác X_p(t)/V_c cho thuốc 2 ngăn.</text>

  <rect x="342" y="144" width="324" height="33" rx="5" fill="#faf5ff" stroke="#c084fc" stroke-width="1.1"/>
  <text x="350" y="157" font-size="8.2" font-weight="bold" fill="#6b21a8">4. Giải chập Số học Volterra — Tikhonov (Chuẩn vàng FDA):</text>
  <text x="350" y="169" font-size="7.8" fill="#581c87">Đúng cho mọi số ngăn (1, 2, 3 ngăn); điều chuẩn λ&gt;0 khử nhiễu răng cưa.</text>

  <text x="340" y="205" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Đồ thị minh họa nguyên lý giải chập trên dữ liệu viên ER của dược chất phân bố 2 ngăn.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab3_release_mechanisms_svg() -> str:
    """
    Sơ đồ cơ chế giải phóng dược chất In Vitro (Korsmeyer-Peppas n, Weibull beta)
    và hình học diện tích Giữa hai Đường cong ABC = MDT_vitro tại Phân hệ 3.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="19" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">CƠ CHẾ ĐỘNG HỌC HÒA TAN IN VITRO &amp; DIỆN TÍCH ABC = MDT_vitro (PHÂN HỆ 3)</text>

  <!-- Panel trái: Diện tích ABC trên đường cong F_diss(t) -->
  <rect x="42" y="32" width="270" height="142" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Vùng tô màu ABC phía trên đường cong -->
  <path d="M 42 46 L 295 46 L 295 50 C 230 52, 145 70, 95 125 L 42 174 Z" fill="#dbeafe" opacity="0.75"/>
  <text x="135" y="78" font-size="8.8" font-weight="bold" fill="#1e40af">Vùng ABC</text>
  <text x="135" y="90" font-size="7.8" fill="#1e3a8a">MDT = ABC / F_max</text>

  <!-- Đường chuẩn F_max -->
  <line x1="42" y1="46" x2="312" y2="46" stroke="#dc2626" stroke-width="1.3" stroke-dasharray="4,3"/>
  <text x="36" y="49" text-anchor="end" font-size="7.8" font-weight="bold" fill="#dc2626">F_max</text>

  <!-- 3 đường cong cơ chế giải phóng -->
  <path d="M 42 174 Q 75 95, 295 48" fill="none" stroke="#0284c7" stroke-width="2.2"/>
  <path d="M 42 174 C 95 165, 145 65, 295 48" fill="none" stroke="#15803d" stroke-width="2.4"/>
  <line x1="42" y1="174" x2="265" y2="46" stroke="#d97706" stroke-width="2" stroke-dasharray="5,3"/>

  <text x="95" y="112" font-size="7.8" font-weight="bold" fill="#0284c7">Fickian (n≈0.45, β&lt;1)</text>
  <text x="188" y="122" font-size="7.8" font-weight="bold" fill="#15803d">Sigmoid (β&gt;1)</text>
  <text x="195" y="76" font-size="7.8" font-weight="bold" fill="#b45309">Bậc 0 (n≈0.89)</text>

  <line x1="42" y1="174" x2="312" y2="174" stroke="#475569" stroke-width="1.2"/>
  <line x1="42" y1="32" x2="42" y2="174" stroke="#475569" stroke-width="1.2"/>
  <text x="177" y="190" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#334155">Thời gian hòa tan t (h)</text>

  <!-- Panel phải: Bảng phân loại cơ chế Korsmeyer-Peppas & Weibull -->
  <rect x="330" y="32" width="335" height="44" rx="6" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.2"/>
  <text x="340" y="47" font-size="8.5" font-weight="bold" fill="#1e40af">1. Khuếch tán thuần túy Fickian (Higuchi / Peppas n ≈ 0.45):</text>
  <text x="340" y="60" font-size="7.8" fill="#1e3a8a">Khung cốt полиme không trương nở; tốc độ thoát thuốc giảm dần theo 1/√t.</text>
  <text x="340" y="71" font-size="7.6" fill="#334155">Hình dạng Weibull tương ứng: β ≤ 0.75 (tốc độ giải phóng cao ở đầu kỳ).</text>

  <rect x="330" y="81" width="335" height="44" rx="6" fill="#f0fdf4" stroke="#4ade80" stroke-width="1.2"/>
  <text x="340" y="96" font-size="8.5" font-weight="bold" fill="#166534">2. Giải phóng hỗn hợp Anomalous (0.45 &lt; n &lt; 0.89 | Weibull β &gt; 1):</text>
  <text x="340" y="109" font-size="7.8" fill="#14532d">Kết hợp khuếch tán qua lớp gel và ăn mòn khung cốt trương nở (HPMC).</text>
  <text x="340" y="120" font-size="7.6" fill="#334155">Khi β &gt; 1: Đường cong chữ S (Sigmoid) có pha tiềm tàng thẩm thấu đầu kỳ.</text>

  <rect x="330" y="130" width="335" height="44" rx="6" fill="#fffbeb" stroke="#fbbf24" stroke-width="1.2"/>
  <text x="340" y="145" font-size="8.5" font-weight="bold" fill="#b45309">3. Vận chuyển Case-II / Động học Bậc 0 (n ≥ 0.89 — Zero-Order):</text>
  <text x="340" y="158" font-size="7.8" fill="#92400e">Kiểm soát bởi tốc độ trương nở/ăn mòn bề mặt hoặc bơm thẩm thấu OROS.</text>
  <text x="340" y="169" font-size="7.6" fill="#334155">Tốc độ giải phóng dF/dt = k₀ không đổi theo thời gian (Lý tưởng cho viên ER).</text>

  <text x="340" y="205" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Chỉ dùng phần dữ liệu F_diss ≤ 60% khi định danh số mũ n của Korsmeyer-Peppas (Ritger &amp; Peppas 1987).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab4_four_levels_ivivc_svg() -> str:
    """
    Sơ đồ Hệ thống Phân cấp 4 Mức độ Tương quan IVIVC (Level A, B, C, D) và Biểu đồ Levy
    theo hướng dẫn US FDA (1997) & ICH M9/SUPAC-MR tại Phân hệ 4.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="19" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">PHÂN CẤP 4 MỨC ĐỘ TƯƠNG QUAN IVIVC (FDA 1997) &amp; ĐỒ THỊ ĐỒNG ĐẲNG LEVY (PHÂN HỆ 4)</text>

  <!-- 4 Khối Mức độ A, B, C, D -->
  <rect x="14" y="32" width="155" height="145" rx="7" fill="#dcfce7" stroke="#16a34a" stroke-width="1.8"/>
  <text x="91" y="49" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#14532d">MỨC A (LEVEL A) ★</text>
  <text x="91" y="62" text-anchor="middle" font-size="8" font-weight="bold" fill="#166534">Điểm – Điểm (Point-to-Point)</text>
  <text x="22" y="78" font-size="7.7" fill="#14532d">• Ánh xạ toàn bộ đường cong:</text>
  <text x="26" y="90" font-size="7.7" font-weight="bold" fill="#15803d">%F_abs(t) = f(%F_diss(t_vitro))</text>
  <text x="22" y="105" font-size="7.6" fill="#14532d">• Hỗ trợ Levy Time-Scaling:</text>
  <text x="26" y="117" font-size="7.6" fill="#334155">t_vivo = α₀ + α₁ · t_vitro</text>
  <text x="22" y="133" font-size="7.6" fill="#14532d">• Hỗ trợ Phi tuyến (Sigmoid/MM).</text>
  <text x="22" y="149" font-size="7.6" font-weight="bold" fill="#15803d">✓ Dự đoán lại toàn bộ C(t).</text>
  <text x="22" y="163" font-size="7.6" font-weight="bold" fill="#15803d">✓ Cấp phép Biowaiver cao nhất.</text>

  <rect x="179" y="32" width="155" height="145" rx="7" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="256" y="49" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#1e3a8a">MỨC B (LEVEL B)</text>
  <text x="256" y="62" text-anchor="middle" font-size="8" font-weight="bold" fill="#1d4ed8">Mô-men Thống kê (Moment)</text>
  <text x="187" y="78" font-size="7.7" fill="#1e3a8a">• So sánh thời gian trung bình:</text>
  <text x="191" y="90" font-size="7.7" font-weight="bold" fill="#1d4ed8">MDT_vitro vs MRT_oral / MAT</text>
  <text x="187" y="106" font-size="7.6" fill="#1e3a8a">• MAT = MRT_oral − MRT_IV.</text>
  <text x="187" y="122" font-size="7.6" fill="#334155">• Dùng toàn bộ dữ liệu để tính</text>
  <text x="191" y="134" font-size="7.6" fill="#334155">tích phân AUMC/AUC.</text>
  <text x="187" y="150" font-size="7.6" font-weight="bold" fill="#b91c1c">✗ Không duy nhất cho C(t)</text>
  <text x="187" y="163" font-size="7.6" fill="#7f1d1d">(Không tự xin Biowaiver đơn độc).</text>

  <rect x="344" y="32" width="155" height="145" rx="7" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
  <text x="421" y="49" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#92400e">MỨC C (LEVEL C)</text>
  <text x="421" y="62" text-anchor="middle" font-size="8" font-weight="bold" fill="#b45309">Đơn điểm &amp; Đa điểm</text>
  <text x="352" y="78" font-size="7.7" fill="#92400e">• Tương quan từng điểm rời rạc:</text>
  <text x="356" y="90" font-size="7.7" font-weight="bold" fill="#b45309">%F_diss(t_i) vs C_max, AUC</text>
  <text x="352" y="106" font-size="7.6" fill="#92400e">• Multiple Level C: ≥ 3 thời điểm</text>
  <text x="356" y="118" font-size="7.6" fill="#334155">(Đầu ~20%, Giữa ~50%, Cuối ≥80%).</text>
  <text x="352" y="134" font-size="7.6" fill="#15803d">✓ Thiết lập tiêu chuẩn Q(t)%.</text>
  <text x="352" y="150" font-size="7.6" font-weight="bold" fill="#15803d">✓ Multiple Level C có thể</text>
  <text x="356" y="163" font-size="7.6" font-weight="bold" fill="#15803d">hỗ trợ Biowaiver (FDA).</text>

  <rect x="509" y="32" width="157" height="145" rx="7" fill="#f3e8ff" stroke="#9333ea" stroke-width="1.5"/>
  <text x="587" y="49" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#581c87">MỨC D (LEVEL D)</text>
  <text x="587" y="62" text-anchor="middle" font-size="8" font-weight="bold" fill="#6b21a8">Thứ hạng Phi tham số</text>
  <text x="517" y="78" font-size="7.7" fill="#581c87">• Đánh giá thứ tự bán định lượng:</text>
  <text x="521" y="90" font-size="7.7" font-weight="bold" fill="#6b21a8">Spearman ρ_s &amp; Kendall τ</text>
  <text x="517" y="106" font-size="7.6" fill="#581c87">• Kiểm tra trật tự đơn điệu:</text>
  <text x="521" y="118" font-size="7.6" fill="#334155">Chậm &lt; Trung bình &lt; Nhanh.</text>
  <text x="517" y="134" font-size="7.6" fill="#15803d">✓ Sàng lọc công thức R&amp;D sớm.</text>
  <text x="517" y="150" font-size="7.6" font-weight="bold" fill="#b91c1c">✗ Không phải tương quan định</text>
  <text x="521" y="163" font-size="7.6" fill="#7f1d1d">lượng chính thức để nộp BE.</text>

  <text x="340" y="198" text-anchor="middle" font-size="8" font-style="italic" fill="#475569">*Chỉ có IVIVC Mức A cho phép tái tạo đường cong nồng độ C_pred(t) bằng phép tích chập ở Phân hệ 5, 6 và 7.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab5_validation_flowchart_svg() -> str:
    """
    Lưu đồ quy trình Tích chập Tiến (Forward Convolution — Zero-Origin Finite-Volume)
    và Tiêu chuẩn Thẩm định Nội bộ / Ngoại lai (%PE FDA 1997) tại Phân hệ 5.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 210" style="width:100%; height:auto; max-height:240px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <defs>
    <marker id="arr-t5" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
  </defs>
  <text x="340" y="19" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">CHUỖI TÍCH CHẬP TIẾN &amp; TIÊU CHUẨN THẨM ĐỊNH SAI SỐ DỰ ĐOÁN %PE (FDA 1997 — PHÂN HỆ 5)</text>

  <!-- Bước 1 -->
  <rect x="14" y="34" width="150" height="62" rx="7" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="89" y="50" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#1e40af">1. Ánh xạ IVIVC Mức A</text>
  <text x="89" y="63" text-anchor="middle" font-size="7.8" fill="#334155">%F_diss(t) → %F_abs,pred(t)</text>
  <text x="89" y="75" text-anchor="middle" font-size="7.6" fill="#475569">Chèn gốc neo vật lý</text>
  <text x="89" y="86" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#1d4ed8">(t = 0, %F_abs,pred = 0)</text>
  <line x1="164" y1="65" x2="180" y2="65" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t5)"/>

  <!-- Bước 2 -->
  <rect x="182" y="34" width="160" height="62" rx="7" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.5"/>
  <text x="262" y="50" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#166534">2. Tốc độ Hấp thu Hữu hạn</text>
  <text x="262" y="63" text-anchor="middle" font-size="7.8" fill="#14532d">R_in,k = F·D·Δ(%F_abs)/(100·Δt)</text>
  <text x="262" y="75" text-anchor="middle" font-size="7.6" fill="#475569">Bảo toàn 100% khối lượng</text>
  <text x="262" y="86" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#15803d">Không làm rò rỉ liều ở t = 0</text>
  <line x1="342" y1="65" x2="358" y2="65" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t5)"/>

  <!-- Bước 3 -->
  <rect x="360" y="34" width="150" height="62" rx="7" fill="#faf5ff" stroke="#9333ea" stroke-width="1.5"/>
  <text x="435" y="50" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#6b21a8">3. Tích chập với UIR c_δ(t)</text>
  <text x="435" y="63" text-anchor="middle" font-size="7.8" fill="#581c87">C_pred(t) = R_in(t) * c_δ(t)</text>
  <text x="435" y="75" text-anchor="middle" font-size="7.6" fill="#475569">Tích phân giải tích chính xác</text>
  <text x="435" y="86" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#6b21a8">trên từng đoạn hằng số Δt_k</text>
  <line x1="510" y1="65" x2="526" y2="65" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t5)"/>

  <!-- Bước 4 -->
  <rect x="528" y="34" width="138" height="62" rx="7" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
  <text x="597" y="50" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#92400e">4. Tính NCA &amp; %PE</text>
  <text x="597" y="63" text-anchor="middle" font-size="7.8" fill="#b45309">C_max,pred &amp; AUC_pred</text>
  <text x="597" y="75" text-anchor="middle" font-size="7.6" fill="#334155">%PE = |Pred − Obs|/Obs × 100</text>
  <text x="597" y="86" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#92400e">và Bias = (Pred − Obs)/Obs</text>

  <!-- 2 Khung tiêu chuẩn FDA ở hàng dưới -->
  <rect x="14" y="108" width="320" height="82" rx="7" fill="#f0fdf4" stroke="#22c55e" stroke-width="1.5"/>
  <text x="174" y="125" text-anchor="middle" font-size="9.2" font-weight="bold" fill="#14532d">THẨM ĐỊNH NỘI BỘ (INTERNAL VALIDATION — FDA 1997)</text>
  <text x="24" y="142" font-size="8" fill="#166534">• <b>Điều kiện 1 (Trung bình):</b> MAPPE (Mean |%PE|) của C_max và AUC <b>≤ 10.0%</b>.</text>
  <text x="24" y="157" font-size="8" fill="#166534">• <b>Điều kiện 2 (Từng lô):</b> Không có bất kỳ lô đơn lẻ nào có |%PE| <b>&gt; 15.0%</b>.</text>
  <text x="24" y="173" font-size="7.8" font-style="italic" fill="#15803d">→ Nếu vi phạm 1 trong 2 điều kiện: Kết luận &quot;Chưa hoàn toàn thuyết phục&quot; (Bắt buộc chạy Ngoại lai).</text>

  <rect x="346" y="108" width="320" height="82" rx="7" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="506" y="125" text-anchor="middle" font-size="9.2" font-weight="bold" fill="#1e3a8a">THẨM ĐỊNH NGOẠI LAI (EXTERNAL VALIDATION — LÔ ĐỘC LẬP)</text>
  <text x="356" y="142" font-size="8" fill="#15803d">• <b>ĐẠT (PASS):</b> |%PE| của C_max <b>≤ 10.0%</b> VÀ |%PE| của AUC <b>≤ 10.0%</b>.</text>
  <text x="356" y="157" font-size="8" fill="#b45309">• <b>NGHI NGỜ (INCONCLUSIVE):</b> <b>10.0% &lt; |%PE| ≤ 20.0%</b> (cần dữ liệu bổ sung).</text>
  <text x="356" y="173" font-size="8" fill="#dc2626">• <b>KHÔNG ĐẠT (FAIL):</b> Bất kỳ chỉ số nào có <b>|%PE| &gt; 20.0%</b>.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab6_superposition_safespace_svg() -> str:
    """
    Sơ đồ Nguyên lý Chồng chất Đa liều (Steady-State Superposition: MEC, MTC, PTF, R_ac)
    và Khung An toàn Sinh dược học (Dissolution Safe Space) tại Phân hệ 6.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="19" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">CHỒNG CHẤT ĐA LIỀU Ở TRẠNG THÁI CÂN BẰNG &amp; BIÊN AN TOÀN HÒA TAN (SAFE SPACE — PHÂN HỆ 6)</text>

  <!-- Panel trái: Chồng chất đa liều & Cửa sổ điều trị [MEC, MTC] -->
  <rect x="38" y="30" width="295" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Vùng cửa sổ điều trị [MEC, MTC] -->
  <rect x="38" y="54" width="295" height="72" fill="#dcfce7" opacity="0.55"/>
  <line x1="38" y1="54" x2="333" y2="54" stroke="#dc2626" stroke-width="1.3" stroke-dasharray="5,3"/>
  <text x="328" y="49" text-anchor="end" font-size="7.8" font-weight="bold" fill="#dc2626">MTC (Ngưỡng Độc tính)</text>
  <line x1="38" y1="126" x2="333" y2="126" stroke="#d97706" stroke-width="1.3" stroke-dasharray="5,3"/>
  <text x="328" y="137" text-anchor="end" font-size="7.8" font-weight="bold" fill="#b45309">MEC (Ngưỡng Hiệu quả)</text>

  <!-- Đường cong tích lũy đa liều tới Steady State -->
  <path d="M 38 175 Q 55 112, 72 145 Q 90 86, 108 122 Q 126 72, 144 112 Q 162 66, 180 108 Q 198 64, 216 107 Q 234 64, 252 107 Q 270 64, 288 107 Q 306 64, 324 107" fill="none" stroke="#1d4ed8" stroke-width="2.2"/>
  <!-- Đường trung bình C_av,ss -->
  <line x1="180" y1="86" x2="328" y2="86" stroke="#15803d" stroke-width="1.5" stroke-dasharray="3,2"/>
  <text x="254" y="81" text-anchor="middle" font-size="7.8" font-weight="bold" fill="#15803d">C_av,ss = AUC_τ,ss / τ</text>

  <line x1="38" y1="175" x2="333" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="38" y1="30" x2="38" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="185" y="191" text-anchor="middle" font-size="8.3" font-weight="bold" fill="#334155">Thời gian đa liều (Chu kỳ τ) → Trạng thái cân bằng (Steady-State)</text>

  <!-- Panel phải: Biểu đồ Safe Space (+/- 20% PK Bounds) -->
  <rect x="352" y="30" width="314" height="145" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>
  <text x="509" y="45" text-anchor="middle" font-size="8.8" font-weight="bold" fill="#0f172a">Khung Không gian An toàn Hòa tan (Dissolution Safe Space)</text>

  <!-- Dải băng Safe Space giữa Lô Chậm (-20%) và Lô Nhanh (+20%) -->
  <path d="M 370 162 C 410 110, 465 58, 645 52 L 645 64 C 495 95, 435 148, 370 162 Z" fill="#bbf7d0" opacity="0.75"/>
  <!-- Biên trên (+20% Cmax/AUC) -->
  <path d="M 370 162 C 410 110, 465 58, 645 52" fill="none" stroke="#15803d" stroke-width="1.8" stroke-dasharray="4,2"/>
  <!-- Đường mục tiêu chuẩn (Target) -->
  <path d="M 370 162 C 422 128, 480 76, 645 57" fill="none" stroke="#1d4ed8" stroke-width="2.4"/>
  <!-- Biên dưới (-20% Cmax/AUC) -->
  <path d="M 370 162 C 435 148, 495 95, 645 64" fill="none" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="4,2"/>

  <text x="485" y="64" font-size="7.8" font-weight="bold" fill="#15803d">Biên Trên (+20% C_max / AUC)</text>
  <text x="515" y="92" font-size="7.8" font-weight="bold" fill="#1d4ed8">Hồ sơ Mục tiêu (Target)</text>
  <text x="520" y="122" font-size="7.8" font-weight="bold" fill="#dc2626">Biên Dưới (−20% C_max / AUC)</text>
  <text x="509" y="154" text-anchor="middle" font-size="7.8" fill="#334155">Mọi lô sản xuất nằm trong dải xanh đảm bảo BE in vivo (±20%)</text>

  <text x="340" y="205" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Độ dao động đỉnh-đáy %PTF = (C_max,ss − C_min,ss)/C_av,ss × 100% | Hệ số tích lũy R_ac = AUC_τ,ss / AUC_0-τ,liều 1.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab7_vbe_pipeline_svg() -> str:
    """
    Sơ đồ Quy trình 5 Bước Mô phỏng Tương đương Sinh học Ảo (Virtual Bioequivalence — VBE)
    và Khung Tiêu chuẩn Pháp quy (Average BE 80–125%, RSABE/ABEL, NTI) tại Phân hệ 7.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 210" style="width:100%; height:auto; max-height:240px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <defs>
    <marker id="arr-t7" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
  </defs>
  <text x="340" y="19" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0f172a">QUY TRÌNH 5 BƯỚC MÔ PHỎNG TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BE MONTE CARLO — PHÂN HỆ 7)</text>

  <!-- 5 Bước trên hàng 1 -->
  <rect x="10" y="32" width="120" height="64" rx="6" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.4"/>
  <text x="70" y="47" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#1e40af">Bước 1: Hòa tan T vs R</text>
  <text x="70" y="59" text-anchor="middle" font-size="7.5" fill="#334155">Tính hệ số f₁, f₂</text>
  <text x="70" y="71" text-anchor="middle" font-size="7.5" fill="#475569">&amp; Bootstrap E[f₂]</text>
  <text x="70" y="83" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#1d4ed8">(Chuẩn f₂ ≥ 50)</text>
  <line x1="130" y1="64" x2="142" y2="64" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-t7)"/>

  <rect x="144" y="32" width="124" height="64" rx="6" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.4"/>
  <text x="206" y="47" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#166534">Bước 2: Quần thể Ảo</text>
  <text x="206" y="59" text-anchor="middle" font-size="7.5" fill="#334155">N người (2×2, 2×3×3,</text>
  <text x="206" y="71" text-anchor="middle" font-size="7.5" fill="#475569">2×2×4, Song song)</text>
  <text x="206" y="83" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#15803d">Sinh BSV &amp; WSV (Lognormal)</text>
  <line x1="268" y1="64" x2="280" y2="64" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-t7)"/>

  <rect x="282" y="32" width="124" height="64" rx="6" fill="#faf5ff" stroke="#9333ea" stroke-width="1.4"/>
  <text x="344" y="47" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#6b21a8">Bước 3: Tích chập Cá thể</text>
  <text x="344" y="59" text-anchor="middle" font-size="7.5" fill="#334155">Ánh xạ IVIVC Mức A</text>
  <text x="344" y="71" text-anchor="middle" font-size="7.5" fill="#475569">+ Co giãn CL_i, V_i</text>
  <text x="344" y="83" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#6b21a8">+ Nhiễu định lượng ε_ij</text>
  <line x1="406" y1="64" x2="418" y2="64" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-t7)"/>

  <rect x="420" y="32" width="120" height="64" rx="6" fill="#fffbeb" stroke="#d97706" stroke-width="1.4"/>
  <text x="480" y="47" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#92400e">Bước 4: NCA Cá thể</text>
  <text x="480" y="59" text-anchor="middle" font-size="7.5" fill="#334155">Trích xuất C_max,ij,</text>
  <text x="480" y="71" text-anchor="middle" font-size="7.5" fill="#475569">AUC_0-t,ij, AUC_inf,ij</text>
  <text x="480" y="83" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#b45309">&amp; T_max,ij cho từng kỳ</text>
  <line x1="540" y1="64" x2="552" y2="64" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arr-t7)"/>

  <rect x="554" y="32" width="116" height="64" rx="6" fill="#dcfce7" stroke="#15803d" stroke-width="1.6"/>
  <text x="612" y="47" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#14532d">Bước 5: Kiểm định BE</text>
  <text x="612" y="59" text-anchor="middle" font-size="7.5" fill="#166534">ANOVA ln(PK) → GMR</text>
  <text x="612" y="71" text-anchor="middle" font-size="7.5" fill="#14532d">&amp; 90% CI (TOST)</text>
  <text x="612" y="83" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#15803d">+ Bề mặt Lực thống kê</text>

  <!-- Hàng 2: 3 Khung Tiêu chuẩn Pháp quy BE -->
  <rect x="10" y="108" width="212" height="78" rx="6" fill="#f0fdf4" stroke="#22c55e" stroke-width="1.3"/>
  <text x="116" y="123" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#14532d">1. BE Trung bình Chuẩn (ABE — ASEAN/FDA/EMA)</text>
  <text x="18" y="138" font-size="7.7" fill="#166534">• Khoảng tin cậy 90% CI của GMR (T/R):</text>
  <text x="24" y="151" font-size="8" font-weight="bold" fill="#15803d">Nằm trọn trong [80.00%, 125.00%]</text>
  <text x="18" y="166" font-size="7.5" fill="#334155">• Kiểm định Hai Một Phía (TOST, α = 0.05).</text>

  <rect x="234" y="108" width="212" height="78" rx="6" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.3"/>
  <text x="340" y="123" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#1e3a8a">2. Thuốc Biến thiên Cao (HVD: CV_wR &gt; 30%)</text>
  <text x="242" y="138" font-size="7.7" fill="#1e40af">• <b>EMA ABEL:</b> Mở rộng giới hạn C_max theo s_wR</text>
  <text x="248" y="150" font-size="7.6" fill="#334155">(tối đa [69.84%, 143.19%] khi CV_wR ≥ 50%).</text>
  <text x="242" y="164" font-size="7.7" fill="#1e40af">• <b>FDA RSABE:</b> Tiêu chuẩn Howe + GMR ∈ [0.8, 1.25].</text>

  <rect x="458" y="108" width="212" height="78" rx="6" fill="#fef2f2" stroke="#ef4444" stroke-width="1.3"/>
  <text x="564" y="123" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#991b1b">3. Thuốc Khoảng Điều trị Hẹp (NTI Drugs)</text>
  <text x="466" y="138" font-size="7.7" fill="#7f1d1d">• <b>EMA NTI:</b> Thu hẹp giới hạn 90% CI về</text>
  <text x="472" y="150" font-size="8" font-weight="bold" fill="#dc2626">[90.00%, 111.11%]</text>
  <text x="466" y="164" font-size="7.7" fill="#7f1d1d">• <b>FDA NTI:</b> RSABE thu hẹp + kiểm định s_wT/s_wR.</text>

  <text x="340" y="201" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Thiết kế Lặp lại (2×3×3 hoặc 2×2×4 Replicate) là bắt buộc nếu muốn tách riêng phương sai nội cá thể s²_wR của thuốc đối chứng.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab2_workflow_svg() -> str:
    """
    Sơ đồ Quy trình Xử lý Dữ liệu & Thuật toán 6 Bước của Phân hệ 2:
    Từ bảng C_oral(t) & LLOQ -> NCA (Hình thang + Smart lambda_z + F) -> Mô hình Ngăn Đường uống ->
    4 Phương pháp Giải chập -> Bảng Hộp trắng -> Xuất %F_abs(t) sang Phân hệ 4.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 210" style="width:100%; height:auto; max-height:240px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <defs>
    <marker id="arr-t2w" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
  </defs>
  <text x="340" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">QUY TRÌNH XỬ LÝ DỮ LIỆU &amp; GIẢI CHẬP ĐỘNG HỌC HẤP THU IN VIVO (PHÂN HỆ 2)</text>

  <!-- Bước 1 -->
  <rect x="12" y="30" width="154" height="66" rx="7" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="89" y="45" text-anchor="middle" font-size="8.4" font-weight="bold" fill="#1e40af">1. Dữ liệu &amp; Lọc LLOQ</text>
  <text x="89" y="57" text-anchor="middle" font-size="7.5" fill="#334155">Đa công thức (Slow/Med/Fast)</text>
  <text x="89" y="69" text-anchor="middle" font-size="7.5" fill="#475569">Gán C &lt; LLOQ = 0; cắt BLQ đuôi</text>
  <text x="89" y="81" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#1d4ed8">Chèn gốc (t=0, C=0) cho uống</text>
  <line x1="166" y1="63" x2="180" y2="63" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t2w)"/>

  <!-- Bước 2 -->
  <rect x="182" y="30" width="156" height="66" rx="7" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.5"/>
  <text x="260" y="45" text-anchor="middle" font-size="8.4" font-weight="bold" fill="#166534">2. Phân tích Không ngăn NCA</text>
  <text x="260" y="57" text-anchor="middle" font-size="7.5" fill="#14532d">Hình thang AUC_0-t, AUMC_0-t</text>
  <text x="260" y="69" text-anchor="middle" font-size="7.5" fill="#475569">Smart λ_z (Max R²_adj, Min AIC)</text>
  <text x="260" y="81" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#15803d">MRT_oral &amp; Sinh khả dụng F%</text>
  <line x1="338" y1="63" x2="352" y2="63" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t2w)"/>

  <!-- Bước 3 -->
  <rect x="354" y="30" width="154" height="66" rx="7" fill="#fffbeb" stroke="#d97706" stroke-width="1.5"/>
  <text x="431" y="45" text-anchor="middle" font-size="8.4" font-weight="bold" fill="#92400e">3. Khớp Ngăn Đường uống</text>
  <text x="431" y="57" text-anchor="middle" font-size="7.5" fill="#b45309">Mô hình 1, 2, 3 ngăn ± T_lag</text>
  <text x="431" y="69" text-anchor="middle" font-size="7.5" fill="#334155">Ước lượng k_a (h⁻¹) &amp; T_lag (h)</text>
  <text x="431" y="81" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#92400e">Kiểm tra Flip-Flop (k_a vs λ_z)</text>
  <line x1="508" y1="63" x2="522" y2="63" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t2w)"/>

  <!-- Bước 4 -->
  <rect x="524" y="30" width="144" height="66" rx="7" fill="#faf5ff" stroke="#9333ea" stroke-width="1.5"/>
  <text x="596" y="45" text-anchor="middle" font-size="8.4" font-weight="bold" fill="#6b21a8">4. Tham chiếu Phân hệ 1</text>
  <text x="596" y="57" text-anchor="middle" font-size="7.5" fill="#581c87">Nhận V_c, k₁₀, k₁₂, k₂₁</text>
  <text x="596" y="69" text-anchor="middle" font-size="7.5" fill="#475569">AUC_0-∞,IV, D_ref &amp; UIR c_δ(t)</text>
  <text x="596" y="81" text-anchor="middle" font-size="7.5" font-weight="bold" fill="#6b21a8">từ locked_uir_model</text>

  <!-- Hàng dưới: 4 phương pháp giải chập & Xuất sang Phân hệ 4 -->
  <rect x="12" y="110" width="435" height="80" rx="7" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
  <text x="229" y="126" text-anchor="middle" font-size="8.8" font-weight="bold" fill="#0f172a">5. Chạy Đồng thời 4 Thuật toán Giải chập (run_all_deconvolutions_for_formulation)</text>
  <text x="22" y="142" font-size="7.7" fill="#334155">• <b>Loo-Riegelman (Proost 1985):</b> Cân bằng 2 ngăn chính xác với X_p(t)/V_c.</text>
  <text x="22" y="155" font-size="7.7" fill="#334155">• <b>Volterra – Tikhonov (NNLS):</b> Ma trận bậc thang K_ij + điều chuẩn sai phân λ·||D·r||² (r ≥ 0).</text>
  <text x="22" y="168" font-size="7.7" fill="#334155">• <b>Wagner-Nelson (1963) &amp; Modified W-N:</b> 1 ngăn cổ điển hoặc hiệu chỉnh F.A.T. / 2 ngăn / MM.</text>
  <text x="22" y="181" font-size="7.5" font-style="italic" fill="#475569">→ Bảng Hộp trắng Toán học từng bước (ΔAUC, k₁₀·AUC, X_p/V_c, C_tái tạo, R_in, %F(t), %F_abs(t)).</text>
  <line x1="447" y1="150" x2="465" y2="150" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-t2w)"/>

  <rect x="467" y="110" width="201" height="80" rx="7" fill="#dcfce7" stroke="#16a34a" stroke-width="1.8"/>
  <text x="567" y="126" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#14532d">6. Xuất Đầu ra sang Phân hệ 4</text>
  <text x="567" y="141" text-anchor="middle" font-size="7.6" fill="#166534">• %F_abs(t) [0–100%] → IVIVC Mức A</text>
  <text x="567" y="154" text-anchor="middle" font-size="7.6" fill="#166534">• MRT_oral, MAT → IVIVC Mức B</text>
  <text x="567" y="167" text-anchor="middle" font-size="7.6" fill="#166534">• C_max, AUC_0-t, AUC_∞ → Mức C/D</text>
  <text x="567" y="180" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#15803d">• F tuyệt đối → Tích chập Phân hệ 5–7</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab2_nca_trapezoidal_svg() -> str:
    """
    Sơ đồ Minh họa Giải tích Không ngăn (NCA) tại Phân hệ 2:
    Xử lý LLOQ, Chèn gốc (0,0), Tích phân Hình thang (AUC_0-t, AUMC_0-t),
    Chọn điểm thông minh Smart lambda_z và Ngoại suy vùng đuôi AUC_extrap = C_last / lambda_z.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">PHÂN TÍCH KHÔNG NGĂN (NCA): QUY TẮC HÌNH THANG, LỌC LLOQ &amp; NGOẠI SUY VÙNG ĐUÔI</text>

  <!-- Panel trái: Đồ thị C(t) với các hình thang & vùng ngoại suy -->
  <rect x="38" y="30" width="295" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Vùng hình thang AUC_0-t -->
  <polygon points="38,175 65,120 98,58 140,78 188,108 242,138 242,175" fill="#dbeafe" opacity="0.75"/>
  <!-- Vùng ngoại suy AUC_extrap từ t_last đến vô cùng -->
  <path d="M 242 138 Q 275 158, 325 173 L 325 175 L 242 175 Z" fill="#fef08a" opacity="0.85"/>

  <!-- Các vách chia hình thang -->
  <line x1="65" y1="120" x2="65" y2="175" stroke="#93c5fd" stroke-width="1" stroke-dasharray="2,2"/>
  <line x1="98" y1="58" x2="98" y2="175" stroke="#93c5fd" stroke-width="1" stroke-dasharray="2,2"/>
  <line x1="140" y1="78" x2="140" y2="175" stroke="#93c5fd" stroke-width="1" stroke-dasharray="2,2"/>
  <line x1="188" y1="108" x2="188" y2="175" stroke="#93c5fd" stroke-width="1" stroke-dasharray="2,2"/>
  <line x1="242" y1="138" x2="242" y2="175" stroke="#dc2626" stroke-width="1.3" stroke-dasharray="3,2"/>

  <!-- Đường ngưỡng LLOQ -->
  <line x1="38" y1="154" x2="333" y2="154" stroke="#ef4444" stroke-width="1.1" stroke-dasharray="4,3"/>
  <text x="329" y="150" text-anchor="end" font-size="7.5" font-weight="bold" fill="#dc2626">LLOQ (Ngưỡng định lượng dưới)</text>

  <!-- Đường cong C(t) -->
  <polyline points="38,175 65,120 98,58 140,78 188,108 242,138" fill="none" stroke="#1d4ed8" stroke-width="2.4"/>
  <path d="M 242 138 Q 275 158, 325 173" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="4,2"/>

  <!-- Điểm dữ liệu -->
  <circle cx="38" cy="175" r="3.5" fill="#1d4ed8"/>
  <circle cx="65" cy="120" r="3.5" fill="#1d4ed8"/>
  <circle cx="98" cy="58" r="4.5" fill="#dc2626"/>
  <circle cx="140" cy="78" r="4" fill="#15803d"/>
  <circle cx="188" cy="108" r="4" fill="#15803d"/>
  <circle cx="242" cy="138" r="4" fill="#15803d"/>
  <circle cx="290" cy="164" r="3.5" fill="#94a3b8"/>

  <text x="98" y="49" text-anchor="middle" font-size="8" font-weight="bold" fill="#dc2626">(T_max, C_max)</text>
  <text x="142" y="138" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#1e40af">AUC_0-t (Hình thang)</text>
  <text x="282" y="132" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#b45309">C_last / λ_z</text>
  <text x="200" y="72" font-size="7.6" font-weight="bold" fill="#15803d">k≥3 điểm sau T_max → Smart λ_z</text>

  <line x1="38" y1="175" x2="333" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="38" y1="30" x2="38" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="242" y="187" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#dc2626">t_last</text>
  <text x="155" y="191" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155">Thời gian lấy mẫu t (h)</text>

  <!-- Panel phải: Giải thích quy tắc tính thực tế trong core/metrics.py -->
  <rect x="348" y="30" width="318" height="145" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>
  <text x="507" y="45" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#0f172a">Thuật toán Thực tế trong compute_nca_parameters()</text>
  <text x="356" y="61" font-size="7.7" fill="#334155">• <b>Xử lý LLOQ &amp; Gốc (0,0):</b> Mọi điểm C &lt; LLOQ được gán bằng 0;</text>
  <text x="362" y="73" font-size="7.6" fill="#475569">cắt bỏ đuôi BLQ sau t_last; tự động chèn (0, 0) nếu t₀ &gt; 0 (đường uống).</text>
  <text x="356" y="88" font-size="7.7" fill="#1e40af">• <b>Diện tích Hình thang Tuyến tính (AUC &amp; AUMC):</b></text>
  <text x="362" y="100" font-size="7.6" fill="#1e3a8a">ΔAUC_i = 0.5·(C_{i−1}+C_i)·Δt_i  |  ΔAUMC_i = 0.5·(t_{i−1}C_{i−1}+t_iC_i)·Δt_i</text>
  <text x="356" y="115" font-size="7.7" fill="#166534">• <b>Smart λ_z Selection:</b> Quét mọi tập k ≥ 3 điểm dương sau T_max,</text>
  <text x="362" y="127" font-size="7.6" fill="#14532d">hồi quy ln(C) theo t, chọn tập có R²_adj lớn nhất (ưu tiên AIC nhỏ nhất).</text>
  <text x="356" y="142" font-size="7.7" fill="#92400e">• <b>Tiêu chuẩn Ngoại suy FDA/EMA:</b> %AUC_extrap = (AUC_extrap / AUC_∞)×100</text>
  <text x="362" y="154" font-size="7.6" font-weight="bold" fill="#b45309">phải ≤ 20% để đảm bảo ước lượng AUC_0-∞ và F tuyệt đối đáng tin cậy.</text>
  <text x="356" y="168" font-size="7.6" fill="#581c87">• <b>Sinh khả dụng tuyệt đối:</b> F = (AUC_0-∞,oral · D_ref) / (AUC_0-∞,IV · D_oral).</text>

  <text x="340" y="205" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Điểm chấm xám bên phải t_last rơi xuống dưới ngưỡng LLOQ nên tự động bị loại khỏi phép tính diện tích hình thang.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab2_f_vs_fabs_svg() -> str:
    """
    Sơ đồ Phân biệt Bản chất Sinh dược học giữa %F(t) (% Liều uống vào máu, tiệm cận F×100%)
    và %F_abs(t) (Phân suất hấp thu đã chuẩn hóa về 100%, dùng lập tương quan IVIVC Mức A).
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 210" style="width:100%; height:auto; max-height:240px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">PHÂN BIỆT SỐNG CÒN GIỮA %F(t) VÀ %F_abs(t) TRONG XÂY DỰNG TƯƠNG QUAN IVIVC</text>

  <!-- Khung đồ thị bên trái -->
  <rect x="42" y="30" width="280" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Ngưỡng 100% -->
  <line x1="42" y1="45" x2="322" y2="45" stroke="#15803d" stroke-width="1.3" stroke-dasharray="4,3"/>
  <text x="37" y="48" text-anchor="end" font-size="7.8" font-weight="bold" fill="#15803d">100%</text>
  <!-- Ngưỡng F * 100% (ví dụ 75%) -->
  <line x1="42" y1="78" x2="322" y2="78" stroke="#2563eb" stroke-width="1.3" stroke-dasharray="4,3"/>
  <text x="37" y="81" text-anchor="end" font-size="7.8" font-weight="bold" fill="#2563eb">F=75%</text>

  <!-- Đường %F_abs(t) tiệm cận 100% -->
  <path d="M 42 175 C 85 130, 140 52, 235 46 L 312 45" fill="none" stroke="#15803d" stroke-width="2.6"/>
  <text x="205" y="40" font-size="8" font-weight="bold" fill="#15803d">%F_abs(t) = A_abs(t) / A_abs,∞ × 100%</text>

  <!-- Đường %F(t) tiệm cận F=75% -->
  <path d="M 42 175 C 85 142, 140 84, 235 79 L 312 78" fill="none" stroke="#2563eb" stroke-width="2.4" stroke-dasharray="5,3"/>
  <text x="205" y="92" font-size="8" font-weight="bold" fill="#2563eb">%F(t) = A_abs(t) / D_oral × 100%</text>

  <!-- Khoảng hao hụt chuyển hóa bước một (1 - F) -->
  <line x1="295" y1="46" x2="295" y2="77" stroke="#dc2626" stroke-width="1.6"/>
  <text x="288" y="65" text-anchor="end" font-size="7.5" font-weight="bold" fill="#dc2626">Hao hụt 1−F (25%)</text>

  <line x1="42" y1="175" x2="322" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="42" y1="30" x2="42" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="182" y="191" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155">Thời gian t (h)</text>

  <!-- Khung giải thích bên phải -->
  <rect x="338" y="30" width="328" height="68" rx="6" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.2"/>
  <text x="348" y="45" font-size="8.4" font-weight="bold" fill="#1e40af">1. %F(t) — Phần trăm Liều uống Đã hấp thu vào Tuần hoàn:</text>
  <text x="348" y="58" font-size="7.7" fill="#1e3a8a">• Công thức: %F(t) = [A_abs(t) / D_oral] × 100%.</text>
  <text x="348" y="70" font-size="7.7" fill="#334155">• Khi t → ∞, %F(t) tiệm cận về Sinh khả dụng tuyệt đối F × 100%</text>
  <text x="354" y="82" font-size="7.6" fill="#475569">(nhỏ hơn 100% nếu thuốc bị chuyển hóa bước 1 qua gan/ruột hoặc hấp thu không hết).</text>

  <rect x="338" y="106" width="328" height="69" rx="6" fill="#f0fdf4" stroke="#4ade80" stroke-width="1.2"/>
  <text x="348" y="121" font-size="8.4" font-weight="bold" fill="#166534">2. %F_abs(t) — Phân suất Hấp thu Chuẩn hóa (Dùng cho IVIVC):</text>
  <text x="348" y="134" font-size="7.7" fill="#14532d">• Công thức: %F_abs(t) = [A_abs(t) / A_abs,∞] × 100% = [%F(t) / F%] × 100%.</text>
  <text x="348" y="146" font-size="7.7" fill="#334155">• Luôn tiệm cận 100%, giúp đồng thang đo với độ hòa tan %F_diss(t) ở Phân hệ 4.</text>
  <text x="348" y="158" font-size="7.6" font-weight="bold" fill="#15803d">• Ở Phân hệ 5–7, ứng dụng nhân lại với F·D_oral để bảo toàn nồng độ C_pred(t)!</text>

  <text x="340" y="202" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Ví dụ minh họa với viên ER có liều D_oral = 100 mg, tổng lượng vào tuần hoàn A_abs,∞ = 75 mg (F = 0.75).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab2_tikhonov_lcurve_svg() -> str:
    """
    Sơ đồ Nguyên lý Điều chuẩn Tikhonov (Tikhonov Regularization) và Ràng buộc Không âm (NNLS)
    để giải bài toán ngược đặt không chỉnh Volterra tại Phân hệ 2.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 210" style="width:100%; height:auto; max-height:240px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">ĐIỀU CHUẨN TIKHONOV (λ) TRONG GIẢI CHẬP SỐ HỌC VOLTERRA: KHỬ NHIỄU RĂNG CƯA R_in(t)</text>

  <!-- Đồ thị tốc độ hấp thu R_in(t) với 3 mức lambda -->
  <rect x="40" y="30" width="285" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Đường lambda = 0 (Dao động răng cưa mạnh do nhiễu đo lường) -->
  <polyline points="40,175 62,48 82,162 104,38 126,142 150,62 176,138 205,92 240,158 275,142 315,172" fill="none" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="3,2"/>
  <!-- Đường lambda quá lớn = 0.20 (Quá mượt / bẹt đỉnh) -->
  <path d="M 40 175 Q 115 102, 195 112 Q 255 128, 315 165" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="5,3"/>
  <!-- Đường lambda tối ưu ~ 0.02 (Khôi phục đúng đỉnh sinh lý) -->
  <path d="M 40 175 C 72 68, 118 54, 165 88 C 212 125, 260 162, 315 174" fill="none" stroke="#15803d" stroke-width="2.7"/>

  <text x="128" y="44" font-size="7.8" font-weight="bold" fill="#dc2626">λ = 0 (Dao động răng cưa)</text>
  <text x="172" y="75" font-size="8" font-weight="bold" fill="#15803d">λ ≈ 0.02 ★ (Tối ưu sinh lý)</text>
  <text x="235" y="114" font-size="7.8" font-weight="bold" fill="#b45309">λ = 0.20 (Bẹt đỉnh)</text>

  <line x1="40" y1="175" x2="325" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="40" y1="30" x2="40" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="102" text-anchor="middle" font-size="8.3" font-weight="bold" fill="#334155" transform="rotate(-90 16,102)">Tốc độ R_in(t) (mg/h)</text>
  <text x="182" y="191" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155">Thời gian t (h)</text>

  <!-- Khung giải thích toán học bên phải -->
  <rect x="340" y="30" width="326" height="145" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>
  <text x="503" y="45" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#0f172a">Bài toán Tối ưu Bậc thang Có Ràng buộc (numerical_deconvolution)</text>
  <text x="348" y="62" font-size="7.8" font-weight="bold" fill="#1e40af">Hàm mục tiêu NNLS tăng cường:</text>
  <text x="354" y="75" font-size="7.8" fill="#1e3a8a">min_{r ≥ 0}  || C_obs − K · r ||₂²  +  (λ · ||K|| / ||D||)² · || D · r ||₂²</text>
  <text x="348" y="93" font-size="7.7" fill="#991b1b">• <b>Khi λ = 0.00 (Không điều chuẩn):</b> Ma trận Volterra K có số điều kiện lớn;</text>
  <text x="354" y="105" font-size="7.6" fill="#7f1d1d">nhiễu đo lường ±3% trên C_obs bị khuếch đại thành dao động răng cưa lớn.</text>
  <text x="348" y="121" font-size="7.7" fill="#166534">• <b>Khi λ ∈ [0.01, 0.05] (Khuyến nghị: 0.02):</b> Ma trận sai phân bậc nhất D</text>
  <text x="354" y="133" font-size="7.6" fill="#14532d">phạt bước nhảy |r_{j+1} − r_j|, giữ đường R_in(t) mượt mà và C_tái tạo bám sát C_obs.</text>
  <text x="348" y="149" font-size="7.7" fill="#92400e">• <b>Khi λ quá lớn (&gt; 0.10):</b> Hình phạt độ trơn lấn át độ khớp dữ liệu → làm</text>
  <text x="354" y="161" font-size="7.6" fill="#b45309">bẹt đỉnh hấp thu (Over-smoothing) và làm lệch C_tái tạo(t) khỏi C_obs(t).</text>

  <text x="340" y="202" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Ràng buộc không âm r_j ≥ 0 (scipy.optimize.nnls) ngăn chặn hoàn toàn tốc độ hấp thu âm phi vật lý.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab2_flip_flop_kinetics_svg() -> str:
    """
    Sơ đồ Nguyên lý Động học Đảo pha (Flip-Flop Kinetics: ka < k10) trên Thang Bán Lôgarit
    giữa Dạng Giải phóng Ngay (IR / Oral Solution) và Dạng Giải phóng Kéo dài (ER),
    và vai trò bắt buộc của Tham chiếu Phân hệ 1 trong Giải chập Phân hệ 2.
    """
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">ĐỘNG HỌC ĐẢO PHA (FLIP-FLOP KINETICS: k_a &lt; k₁₀) TRÊN THANG BÁN LÔGARIT (PHÂN HỆ 2)</text>

  <!-- Panel trái: Đồ thị Semi-log -->
  <rect x="40" y="30" width="286" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Đường IV Bolus (thẳng dốc độ dốc -k10) -->
  <line x1="40" y1="38" x2="178" y2="175" stroke="#64748b" stroke-width="1.8" stroke-dasharray="4,3"/>
  <text x="86" y="64" font-size="7.6" font-weight="bold" fill="#475569">IV Tham chiếu (Độ dốc = −k₁₀)</text>

  <!-- Đường IR / Dung dịch (ka > k10): pha cuối song song với IV -->
  <path d="M 40 175 Q 52 52, 74 52 Q 112 90, 198 175" fill="none" stroke="#2563eb" stroke-width="2.3"/>
  <text x="122" y="96" font-size="7.7" font-weight="bold" fill="#1d4ed8">Dạng IR (k_a &gt; k₁₀): Đuôi ∥ IV</text>

  <!-- Đường ER Flip-Flop (ka < k10): pha cuối thoải hơn nhiều, độ dốc = -ka -->
  <path d="M 40 175 Q 88 92, 138 96 L 318 148" fill="none" stroke="#dc2626" stroke-width="2.5"/>
  <text x="225" y="114" font-size="7.8" font-weight="bold" fill="#dc2626">Viên ER Đảo pha (k_a &lt; k₁₀)</text>
  <text x="232" y="126" font-size="7.4" fill="#991b1b">Độ dốc đuôi = −λ_z,oral ≈ −k_a</text>

  <line x1="40" y1="175" x2="326" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="40" y1="30" x2="40" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="102" text-anchor="middle" font-size="8.3" font-weight="bold" fill="#334155" transform="rotate(-90 16,102)">ln C_plasma(t)</text>
  <text x="183" y="191" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155">Thời gian sau khi uống t (h)</text>

  <!-- Panel phải: 2 Khung giải thích -->
  <rect x="340" y="30" width="326" height="68" rx="6" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.2"/>
  <text x="349" y="45" font-size="8.3" font-weight="bold" fill="#1e40af">1. Động học Thuận chiều (Normal Kinetics — k_a &gt; k₁₀):</text>
  <text x="349" y="58" font-size="7.6" fill="#1e3a8a">• Hấp thu nhanh hơn thải trừ; pha cuối đường uống song song với đường IV.</text>
  <text x="349" y="70" font-size="7.6" fill="#334155">• Độ dốc pha cuối λ_z phản ánh đúng k₁₀ (hoặc β); phương trình Bateman không đổi</text>
  <text x="355" y="82" font-size="7.6" fill="#475569">khi giữ nguyên thứ tự tham số tốc độ.</text>

  <rect x="340" y="106" width="326" height="69" rx="6" fill="#fef2f2" stroke="#f87171" stroke-width="1.2"/>
  <text x="349" y="121" font-size="8.3" font-weight="bold" fill="#991b1b">2. Động học Đảo pha (Flip-Flop — Viên ER có k_a &lt; k₁₀):</text>
  <text x="349" y="134" font-size="7.6" fill="#7f1d1d">• Giải phóng kéo dài chậm hơn thải trừ → k_a kiểm soát độ dốc pha cuối (t₁/₂ kéo dài).</text>
  <text x="349" y="146" font-size="7.6" fill="#334155">• <b>Hệ quả với Phân hệ 2:</b> Nếu dùng λ_z,oral ≈ k_a làm k₁₀ trong Wagner-Nelson sẽ</text>
  <text x="355" y="158" font-size="7.6" font-weight="bold" fill="#dc2626">sai hoàn toàn %F_abs(t)! Bắt buộc phải lấy k₁₀, λ_i từ Phân hệ 1 để giải chập.</text>

  <text x="340" y="203" text-anchor="middle" font-size="7.8" font-style="italic" fill="#64748b">*Kiểm chứng thực tế: So sánh λ_z (NCA Phân hệ 2) với k₁₀ / β (Phân hệ 1). Nếu λ_z,oral &lt;&lt; λ_z,IV thì thuốc đang ở chế độ Flip-Flop.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


# ==============================================================================
# SƠ ĐỒ CHUYÊN BIỆT PHÂN HỆ 3: MÔ HÌNH HÓA ĐỘNG HỌC HÒA TAN IN VITRO & MA TRẬN f1/f2
# ==============================================================================

def get_tab3_workflow_svg() -> str:
    """Sơ đồ quy trình xử lý dữ liệu và mô hình hóa động học hòa tan In Vitro tại Phân hệ 3."""
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 700 205" style="width:100%; height:auto; max-height:230px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <defs>
    <marker id="arr_t3w" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#2563eb"/>
    </marker>
    <marker id="arr_t3g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#059669"/>
    </marker>
  </defs>
  <text x="350" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">QUY TRÌNH XỬ LÝ DỮ LIỆU HÒA TAN IN VITRO — PHÂN HỆ 3 (core/dissolution.py)</text>

  <!-- Step 1 -->
  <rect x="14" y="34" width="145" height="96" rx="8" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.4"/>
  <text x="86" y="51" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#1e40af">1. Dữ liệu Hòa tan</text>
  <text x="86" y="64" text-anchor="middle" font-size="7.6" fill="#334155">df_diss_dict (t, %F_diss)</text>
  <text x="86" y="79" text-anchor="middle" font-size="7.5" fill="#475569">Nhiều công thức (A, B, C)</text>
  <text x="86" y="93" text-anchor="middle" font-size="7.4" fill="#475569">Từ USP 1/2/4, tối thiểu</text>
  <text x="86" y="106" text-anchor="middle" font-size="7.4" fill="#475569">n ≥ 3 mốc thời gian</text>
  <text x="86" y="120" text-anchor="middle" font-size="7.2" fill="#1d4ed8">Giới hạn clip [0, 100%]</text>

  <line x1="159" y1="82" x2="181" y2="82" stroke="#2563eb" stroke-width="2" marker-end="url(#arr_t3w)"/>

  <!-- Step 2 -->
  <rect x="183" y="34" width="168" height="96" rx="8" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.4"/>
  <text x="267" y="51" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#166534">2. Tính Toán Song Song</text>
  <text x="267" y="65" text-anchor="middle" font-size="7.5" fill="#14532d">• MDT_vitro = ABC / F_last</text>
  <text x="267" y="79" text-anchor="middle" font-size="7.5" fill="#334155">• Khớp 6 mô hình curve_fit</text>
  <text x="267" y="93" text-anchor="middle" font-size="7.5" fill="#334155">• Tạo đường nội suy PCHIP</text>
  <text x="267" y="107" text-anchor="middle" font-size="7.5" fill="#334155">• Ma trận f1, f2 (cắt ≤85%)</text>
  <text x="267" y="121" text-anchor="middle" font-size="7.2" fill="#15803d">Xếp hạng AIC thấp nhất</text>

  <line x1="351" y1="82" x2="373" y2="82" stroke="#2563eb" stroke-width="2" marker-end="url(#arr_t3w)"/>

  <!-- Step 3 -->
  <rect x="375" y="34" width="150" height="96" rx="8" fill="#fefce8" stroke="#ca8a04" stroke-width="1.4"/>
  <text x="450" y="51" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#854d0e">3. Khóa Hàm Đại diện</text>
  <text x="450" y="65" text-anchor="middle" font-size="7.5" fill="#713f12">locked_diss_models[F]</text>
  <text x="450" y="79" text-anchor="middle" font-size="7.4" fill="#334155">Chọn từ 6 mô hình hoặc</text>
  <text x="450" y="93" text-anchor="middle" font-size="7.4" fill="#334155">Nội suy đơn điệu PCHIP</text>
  <text x="450" y="107" text-anchor="middle" font-size="7.4" fill="#334155">Cung cấp evaluate &amp; invert</text>
  <text x="450" y="121" text-anchor="middle" font-size="7.2" fill="#a16207">Tìm t_vitro(p%) cho Levy</text>

  <line x1="525" y1="82" x2="547" y2="82" stroke="#059669" stroke-width="2" marker-end="url(#arr_t3g)"/>

  <!-- Step 4 -->
  <rect x="549" y="34" width="137" height="96" rx="8" fill="#faf5ff" stroke="#9333ea" stroke-width="1.4"/>
  <text x="617" y="51" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#6b21a8">4. Truyền Sang IVIVC</text>
  <text x="617" y="65" text-anchor="middle" font-size="7.4" fill="#4c1d95">• Phân hệ 4: Level A, B, C</text>
  <text x="617" y="79" text-anchor="middle" font-size="7.4" fill="#334155">• Phân hệ 5: Tích chập %PE</text>
  <text x="617" y="93" text-anchor="middle" font-size="7.4" fill="#334155">• Phân hệ 6: Safe Space</text>
  <text x="617" y="107" text-anchor="middle" font-size="7.4" fill="#334155">• Phân hệ 7: VBE in vitro</text>
  <text x="617" y="121" text-anchor="middle" font-size="7.2" fill="#7e22ce">Chuỗi dự đoán xuyên suốt</text>

  <!-- Bottom summary bar -->
  <rect x="14" y="142" width="672" height="44" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>
  <text x="350" y="159" text-anchor="middle" font-size="8.1" font-weight="bold" fill="#0f172a">Kiểm tra Điều kiện Đầu vào Cho Mô hình IVIVC Mức A (US FDA 1997):</text>
  <text x="350" y="175" text-anchor="middle" font-size="7.6" fill="#475569">Cần ≥ 3 công thức (Chậm, TB, Nhanh) khác biệt tốc độ hòa tan rõ rệt (f₂ &lt; 50 hoặc ΔTB ≥ 10%) và R² khớp cao.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab3_mdt_abc_svg() -> str:
    """Sơ đồ minh họa hình học Phương pháp Diện tích Phần bù ABC tính MDT_vitro."""
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">HÌNH HỌC DIỆN TÍCH PHẦN BÙ (ABC) &amp; THỜI GIAN HÒA TAN TRUNG BÌNH MDT_vitro</text>

  <!-- Plot Area -->
  <rect x="46" y="30" width="290" height="142" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Shaded ABC region above dissolution curve up to F_last -->
  <path d="M 46 38 L 326 38 L 326 42 L 265 47 L 205 58 L 155 78 L 112 108 L 78 140 L 46 172 Z" fill="#fef3c7" fill-opacity="0.88"/>
  <!-- Shaded AUC_diss below curve -->
  <path d="M 46 172 L 78 140 L 112 108 L 155 78 L 205 58 L 265 47 L 326 42 L 326 172 Z" fill="#dbeafe" fill-opacity="0.72"/>

  <!-- F_last horizontal line -->
  <line x1="46" y1="38" x2="334" y2="38" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="5,3"/>
  <text x="52" y="34" font-size="7.6" font-weight="bold" fill="#dc2626">F_last (t_last) ≈ 98.5%</text>

  <!-- Dissolution Curve -->
  <polyline points="46,172 78,140 112,108 155,78 205,58 265,47 326,42" fill="none" stroke="#1d4ed8" stroke-width="2.5"/>
  <circle cx="78" cy="140" r="2.8" fill="#1e3a8a"/>
  <circle cx="112" cy="108" r="2.8" fill="#1e3a8a"/>
  <circle cx="155" cy="78" r="2.8" fill="#1e3a8a"/>
  <circle cx="205" cy="58" r="2.8" fill="#1e3a8a"/>
  <circle cx="265" cy="47" r="2.8" fill="#1e3a8a"/>
  <circle cx="326" cy="42" r="2.8" fill="#1e3a8a"/>

  <!-- Vertical MDT marker -->
  <line x1="122" y1="38" x2="122" y2="172" stroke="#059669" stroke-width="1.6" stroke-dasharray="3,2"/>
  <text x="126" y="164" font-size="7.6" font-weight="bold" fill="#047857">MDT_vitro = 5.51 h</text>

  <!-- Region labels -->
  <text x="115" y="64" font-size="8.4" font-weight="bold" fill="#92400e">Vùng ABC</text>
  <text x="92" y="76" font-size="7.2" fill="#78350f">∫[F_last − F(t)]dt</text>
  <text x="225" y="128" font-size="8.2" font-weight="bold" fill="#1e40af">AUC_diss</text>
  <text x="215" y="140" font-size="7.1" fill="#1e3a8a">∫ F_diss(t) dt</text>

  <!-- Axes -->
  <line x1="46" y1="172" x2="336" y2="172" stroke="#475569" stroke-width="1.2"/>
  <line x1="46" y1="30" x2="46" y2="172" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="102" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155" transform="rotate(-90 16,102)">% Hòa tan F_diss(t)</text>
  <text x="191" y="187" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155">Thời gian thử nghiệm t (h)</text>

  <!-- Right Panel: Boxes explaining math & code -->
  <rect x="350" y="30" width="316" height="68" rx="6" fill="#fffbeb" stroke="#f59e0b" stroke-width="1.2"/>
  <text x="359" y="45" font-size="8.2" font-weight="bold" fill="#92400e">1. Đẳng thức Hình học &amp; Thống kê (compute_mdt_vitro):</text>
  <text x="359" y="59" font-size="7.5" fill="#78350f">• ΔABC_i = [F_last − 0.5·(F_{i-1} + F_i)] · Δt_i  (%·h)</text>
  <text x="359" y="72" font-size="7.5" fill="#334155">• Tổng ∑ΔABC_i = ∑ t_tb,i · ΔF_diss,i (Tích phân từng phần)</text>
  <text x="359" y="85" font-size="7.5" font-weight="bold" fill="#b45309">• MDT_vitro = ABC / F_last  (Đơn vị: giờ, Không phụ thuộc mô hình)</text>

  <rect x="350" y="106" width="316" height="66" rx="6" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.2"/>
  <text x="359" y="121" font-size="8.2" font-weight="bold" fill="#1e40af">2. Điều kiện Hợp lệ &amp; Ý nghĩa trong Chuỗi IVIVC:</text>
  <text x="359" y="135" font-size="7.5" fill="#1e3a8a">• Yêu cầu F_last &gt; 0 và ΔF_diss ≥ 0 (đường cong không giảm).</text>
  <text x="359" y="148" font-size="7.5" fill="#334155">• Nếu có đoạn sụt lún âm, code trả về MDT = NaN và cảnh báo.</text>
  <text x="359" y="161" font-size="7.5" fill="#334155">• Công thức Chậm (8.22 h) &gt; TB (5.51 h) &gt; Nhanh (2.90 h) → Mức B.</text>

  <text x="340" y="203" text-anchor="middle" font-size="7.7" font-style="italic" fill="#64748b">*Minh họa giả định: Hình chữ nhật tổng diện tích F_last·t_last bằng tổng vùng màu vàng (ABC) cộng vùng màu xanh (AUC_diss).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab3_release_mechanisms_svg() -> str:
    """Sơ đồ liên hệ Cơ chế Giải phóng Vật lý với tham số Weibull (beta) và Korsmeyer-Peppas (n)."""
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 212" style="width:100%; height:auto; max-height:240px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.0" font-weight="bold" fill="#0f172a">LIÊN HỆ CƠ CHẾ GIẢI PHÓNG THUỐC VỚI THAM SỐ HÌNH DẠNG WEIBULL (β) VÀ SỐ MŨ PEPPAS (n)</text>

  <!-- Box 1: Fickian Diffusion -->
  <rect x="16" y="32" width="206" height="142" rx="8" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.3"/>
  <text x="119" y="49" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#1e40af">1. Khuếch tán Fickian</text>
  <text x="119" y="62" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#2563eb">n ≈ 0.45 (Trụ) | β &lt; 0.75</text>
  <!-- Mini curve parabolic -->
  <rect x="44" y="70" width="150" height="52" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>
  <path d="M 46 120 Q 75 76, 190 74" fill="none" stroke="#2563eb" stroke-width="2.2"/>
  <text x="119" y="136" text-anchor="middle" font-size="7.3" fill="#334155">Giải phóng nhanh đầu kỳ (∝ √t)</text>
  <text x="119" y="149" text-anchor="middle" font-size="7.2" fill="#475569">Đặc trưng cốt trơ không rã</text>
  <text x="119" y="162" text-anchor="middle" font-size="7.1" fill="#1d4ed8">Tương đương mô hình Higuchi</text>

  <!-- Box 2: Anomalous / First-Order -->
  <rect x="237" y="32" width="206" height="142" rx="8" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.3"/>
  <text x="340" y="49" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#166534">2. Vận chuyển Không Fick</text>
  <text x="340" y="62" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#15803d">0.45 &lt; n &lt; 0.89 | β ≈ 0.8–1.2</text>
  <!-- Mini curve smooth exponential / mild S -->
  <rect x="265" y="70" width="150" height="52" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>
  <path d="M 267 120 C 292 104, 330 78, 411 74" fill="none" stroke="#16a34a" stroke-width="2.2"/>
  <text x="340" y="136" text-anchor="middle" font-size="7.3" fill="#334155">Khuếch tán + Trương nở polyme</text>
  <text x="340" y="149" text-anchor="middle" font-size="7.2" fill="#475569">Khi β = 1: Weibull ≡ Wagner bậc 1</text>
  <text x="340" y="162" text-anchor="middle" font-size="7.1" fill="#15803d">Phổ biến ở viên cốt thân nước HPMC</text>

  <!-- Box 3: Case-II / Sigmoid -->
  <rect x="458" y="32" width="206" height="142" rx="8" fill="#fef2f2" stroke="#dc2626" stroke-width="1.3"/>
  <text x="561" y="49" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#991b1b">3. Case-II / Sigmoid Chữ S</text>
  <text x="561" y="62" text-anchor="middle" font-size="7.6" font-weight="bold" fill="#dc2626">n ≥ 0.89 | β &gt; 1.2 (Sigmoid)</text>
  <!-- Mini curve S-shape -->
  <rect x="486" y="70" width="150" height="52" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>
  <path d="M 488 120 C 520 119, 540 94, 565 82 C 588 74, 610 74, 632 74" fill="none" stroke="#dc2626" stroke-width="2.2"/>
  <text x="561" y="136" text-anchor="middle" font-size="7.3" fill="#334155">Có pha trễ trương nở / điểm uốn</text>
  <text x="561" y="149" text-anchor="middle" font-size="7.2" fill="#475569">Vùng n ≈ 0.89: Bậc 0 (Giãn mạch)</text>
  <text x="561" y="162" text-anchor="middle" font-size="7.1" fill="#b91c1c">Mô hình Weibull / Hill khớp rất tốt</text>

  <text x="340" y="191" text-anchor="middle" font-size="7.6" fill="#475569">Lưu ý giới hạn hình học (Ritger &amp; Peppas 1987): Mốc (0.45 / 0.89) áp dụng cho viên nén hình trụ; với màng mỏng là (0.50 / 1.00), vi cầu là (0.43 / 0.85).</text>
  <text x="340" y="204" text-anchor="middle" font-size="7.4" font-style="italic" fill="#dc2626">*Phương trình Korsmeyer-Peppas chỉ có ý nghĩa cơ chế trong đoạn đầu F_diss(t) ≤ 60% (tránh suy diễn vượt ngưỡng này).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab3_six_models_comparison_svg() -> str:
    """Đồ thị minh họa đặc tính giải phóng muộn của 6 mô hình động học và nội suy PCHIP."""
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 218" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.0" font-weight="bold" fill="#0f172a">SO SÁNH ĐẶC TÍNH TOÁN HỌC 6 MÔ HÌNH HÒA TAN &amp; NỘI SUY PCHIP TRÊN TOÀN MIỀN THỜI GIAN</text>

  <!-- Plot -->
  <rect x="46" y="30" width="292" height="145" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- 60% threshold line -->
  <line x1="46" y1="88" x2="338" y2="88" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="4,3"/>
  <text x="50" y="84" font-size="7.3" font-weight="bold" fill="#b45309">Ngưỡng 60% (Giới hạn Korsmeyer-Peppas)</text>
  <!-- 100% cap line -->
  <line x1="46" y1="40" x2="338" y2="40" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3,3"/>
  <text x="50" y="37" font-size="7.2" fill="#64748b">100% (Trần bão hòa)</text>

  <!-- Asymptotic Sigmoid (Weibull / Hill / Wagner) -->
  <path d="M 46 175 C 88 145, 130 82, 190 54 C 240 43, 290 42, 332 41" fill="none" stroke="#16a34a" stroke-width="2.5"/>
  <!-- Power Law / Higuchi overshoots & hits 100% cap -->
  <path d="M 46 175 Q 112 108, 178 40 L 332 40" fill="none" stroke="#dc2626" stroke-width="1.9" stroke-dasharray="5,3"/>
  <!-- Makoid-Banakar dips after peak t = n/c -->
  <path d="M 46 175 C 90 140, 145 72, 225 46 Q 275 44, 332 62" fill="none" stroke="#9333ea" stroke-width="1.9" stroke-dasharray="2,2"/>

  <text x="206" y="54" font-size="7.3" font-weight="bold" fill="#15803d">Weibull / Hill / Wagner (Tiệm cận F_max)</text>
  <text x="180" y="34" font-size="7.1" font-weight="bold" fill="#dc2626">Peppas / Higuchi (Đụng trần 100%)</text>
  <text x="234" y="72" font-size="7.1" font-weight="bold" fill="#7e22ce">Makoid-Banakar (Võng khi t &gt; n/c)</text>

  <line x1="46" y1="175" x2="338" y2="175" stroke="#475569" stroke-width="1.2"/>
  <line x1="46" y1="30" x2="46" y2="175" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="102" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155" transform="rotate(-90 16,102)">% Hòa tan F_diss(t)</text>
  <text x="192" y="191" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155">Thời gian hòa tan t (h)</text>

  <!-- Right Panel: Summary groups -->
  <rect x="352" y="30" width="314" height="45" rx="6" fill="#f0fdf4" stroke="#4ade80" stroke-width="1.2"/>
  <text x="360" y="44" font-size="8.0" font-weight="bold" fill="#166534">Nhóm 1 — Mô hình Tiệm cận F_max (Weibull, Hill, Wagner):</text>
  <text x="360" y="57" font-size="7.3" fill="#334155">Phù hợp toàn đồ thị 0–100%, có tham số T_lag và giải ngược giải tích trực tiếp.</text>
  <text x="360" y="69" font-size="7.2" fill="#15803d">Trên bộ mẫu A/B/C: Weibull đạt AIC thấp nhất tuyệt đối (WSS ≈ 1.42 cho CT B).</text>

  <rect x="352" y="81" width="314" height="45" rx="6" fill="#fef2f2" stroke="#f87171" stroke-width="1.2"/>
  <text x="360" y="95" font-size="8.0" font-weight="bold" fill="#991b1b">Nhóm 2 — Mô hình Sơ kỳ &amp; Thực nghiệm (Peppas, Higuchi, M-B):</text>
  <text x="360" y="108" font-size="7.3" fill="#334155">Higuchi / Peppas không có tiệm cận ngang (code cắt trần 100%, khớp ưu tiên F ≤ 65%).</text>
  <text x="360" y="120" font-size="7.2" fill="#7e22ce">Makoid-Banakar k·t^n·e^(−ct) có thể giảm giả tạo sau đỉnh t_peak = n/c nếu c &gt; 0.</text>

  <rect x="352" y="132" width="314" height="43" rx="6" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.2"/>
  <text x="360" y="146" font-size="8.0" font-weight="bold" fill="#1e40af">Nhóm 3 — Nội suy Đơn điệu Từng khúc PCHIP (Phi tham số):</text>
  <text x="360" y="159" font-size="7.3" fill="#334155">Đi qua chính xác mọi điểm (đã đơn điệu hóa), không vọt lố vượt 100%,</text>
  <text x="360" y="170" font-size="7.2" fill="#1d4ed8">rất hữu ích làm phương án dự phòng cho đường cong 2 pha không khớp mô hình nào.</text>

  <text x="340" y="206" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">*Đồ thị minh họa mô phỏng hành vi tiệm cận đặc trưng của các phương trình động học hòa tan trong core/dissolution.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab3_f1_f2_cutoff_svg() -> str:
    """Sơ đồ minh họa Ma trận Tương đồng f1 / f2, quy tắc cắt 85% FDA/EMA và hai mục đích đối nghịch."""
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 215" style="width:100%; height:auto; max-height:245px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <text x="340" y="18" text-anchor="middle" font-size="11.0" font-weight="bold" fill="#0f172a">QUY TẮC CẮT MỐC 85% CỦA CHỈ SỐ f₁ / f₂ &amp; HAI NGƯỠNG QUYẾT ĐỊNH PHÁP QUY</text>

  <!-- Left Plot: 85% cutoff rule -->
  <rect x="44" y="30" width="286" height="142" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Included vs Excluded shading -->
  <rect x="44" y="30" width="166" height="142" fill="#dcfce7" fill-opacity="0.35"/>
  <rect x="210" y="30" width="120" height="142" fill="#fee2e2" fill-opacity="0.35"/>
  <!-- 85% line -->
  <line x1="44" y1="52" x2="330" y2="52" stroke="#dc2626" stroke-width="1.3" stroke-dasharray="4,3"/>
  <text x="48" y="48" font-size="7.3" font-weight="bold" fill="#dc2626">Ngưỡng 85% (Cắt bỏ các mốc dư phía sau)</text>
  <!-- Vertical cutoff line -->
  <line x1="210" y1="30" x2="210" y2="172" stroke="#059669" stroke-width="1.5" stroke-dasharray="3,2"/>

  <!-- Curve R (Fast) and T (Medium) -->
  <polyline points="44,172 78,125 112,92 152,66 196,50 250,42 308,38" fill="none" stroke="#2563eb" stroke-width="2.2"/>
  <polyline points="44,172 78,145 112,122 152,98 196,76 250,58 308,45" fill="none" stroke="#d97706" stroke-width="2.2"/>
  <circle cx="196" cy="50" r="3.5" fill="#059669"/>
  <text x="130" y="164" text-anchor="middle" font-size="7.2" font-weight="bold" fill="#15803d">Vùng tính f₁, f₂ (t &gt; 0)</text>
  <text x="270" y="164" text-anchor="middle" font-size="7.2" font-weight="bold" fill="#b91c1c">Loại trừ (Bình nguyên)</text>
  <text x="196" y="39" text-anchor="middle" font-size="7.0" font-weight="bold" fill="#047857">Tối đa 1 điểm &gt; 85%</text>

  <line x1="44" y1="172" x2="330" y2="172" stroke="#475569" stroke-width="1.2"/>
  <line x1="44" y1="30" x2="44" y2="172" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="102" text-anchor="middle" font-size="8.2" font-weight="bold" fill="#334155" transform="rotate(-90 16,102)">% Hòa tan</text>
  <text x="187" y="187" text-anchor="middle" font-size="8.0" font-weight="bold" fill="#334155">Thời gian t (h) [Bỏ mốc t = 0]</text>

  <!-- Right Panel: Dual Interpretation -->
  <rect x="344" y="30" width="322" height="66" rx="6" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.2"/>
  <text x="353" y="45" font-size="8.2" font-weight="bold" fill="#1e40af">Ngữ cảnh A — Xây dựng Mô hình IVIVC (Phân hệ 3):</text>
  <text x="353" y="59" font-size="7.5" fill="#1e3a8a">• Mục tiêu: Các công thức Chậm / TB / Nhanh PHẢI KHÁC NHAU RÕ RỆT!</text>
  <text x="353" y="72" font-size="7.5" font-weight="bold" fill="#15803d">• ĐẠT khi: f₂ &lt; 50 (hoặc chênh lệch TB ≥ 10%).</text>
  <text x="353" y="85" font-size="7.3" fill="#475569">• Bộ mẫu IVIVC: f₂(A,B)=37.92, f₂(A,C)=21.32, f₂(B,C)=31.98 (Đều ĐẠT).</text>

  <rect x="344" y="104" width="322" height="68" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.2"/>
  <text x="353" y="119" font-size="8.2" font-weight="bold" fill="#854d0e">Ngữ cảnh B — So sánh Tương đồng Lô / Biowaiver (SUPAC):</text>
  <text x="353" y="133" font-size="7.5" fill="#713f12">• Mục tiêu: Chứng minh lô cải tiến (Test) giống lô gốc (Reference).</text>
  <text x="353" y="146" font-size="7.5" font-weight="bold" fill="#b45309">• ĐẠT tương đồng khi: f₂ ≥ 50 (50–100) VÀ f₁ ≤ 15% (0–15%).</text>
  <text x="353" y="159" font-size="7.3" fill="#475569">• Bảng chi tiết điều kiện n≥12 viên &amp; CV% ≤ 20%/10% xử lý tại Phân hệ 7.</text>

  <text x="340" y="203" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">*Quy chuẩn EMA Q&amp;A 3.11 &amp; US FDA (1997): Chỉ đưa vào tối đa một điểm đầu tiên vượt 85% để tránh thổi phồng giả tạo giá trị f₂.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab3_model_inversion_levy_svg() -> str:
    """Sơ đồ giải thích cơ chế Nội suy PCHIP và Hàm ngược Mô hình Hòa tan phục vụ Đồ thị Levy (Phân hệ 4)."""
    svg = """
<div style="width:100%; overflow-x:auto; margin: 10px 0;">
<svg viewBox="0 0 680 198" style="width:100%; height:auto; max-height:225px; display:block; margin:auto; background:#ffffff; border-radius:10px; border:1px solid #cbd5e1; box-shadow:0 2px 6px rgba(0,0,0,0.05);" font-family="Segoe UI, Roboto, sans-serif">
  <defs>
    <marker id="arr_t3l" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#7c3aed"/>
    </marker>
  </defs>
  <text x="340" y="18" text-anchor="middle" font-size="11.0" font-weight="bold" fill="#0f172a">GIẢI NGƯỢC MÔ HÌNH HÒA TAN (invert_dissolution_model) KẾT NỐI PHÂN HỆ 3 → PHÂN HỆ 4</text>

  <!-- Left Plot showing target_pct -> t_vitro -->
  <rect x="44" y="30" width="268" height="132" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <path d="M 44 162 C 86 132, 130 74, 198 48 C 244 38, 282 37, 308 36" fill="none" stroke="#2563eb" stroke-width="2.4"/>
  <!-- Horizontal from Y=50% to curve, then down to X=t_vitro(50%) -->
  <line x1="44" y1="88" x2="132" y2="88" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="4,2" marker-end="url(#arr_t3l)"/>
  <line x1="132" y1="88" x2="132" y2="160" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="4,2" marker-end="url(#arr_t3l)"/>
  <circle cx="132" cy="88" r="3.6" fill="#7c3aed"/>
  <text x="50" y="83" font-size="7.5" font-weight="bold" fill="#6d28d9">Mức p% = 50%</text>
  <text x="136" y="154" font-size="7.5" font-weight="bold" fill="#6d28d9">t_vitro(50%)</text>

  <line x1="44" y1="162" x2="312" y2="162" stroke="#475569" stroke-width="1.2"/>
  <line x1="44" y1="30" x2="44" y2="162" stroke="#475569" stroke-width="1.2"/>
  <text x="16" y="96" text-anchor="middle" font-size="8.0" font-weight="bold" fill="#334155" transform="rotate(-90 16,96)">%F_diss(t)</text>
  <text x="178" y="177" text-anchor="middle" font-size="8.0" font-weight="bold" fill="#334155">Thời gian in vitro t_vitro (h)</text>

  <!-- Right Panel: Analytical vs brentq & PCHIP -->
  <rect x="328" y="30" width="338" height="63" rx="6" fill="#faf5ff" stroke="#a855f7" stroke-width="1.2"/>
  <text x="337" y="45" font-size="8.1" font-weight="bold" fill="#6b21a8">1. Hai Cơ chế Giải ngược Trong core/dissolution.py:</text>
  <text x="337" y="59" font-size="7.4" fill="#334155">• Giải tích chính xác: Weibull, Hill và Wagner (nhanh, sai số bằng 0 khi p% &lt; F_max).</text>
  <text x="337" y="72" font-size="7.4" fill="#334155">• Giải số học (brentq): Korsmeyer-Peppas, Higuchi, Makoid-Banakar và PCHIP trên [0, 96h].</text>
  <text x="337" y="85" font-size="7.2" fill="#7e22ce">• Nếu target_pct ≥ F_max (ngoài miền đạt được), hàm trả về NaN để tránh ngoại suy sai.</text>

  <rect x="328" y="100" width="338" height="62" rx="6" fill="#eff6ff" stroke="#60a5fa" stroke-width="1.2"/>
  <text x="337" y="115" font-size="8.1" font-weight="bold" fill="#1e40af">2. Tại sao Cần Khóa Mô hình Hòa tan Đơn điệu &amp; Mượt?</text>
  <text x="337" y="129" font-size="7.4" fill="#334155">• Nếu hàm khóa bị gãy khúc hoặc giảm ngược (như Makoid-Banakar pha cuối),</text>
  <text x="337" y="142" font-size="7.4" fill="#334155">phép giải ngược t_vitro(p%) cho Đồ thị Levy và phép lấy đạo hàm tốc độ hòa tan</text>
  <text x="337" y="154" font-size="7.4" fill="#1d4ed8">truyền sang Phân hệ 4–7 sẽ bị đa nghiệm hoặc cho tốc độ âm phi vật lý!</text>

  <text x="340" y="190" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">*Trong Phân hệ 3, mô hình đã khóa lưu tại st.session_state['locked_diss_models'][công_thức].</text>
</svg>
</div>
"""
    return _compact_svg(svg)


# ==============================================================================
# PHÂN HỆ 4: SƠ ĐỒ & ĐỒ THỊ TƯƠNG QUAN IVIVC (6 SVGs)
# ==============================================================================

def get_tab4_workflow_svg() -> str:
    """Lưu đồ quy trình xây dựng và khóa mô hình IVIVC trong Phân hệ 4."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 215" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-t4w" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">LƯU ĐỒ QUY TRÌNH PHÂN HỆ 4: THIẾT LẬP MÔ HÌNH TƯƠNG QUAN IVIVC</text>
  <rect x="16" y="38" width="142" height="62" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="87" y="55" text-anchor="middle" font-size="9" font-weight="700" fill="#1e40af">1. Dữ liệu Đầu vào</text>
  <text x="87" y="70" text-anchor="middle" font-size="8" fill="#334155">%F_abs(t) [Phân hệ 2]</text>
  <text x="87" y="84" text-anchor="middle" font-size="8" fill="#334155">%F_diss(t) [Phân hệ 3]</text>
  <line x1="158" y1="69" x2="180" y2="69" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-t4w)"/>
  <rect x="182" y="38" width="146" height="62" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
  <text x="255" y="55" text-anchor="middle" font-size="9" font-weight="700" fill="#854d0e">2. Tiền xử lý &amp; Levy</text>
  <text x="255" y="70" text-anchor="middle" font-size="8" fill="#334155">Chuẩn hóa [0–100%] đơn điệu</text>
  <text x="255" y="84" text-anchor="middle" font-size="8" fill="#334155">Levy t_vivo vs t_vitro</text>
  <line x1="328" y1="69" x2="350" y2="69" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-t4w)"/>
  <rect x="352" y="38" width="152" height="62" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
  <text x="428" y="55" text-anchor="middle" font-size="9" font-weight="700" fill="#5b21b6">3. Khớp 4 Mức IVIVC</text>
  <text x="428" y="70" text-anchor="middle" font-size="8" fill="#334155">Level A (7 mô hình), B</text>
  <text x="428" y="84" text-anchor="middle" font-size="8" fill="#334155">Level C (PK–Hòa tan), D</text>
  <line x1="504" y1="69" x2="526" y2="69" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-t4w)"/>
  <rect x="528" y="38" width="136" height="62" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="596" y="55" text-anchor="middle" font-size="9" font-weight="700" fill="#065f46">4. Khóa Mô hình</text>
  <text x="596" y="70" text-anchor="middle" font-size="8" fill="#334155">Chọn phương trình tối ưu</text>
  <text x="596" y="84" text-anchor="middle" font-size="8" fill="#334155">Lưu locked_ivivc_model</text>
  <line x1="596" y1="100" x2="596" y2="122" stroke="#059669" stroke-width="1.5" marker-end="url(#arr-t4w)"/>
  <rect x="64" y="124" width="552" height="64" rx="6" fill="#f8fafc" stroke="#94a3b8" stroke-dasharray="4 3"/>
  <text x="340" y="142" text-anchor="middle" font-size="9" font-weight="700" fill="#0f172a">Chuyển giao Mô hình đã Khóa sang Phân hệ 5, 6, 7</text>
  <text x="340" y="158" text-anchor="middle" font-size="8" fill="#334155">• Phân hệ 5: Thẩm định %PE (C_max, AUC)  • Phân hệ 6: Dự đoán đơn/đa liều &amp; Safe Space</text>
  <text x="340" y="173" text-anchor="middle" font-size="8" fill="#334155">• Phân hệ 7: Mô phỏng VBE từ đường cong hòa tan R/T qua mô hình Level A đã khóa</text>
  <text x="340" y="204" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Sơ đồ luồng xử lý thực tế trong core/ivivc.py và tabs/tab4_ivivc_levels.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab4_levy_time_scaling_svg() -> str:
    """Sơ đồ Đồng bộ Thang thời gian Levy Plot (t_vivo vs t_vitro)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 225" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-levy" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">ĐỒNG BỘ THANG THỜI GIAN BẰNG ĐỒ THỊ LEVY (TIME-SCALING LEVY PLOT)</text>
  <g transform="translate(46,40)">
    <line x1="0" y1="135" x2="210" y2="135" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-levy)"/>
    <line x1="0" y1="135" x2="0" y2="10" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-levy)"/>
    <text x="105" y="152" text-anchor="middle" font-size="8" fill="#475569">Thời gian (h)</text>
    <text x="-8" y="24" text-anchor="end" font-size="8" fill="#475569">100%</text>
    <path d="M 0,135 Q 40,25 110,18 L 195,18" fill="none" stroke="#2563eb" stroke-width="2.2"/>
    <path d="M 0,135 Q 90,75 165,24 L 195,20" fill="none" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="5 3"/>
    <line x1="0" y1="68" x2="112" y2="68" stroke="#64748b" stroke-width="1" stroke-dasharray="3 2"/>
    <line x1="36" y1="68" x2="36" y2="135" stroke="#2563eb" stroke-width="1.1" stroke-dasharray="2 2"/>
    <line x1="112" y1="68" x2="112" y2="135" stroke="#dc2626" stroke-width="1.1" stroke-dasharray="2 2"/>
    <circle cx="36" cy="68" r="3.5" fill="#2563eb"/>
    <circle cx="112" cy="68" r="3.5" fill="#dc2626"/>
    <text x="36" y="145" text-anchor="middle" font-size="7.5" fill="#1d4ed8">t_vit(50%)</text>
    <text x="112" y="145" text-anchor="middle" font-size="7.5" fill="#dc2626">t_viv(50%)</text>
    <text x="120" y="12" font-size="8.5" font-weight="700" fill="#0f172a">Cùng phân vị % (10–90%)</text>
    <text x="45" y="34" font-size="7.5" fill="#2563eb">%F_diss (nhanh hơn)</text>
    <text x="122" y="54" font-size="7.5" fill="#dc2626">%F_abs (chậm hơn)</text>
  </g>
  <line x1="286" y1="108" x2="326" y2="108" stroke="#059669" stroke-width="2" marker-end="url(#arr-levy)"/>
  <g transform="translate(362,40)">
    <line x1="0" y1="135" x2="225" y2="135" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-levy)"/>
    <line x1="0" y1="135" x2="0" y2="10" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-levy)"/>
    <text x="112" y="152" text-anchor="middle" font-size="8" fill="#475569">t_vitro (h)</text>
    <text x="-8" y="16" text-anchor="end" font-size="8" fill="#475569">t_vivo</text>
    <line x1="0" y1="135" x2="205" y2="38" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="4 3"/>
    <line x1="0" y1="122" x2="200" y2="20" stroke="#059669" stroke-width="2.4"/>
    <circle cx="30" cy="107" r="3.5" fill="#059669"/>
    <circle cx="70" cy="86" r="3.5" fill="#2563eb"/>
    <circle cx="115" cy="63" r="3.5" fill="#dc2626"/>
    <circle cx="165" cy="38" r="3.5" fill="#7c3aed"/>
    <text x="112" y="12" text-anchor="middle" font-size="8.5" font-weight="700" fill="#065f46">Đồ thị Levy: t_vivo = f(t_vitro)</text>
    <text x="125" y="100" font-size="8" fill="#0f172a">Tuyến tính / Bậc 2 / Lũy thừa</text>
    <text x="125" y="114" font-size="7.5" fill="#475569">t_vitro* = f⁻¹(t_vivo)</text>
  </g>
  <text x="340" y="213" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Minh họa cơ chế quy đổi thang thời gian giữa %F_diss và %F_abs tại các phân vị 10–90% trước khi hồi quy Level A.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab4_four_levels_comparison_svg() -> str:
    """Sơ đồ so sánh 4 cấp độ tương quan IVIVC (Level A, B, C, D) theo FDA 1997."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 225" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">PHÂN CẤP 4 MỨC TƯƠNG QUAN IVIVC (FDA 1997 / SUPAC-MR)</text>
  <rect x="18" y="38" width="154" height="150" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.8"/>
  <text x="95" y="57" text-anchor="middle" font-size="10" font-weight="700" fill="#065f46">LEVEL A (Cao nhất)</text>
  <text x="95" y="75" text-anchor="middle" font-size="8" fill="#334155">Điểm–điểm toàn đường cong</text>
  <text x="95" y="92" text-anchor="middle" font-size="8" fill="#0f172a">%F_abs(t) vs %F_diss(t)</text>
  <text x="95" y="112" text-anchor="middle" font-size="7.8" fill="#334155">Dự đoán C_plasma(t) trọn vẹn</text>
  <text x="95" y="130" text-anchor="middle" font-size="7.8" fill="#334155">7 mô hình (tuyến/phi tuyến)</text>
  <rect x="30" y="150" width="130" height="24" rx="4" fill="#059669"/>
  <text x="95" y="166" text-anchor="middle" font-size="8" font-weight="700" fill="#ffffff">Biowaiver SUPAC-MR</text>

  <rect x="182" y="38" width="154" height="150" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="259" y="57" text-anchor="middle" font-size="10" font-weight="700" fill="#1e40af">LEVEL B (Moment)</text>
  <text x="259" y="75" text-anchor="middle" font-size="8" fill="#334155">Thời gian lưu trung bình</text>
  <text x="259" y="92" text-anchor="middle" font-size="8" fill="#0f172a">MAT vs MDT</text>
  <text x="259" y="112" text-anchor="middle" font-size="7.8" fill="#334155">Không duy nhất đường cong</text>
  <text x="259" y="130" text-anchor="middle" font-size="7.8" fill="#334155">Không dự đoán được C(t)</text>
  <rect x="194" y="150" width="130" height="24" rx="4" fill="#2563eb"/>
  <text x="259" y="166" text-anchor="middle" font-size="8" font-weight="700" fill="#ffffff">Kiểm tra QC bổ trợ</text>

  <rect x="346" y="38" width="154" height="150" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
  <text x="423" y="57" text-anchor="middle" font-size="10" font-weight="700" fill="#854d0e">LEVEL C (Đơn/Đa điểm)</text>
  <text x="423" y="75" text-anchor="middle" font-size="8" fill="#334155">1 hoặc nhiều mốc PK</text>
  <text x="423" y="92" text-anchor="middle" font-size="8" fill="#0f172a">C_max, AUC vs t_50%, Q_t</text>
  <text x="423" y="112" text-anchor="middle" font-size="7.8" fill="#334155">Multiple Level C: nhiều mốc</text>
  <text x="423" y="130" text-anchor="middle" font-size="7.8" fill="#334155">Thiết lập giới hạn hòa tan</text>
  <rect x="358" y="150" width="130" height="24" rx="4" fill="#ca8a04"/>
  <text x="423" y="166" text-anchor="middle" font-size="8" font-weight="700" fill="#ffffff">Sàng lọc công thức</text>

  <rect x="510" y="38" width="152" height="150" rx="6" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
  <text x="586" y="57" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">LEVEL D (Thứ tự)</text>
  <text x="586" y="75" text-anchor="middle" font-size="8" fill="#334155">So sánh xếp hạng thứ bậc</text>
  <text x="586" y="92" text-anchor="middle" font-size="8" fill="#0f172a">Slow &lt; Medium &lt; Fast</text>
  <text x="586" y="112" text-anchor="middle" font-size="7.8" fill="#334155">Spearman ρ / Thứ tự C_max</text>
  <text x="586" y="130" text-anchor="middle" font-size="7.8" fill="#334155">Định tính, không hàm số</text>
  <rect x="522" y="150" width="128" height="24" rx="4" fill="#64748b"/>
  <text x="586" y="166" text-anchor="middle" font-size="8" font-weight="700" fill="#ffffff">Không dùng Biowaiver</text>
  <text x="340" y="212" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Từ phải sang trái: Giá trị định lượng, khả năng dự đoán sinh dược học và sức nặng pháp quy tăng dần.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab4_nonlinear_level_a_svg() -> str:
    """Đồ thị so sánh hình thái đường cong Level A tuyến tính và phi tuyến trong core/ivivc.py."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-nla" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">SO SÁNH MÔ HÌNH LEVEL A TUYẾN TÍNH VÀ PHI TUYẾN TRONG CORE/IVIVC.PY</text>
  <g transform="translate(55,36)">
    <line x1="0" y1="145" x2="250" y2="145" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-nla)"/>
    <line x1="0" y1="145" x2="0" y2="8" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-nla)"/>
    <text x="125" y="164" text-anchor="middle" font-size="8.5" fill="#334155">% Hòa tan In Vitro (%F_diss)</text>
    <text x="-8" y="20" text-anchor="end" font-size="8" fill="#334155">%F_abs</text>
    <line x1="0" y1="145" x2="230" y2="20" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="3 3"/>
    <line x1="0" y1="145" x2="225" y2="28" stroke="#2563eb" stroke-width="2.2"/>
    <path d="M 0,145 Q 65,40 225,25" fill="none" stroke="#dc2626" stroke-width="2.2"/>
    <path d="M 0,145 C 75,142 125,32 225,22" fill="none" stroke="#059669" stroke-width="2.2" stroke-dasharray="6 3"/>
    <text x="172" y="64" font-size="7.8" fill="#2563eb">Linear (aX + b)</text>
    <text x="58" y="45" font-size="7.8" fill="#dc2626">Bão hòa (M–M / Exp)</text>
    <text x="115" y="128" font-size="7.8" fill="#059669">Sigmoid Hill</text>
  </g>
  <rect x="335" y="42" width="325" height="142" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="497" y="62" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">7 Dạng Mô hình Level A Triển khai Thực tế</text>
  <text x="350" y="82" font-size="8" fill="#1e40af">1. Linear: Y = a·X + b (Chuẩn FDA ưu tiên khi tuyến tính)</text>
  <text x="350" y="98" font-size="8" fill="#334155">2. Quadratic / 3. Cubic: Đa thức bậc 2 và bậc 3</text>
  <text x="350" y="114" font-size="8" fill="#334155">4. Shifted Power: α·X^β + γ (độ cong lũy thừa có bù gốc)</text>
  <text x="350" y="130" font-size="8" fill="#b91c1c">5. Michaelis–Menten &amp; 6. Exp Saturation: Hấp thu bão hòa</text>
  <text x="350" y="146" font-size="8" fill="#065f46">7. Sigmoid Hill: Trễ khởi phát + bão hòa cuối (EC50, n)</text>
  <text x="350" y="166" font-size="7.5" fill="#475569">Lựa chọn theo AICc, R², %PE dự đoán và tính hợp lý sinh dược học.</text>
  <text x="340" y="206" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Đường cong minh họa hình thái 7 mô hình Level A trong LEVEL_A_MODEL_NAMES (core/ivivc.py).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab4_physical_boundary_correction_svg() -> str:
    """Sơ đồ chuẩn hóa ranh giới vật lý physical_absorption_fraction trong core/ivivc.py."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 215" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-pbc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">CHUẨN HÓA RANH GIỚI VẬT LÝ %F_abs(t) (PHYSICAL_ABSORPTION_FRACTION)</text>
  <g transform="translate(48,38)">
    <line x1="0" y1="115" x2="210" y2="115" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-pbc)"/>
    <line x1="0" y1="138" x2="0" y2="10" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-pbc)"/>
    <line x1="0" y1="25" x2="200" y2="25" stroke="#dc2626" stroke-width="1" stroke-dasharray="3 2"/>
    <text x="-6" y="28" text-anchor="end" font-size="7.5" fill="#dc2626">100%</text>
    <text x="-6" y="118" text-anchor="end" font-size="7.5" fill="#475569">0%</text>
    <path d="M 0,115 L 18,128 Q 65,65 110,48 L 138,16 L 168,36 L 195,22" fill="none" stroke="#94a3b8" stroke-width="2" stroke-dasharray="4 3"/>
    <path d="M 0,115 Q 60,65 110,48 L 138,25 L 195,25" fill="none" stroke="#059669" stroke-width="2.4"/>
    <text x="105" y="150" text-anchor="middle" font-size="8" fill="#334155">Đường thô (xám) vs Chuẩn hóa [0–100%] (xanh)</text>
  </g>
  <rect x="295" y="40" width="112" height="58" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="1.4"/>
  <text x="351" y="57" text-anchor="middle" font-size="8.5" font-weight="700" fill="#991b1b">Nhiễu Giải chập</text>
  <text x="351" y="72" text-anchor="middle" font-size="7.5" fill="#334155">F &lt; 0, F &gt; 100%</text>
  <text x="351" y="85" text-anchor="middle" font-size="7.5" fill="#334155">hoặc giảm cục bộ</text>
  <line x1="407" y1="69" x2="432" y2="69" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-pbc)"/>
  <rect x="434" y="40" width="226" height="122" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="547" y="58" text-anchor="middle" font-size="9" font-weight="700" fill="#065f46">3 Bước Xử lý trong core/ivivc.py</text>
  <text x="446" y="77" font-size="8" fill="#334155">1. Neo gốc 0 tại t = 0: trừ F(t_0) khỏi toàn dãy</text>
  <text x="446" y="95" font-size="8" fill="#334155">2. Tùy chọn rescale terminal về 100% ở t_end</text>
  <text x="446" y="113" font-size="8" fill="#334155">3. Ép đơn điệu np.maximum.accumulate + clip</text>
  <text x="446" y="131" font-size="7.5" fill="#065f46">→ Đảm bảo R_in(t) = dF_abs/dt ≥ 0 khi tích chập</text>
  <text x="446" y="146" font-size="7.5" fill="#475569">(tránh tốc độ hấp thu âm phi vật lý)</text>
  <text x="340" y="202" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Minh họa tác dụng của hàm physical_absorption_fraction trước khi hồi quy Level A và tích chập.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab4_bcs_ivivc_matrix_svg() -> str:
    """Ma trận BCS I–IV và khả năng thiết lập IVIVC Level A."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">MA TRẬN PHÂN LOẠI SINH DƯỢC HỌC (BCS) VÀ KHẢ NĂNG THIẾT LẬP IVIVC</text>
  <text x="235" y="42" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">Độ tan CAO (High Solubility)</text>
  <text x="505" y="42" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">Độ tan THẤP (Low Solubility)</text>
  <text x="58" y="88" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">Tính thấm</text>
  <text x="58" y="101" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">CAO</text>
  <text x="58" y="158" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">Tính thấm</text>
  <text x="58" y="171" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">THẤP</text>

  <rect x="108" y="52" width="256" height="68" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.6"/>
  <text x="236" y="72" text-anchor="middle" font-size="9.5" font-weight="700" fill="#065f46">BCS Nhóm I (ER/MR)</text>
  <text x="236" y="89" text-anchor="middle" font-size="8" fill="#334155">Giải phóng thuốc kiểm soát tốc độ hấp thu</text>
  <text x="236" y="105" text-anchor="middle" font-size="8" font-weight="700" fill="#059669">Kỳ vọng thiết lập Level A rất cao (nếu bào chế MR)</text>

  <rect x="376" y="52" width="276" height="68" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.6"/>
  <text x="514" y="72" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e40af">BCS Nhóm II (IR &amp; ER/MR)</text>
  <text x="514" y="89" text-anchor="middle" font-size="8" fill="#334155">Hòa tan là bước giới hạn tốc độ (Rate-limiting)</text>
  <text x="514" y="105" text-anchor="middle" font-size="8" font-weight="700" fill="#1d4ed8">Rất phù hợp IVIVC Level A (cần môi trường sink)</text>

  <rect x="108" y="128" width="256" height="68" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
  <text x="236" y="148" text-anchor="middle" font-size="9.5" font-weight="700" fill="#854d0e">BCS Nhóm III</text>
  <text x="236" y="165" text-anchor="middle" font-size="8" fill="#334155">Tính thấm giới hạn hấp thu (dạng ER có thể thử)</text>
  <text x="236" y="181" text-anchor="middle" font-size="8" fill="#92400e">Khó thiết lập Level A cho dạng IR</text>

  <rect x="376" y="128" width="276" height="68" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>
  <text x="514" y="148" text-anchor="middle" font-size="9.5" font-weight="700" fill="#991b1b">BCS Nhóm IV</text>
  <text x="514" y="165" text-anchor="middle" font-size="8" fill="#334155">Độ tan và tính thấm đều thấp, biến thiên cao</text>
  <text x="514" y="181" text-anchor="middle" font-size="8" fill="#b91c1c">Hiếm khi thiết lập được IVIVC định lượng bền vững</text>
  <text x="340" y="211" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Định hướng sinh dược học theo FDA IVIVC Guidance (1997) và Amidon et al. (1995).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


# ==============================================================================
# PHÂN HỆ 5: SƠ ĐỒ THẨM ĐỊNH MÔ HÌNH IVIVC (6 SVGs)
# ==============================================================================

def get_tab5_workflow_svg() -> str:
    """Lưu đồ quy trình Thẩm định Nội bộ và Ngoại bộ trong Phân hệ 5."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-t5w" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">LƯU ĐỒ QUY TRÌNH PHÂN HỆ 5: THẨM ĐỊNH DỰ ĐOÁN MÔ HÌNH IVIVC</text>
  <rect x="16" y="42" width="136" height="62" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="84" y="59" text-anchor="middle" font-size="9" font-weight="700" fill="#1e40af">1. Mô hình Đã khóa</text>
  <text x="84" y="75" text-anchor="middle" font-size="8" fill="#334155">Level A + Levy (Tab 4)</text>
  <text x="84" y="89" text-anchor="middle" font-size="8" fill="#334155">UIR(t) (Phân hệ 1)</text>
  <line x1="152" y1="73" x2="174" y2="73" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-t5w)"/>
  <rect x="176" y="42" width="150" height="62" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
  <text x="251" y="59" text-anchor="middle" font-size="9" font-weight="700" fill="#5b21b6">2. Tích chập Số học</text>
  <text x="251" y="75" text-anchor="middle" font-size="8" fill="#334155">R_in(t) * UIR(t) * dt</text>
  <text x="251" y="89" text-anchor="middle" font-size="8" fill="#334155">→ C_pred(t), C_max, AUC</text>
  <line x1="326" y1="73" x2="348" y2="73" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-t5w)"/>
  <rect x="350" y="34" width="154" height="78" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
  <text x="427" y="51" text-anchor="middle" font-size="9" font-weight="700" fill="#854d0e">3. Thẩm định Nội bộ 5.1</text>
  <text x="427" y="67" text-anchor="middle" font-size="8" fill="#334155">Công thức huấn luyện</text>
  <text x="427" y="82" text-anchor="middle" font-size="8" fill="#334155">Mean |%PE| ≤ 10%</text>
  <text x="427" y="96" text-anchor="middle" font-size="8" fill="#334155">Indiv |%PE| ≤ 15%</text>
  <line x1="504" y1="73" x2="526" y2="73" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-t5w)"/>
  <rect x="528" y="34" width="136" height="78" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="596" y="51" text-anchor="middle" font-size="9" font-weight="700" fill="#065f46">4. Ngoại bộ 5.2</text>
  <text x="596" y="67" text-anchor="middle" font-size="8" fill="#334155">Công thức độc lập mới</text>
  <text x="596" y="82" text-anchor="middle" font-size="8" fill="#334155">|%PE| ≤ 10% (Đạt)</text>
  <text x="596" y="96" text-anchor="middle" font-size="8" fill="#334155">10–20% (Không kl)</text>
  <rect x="78" y="132" width="524" height="58" rx="6" fill="#f8fafc" stroke="#94a3b8" stroke-dasharray="4 3"/>
  <text x="340" y="150" text-anchor="middle" font-size="9" font-weight="700" fill="#0f172a">Cổng Kiểm soát Sang Phân hệ 6 &amp; 7 (Safe Space / Dự đoán PK / VBE)</text>
  <text x="340" y="167" text-anchor="middle" font-size="8" fill="#334155">Nếu Internal PASS → Phân hệ 6 (Safe Space evaluable) &amp; Phân hệ 7 tin cậy cao; Nếu FAIL → Xem xét lại UIR / Level A</text>
  <text x="340" y="206" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Theo quy chuẩn FDA IVIVC Guidance (1997) và EMA Guideline on PK/Clinical Evaluation of Modified Release Forms (2014).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab5_finite_volume_convolution_svg() -> str:
    """Sơ đồ cơ chế tích chập thể tích hữu hạn gốc 0 (zero_origin_finite_volume_v1) trong core/convolution.py."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-fvc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">NGUYÊN LÝ TÍCH CHẬP THỂ TÍCH HỮU HẠN GỐC 0 (CORE/CONVOLUTION.PY)</text>
  <rect x="18" y="38" width="120" height="62" rx="6" fill="#eff6ff" stroke="#2563eb"/>
  <text x="78" y="56" text-anchor="middle" font-size="8.8" font-weight="700" fill="#1e40af">Bước 1: Hòa tan</text>
  <text x="78" y="72" text-anchor="middle" font-size="8" fill="#334155">%F_diss(t_vitro)</text>
  <text x="78" y="86" text-anchor="middle" font-size="7.5" fill="#475569">Lưới đều dt = 0.02 h</text>
  <line x1="138" y1="69" x2="156" y2="69" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-fvc)"/>
  <rect x="158" y="38" width="122" height="62" rx="6" fill="#fefce8" stroke="#ca8a04"/>
  <text x="219" y="56" text-anchor="middle" font-size="8.8" font-weight="700" fill="#854d0e">Bước 2: Levy Inverse</text>
  <text x="219" y="72" text-anchor="middle" font-size="8" fill="#334155">t_vit* = f⁻¹(t_viv)</text>
  <text x="219" y="86" text-anchor="middle" font-size="7.5" fill="#475569">Kẹp [0, t_vit,max]</text>
  <line x1="280" y1="69" x2="298" y2="69" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-fvc)"/>
  <rect x="300" y="38" width="122" height="62" rx="6" fill="#f5f3ff" stroke="#7c3aed"/>
  <text x="361" y="56" text-anchor="middle" font-size="8.8" font-weight="700" fill="#5b21b6">Bước 3: Level A</text>
  <text x="361" y="72" text-anchor="middle" font-size="8" fill="#334155">F_abs = g(F_diss)</text>
  <text x="361" y="86" text-anchor="middle" font-size="7.5" fill="#475569">Đơn điệu F_abs(0)=0</text>
  <line x1="422" y1="69" x2="440" y2="69" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-fvc)"/>
  <rect x="442" y="38" width="220" height="62" rx="6" fill="#ecfdf5" stroke="#059669"/>
  <text x="552" y="56" text-anchor="middle" font-size="8.8" font-weight="700" fill="#065f46">Bước 4–5: Lượng tử Thể tích Hữu hạn</text>
  <text x="552" y="72" text-anchor="middle" font-size="8" fill="#334155">R_in[k] = (Dose/100)·(F[k]−F[k−1])/dt</text>
  <text x="552" y="86" text-anchor="middle" font-size="7.5" fill="#065f46">Bảo toàn khối lượng ∫R_in dt = Dose·F_end</text>

  <line x1="552" y1="100" x2="552" y2="122" stroke="#059669" stroke-width="1.5" marker-end="url(#arr-fvc)"/>
  <rect x="48" y="124" width="584" height="66" rx="6" fill="#f8fafc" stroke="#334155"/>
  <text x="340" y="142" text-anchor="middle" font-size="9.2" font-weight="700" fill="#0f172a">Bước 6: Tích chập Rời rạc với Đáp ứng Đơn vị Cơ thể (UIR)</text>
  <text x="340" y="160" text-anchor="middle" font-size="8.5" fill="#1e40af">C_pred(t_n) = ∑ R_in(τ_k) · UIR(t_n − τ_k) · dt   với UIR(t) = ∑ A_i · e^(−α_i·t)</text>
  <text x="340" y="177" text-anchor="middle" font-size="7.8" fill="#475569">Lượng giải phóng trong (t_{k-1}, t_k] không bị mất hay trễ quá mức; tính C_max, T_max, AUC0-t (hình thang) &amp; AUC0-inf.</text>
  <text x="340" y="208" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Sơ đồ ánh xạ chính xác hàm predict_plasma_from_dissolution trong core/convolution.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab5_internal_vs_external_criteria_svg() -> str:
    """Sơ đồ vùng quyết định %PE Thẩm định Nội bộ vs Ngoại bộ theo FDA 1997."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">NGƯỠNG ĐÁNH GIÁ SAI SỐ DỰ ĐOÁN |%PE| THEO FDA IVIVC GUIDANCE (1997)</text>
  <rect x="24" y="38" width="305" height="145" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="176" y="57" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e40af">5.1 THẨM ĐỊNH NỘI BỘ (Internal)</text>
  <text x="176" y="73" text-anchor="middle" font-size="8" fill="#475569">Trên các công thức dùng để xây dựng IVIVC</text>
  <rect x="40" y="84" width="273" height="22" rx="4" fill="#059669"/>
  <text x="176" y="99" text-anchor="middle" font-size="8" font-weight="700" fill="#ffffff">Mean |%PE| ≤ 10%  VÀ  Mỗi công thức ≤ 15% → ĐẠT</text>
  <rect x="40" y="112" width="273" height="26" rx="4" fill="#fef3c7" stroke="#d97706"/>
  <text x="176" y="129" text-anchor="middle" font-size="7.8" fill="#92400e">Nếu Mean 10–20% hoặc có cá thể &gt; 15% → Không kl</text>
  <rect x="40" y="144" width="273" height="26" rx="4" fill="#fee2e2" stroke="#dc2626"/>
  <text x="176" y="161" text-anchor="middle" font-size="7.8" fill="#991b1b">Nếu Mean &gt; 20% → KHÔNG ĐẠT (sửa mô hình)</text>

  <rect x="351" y="38" width="305" height="145" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
  <text x="503" y="57" text-anchor="middle" font-size="9.5" font-weight="700" fill="#5b21b6">5.2 THẨM ĐỊNH NGOẠI BỘ (External)</text>
  <text x="503" y="73" text-anchor="middle" font-size="8" fill="#475569">Trên công thức độc lập KHÔNG tham gia huấn luyện</text>
  <rect x="367" y="84" width="273" height="22" rx="4" fill="#059669"/>
  <text x="503" y="99" text-anchor="middle" font-size="8" font-weight="700" fill="#ffffff">|%PE| ≤ 10% (C_max và AUC) → DỰ ĐOÁN VỮNG (PASS)</text>
  <rect x="367" y="112" width="273" height="26" rx="4" fill="#fef3c7" stroke="#d97706"/>
  <text x="503" y="129" text-anchor="middle" font-size="7.8" fill="#92400e">10% &lt; |%PE| ≤ 20% → Không kết luận (Cần thêm dữ liệu)</text>
  <rect x="367" y="144" width="273" height="26" rx="4" fill="#fee2e2" stroke="#dc2626"/>
  <text x="503" y="161" text-anchor="middle" font-size="7.8" fill="#991b1b">|%PE| &gt; 20% → Không đủ năng lực dự đoán ngoại suy</text>
  <text x="340" y="205" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">%PE = [(Observed − Predicted) / Observed] × 100%; đánh giá đồng thời cho cả C_max và AUC0-t.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab5_cmax_vs_auc_sensitivity_svg() -> str:
    """Đồ thị minh họa lý do C_max nhạy hơn AUC0-t trước sai số tốc độ giải phóng."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-cas" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">TẠI SAO %PE CỦA C_max THƯỜNG LỚN HƠN %PE CỦA AUC0-t?</text>
  <g transform="translate(48,38)">
    <line x1="0" y1="130" x2="275" y2="130" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-cas)"/>
    <line x1="0" y1="130" x2="0" y2="10" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-cas)"/>
    <text x="138" y="148" text-anchor="middle" font-size="8" fill="#334155">Thời gian (h)</text>
    <text x="-8" y="22" text-anchor="end" font-size="8" fill="#334155">C(t)</text>
    <path d="M 0,130 C 35,35 75,35 125,82 T 255,122 L 255,130 Z" fill="rgba(37,99,235,0.10)"/>
    <path d="M 0,130 C 35,35 75,35 125,82 T 255,122" fill="none" stroke="#2563eb" stroke-width="2.2"/>
    <path d="M 0,130 C 48,60 95,58 145,84 T 258,116" fill="none" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="5 3"/>
    <line x1="58" y1="53" x2="58" y2="75" stroke="#dc2626" stroke-width="1.6"/>
    <text x="64" y="62" font-size="8" font-weight="700" fill="#dc2626">ΔC_max lớn</text>
    <text x="148" y="42" font-size="8" fill="#2563eb">Thực nghiệm C_obs(t)</text>
    <text x="148" y="56" font-size="8" fill="#dc2626">Dự đoán C_pred(t)</text>
  </g>
  <rect x="355" y="42" width="305" height="134" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="507" y="61" text-anchor="middle" font-size="9.2" font-weight="700" fill="#0f172a">Giải thích Cơ chế Dược động học</text>
  <text x="368" y="81" font-size="8" fill="#1e40af">• AUC0-inf phụ thuộc chủ yếu tổng lượng hấp thu (F_total)</text>
  <text x="368" y="96" font-size="7.8" fill="#475569">  Sai số tốc độ ngắn hạn dễ bù trừ khi tích phân 0→t</text>
  <text x="368" y="116" font-size="8" fill="#b91c1c">• C_max nhạy trực tiếp với đạo hàm R_in(t) = dF_abs/dt</text>
  <text x="368" y="131" font-size="7.8" fill="#475569">  Hòa tan sớm bùng phát hay trễ T_lag làm lệch đỉnh mạnh</text>
  <text x="368" y="151" font-size="8" fill="#065f46">• Gợi ý xử lý: kiểm tra Levy Plot hoặc mô hình Level A</text>
  <text x="368" y="165" font-size="7.8" fill="#475569">  phi tuyến khi C_max bị lệch có hệ thống</text>
  <text x="340" y="202" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Đồ thị minh họa sự khác biệt về độ nhạy giữa chỉ số cường độ (C_max) và chỉ số mức độ tiếp xúc (AUC).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab5_bias_vs_mape_svg() -> str:
    """Sơ đồ phân biệt Signed Mean %PE (Bias) vs Mean |%PE| (MAPE)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 210" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">PHÂN BIỆT SAI SỐ CÓ DẤU (SIGNED %PE) VÀ SAI SỐ TUYỆT ĐỐI (|%PE|)</text>
  <rect x="20" y="38" width="308" height="140" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="174" y="57" text-anchor="middle" font-size="9.5" font-weight="700" fill="#065f46">Kịch bản A: Dự đoán Chính xác &amp; Cân bằng</text>
  <text x="174" y="76" text-anchor="middle" font-size="8" fill="#334155">Slow: +4%   |   Medium: −2%   |   Fast: −2%</text>
  <text x="174" y="98" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">Mean Signed %PE = 0.0% (Không lệch hệ thống)</text>
  <text x="174" y="116" text-anchor="middle" font-size="8.5" font-weight="700" fill="#059669">Mean |%PE| = 2.7% ≤ 10% (Max 4% ≤ 15%)</text>
  <rect x="84" y="132" width="180" height="24" rx="4" fill="#059669"/>
  <text x="174" y="148" text-anchor="middle" font-size="8.5" font-weight="700" fill="#ffffff">KẾT LUẬN: ĐẠT THẨM ĐỊNH</text>

  <rect x="352" y="38" width="308" height="140" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>
  <text x="506" y="57" text-anchor="middle" font-size="9.5" font-weight="700" fill="#991b1b">Kịch bản B: Triệt tiêu Dấu nhưng Lệch Nặng</text>
  <text x="506" y="76" text-anchor="middle" font-size="8" fill="#334155">Slow: +18%   |   Medium: 0%   |   Fast: −18%</text>
  <text x="506" y="98" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">Mean Signed %PE = 0.0% (Ảo giác cân bằng!)</text>
  <text x="506" y="116" text-anchor="middle" font-size="8.5" font-weight="700" fill="#dc2626">Mean |%PE| = 12.0% &gt; 10% (Max 18% &gt; 15%)</text>
  <rect x="406" y="132" width="200" height="24" rx="4" fill="#dc2626"/>
  <text x="506" y="148" text-anchor="middle" font-size="8.5" font-weight="700" fill="#ffffff">KẾT LUẬN: KHÔNG ĐẠT FDA</text>
  <text x="340" y="196" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Ví dụ số minh họa lý do FDA luôn dùng trung bình giá trị tuyệt đối |%PE| để quyết định PASS/FAIL.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab5_lofocv_validation_svg() -> str:
    """Sơ đồ khái niệm Thẩm định chéo Bỏ-Một-Công-Thức (LOFOCV) để đánh giá ngoài mẫu."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">KHÁI NIỆM THẨM ĐỊNH CHÉO BỎ-MỘT-CÔNG-THỨC (LOFOCV — NÂNG CAO)</text>
  <rect x="20" y="38" width="640" height="36" rx="5" fill="#eff6ff" stroke="#93c5fd"/>
  <text x="90" y="60" font-size="8.5" font-weight="700" fill="#1e40af">Vòng lặp 1:</text>
  <rect x="165" y="45" width="130" height="22" rx="4" fill="#dcfce7" stroke="#059669"/>
  <text x="230" y="60" text-anchor="middle" font-size="8" font-weight="700" fill="#065f46">Huấn luyện: Med + Fast</text>
  <rect x="315" y="45" width="135" height="22" rx="4" fill="#fef3c7" stroke="#d97706"/>
  <text x="382" y="60" text-anchor="middle" font-size="8" font-weight="700" fill="#92400e">Dự đoán ngoài mẫu: Slow</text>
  <text x="555" y="60" text-anchor="middle" font-size="7.8" fill="#334155">Lưu ý: Ngoại suy biên dưới!</text>

  <rect x="20" y="82" width="640" height="36" rx="5" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="90" y="104" font-size="8.5" font-weight="700" fill="#1e40af">Vòng lặp 2:</text>
  <rect x="165" y="89" width="130" height="22" rx="4" fill="#dcfce7" stroke="#059669"/>
  <text x="230" y="104" text-anchor="middle" font-size="8" font-weight="700" fill="#065f46">Huấn luyện: Slow + Fast</text>
  <rect x="315" y="89" width="135" height="22" rx="4" fill="#dcfce7" stroke="#16a34a"/>
  <text x="382" y="104" text-anchor="middle" font-size="8" font-weight="700" fill="#166534">Dự đoán nội suy: Medium</text>
  <text x="555" y="104" text-anchor="middle" font-size="7.8" fill="#065f46">Tin cậy nhất (trong dải [S, F])</text>

  <rect x="20" y="126" width="640" height="36" rx="5" fill="#eff6ff" stroke="#93c5fd"/>
  <text x="90" y="148" font-size="8.5" font-weight="700" fill="#1e40af">Vòng lặp 3:</text>
  <rect x="165" y="133" width="130" height="22" rx="4" fill="#dcfce7" stroke="#059669"/>
  <text x="230" y="148" text-anchor="middle" font-size="8" font-weight="700" fill="#065f46">Huấn luyện: Slow + Med</text>
  <rect x="315" y="133" width="135" height="22" rx="4" fill="#fef3c7" stroke="#d97706"/>
  <text x="382" y="148" text-anchor="middle" font-size="8" font-weight="700" fill="#92400e">Dự đoán ngoài mẫu: Fast</text>
  <text x="555" y="148" text-anchor="middle" font-size="7.8" fill="#334155">Lưu ý: Ngoại suy biên trên!</text>

  <text x="340" y="182" text-anchor="middle" font-size="8" font-weight="700" fill="#0f172a">Ứng dụng hiện cài đặt Thẩm định Nội bộ (5.1) và Ngoại bộ (5.2) chuẩn FDA; LOFOCV là kỹ thuật đánh giá bổ trợ khi N_form ≥ 4.</text>
  <text x="340" y="200" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">LOFOCV không thay thế công thức ngoại bộ độc lập thực thụ nếu chỉ có 3 công thức (Vòng 1 và 3 thành ngoại suy).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


# ==============================================================================
# PHÂN HỆ 6: SƠ ĐỒ DỰ ĐOÁN PK, ĐA LIỀU & SAFE SPACE (6 SVGs)
# ==============================================================================

def get_tab6_workflow_svg() -> str:
    """Lưu đồ 3 nhánh chức năng Phân hệ 6 (6.1 Đơn liều, 6.2 Đa liều, 6.3 Safe Space)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-t6w" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">KIẾN TRÚC PHÂN HỆ 6: DỰ ĐOÁN ĐƠN LIỀU, ĐA LIỀU VÀ KHÔNG GIAN AN TOÀN</text>
  <rect x="20" y="42" width="176" height="128" rx="6" fill="#f8fafc" stroke="#475569" stroke-width="1.5"/>
  <text x="108" y="64" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Đầu vào Đã khóa</text>
  <text x="108" y="84" text-anchor="middle" font-size="8" fill="#334155">• locked_uir_model (P1)</text>
  <text x="108" y="102" text-anchor="middle" font-size="8" fill="#334155">• locked_ivivc_model (P4)</text>
  <text x="108" y="120" text-anchor="middle" font-size="8" fill="#334155">• Trạng thái Thẩm định (P5)</text>
  <text x="108" y="142" text-anchor="middle" font-size="7.8" fill="#065f46">Không cần PK lâm sàng mới</text>

  <line x1="196" y1="64" x2="238" y2="56" stroke="#2563eb" stroke-width="1.5" marker-end="url(#arr-t6w)"/>
  <line x1="196" y1="106" x2="238" y2="106" stroke="#7c3aed" stroke-width="1.5" marker-end="url(#arr-t6w)"/>
  <line x1="196" y1="148" x2="238" y2="156" stroke="#059669" stroke-width="1.5" marker-end="url(#arr-t6w)"/>

  <rect x="240" y="34" width="420" height="42" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="450" y="51" text-anchor="middle" font-size="9" font-weight="700" fill="#1e40af">6.1 Dự đoán Đơn liều (Thực nghiệm hoặc Thanh trượt Weibull α, β, F_max, T_lag)</text>
  <text x="450" y="67" text-anchor="middle" font-size="7.8" fill="#334155">Tích chập → C_pred(t), C_max, T_max, AUC0-t so với Công thức Cơ sở</text>

  <rect x="240" y="85" width="420" height="42" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
  <text x="450" y="102" text-anchor="middle" font-size="9" font-weight="700" fill="#5b21b6">6.2 Mô phỏng Đa liều Chồng chất (D_m, D_load, τ, N_doses, MEC, MTC)</text>
  <text x="450" y="118" text-anchor="middle" font-size="7.8" fill="#334155">Tính trạng thái cân bằng C_ss,max, C_ss,min, C_ss,avg, R_ac và %PTF</text>

  <rect x="240" y="136" width="420" height="42" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="450" y="153" text-anchor="middle" font-size="9" font-weight="700" fill="#065f46">6.3 Không gian An toàn Hòa tan (Safe Space / SUPAC-MR Target ± Δ%)</text>
  <text x="450" y="169" text-anchor="middle" font-size="7.8" fill="#334155">Kiểm tra điều kiện thẩm định, biên huấn luyện Level A &amp; chênh lệch ≤ 20%</text>

  <text x="340" y="202" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Sơ đồ cấu trúc thực thi trong tabs/tab6_prediction_be.py và core/convolution.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab6_weibull_design_space_svg() -> str:
    """Đồ thị ảnh hưởng các tham số Weibull (alpha, beta, Tlag) lên hòa tan và C_plasma(t)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-wds" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">TÁC ĐỘNG CỦA THAM SỐ WEIBULL (α, β, F_max, T_lag) ĐẾN HÒA TAN VÀ C_plasma</text>
  <g transform="translate(46,38)">
    <line x1="0" y1="132" x2="215" y2="132" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-wds)"/>
    <line x1="0" y1="132" x2="0" y2="8" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-wds)"/>
    <text x="108" y="149" text-anchor="middle" font-size="8" fill="#334155">Hòa tan In Vitro (α nhỏ → nhanh)</text>
    <path d="M 0,132 Q 35,20 110,16 L 195,16" fill="none" stroke="#059669" stroke-width="2.2"/>
    <path d="M 0,132 Q 65,65 145,25 L 195,20" fill="none" stroke="#2563eb" stroke-width="2.2"/>
    <path d="M 22,132 C 85,126 125,68 195,38" fill="none" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="5 3"/>
    <text x="26" y="40" font-size="7.5" fill="#059669">α nhỏ (nhanh)</text>
    <text x="72" y="75" font-size="7.5" fill="#2563eb">Cơ sở</text>
    <text x="122" y="110" font-size="7.5" fill="#dc2626">α lớn, T_lag &gt; 0</text>
  </g>
  <line x1="286" y1="104" x2="326" y2="104" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-wds)"/>
  <g transform="translate(362,38)">
    <line x1="0" y1="132" x2="230" y2="132" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-wds)"/>
    <line x1="0" y1="132" x2="0" y2="8" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-wds)"/>
    <text x="115" y="149" text-anchor="middle" font-size="8" fill="#334155">Hồ sơ Nồng độ C_pred(t) Tương ứng</text>
    <path d="M 0,132 C 28,22 65,30 115,92 L 210,126" fill="none" stroke="#059669" stroke-width="2.2"/>
    <path d="M 0,132 C 45,52 90,55 140,95 L 210,122" fill="none" stroke="#2563eb" stroke-width="2.2"/>
    <path d="M 22,132 C 75,85 125,78 175,98 L 215,116" fill="none" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="5 3"/>
    <text x="58" y="25" font-size="7.5" fill="#059669">C_max cao, T_max ngắn</text>
    <text x="108" y="68" font-size="7.5" fill="#dc2626">Đỉnh thấp, kéo dài</text>
  </g>
  <text x="340" y="206" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Đồ thị mô phỏng minh họa phương trình F_diss(t) = F_max · [1 − exp(−(t − T_lag)^β / α)] trong tabs/tab6_prediction_be.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab6_superposition_steadystate_svg() -> str:
    """Sơ đồ nguyên lý chồng chất đa liều (Linear Superposition) tiến tới trạng thái cân bằng."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-sup" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">NGUYÊN LÝ CHỒNG CHẤT TUYẾN TÍNH ĐA LIỀU (LINEAR SUPERPOSITION)</text>
  <g transform="translate(52,38)">
    <line x1="0" y1="130" x2="365" y2="130" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-sup)"/>
    <line x1="0" y1="130" x2="0" y2="10" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-sup)"/>
    <text x="180" y="148" text-anchor="middle" font-size="8" fill="#334155">Thời gian đa liều: t = 0, τ, 2τ, 3τ, ... (N_doses)</text>
    <path d="M 0,130 C 18,75 40,78 72,108 L 155,127" fill="none" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="3 2"/>
    <path d="M 70,130 C 88,75 110,78 142,108 L 225,127" fill="none" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="3 2"/>
    <path d="M 140,130 C 158,75 180,78 212,108 L 295,127" fill="none" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="3 2"/>
    <path d="M 0,130 C 18,75 40,78 70,104 C 90,52 115,58 140,86 C 160,36 185,42 210,74 C 230,28 255,34 280,68 C 300,26 325,33 350,67" fill="none" stroke="#2563eb" stroke-width="2.4"/>
    <line x1="210" y1="30" x2="355" y2="30" stroke="#dc2626" stroke-width="1" stroke-dasharray="4 3"/>
    <line x1="210" y1="68" x2="355" y2="68" stroke="#059669" stroke-width="1" stroke-dasharray="4 3"/>
    <text x="357" y="33" font-size="7.5" fill="#dc2626">C_ss,max</text>
    <text x="357" y="71" font-size="7.5" fill="#059669">C_ss,min</text>
  </g>
  <rect x="442" y="42" width="218" height="132" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="551" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#0f172a">Công thức Chồng chất</text>
  <text x="454" y="81" font-size="8" fill="#1e40af">C_multi(t) = S_load·C_1(t)</text>
  <text x="454" y="96" font-size="8" fill="#1e40af">  + ∑ C_1(t − k·τ) · u(t − k·τ)</text>
  <text x="454" y="116" font-size="7.8" fill="#334155">• Liều nạp: S_load = D_load / D_m</text>
  <text x="454" y="132" font-size="7.8" fill="#334155">• Hệ số tích lũy R_ac =</text>
  <text x="454" y="146" font-size="7.8" fill="#065f46">  AUC_τ,ss / AUC_0-τ (liều 1)</text>
  <text x="454" y="163" font-size="7.5" fill="#64748b">Giả định: Động học tuyến tính LTI</text>
  <text x="340" y="205" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Mô phỏng minh họa cơ chế simulate_multiple_dose_superposition trong core/convolution.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab6_therapeutic_window_ptf_svg() -> str:
    """Sơ đồ Cửa sổ Trị liệu (MEC–MTC) và chỉ số dao động đỉnh–đáy %PTF ở trạng thái cân bằng."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 215" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-tw" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">CỬA SỔ TRỊ LIỆU (MEC – MTC) VÀ DAO ĐỘNG ĐỈNH–ĐÁY (%PTF) Ở TRẠNG THÁI CÂN BẰNG</text>
  <g transform="translate(52,38)">
    <rect x="0" y="34" width="320" height="66" fill="rgba(16,185,129,0.10)"/>
    <line x1="0" y1="34" x2="320" y2="34" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="5 3"/>
    <line x1="0" y1="100" x2="320" y2="100" stroke="#d97706" stroke-width="1.5" stroke-dasharray="5 3"/>
    <line x1="0" y1="128" x2="320" y2="128" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-tw)"/>
    <line x1="0" y1="128" x2="0" y2="10" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-tw)"/>
    <text x="325" y="37" font-size="8" font-weight="700" fill="#dc2626">MTC (Ngưỡng độc)</text>
    <text x="325" y="103" font-size="8" font-weight="700" fill="#d97706">MEC (Hiệu lực tối thiểu)</text>
    <path d="M 20,86 C 55,46 85,50 130,86 C 165,46 195,50 240,86 C 275,46 295,50 315,78" fill="none" stroke="#059669" stroke-width="2.4"/>
    <path d="M 20,116 C 45,16 70,22 130,116 C 155,16 180,22 240,116 C 265,16 290,22 315,96" fill="none" stroke="#94a3b8" stroke-width="1.8" stroke-dasharray="4 3"/>
    <text x="72" y="25" font-size="7.5" fill="#64748b">Dao động mạnh (vượt MTC/dưới MEC)</text>
    <text x="180" y="72" font-size="7.8" font-weight="700" fill="#065f46">ER tối ưu (nằm gọn vùng xanh)</text>
  </g>
  <rect x="448" y="42" width="212" height="126" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="554" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#0f172a">Chỉ số Mục tiêu 6.2</text>
  <text x="460" y="81" font-size="8" fill="#1e40af">%PTF = 100 · (C_ss,max − C_ss,min) / C_ss,avg</text>
  <text x="460" y="101" font-size="7.8" fill="#334155">• Giải phóng kéo dài giúp giảm %PTF</text>
  <text x="460" y="117" font-size="7.8" fill="#334155">• Tối ưu (D_m, τ) giữ trọn trong [MEC, MTC]</text>
  <text x="460" y="135" font-size="7.8" fill="#334155">• Báo cáo % Thời gian trên MEC và</text>
  <text x="460" y="150" font-size="7.8" fill="#dc2626">  cảnh báo vượt MTC ở chu kỳ cuối</text>
  <text x="340" y="200" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Đồ thị mô phỏng minh họa đánh giá khoảng trị liệu trong Nhánh 6.2 (tabs/tab6_prediction_be.py).</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab6_safe_space_limits_svg() -> str:
    """Sơ đồ thiết lập Không gian An toàn Hòa tan (Safe Space / Target +/- delta%) theo SUPAC-MR."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-ssl" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">KHÔNG GIAN AN TOÀN HÒA TAN (SAFE SPACE — TARGET ± Δ% VÀ CHÊNH LỆCH PK ≤ 20%)</text>
  <g transform="translate(46,38)">
    <line x1="0" y1="130" x2="215" y2="130" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-ssl)"/>
    <line x1="0" y1="130" x2="0" y2="8" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-ssl)"/>
    <text x="108" y="148" text-anchor="middle" font-size="8" fill="#334155">Dải Giới hạn Hòa tan (Target ± Δ%)</text>
    <polygon points="0,130 55,34 115,15 195,12 195,30 115,38 55,62 0,130" fill="rgba(37,99,235,0.16)"/>
    <path d="M 0,130 Q 55,42 115,18 L 195,14" fill="none" stroke="#059669" stroke-width="1.8" stroke-dasharray="4 2"/>
    <path d="M 0,130 Q 55,54 115,28 L 195,21" fill="none" stroke="#1e293b" stroke-width="2.2"/>
    <path d="M 0,130 Q 55,66 115,38 L 195,30" fill="none" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="4 2"/>
    <text x="115" y="12" font-size="7.5" fill="#059669">Upper (+Δ%)</text>
    <text x="115" y="54" font-size="7.5" fill="#dc2626">Lower (−Δ%)</text>
  </g>
  <line x1="280" y1="104" x2="322" y2="104" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-ssl)"/>
  <g transform="translate(348,38)">
    <line x1="0" y1="130" x2="295" y2="130" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-ssl)"/>
    <line x1="0" y1="130" x2="0" y2="8" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-ssl)"/>
    <text x="148" y="148" text-anchor="middle" font-size="8" fill="#334155">Đáp ứng C_pred(t) &amp; Kiểm tra SUPAC-MR</text>
    <path d="M 0,130 C 40,28 85,32 140,86 L 230,122" fill="none" stroke="#059669" stroke-width="1.8" stroke-dasharray="4 2"/>
    <path d="M 0,130 C 45,42 90,46 145,92 L 230,124" fill="none" stroke="#1e293b" stroke-width="2.2"/>
    <path d="M 0,130 C 50,58 95,62 150,98 L 230,126" fill="none" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="4 2"/>
    <rect x="145" y="20" width="150" height="48" rx="5" fill="#ecfdf5" stroke="#059669"/>
    <text x="220" y="37" text-anchor="middle" font-size="8" font-weight="700" fill="#065f46">|Upper − Lower| / Target ≤ 20%</text>
    <text x="220" y="54" text-anchor="middle" font-size="7.5" fill="#334155">Kiểm cho cả C_max và AUC0-t</text>
  </g>
  <text x="340" y="205" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Minh họa cơ chế _compute_tab6_safe_space: kẹp [0, 100%] và kiểm tra biên theo FDA 1997 / SUPAC-MR.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab6_domain_gating_svg() -> str:
    """Sơ đồ cổng kiểm soát điều kiện thẩm định và miền hiệu chuẩn Level A (Domain Gating) trong Tab 6."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 210" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-dg" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">CỔNG KIỂM SOÁT MIỀN HIỆU LỰC &amp; THẨM ĐỊNH KHI THIẾT LẬP SAFE SPACE (TAB 6.3)</text>
  <rect x="20" y="42" width="190" height="72" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="115" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#1e40af">Cổng 1: Thẩm định Tab 5</text>
  <text x="115" y="78" text-anchor="middle" font-size="8" fill="#334155">validation_internal_stage</text>
  <text x="115" y="94" text-anchor="middle" font-size="8" fill="#065f46">overall_pass == True?</text>
  <line x1="210" y1="78" x2="238" y2="78" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-dg)"/>

  <rect x="240" y="42" width="208" height="72" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
  <text x="344" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#854d0e">Cổng 2: Miền Dữ liệu Huấn luyện</text>
  <text x="344" y="78" text-anchor="middle" font-size="8" fill="#334155">Target ± Δ% ∈ [F_min, F_max]</text>
  <text x="344" y="94" text-anchor="middle" font-size="8" fill="#334155">và T_span nằm trong dải IVIVC</text>
  <line x1="448" y1="78" x2="476" y2="78" stroke="#475569" stroke-width="1.5" marker-end="url(#arr-dg)"/>

  <rect x="478" y="42" width="182" height="72" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.6"/>
  <text x="569" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#065f46">Cổng 3: Đánh giá Safe Space</text>
  <text x="569" y="78" text-anchor="middle" font-size="8" fill="#334155">evaluable = True &amp; validated</text>
  <text x="569" y="94" text-anchor="middle" font-size="8" fill="#065f46">→ fda_pass khi chênh ≤ 20%</text>

  <rect x="20" y="130" width="640" height="48" rx="6" fill="#fef2f2" stroke="#dc2626"/>
  <text x="340" y="149" text-anchor="middle" font-size="8.5" font-weight="700" fill="#991b1b">Cảnh báo Ngoại suy (Out-of-Domain) hoặc Chưa Thẩm định</text>
  <text x="340" y="166" text-anchor="middle" font-size="8" fill="#334155">Nếu Δ% vượt ra ngoài vùng Slow–Fast hoặc Phân hệ 5 chưa đạt, fda_pass bị khóa False để tránh kết luận sai pháp quy.</text>
  <text x="340" y="197" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Phản ánh đúng biến validated và evaluable trong tabs/tab6_prediction_be.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


# ==============================================================================
# PHÂN HỆ 7: SƠ ĐỒ TƯƠNG ĐƯƠNG SINH HỌC ẢO VBE (6 SVGs)
# ==============================================================================

def get_tab7_workflow_svg() -> str:
    """Lưu đồ kiến trúc 5 bước Phân hệ 7 (Virtual Bioequivalence - VBE)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-t7w" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">KIẾN TRÚC 5 BƯỚC PHÂN HỆ 7: MÔ PHỎNG TƯƠNG ĐƯƠNG SINH HỌC ẢO (VBE)</text>
  <rect x="14" y="42" width="118" height="72" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.4"/>
  <text x="73" y="59" text-anchor="middle" font-size="8.8" font-weight="700" fill="#1e40af">Bước 1: Hòa tan</text>
  <text x="73" y="75" text-anchor="middle" font-size="7.5" fill="#334155">Dữ liệu R &amp; T</text>
  <text x="73" y="89" text-anchor="middle" font-size="7.5" fill="#334155">f1/f2 Bootstrap 5000</text>
  <text x="73" y="103" text-anchor="middle" font-size="7.5" fill="#334155">Khớp 6 mô hình</text>
  <line x1="132" y1="78" x2="147" y2="78" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-t7w)"/>

  <rect x="149" y="42" width="120" height="72" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.4"/>
  <text x="209" y="59" text-anchor="middle" font-size="8.8" font-weight="700" fill="#854d0e">Bước 2: Thiết kế</text>
  <text x="209" y="75" text-anchor="middle" font-size="7.5" fill="#334155">Cỡ mẫu TOST N</text>
  <text x="209" y="89" text-anchor="middle" font-size="7.5" fill="#334155">2x2 / Parallel / Rep</text>
  <text x="209" y="103" text-anchor="middle" font-size="7.5" fill="#334155">Tách 3 nguồn CV</text>
  <line x1="269" y1="78" x2="284" y2="78" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-t7w)"/>

  <rect x="286" y="42" width="120" height="72" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.4"/>
  <text x="346" y="59" text-anchor="middle" font-size="8.8" font-weight="700" fill="#5b21b6">Bước 3: Quần thể</text>
  <text x="346" y="75" text-anchor="middle" font-size="7.5" fill="#334155">Monte Carlo N×Trials</text>
  <text x="346" y="89" text-anchor="middle" font-size="7.5" fill="#334155">IVIVC + UIR đã khóa</text>
  <text x="346" y="103" text-anchor="middle" font-size="7.5" fill="#334155">C(t) từng cá thể ảo</text>
  <line x1="406" y1="78" x2="421" y2="78" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-t7w)"/>

  <rect x="423" y="42" width="118" height="72" rx="6" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.4"/>
  <text x="482" y="59" text-anchor="middle" font-size="8.8" font-weight="700" fill="#166534">Bước 4: NCA</text>
  <text x="482" y="75" text-anchor="middle" font-size="7.5" fill="#334155">Linear-Up/Log-Down</text>
  <text x="482" y="89" text-anchor="middle" font-size="7.5" fill="#334155">Smart λ_z, LLOQ</text>
  <text x="482" y="103" text-anchor="middle" font-size="7.5" fill="#334155">C_max, T_max, AUC</text>
  <line x1="541" y1="78" x2="556" y2="78" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-t7w)"/>

  <rect x="558" y="42" width="108" height="72" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.6"/>
  <text x="612" y="59" text-anchor="middle" font-size="8.8" font-weight="700" fill="#065f46">Bước 5: Thống kê</text>
  <text x="612" y="75" text-anchor="middle" font-size="7.5" fill="#334155">TOST / RSABE / NTI</text>
  <text x="612" y="89" text-anchor="middle" font-size="7.5" fill="#334155">ANOVA, T_max, Out</text>
  <text x="612" y="103" text-anchor="middle" font-size="7.5" fill="#065f46">P(BE) Đa Trial</text>

  <rect x="34" y="132" width="612" height="54" rx="6" fill="#f8fafc" stroke="#94a3b8" stroke-dasharray="4 3"/>
  <text x="340" y="150" text-anchor="middle" font-size="8.8" font-weight="700" fill="#0f172a">Nguyên tắc Bất biến Mô hình (No Refitting Rule)</text>
  <text x="340" y="167" text-anchor="middle" font-size="8" fill="#334155">Phân hệ 7 giữ cố định UIR (P1) và Level A IVIVC (P4); chỉ truyền biến thiên hòa tan R/T và biến thiên sinh học lâm sàng.</text>
  <text x="340" y="204" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Phản ánh đường ống run_full_vbe_pipeline trong core/vbe_engine.py và tabs/tab7_virtual_be.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab7_f2_bootstrap_decision_svg() -> str:
    """Sơ đồ cây quyết định đánh giá tương đồng hòa tan f1/f2 và Bootstrap n=5000 (EMA Q&A 3.11 / FDA)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-f2b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">QUY TRÌNH QUYẾT ĐỊNH TƯƠNG ĐỒNG HÒA TAN f1/f2 VÀ BOOTSTRAP (EMA / FDA)</text>
  <rect x="20" y="38" width="150" height="58" rx="6" fill="#eff6ff" stroke="#2563eb"/>
  <text x="95" y="56" text-anchor="middle" font-size="8.5" font-weight="700" fill="#1e40af">1. Kiểm tra Nhanh</text>
  <text x="95" y="72" text-anchor="middle" font-size="7.5" fill="#334155">R &amp; T ≥ 85% tại ≤ 15 phút?</text>
  <text x="95" y="86" text-anchor="middle" font-size="7.5" fill="#059669">→ Rất nhanh (Không cần f2)</text>
  <line x1="170" y1="67" x2="192" y2="67" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-f2b)"/>

  <rect x="194" y="38" width="224" height="58" rx="6" fill="#fefce8" stroke="#ca8a04"/>
  <text x="306" y="56" text-anchor="middle" font-size="8.5" font-weight="700" fill="#854d0e">2. Điều kiện Áp dụng f2 Chuẩn</text>
  <text x="306" y="72" text-anchor="middle" font-size="7.5" fill="#334155">CV ≤ 20% (điểm đầu), ≤ 10% (sau)</text>
  <text x="306" y="86" text-anchor="middle" font-size="7.5" fill="#334155">≥ 3 điểm; cắt đến điểm đầu tiên &gt; 85%</text>
  <line x1="418" y1="67" x2="440" y2="67" stroke="#475569" stroke-width="1.4" marker-end="url(#arr-f2b)"/>

  <rect x="442" y="38" width="218" height="58" rx="6" fill="#ecfdf5" stroke="#059669"/>
  <text x="551" y="56" text-anchor="middle" font-size="8.5" font-weight="700" fill="#065f46">3a. Nếu Đạt Điều kiện f2</text>
  <text x="551" y="72" text-anchor="middle" font-size="7.5" fill="#334155">f2 ≥ 50 (và f1 ≤ 15%)</text>
  <text x="551" y="86" text-anchor="middle" font-size="7.5" fill="#065f46">→ Tương đồng (Similar)</text>

  <line x1="306" y1="96" x2="306" y2="118" stroke="#dc2626" stroke-width="1.4" marker-end="url(#arr-f2b)"/>
  <rect x="90" y="120" width="500" height="62" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
  <text x="340" y="139" text-anchor="middle" font-size="9" font-weight="700" fill="#5b21b6">3b. Khi CV Vượt Ngưỡng → Kích hoạt Bootstrap f2 (n_boot = 5000)</text>
  <text x="340" y="156" text-anchor="middle" font-size="8" fill="#334155">Lấy mẫu lại (bình phương/từng viên nếu có dữ liệu cá thể) 5000 lần; tính Cận dưới 90% CI (bách phân vị 5%)</text>
  <text x="340" y="171" text-anchor="middle" font-size="7.8" fill="#065f46">Nếu Lower 90% CI của f2_boot ≥ 50 → Tương đồng theo EMA Q&amp;A 3.11</text>
  <text x="340" y="204" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Khớp đúng logic evaluate_regulatory_f1_f2 trong core/vbe_engine.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab7_variance_segregation_svg() -> str:
    """Sơ đồ phân tách 3 nguồn biến thiên độc lập trong mô phỏng Monte Carlo VBE."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 220" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <defs>
    <marker id="arr-vs" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">PHÂN TÁCH 3 NGUỒN BIẾN THIÊN ĐỘC LẬP TRONG MÔ PHỎNG VBE (VARIANCE SEGREGATION)</text>
  <rect x="20" y="38" width="210" height="44" rx="6" fill="#eff6ff" stroke="#2563eb"/>
  <text x="125" y="55" text-anchor="middle" font-size="8.5" font-weight="700" fill="#1e40af">1. Biến thiên Hòa tan (In Vitro)</text>
  <text x="125" y="71" text-anchor="middle" font-size="7.5" fill="#334155">CV_diss × diss_cv_multiplier → IVIVC</text>

  <rect x="20" y="90" width="210" height="48" rx="6" fill="#fefce8" stroke="#ca8a04"/>
  <text x="125" y="107" text-anchor="middle" font-size="8.5" font-weight="700" fill="#854d0e">2. Nội cá thể Hệ thống (WSV_sys)</text>
  <text x="125" y="122" text-anchor="middle" font-size="7.5" fill="#334155">CV_intra tổng (tùy chọn khấu trừ hòa tan)</text>

  <rect x="20" y="146" width="210" height="44" rx="6" fill="#f5f3ff" stroke="#7c3aed"/>
  <text x="125" y="163" text-anchor="middle" font-size="8.5" font-weight="700" fill="#5b21b6">3. Liên cá thể &amp; Sai số Đo (BSV)</text>
  <text x="125" y="179" text-anchor="middle" font-size="7.5" fill="#334155">CV_inter (CL, Vd cá thể) + Residual CV</text>

  <line x1="230" y1="60" x2="310" y2="108" stroke="#2563eb" stroke-width="1.5" marker-end="url(#arr-vs)"/>
  <line x1="230" y1="114" x2="310" y2="114" stroke="#ca8a04" stroke-width="1.5" marker-end="url(#arr-vs)"/>
  <line x1="230" y1="168" x2="310" y2="120" stroke="#7c3aed" stroke-width="1.5" marker-end="url(#arr-vs)"/>

  <rect x="312" y="54" width="348" height="122" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.6"/>
  <text x="486" y="75" text-anchor="middle" font-size="9.5" font-weight="700" fill="#065f46">Tổng hợp Nồng độ Cá thể Ảo C_ij(t)</text>
  <text x="326" y="96" font-size="8" fill="#334155">• Nếu tách biến thiên tách biệt (deduct_diss_var = True):</text>
  <text x="326" y="112" font-size="8" fill="#1e40af">  σ²_intra,sys = max(0, σ²_intra,tot − σ²_PK,from_diss)</text>
  <text x="326" y="130" font-size="7.8" fill="#334155">  Tránh tính trùng lặp hai lần biến thiên hòa tan!</text>
  <text x="326" y="148" font-size="7.8" fill="#334155">• Hỗ trợ nhập riêng CV_intra cho R (CV_WR) và T (CV_WT)</text>
  <text x="326" y="164" font-size="7.8" fill="#065f46">  để mô phỏng thuốc biến thiên cao / hệ số lặp lại.</text>
  <text x="340" y="207" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Cơ chế phân tầng phương sai trong Bước 2.3 và Bước 3 của Phân hệ 7.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab7_crossover_vs_replicate_svg() -> str:
    """Sơ đồ so sánh 4 thiết kế nghiên cứu lâm sàng (2x2, Parallel, 3-Period & 4-Period Replicate)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">SO SÁNH 4 THIẾT KẾ NGHIÊN CỨU TƯƠNG ĐƯƠNG SINH HỌC TRONG PHÂN HỆ 7</text>
  <rect x="16" y="38" width="154" height="145" rx="6" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
  <text x="93" y="57" text-anchor="middle" font-size="9.2" font-weight="700" fill="#1e40af">1. Chéo 2×2 Chuẩn</text>
  <text x="93" y="76" text-anchor="middle" font-size="8" fill="#334155">Trình tự: RT | TR</text>
  <text x="93" y="94" text-anchor="middle" font-size="7.8" fill="#334155">2 giai đoạn, 1 lần R/T</text>
  <text x="93" y="114" text-anchor="middle" font-size="7.8" fill="#334155">Loại bỏ BSV (chính mỗi</text>
  <text x="93" y="128" text-anchor="middle" font-size="7.8" fill="#334155">người làm chứng cho mình)</text>
  <text x="93" y="160" text-anchor="middle" font-size="7.8" font-weight="700" fill="#1d4ed8">Không đo được CV_WR</text>

  <rect x="180" y="38" width="154" height="145" rx="6" fill="#fefce8" stroke="#ca8a04" stroke-width="1.5"/>
  <text x="257" y="57" text-anchor="middle" font-size="9.2" font-weight="700" fill="#854d0e">2. Song song (Parallel)</text>
  <text x="257" y="76" text-anchor="middle" font-size="8" fill="#334155">Nhóm R | Nhóm T</text>
  <text x="257" y="94" text-anchor="middle" font-size="7.8" fill="#334155">1 giai đoạn, không washout</text>
  <text x="257" y="114" text-anchor="middle" font-size="7.8" fill="#334155">Chứa cả BSV + WSV →</text>
  <text x="257" y="128" text-anchor="middle" font-size="7.8" fill="#334155">cỡ mẫu N cần rất lớn</text>
  <text x="257" y="160" text-anchor="middle" font-size="7.8" font-weight="700" fill="#92400e">Dùng khi T1/2 rất dài</text>

  <rect x="344" y="38" width="158" height="145" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
  <text x="423" y="57" text-anchor="middle" font-size="9.2" font-weight="700" fill="#5b21b6">3. Lặp 1 phần (3-Period)</text>
  <text x="423" y="76" text-anchor="middle" font-size="8" fill="#334155">RTR | RRT | TRR</text>
  <text x="423" y="94" text-anchor="middle" font-size="7.8" fill="#334155">Lặp R 2 lần, T 1 lần</text>
  <text x="423" y="114" text-anchor="middle" font-size="7.8" fill="#334155">Ước lượng trực tiếp s_WR</text>
  <text x="423" y="128" text-anchor="middle" font-size="7.8" fill="#334155">cho thuốc biến thiên cao</text>
  <text x="423" y="160" text-anchor="middle" font-size="7.8" font-weight="700" fill="#6d28d9">Hỗ trợ RSABE / ABEL</text>

  <rect x="512" y="38" width="152" height="145" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="588" y="57" text-anchor="middle" font-size="9.2" font-weight="700" fill="#065f46">4. Lặp Toàn phần (4-P)</text>
  <text x="588" y="76" text-anchor="middle" font-size="8" fill="#334155">TRTR | RTRT</text>
  <text x="588" y="94" text-anchor="middle" font-size="7.8" fill="#334155">Lặp cả R (2x) và T (2x)</text>
  <text x="588" y="114" text-anchor="middle" font-size="7.8" fill="#334155">Tách cả s_WR và s_WT,</text>
  <text x="588" y="128" text-anchor="middle" font-size="7.8" fill="#334155">kiểm tỷ lệ biến thiên NTI</text>
  <text x="588" y="160" text-anchor="middle" font-size="7.8" font-weight="700" fill="#059669">Bắt buộc NTI (FDA)</text>
  <text x="340" y="203" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Các tùy chọn thiết kế từ STUDY_DESIGN_OPTIONS và tỉ lệ phân bổ nhóm trong tabs/tab7_virtual_be.py.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab7_tost_abe_rsabe_nti_svg() -> str:
    """Sơ đồ so sánh tiêu chuẩn BE: ABE Chuẩn, EMA ABEL, US FDA RSABE (HVD) và NTI."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 222" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">SO SÁNH TIÊU CHUẨN TƯƠNG ĐƯƠNG SINH HỌC (ABE, ABEL, RSABE, NTI)</text>
  <line x1="160" y1="36" x2="160" y2="180" stroke="#94a3b8" stroke-dasharray="3 2"/>
  <line x1="390" y1="36" x2="390" y2="180" stroke="#475569" stroke-width="1.2" stroke-dasharray="3 2"/>
  <line x1="620" y1="36" x2="620" y2="180" stroke="#94a3b8" stroke-dasharray="3 2"/>
  <text x="160" y="192" text-anchor="middle" font-size="7.5" fill="#475569">69.84%</text>
  <text x="235" y="192" text-anchor="middle" font-size="7.5" fill="#475569">80%</text>
  <text x="315" y="192" text-anchor="middle" font-size="7.5" fill="#475569">90%</text>
  <text x="390" y="192" text-anchor="middle" font-size="8" font-weight="700" fill="#0f172a">100%</text>
  <text x="465" y="192" text-anchor="middle" font-size="7.5" fill="#475569">111.11%</text>
  <text x="545" y="192" text-anchor="middle" font-size="7.5" fill="#475569">125%</text>
  <text x="620" y="192" text-anchor="middle" font-size="7.5" fill="#475569">143.19%</text>

  <text x="22" y="59" font-size="8.5" font-weight="700" fill="#1e40af">1. ABE Chuẩn</text>
  <rect x="235" y="45" width="310" height="22" rx="4" fill="#dbeafe" stroke="#2563eb"/>
  <text x="390" y="60" text-anchor="middle" font-size="8" font-weight="700" fill="#1e40af">90% CI ∈ [80.00%, 125.00%]</text>

  <text x="22" y="95" font-size="8.5" font-weight="700" fill="#065f46">2. EMA ABEL</text>
  <rect x="160" y="81" width="460" height="22" rx="4" fill="#dcfce7" stroke="#059669"/>
  <text x="390" y="96" text-anchor="middle" font-size="7.8" font-weight="700" fill="#065f46">Mở rộng theo s_WR (max [69.84, 143.19%]) &amp; GMR ∈ [80,125%]</text>

  <text x="22" y="131" font-size="8.5" font-weight="700" fill="#5b21b6">3. FDA RSABE</text>
  <rect x="210" y="117" width="360" height="22" rx="4" fill="#ede9fe" stroke="#7c3aed"/>
  <text x="390" y="132" text-anchor="middle" font-size="7.8" font-weight="700" fill="#5b21b6">s_WR ≥ 0.294: Bound bậc 2 ≤ 0 và GMR ∈ [80, 125%]</text>

  <text x="22" y="167" font-size="8.5" font-weight="700" fill="#991b1b">4. Thuốc NTI</text>
  <rect x="315" y="153" width="150" height="22" rx="4" fill="#fee2e2" stroke="#dc2626"/>
  <text x="390" y="168" text-anchor="middle" font-size="7.8" font-weight="700" fill="#991b1b">Thu hẹp [90.00, 111.11%]</text>

  <text x="340" y="211" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Minh họa ngưỡng khoảng tin cậy 90% cho ABE chuẩn, HVD (CV_WR &gt; 30%) và thuốc khoảng trị liệu hẹp NTI.</text>
</svg>
</div>
"""
    return _compact_svg(svg)


def get_tab7_trial1_vs_multitrial_pbe_svg() -> str:
    """Sơ đồ phân biệt báo cáo chi tiết Trial 1 và xác suất đạt BE đa thử nghiệm P(BE)."""
    svg = """
<div style="margin:0.4rem 0;">
<svg viewBox="0 0 680 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,-apple-system,sans-serif;">
  <text x="340" y="20" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">PHÂN BIỆT BÁO CÁO ĐƠN LẺ (TRIAL 1) VÀ ĐÁNH GIÁ RỦI RO ĐA THỬ NGHIỆM (P(BE))</text>
  <rect x="20" y="38" width="308" height="145" rx="6" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.6"/>
  <text x="174" y="57" text-anchor="middle" font-size="9.5" font-weight="700" fill="#5b21b6">PHẦN II: BÁO CÁO RIÊNG TRIAL 1</text>
  <text x="34" y="77" font-size="8" fill="#334155">• Đóng vai trò 1 nghiên cứu BE thực nghiệm đơn lẻ</text>
  <text x="34" y="94" font-size="8" fill="#334155">• Kết quả TOST 90% CI từng chỉ tiêu PK (C_max, AUC)</text>
  <text x="34" y="111" font-size="8" fill="#334155">• Bảng ANOVA (Sequence, Period, Treatment, Residual)</text>
  <text x="34" y="128" font-size="8" fill="#334155">• Lực thống kê hậu nghiệm Phillips (1990)</text>
  <text x="34" y="145" font-size="8" fill="#334155">• Kiểm định Wilcoxon &amp; Hodges–Lehmann cho T_max</text>
  <text x="34" y="162" font-size="8" fill="#334155">• Chẩn đoán Outliers (Studentized |r| &gt; 3, Tukey IQR)</text>

  <rect x="352" y="38" width="308" height="145" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.6"/>
  <text x="506" y="57" text-anchor="middle" font-size="9.5" font-weight="700" fill="#065f46">PHẦN I &amp; III: THỐNG KÊ ĐA TRIAL (MONTE CARLO)</text>
  <text x="366" y="77" font-size="8" fill="#334155">• Chạy lặp lại N_trials độc lập (ví dụ 20–200 trials)</text>
  <text x="366" y="94" font-size="8" fill="#334155">• Xác suất P(BE) = Số Trial Đạt Đồng thời / Tổng Trial</text>
  <text x="366" y="111" font-size="8" fill="#334155">• Khoảng tin cậy Wilson 95% &amp; Sai số Monte Carlo (MCSE)</text>
  <text x="366" y="128" font-size="8" fill="#334155">• Forest Plot GMR &amp; 90% CI qua từng Trial #1 → #N</text>
  <text x="366" y="145" font-size="8" fill="#334155">• Đánh giá Cận dưới 95% CI của P(BE) vs Power mục tiêu</text>
  <text x="366" y="162" font-size="8" fill="#334155">• Lưới độ nhạy 6 kịch bản (Phần III, 5 Trials/kịch bản)</text>
  <text x="340" y="203" text-anchor="middle" font-size="7.5" font-style="italic" fill="#64748b">Phân tách rạch ròi kết luận thống kê một nghiên cứu (Trial 1) và xác suất thành công phát triển (P(BE)).</text>
</svg>
</div>
"""
    return _compact_svg(svg)







