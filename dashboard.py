"""
Market Analysis dashboard: a Plotly Dash rebuild of "Sales Dashboard.pbix".

The whole dashboard lives in this one file, read top to bottom:
  1. Load the data            (like Power BI's "Get data")
  2. Add calculated columns   (like Power BI measures)
  3. Build each chart         (one small function per visual)
  4. Lay out the page         (like dragging visuals onto the canvas)
  5. Wire up the filters      (like slicers: a "callback" redraws charts)

Run it:   py dashboard.py      then open http://127.0.0.1:8050 in a browser.
Stop it:  press Ctrl+C in the terminal.

Power BI page it copies (1600 x 900):
  - "Market Analysis" title, Year slicer, Month slicer
  - Card: Total Sales
  - Map: Total Sales by Region
  - Line: Total Sales by Year, one line per Product Category
  - Column: Profit Percentage by Product Category
  - Scatter: Total Sales vs Total Profit per Product Category, coloured by Year
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

# ---------------------------------------------------------------------------
# 1. LOAD THE DATA
# ---------------------------------------------------------------------------
# Path(__file__).parent is "the folder this script is in", so the dashboard
# finds the CSV no matter which folder you run it from.
HERE = Path(__file__).parent
df = pd.read_csv(HERE / "Product_Sales_Dataset.csv")

# ---------------------------------------------------------------------------
# 2. CALCULATED COLUMNS (the Power BI measures)
# ---------------------------------------------------------------------------
# Each row is one order line, so sales = price x quantity.
df["Total Sales"] = df["Selling_Price"] * df["Quantity"]
df["Total Profit"] = (df["Selling_Price"] - df["Cost_Price"]) * df["Quantity"]

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# ---------------------------------------------------------------------------
# COLOURS AND STYLE
# ---------------------------------------------------------------------------
# One fixed colour per category, so "Electronics" is always blue even when a
# filter hides the other categories (colour follows the thing, not its rank).
CATEGORY_COLOURS = {
    "Electronics": "#257de0",   # blue
    "Accessories": "#f47230",   # orange
    "Wearables":   "#00b894",   # aqua
    "Office":      "#f2a600",   # yellow
}
YEAR_COLOURS = {"2021": "#257de0", "2022": "#f47230",
                "2023": "#00b894", "2024": "#6a4ce2"}

INK = "#191919"        # main text
INK_SOFT = "#666666"   # axis labels, subtitles
GRID = "#e7e7e7"       # light grid lines
PAGE = "#f9f9f9"       # page background
CARD = "#ffffff"       # card / chart background
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'


def style_figure(fig, title):
    """Give every chart the same clean look (like a Power BI theme file)."""
    fig.update_layout(
        title={"text": title, "x": 0.02, "font": {"size": 15, "color": INK}},
        font={"family": FONT, "color": INK_SOFT, "size": 12},
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        margin={"l": 50, "r": 20, "t": 50, "b": 40},
        legend={"orientation": "h", "y": -0.2, "title": None},
        hoverlabel={"font_family": FONT},
    )
    fig.update_xaxes(showgrid=False, linecolor="#c2c2c2")
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def money(x):
    """Format a number like Power BI does on cards: 7.53M, 412.6K."""
    if abs(x) >= 1_000_000:
        return f"{x / 1_000_000:,.2f}M"
    if abs(x) >= 1_000:
        return f"{x / 1_000:,.1f}K"
    return f"{x:,.0f}"


# ---------------------------------------------------------------------------
# 3. ONE FUNCTION PER VISUAL
# ---------------------------------------------------------------------------
# Each function takes the *filtered* data and returns a Plotly figure.

def region_map(data):
    """Power BI 'Map' of Total Sales by Region.

    The regions are just North/South/East/West/Central (no country), so a real
    map can't place them. Instead we put a bubble for each region on a compass:
    North at the top, West on the left, and so on. Bubble size = Total Sales.
    """
    compass = {"North": (1, 2), "West": (0, 1), "Central": (1, 1),
               "East": (2, 1), "South": (1, 0)}
    sales = data.groupby("Region", as_index=False)["Total Sales"].sum()
    sales["x"] = sales["Region"].map(lambda r: compass[r][0])
    sales["y"] = sales["Region"].map(lambda r: compass[r][1])
    sales["label"] = sales["Region"] + "<br>" + sales["Total Sales"].map(money)

    fig = go.Figure(go.Scatter(
        x=sales["x"], y=sales["y"], mode="markers+text",
        text=sales["label"], textposition="middle center",
        textfont={"color": "#ffffff", "size": 13},
        marker={
            "size": sales["Total Sales"],
            # sizeref scales the biggest bubble to about 110 pixels across
            "sizeref": 2.0 * sales["Total Sales"].max() / 110 ** 2 if len(sales) else 1,
            "sizemode": "area",
            "color": "#257de0",
            "line": {"color": CARD, "width": 2},
        },
        customdata=sales["Total Sales"],
        hovertemplate="%{text}<extra></extra>",
    ))
    style_figure(fig, "Total Sales by Region")
    fig.update_xaxes(visible=False, range=[-0.7, 2.7])
    fig.update_yaxes(visible=False, range=[-0.7, 2.7])
    return fig


def sales_by_year(data):
    """Power BI 'Line chart': Total Sales by Order Year, a line per category."""
    yearly = (data.groupby(["Order_Year", "Product_Category"], as_index=False)
                  ["Total Sales"].sum())
    fig = px.line(yearly, x="Order_Year", y="Total Sales",
                  color="Product_Category", markers=True,
                  color_discrete_map=CATEGORY_COLOURS)
    fig.update_traces(line={"width": 2}, marker={"size": 8})
    fig.update_xaxes(dtick=1, title=None)   # one tick per year, no 2021.5
    fig.update_yaxes(title=None)
    return style_figure(fig, "Total Sales by Year and Category")


def profit_percentage(data):
    """Power BI 'Column chart': Profit Percentage by Product Category.

    Profit % = total profit / total sales, worked out per category.
    (Adding up row percentages would give the wrong answer.)
    """
    cat = data.groupby("Product_Category", as_index=False)[
        ["Total Sales", "Total Profit"]].sum()
    cat["Profit %"] = cat["Total Profit"] / cat["Total Sales"] * 100
    cat = cat.sort_values("Profit %", ascending=False)
    fig = px.bar(cat, x="Product_Category", y="Profit %", text="Profit %",
                 color="Product_Category", color_discrete_map=CATEGORY_COLOURS)
    fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside",
                      marker_cornerradius=4, showlegend=False,
                      hovertemplate="%{x}: %{y:.1f}%<extra></extra>")
    fig.update_xaxes(title=None)
    fig.update_yaxes(title=None, ticksuffix="%")
    return style_figure(fig, "Profit Percentage by Category")


def sales_vs_profit(data):
    """Power BI 'Scatter chart': each dot is one category in one year.

    X = Total Sales, Y = Total Profit, colour (and shape) = Order Year.
    Hover a dot to see the category and the sum of Selling Price (the
    Power BI tooltip field).
    """
    dots = data.groupby(["Product_Category", "Order_Year"], as_index=False)[
        ["Total Sales", "Total Profit", "Selling_Price"]].sum()
    dots["Year"] = dots["Order_Year"].astype(str)
    fig = px.scatter(dots, x="Total Sales", y="Total Profit",
                     color="Year", symbol="Year",   # shape helps colour-blind readers
                     color_discrete_map=YEAR_COLOURS,
                     hover_name="Product_Category",
                     hover_data={"Selling_Price": ":,.0f", "Year": True,
                                 "Total Sales": ":,.0f", "Total Profit": ":,.0f"})
    fig.update_traces(marker={"size": 11, "line": {"color": CARD, "width": 2}})
    return style_figure(fig, "Total Sales vs Total Profit")


# ---------------------------------------------------------------------------
# 4. PAGE LAYOUT
# ---------------------------------------------------------------------------
# html.Div is a box. dcc.Graph holds a chart. dcc.Dropdown is a slicer.
# The "id" on each piece is how the callback below finds it.

BOX = {"background": CARD, "borderRadius": "8px", "padding": "8px",
       "boxShadow": "0 0 0 1px rgba(11,11,11,0.10)"}

app = Dash(__name__, title="Market Analysis")

app.layout = html.Div(
    style={"background": PAGE, "fontFamily": FONT, "color": INK,
           "padding": "16px", "minHeight": "100vh"},
    children=[
        html.H1("Market Analysis", style={"margin": "0 0 12px", "fontSize": "28px"}),

        # --- Slicers in one row along the top --------------------------------
        html.Div(
            style={"display": "flex", "gap": "16px", "flexWrap": "wrap",
                   "marginBottom": "16px"},
            children=[
                html.Div(style={"minWidth": "220px", "flex": "1"}, children=[
                    html.Label("Order Year", style={"color": INK_SOFT}),
                    dcc.Dropdown(id="year",
                                 options=sorted(df["Order_Year"].unique()),
                                 multi=True, placeholder="All years"),
                ]),
                html.Div(style={"minWidth": "220px", "flex": "2"}, children=[
                    html.Label("Order Month", style={"color": INK_SOFT}),
                    dcc.Dropdown(id="month",
                                 options=[{"label": MONTH_NAMES[m - 1], "value": m}
                                          for m in range(1, 13)],
                                 multi=True, placeholder="All months"),
                ]),
            ],
        ),

        # --- Grid of card + charts -------------------------------------------
        # CSS grid: auto-fit makes the boxes wrap onto new rows on small screens.
        html.Div(
            style={"display": "grid", "gap": "16px",
                   "gridTemplateColumns": "repeat(auto-fit, minmax(380px, 1fr))"},
            children=[
                html.Div(style={**BOX, "padding": "24px"}, children=[
                    html.Div("Total Sales", style={"color": INK_SOFT}),
                    html.Div(id="total-sales",
                             style={"fontSize": "48px", "fontWeight": 600}),
                    html.Div(id="total-note", style={"color": INK_SOFT}),
                ]),
                html.Div(dcc.Graph(id="map"), style=BOX),
                html.Div(dcc.Graph(id="line"), style=BOX),
                html.Div(dcc.Graph(id="column"), style=BOX),
                html.Div(dcc.Graph(id="scatter"), style=BOX),
            ],
        ),
    ],
)


# ---------------------------------------------------------------------------
# 5. CALLBACK: the slicers redraw everything
# ---------------------------------------------------------------------------
# Dash calls this function every time a dropdown changes. Its inputs are the
# dropdown values; whatever it returns goes into the Outputs, in order.

@app.callback(
    Output("total-sales", "children"),
    Output("total-note", "children"),
    Output("map", "figure"),
    Output("line", "figure"),
    Output("column", "figure"),
    Output("scatter", "figure"),
    Input("year", "value"),
    Input("month", "value"),
)
def update(years, months):
    data = df
    if years:                       # empty or None means "all", like a blank slicer
        data = data[data["Order_Year"].isin(years)]
    if months:
        data = data[data["Order_Month"].isin(months)]

    note = f"{len(data):,} orders"
    return (money(data["Total Sales"].sum()), note,
            region_map(data), sales_by_year(data),
            profit_percentage(data), sales_vs_profit(data))


# Only start the web server when this file is run directly (py dashboard.py),
# not when another script imports it.
if __name__ == "__main__":
    app.run(debug=True, port=8050)
