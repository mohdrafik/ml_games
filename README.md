# Streamlit Machine Learning Demo App

An interactive, multi-page Streamlit web application designed to demonstrate and visualize various Machine Learning (ML) algorithms in real-time, including Regression, Clustering, and Neural Networks.

---

## 📌 Project Overview

This repository provides a modular, production-ready blueprint for deploying Machine Learning models via Streamlit. It includes synthetic data generation, dynamic evaluation metrics, interactive charting components, and configurations ready for cloud deployment (via Heroku, Railway, etc.).

### Key Features
* **Multi-Page Navigation:** Separate interactive dashboards for individual ML algorithms.
* **Modular UI Components:** Reusable charts, sidebars, and metric cards to keep code DRY.
* **Production Configurations:** Pre-configured deployment files (`Procfile`, `railway.json`, `packages.txt`).

---

## 🏗️ Repository Architecture

Below is the workflow and data flow mapping how the app's components interact with each other:

```mermaid
graph TD
    A[main.py] --> B[pages/]
    B -->|1. Linear Regression| C[Regression Models]
    B -->|2. Polynomial Regression| C
    B -->|3. KMeans Clustering| D[Clustering Models]
    B -->|4. Neural Networks| E[Deep Learning]
    
    F[utils/] -->|Generates Data & Preprocesses| B
    G[components/] -->|Renders UI, Sidebars & Charts| B
    H[models/] -->|Saves & Loads Weights| B
    
    style A fill:#4CAF50,stroke:#333,stroke-width:2px,color:#fff
    style B fill:#2196F3,stroke:#333,stroke-width:2px,color:#fff

```

---

## 📂 Directory Structure & Module Breakdown

| Directory/File | Description | Key Contents / Responsibility |
| --- | --- | --- |
| **`app/`** | Core application root | Houses all application logic, views, and assets. |
| ├── `main.py` | App Entry Point | The main landing page launching the Streamlit server. |
| ├── `pages/` | Algorithm Dashboards | Dedicated UIs for Linear/Poly Regression, KMeans, and NNs. |
| ├── `components/` | Reusable UI Elements | `charts.py` (plotting), `sidebar.py`, and `metrics.py`. |
| ├── `utils/` | Helper Utilities | Synthetic `data_generator.py`, preprocessing, and model loading. |
| ├── `models/` | Model Storage & Logic | Saved weights (`trained_models/`) and training logic scripts. |
| ├── `assets/` | Static Styling | Images, custom CSS overrides, and UI animations. |
| └── `config/` | Application Settings | Global variables, model hyperparameter bounds, and themes. |
| **`requirements.txt`** | Python Dependencies | Standard pip package management file. |
| **`Procfile` / `railway.json**` | Deployment Configs | Orchestration setups for platform hosting (Heroku / Railway). |
| **`packages.txt`** | System Dependencies | Apt-get packages required for Linux environments (e.g., OpenCV, Graphviz). |

---

## 📊 Codebase Distribution Analysis

The following chart illustrates the functional focus of the codebase files within the `app/` ecosystem, showcasing the architectural split between UI logic, ML modeling, and backend utilities:

```text
[Module Type]     [File Count Allocation]
──────────────────────────────────────────────────────────
Pages / Views     ■■■■■■■■■■■■■■■■■■ 4 Files (25%)
Utilities         ■■■■■■■■■■■■■■■■■■ 4 Files (25%)
UI Components     ■■■■■■■■■■■■■ 3 Files (18.75%)
Models / Logic    ■■■■■■■■■■■■■ 2 Files (12.5%)
Configuration     ■■■■■■■■■■■■■ 2 Files (12.5%)
Main Entry        ■■■■ 1 File (6.25%)
──────────────────────────────────────────────────────────
Total Monitored App Components: 16 Files (100%)

```
## Later updated to modular form: From Monolithic to Modular Architecture as can see below: 
8. Monolithic Architecture Refactoring

**Problem:** All code (database logic, machine learning math, Streamlit UI, and game logic) was originally housed in a single, massive file (`linear_regression.py`). 

**Cause:** As the application grew from a simple educational visualizer into a multiplayer game, a monolithic file became too difficult to maintain, read, and debug.

```mermaid
graph LR
    A[Legacy: linear_regression.py] --> B[Database Logic]
    A --> C[ML Models]
    A --> D[Visualizer UI]
    A --> E[Multiplayer Game UI]
    
    F[New: Modular App] --> G[utils/db.py]
    F --> H[utils/ml_models.py]
    F --> I[pages/1_Linear_Regression.py]
    F --> J[pages/5_ML_Game.py]
    
    style A fill:#f99,stroke:#333,stroke-width:2px
    style F fill:#9f9,stroke:#333,stroke-width:2px
```

<details>
<summary><b>Click to show new directory structure</b></summary>

**Solution:** The codebase was refactored into a modular architecture. Core utilities like database connections and machine learning math were extracted into their own specialized files inside a `utils/` folder. The front-end views were split into separate Streamlit pages inside a `pages/` folder.

**New Modular Structure:**

```text
streamlit_ml_demo/
│
├── .env
├── app/
│   ├── utils/
│   │   ├── db.py            <-- (NEW) All database connection logic goes here
│   │   └── ml_models.py     <-- (NEW) All machine learning math goes here
│   │
│   ├── pages/
│   │   ├── 1_Linear_Regression.py  <-- Only the educational visualizer
│   │   └── 5_ML_Game.py         <-- Only the multiplayer game
│   │
│   └── main.py              <-- A simple welcome page
```
</details>


---

## 🎯 ML Prediction Game: How the Score Is Calculated

In the multiplayer game (`app/pages/5_ML_Game.py`), students try to read the AI's prediction off the red regression line.

### Each round
1. The game picks a random **Study Hours** value between the teacher's *Min* and *Max Study Hours* (one decimal, e.g. `6.4`).
2. The **correct answer** is what the **red line in the plot** predicts for those hours. The red line is the linear regression fitted to the blue "past student" dots:

   ```
   correct answer ≈ 4.21 × study hours + 12.32      (rounded to 1 decimal)
   ```
   (`get_linear_regression_prediction()` in `app/utils/ml_models.py`. It uses exactly the same fitted line that is drawn, so reading the red line correctly gives the full 100 points.)
3. Each student enters a guess for the marks (0 to 150) and clicks **Submit Guess**. If you submit again in the same round, only your last guess counts.
4. When the round ends, each player gets:

   ```
   round score = 100 − | your guess − correct answer |      (rounded to 1 decimal)
   ```
   - The score can't go below **0**. A guess that is 100 or more marks away scores 0.
   - **No guess** in a round scores **0** for that round.

A round ends when its timer runs out, **or as soon as every player who joined has submitted a guess**.

### Total score and winner
- Your **total score** is the sum of your round scores.
- The **Final Results** leaderboard lists players from highest to lowest total. The **highest total wins**. Players with the same total aren't separated by any tie-break.

### Best possible score
- **Per round:** **100 points**, for a guess exactly equal to the correct answer.
- **Whole game:** **100 × number of rounds**. For example, 500 points in a 5-round game.

### Example (study hours = 6.0, so correct answer = 4.21 × 6.0 + 12.32 ≈ 37.6)

| Your guess | Distance from 37.6 | Round score |
|---|---|---|
| 37.6 | 0 | **100.0** (best) |
| 40.1 | 2.5 | 97.5 |
| 28.6 | 9 | 91.0 |
| 150.0 | 112.4 | 0 (can't go below 0) |
| no guess | — | 0 |

The blue dots were generated around `4.5 × hours + 12` plus random noise. The regression line found from those noisy dots is slightly different, which is normal for real data. The game scores against the line the students can see.

---

## 🚀 Getting Started

### 1. Prerequisites

Ensure you have Python 3.9+ installed.

### 2. Installation & Setup

Clone the repository, create a virtual environment, and install the required dependencies:

```bash
# Navigate to project root
cd streamlit_ml_demo

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows use: .venv\Scripts\activate

# Install required dependencies
pip install -r requirements.txt

```

### 3. Running the App Locally

Launch the application server using the following command:

```bash
streamlit run app/main.py

```

## do it later: Scroll down to Networking and click Generate Domain. Railway will give you a free, temporary testing link (like mlgames-production.up.railway.app).

- Click that link and make sure your game works and connects to the database.

- Only after the game works perfectly on the free Railway link will we go to Hostinger. When you are ready for that, you will map a subdomain (like games.mohrafik.it) in Hostinger to point to that Railway link using a CNAME record.