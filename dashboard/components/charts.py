import plotly.graph_objects as go
import plotly.io as pio


PALETTE = [
    "#7196BA",  # Dusty blue
    "#E5A878",  # Peach
    "#82B5A5",  # Sage green
    "#B2A0CC",  # Lavender
    "#D68E8E",  # Muted rose
    "#DCC477",  # Mustard
    "#79B9C6",  # Soft teal
    "#A8A9B4",  # Slate grey
]

BACKGROUND = "#F7F5F0"
CHART_BACKGROUND = "#FFFFFF"
TEXT_COLOR = "#30343B"
GRID_COLOR = "#E5E1DA"


pio.templates["market_intelligence"] = go.layout.Template(
    layout=go.Layout(
        colorway=PALETTE,
        paper_bgcolor=CHART_BACKGROUND,
        plot_bgcolor=CHART_BACKGROUND,
        font=dict(
            family="Arial",
            size=12,
            color=TEXT_COLOR,
        ),
        title=dict(
            font=dict(size=17),
            x=0.02,
            xanchor="left",
        ),
        xaxis=dict(
            gridcolor=GRID_COLOR,
            zeroline=False,
            showline=False,
        ),
        yaxis=dict(
            gridcolor=GRID_COLOR,
            zeroline=False,
            showline=False,
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            font_color=TEXT_COLOR,
        ),
    )
)


def style_chart(fig, height=350):
    """Apply consistent formatting to Plotly charts."""

    fig.update_layout(
        template="market_intelligence",
        height=height,
        margin=dict(
            l=65,
            r=35,
            t=60,
            b=65,
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.20,
            xanchor="center",
            x=0.5,
        ),
        hovermode="closest",
    )

    fig.update_xaxes(
        automargin=True,
        title_standoff=12,
    )

    fig.update_yaxes(
        automargin=True,
        title_standoff=12,
    )

    return fig