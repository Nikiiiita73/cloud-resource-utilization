# Cloud Computing Resource Utilization Analysis

An interactive Streamlit dashboard for analyzing cloud infrastructure resource usage.

## Features
- KPI cards for servers, CPU, memory, storage and estimated cost
- Provider, region, server and date filters
- CPU, memory, storage and network analysis
- Server health distribution
- Cloud cost visualization
- Resource optimization recommendations
- Correlation heatmap
- CSV upload and filtered CSV download

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Start the dashboard:

```bash
streamlit run app.py
```

5. Open the local URL shown in the terminal (usually http://localhost:8501).

## Dataset
The dashboard generates a sample dataset automatically, so it runs without downloading a dataset.
You can also upload a CSV with these columns:

`Date, Server, Provider, Region, Instance Type, CPU Usage (%), Memory Usage (%), Storage Usage (%), Network In (MB), Network Out (MB), Response Time (ms), Estimated Cost ($/day), Status`

**Note:** The built-in sample data is synthetic for academic demonstration. It is not connected to live cloud accounts or billing systems.
