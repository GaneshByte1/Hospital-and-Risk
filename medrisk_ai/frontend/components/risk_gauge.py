"""
MedRisk AI — Risk Gauge Component
Plotly gauge chart for risk score visualization.
"""
import plotly.graph_objects as go


def create_risk_gauge(risk_score: float, risk_category: str = "", height: int = 250):
    """
    Create a Plotly gauge chart for risk score.
    
    Args:
        risk_score: Float 0.0—1.0
        risk_category: Category label
        height: Chart height in pixels
    """
    # Color based on score
    if risk_score < 0.35:
        bar_color = "#4CAF50"  # Green
    elif risk_score < 0.65:
        bar_color = "#FF9800"  # Orange
    elif risk_score < 0.85:
        bar_color = "#F44336"  # Red
    else:
        bar_color = "#B71C1C"  # Dark Red

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=risk_score * 100,
        number={"suffix": "%", "font": {"size": 28, "color": "#ffffff"}},
        title={"text": f"Risk: {risk_category}", "font": {"size": 16, "color": "#b0bec5"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#37474f",
                     "tickfont": {"color": "#78909c"}},
            "bar": {"color": bar_color, "thickness": 0.75},
            "bgcolor": "#263238",
            "borderwidth": 2,
            "bordercolor": "#37474f",
            "steps": [
                {"range": [0, 35], "color": "rgba(76, 175, 80, 0.15)"},
                {"range": [35, 65], "color": "rgba(255, 152, 0, 0.15)"},
                {"range": [65, 85], "color": "rgba(244, 67, 54, 0.15)"},
                {"range": [85, 100], "color": "rgba(183, 28, 28, 0.2)"},
            ],
            "threshold": {
                "line": {"color": "#ffffff", "width": 3},
                "thickness": 0.8,
                "value": risk_score * 100,
            },
        },
    ))

    fig.update_layout(
        height=height,
        margin=dict(t=40, b=10, l=30, r=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#ffffff"},
    )

    return fig


def create_risk_badge_html(risk_score: float, risk_category: str) -> str:
    """Create an HTML badge for risk category."""
    colors = {
        "Low": ("#4CAF50", "#E8F5E9"),
        "Medium": ("#FF9800", "#FFF3E0"),
        "High": ("#F44336", "#FFEBEE"),
        "Critical": ("#B71C1C", "#FFCDD2"),
    }
    bg, text_bg = colors.get(risk_category, ("#9E9E9E", "#F5F5F5"))

    return f"""
    <div style="display: inline-block; padding: 4px 12px; border-radius: 20px; 
                background: {bg}; color: white; font-weight: 600; font-size: 13px;
                letter-spacing: 0.5px;">
        {risk_category} — {risk_score:.0%}
    </div>
    """


def create_mini_risk_bar(risk_score: float) -> str:
    """Create a small inline risk bar using HTML."""
    pct = risk_score * 100
    if risk_score < 0.35:
        color = "#4CAF50"
    elif risk_score < 0.65:
        color = "#FF9800"
    elif risk_score < 0.85:
        color = "#F44336"
    else:
        color = "#B71C1C"

    return f"""
    <div style="display: flex; align-items: center; gap: 8px;">
        <div style="flex: 1; height: 8px; background: #263238; border-radius: 4px; overflow: hidden;">
            <div style="width: {pct}%; height: 100%; background: {color}; border-radius: 4px; 
                        transition: width 0.5s ease;"></div>
        </div>
        <span style="color: {color}; font-weight: 600; font-size: 13px; min-width: 45px;">{pct:.0f}%</span>
    </div>
    """
