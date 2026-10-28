"""
Tiện ích chuẩn hóa bố cục Đồ thị Plotly (Plotly Layout Standardizer).
Đảm bảo không bao giờ xảy ra hiện tượng chữ đè lên nhau, chú giải (legend) đè lên tiêu đề phụ (subplot title)
hoặc phông chữ quá to khi hiển thị trong chế độ chia cột.
"""

import plotly.graph_objects as go


def style_plotly_figure(
    fig: go.Figure,
    height: int = 420,
    show_legend: bool = True,
    legend_y: float = -0.18,
    top_margin: int = 38,
    bottom_margin: int = 68,
) -> go.Figure:
    """
    Áp dụng quy chuẩn hiển thị rõ ràng, gọn gàng cho mọi đồ thị Plotly:
    - Cỡ chữ tiêu đề subplot: 12px, đậm vừa phải, không tràn sang ô bên cạnh
    - Chú giải (Legend) đặt nằm ngang bên dưới đồ thị (y = -0.18) để tuyệt đối không đè lên tiêu đề subplot
    - Cỡ chữ trục tọa độ: 11.5px, vạch chia (tick): 10.5px.
    """
    fig.update_layout(
        height=height,
        font=dict(family="Segoe UI, Roboto, Arial, sans-serif", size=11.5, color="#1e293b"),
        margin=dict(l=48, r=20, t=top_margin, b=bottom_margin if show_legend else 42),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=legend_y,
            xanchor="center",
            x=0.5,
            font=dict(size=11, color="#334155"),
            bgcolor="rgba(255,255,255,0.85)",
        ),
        template="plotly_white",
    )

    # Thu gọn cỡ chữ của tất cả tiêu đề phụ (subplot_titles) và chú thích (annotations)
    fig.for_each_annotation(
        lambda a: a.update(
            font=dict(family="Segoe UI, Roboto, Arial, sans-serif", size=12, color="#1e3a8a"),
        )
    )

    fig.update_xaxes(
        title_font=dict(size=11.5, color="#334155"),
        tickfont=dict(size=10.5, color="#475569"),
        automargin=True,
    )
    fig.update_yaxes(
        title_font=dict(size=11.5, color="#334155"),
        tickfont=dict(size=10.5, color="#475569"),
        automargin=True,
    )
    return fig
