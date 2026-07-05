# Smart Home Device Usage Explorer

A dual-platform data visualization and exploration toolkit for smart home device usage datasets, built as two independent GUI applications:

- **Python (Tkinter)** — a full-featured desktop app for dataset management, subsetting, cleaning, normalization, advanced/geospatial visualization, and data wrangling.
- **R (Shiny)** — a web-based dashboard for quick, interactive visualization of smart home usage data (bar charts, histograms, boxplots, hexbin, scatter, violin, and density plots).

---

## 📁 Repository Contents

| File | Description |
|------|-------------|
| `smart_home_gui.py` | Python Tkinter desktop application with 6 modules: dataset management, subsetting/sampling, basic visualization, cleaning/normalization, advanced (geospatial & time-series) visualization, and transformation/wrangling. |
| `smart_home_shiny_app.R` | R Shiny dashboard for uploading a CSV and generating 15 different plot types on the fly. |

---

## 🐍 Python App — `smart_home_gui.py`

### Features
- **Module 1 – Dataset Management:** Load up to 3 datasets (main, geospatial, time-series), view/inspect attributes, set an active dataset, add descriptions.
- **Module 2 – Subsetting & Sampling:** Random sampling, column dropping, row filtering via pandas query strings.
- **Module 3 – Basic Visualization:** Scatter, line, bar, histogram, density, box, area, and pie charts with configurable axes.
- **Module 4 – Cleaning & Normalization:** Dummy variable encoding, outlier detection, missing value handling, and scaling (MinMax/Standard/Robust/Normalizer).
- **Module 5 – Advanced Visualization:** Geospatial mapping (via Basemap/Geopandas) and time-series analysis (resampling, line plots, distribution plots), plus a natural-language-style query interface.
- **Module 6 – Transformation & Wrangling:** Group-by aggregation, pivot tables, melt (wide-to-long), and dataset merging.

### Requirements
```bash
pip install pandas numpy matplotlib seaborn requests scikit-learn
```
Optional (for full Module 5 geospatial functionality):
```bash
pip install basemap geopandas
```

> **Note:** This file was extracted from a PDF and has broken indentation (a PDF text-extraction artifact). You'll need to fix the indentation before it will run — happy to provide a corrected, runnable version if you'd like.

### Run
```bash
python smart_home_gui.py
```

---

## 📊 R Shiny App — `smart_home_shiny_app.R`

### Features
Upload a `Smart_Home_Device_Usage.csv` file and choose from 15 visualizations, including bar plots by region/house type/gender, histograms, boxplots, 2D bin/hexbin plots, scatter plots with regression lines, violin plots, and density plots. Also includes tabs for viewing raw data, summary statistics, and dataset structure.

### Requirements
```r
install.packages(c("shiny", "tidyverse", "ggplot2", "DT", "hexbin"))
```

### Run
```r
shiny::runApp("smart_home_shiny_app.R")
```

### Expected Dataset Columns
The Shiny app expects a CSV with columns such as:
`Region`, `House_Type`, `Gender`, `Energy_Saving_Mode`, `Home_Automation_Level`, `Daily_Device_Usage_Hours`, `WiFi_Speed_Mbps`, `Monthly_Electricity_Usage_kWh`, `Number_of_Residents`, `Smart_Lights_Count`.

---

## 🛠️ Tech Stack
- **Python:** Tkinter, pandas, NumPy, Matplotlib, Seaborn, scikit-learn, (optional) Basemap, Geopandas
- **R:** Shiny, tidyverse, ggplot2, DT, hexbin

---

## 📄 License
Add a license of your choice (e.g., MIT) here.

## 🙋 Author
Jenicadeva Christa S — B.Tech AI & Data Science, Mepco Schlenk Engineering College
