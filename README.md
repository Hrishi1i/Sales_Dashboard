# PowerBi-Dashboards
This will include all the PowerBi Dashboards that i will create

## Market Analysis in Plotly Dash

`dashboard.py` rebuilds `Sales Dashboard.pbix` as a Plotly Dash web app in a single
file, using the same data (`Product_Sales_Dataset.csv`). Comments in the file explain
each part.

Run it (PowerShell, in this folder):

```powershell
py -m venv .venv                     # one time: make a private Python for this project
.\.venv\Scripts\Activate.ps1         # every time: switch to it (prompt shows (.venv))
pip install -r requirements.txt      # one time: install Dash, pandas, Plotly
py dashboard.py                      # start the dashboard
```

Open http://127.0.0.1:8050 in a browser. Press `Ctrl+C` in the terminal to stop it.
