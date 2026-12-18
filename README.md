# Skillora – Discover Skills. Bridge Gaps. Achieve Placements.

**Project Title:**  
*Improving Placement Readiness Prediction and Skill Gap Analysis Using an Explainable Multi-Agent AI Framework in Comparison with Traditional Machine Learning Models.*

Skillora is a continuous placement monitoring and skill gap analysis platform. Students complete daily assessments on external platforms (such as HackerRank, LeetCode, or campus test portals), and the college placement team uploads CSV/Excel reports into Skillora. Skillora validates and preserves every student's historical record, computes company-specific skill gaps, executes a 5-agent explainable AI pipeline, and delivers **two-line personalized feedback** for every student after every assessment.

---

## Multi-Agent Architecture

```mermaid
flowchart LR
    U[Uploaded CSV/Excel Report + Company Requirements] --> O[Agent 5: Orchestrator Agent]
    O --> P[Agent 1: Profile Agent]
    P -->|Structured Student Profile & History| SG[Agent 2: Skill-Gap Agent]
    SG -->|G(i) = R(i) - S(i) & Cosine Similarity| R[Agent 3: Readiness Agent]
    R -->|Random Forest Mode Vote + SHAP & LIME| REC[Agent 4: Recommendation Agent]
    REC -->|Two-Line Personalized Feedback| DB[(SQLite / Relational DB)]
    O -->|Traceable Execution Logs| DB
```

### Five Agents
1. **Profile Agent (`backend/app/agents/profile_agent.py`)**: Reads student academic details, skill levels, and chronological assessment history; updates verified skill levels from topic-wise marks without overwriting past history.
2. **Skill-Gap Agent (`backend/app/agents/skill_gap_agent.py`)**: Compares the student's skill vector $S$ against company requirements $R$ using $G(i) = R(i) - S(i)$ and Cosine Similarity $CS = \frac{S \cdot R}{|S| \times |R|}$.
3. **Readiness Agent (`backend/app/agents/readiness_agent.py`)**: Runs the trained Random Forest classifier ($y = \text{Mode}(P_1, P_2, \dots, P_T)$) and computes genuine **SHAP** (`TreeExplainer`) and **LIME** (`LimeTabularExplainer`) feature explanations. Readiness tier labels (`Low`, `Medium`, `High`) are used strictly for internal research/placement analytics and are **never** shown in student feedback.
4. **Recommendation Agent (`backend/app/agents/recommendation_agent.py`)**: Synthesizes actual marks, topic-wise scores (when provided), company requirements, skill gaps, and historical trend into **exactly two meaningful lines** of personalized feedback.
5. **Orchestrator Agent (`backend/app/agents/orchestrator_agent.py`)**: Coordinates the sequential pipeline, handles errors, persists outputs, and writes traceable `AgentExecutionLog` records.

---

## Algorithms & Research Evaluation

- **Traditional Baseline Models**: Decision Tree, Naive Bayes, Logistic Regression, and standalone Random Forest trained on core academic, skill, and assessment features.
- **Proposed Explainable Multi-Agent AI Framework**: Uses Random Forest inside the Readiness Agent combined with Profile Agent aggregation, Skill-Gap Agent cosine similarity & gap features, SHAP/LIME explainability, and Recommendation orchestration.
- **Evaluation Protocol (`backend/app/ml/evaluator.py`)**: Identical **80% training / 20% testing stratified split** (`random_state=42`), preprocessing (`SimpleImputer`, `StandardScaler`) fitted strictly on training data to prevent data leakage, reporting Accuracy, Macro & Weighted Precision/Recall/F1, Confusion Matrices, and per-class Classification Reports.
- **Synthetic Demo Disclaimer**: `dataset/placement_synthetic_demo.csv` is clearly labeled as synthetic demonstration data for initial testing and pipeline verification, not real student research findings.

---

## Local Setup & Execution (Windows)

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Train ML & Multi-Agent Models
```powershell
.\.venv\Scripts\python.exe train_models.py
```

### 3. Start Backend Server
```powershell
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```
On first startup, `seed_database` automatically initializes `backend/skillora.db`, creates demo accounts, sample companies, Day 1 baseline assessments, and sample upload files in `dataset/samples/`.

### 4. Frontend Setup & Startup
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open **http://localhost:5173** in your browser.

---

## Demo Login Credentials

### College Placement Team Login (`/login/college`)
- **Email:** `placement@skillora.edu`
- **Password:** `Placement@2026`

### Student Login (`/login/student`)
- **Arjun Nair:** `arjun@skillora.edu` / `Student@2026`
- **Priya Menon:** `priya@skillora.edu` / `Student@2026`
- **Karthik Subramanian:** `karthik@skillora.edu` / `Student@2026`

---

## Uploading Sample Test Reports
1. Sign in to the **College Placement Team** portal.
2. Navigate to **Upload Reports**.
3. Enter assessment metadata (e.g., `Day 2 Assessment - Java & DSA`, date, topics, max marks) and placement requirements.
4. Upload `dataset/samples/day2_java_dsa_report.csv` (or `.xlsx`), or `dataset/samples/day3_overall_only_report.csv`.
5. Click **Validate & Preview Report**, inspect/correct any rows, and click **Confirm Import & Generate Feedback**.
6. Log in as any student to view their updated **My Assessments**, **My Progress** charts, and **Two-Line Personalized Feedback** while confirming Day 1 history remains intact.

---

## Running Automated Tests
```powershell
backend\.venv\Scripts\python.exe -m pytest tests/test_skillora_e2e.py -v
```
