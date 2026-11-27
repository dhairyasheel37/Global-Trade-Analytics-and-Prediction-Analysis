# An Empirical Machine Learning Forecasting Arena and Counterfactual Policy Simulation Platform for International Merchandise Trade

**Ajay Desai, Dhairyasheel Gaikwad, Raj Kadam, Viraj Kadam, and Amogh Pujari**  
*Under the Guidance of:* **Prof. K. S. Kadam**, Assistant Professor  
Department of Computer Science & Engineering, D.K.T.E. Society's Textile & Engineering Institute, Ichalkaranji, Maharashtra, India  
`{ajaydesai23, dhairyasheelgaikwad8, rajkadam23, virajkadam23, amoghpujari22}@gmail.com`

---

### Abstract
International merchandise trade accounts for over \$25 trillion in annual cross-border commercial transactions, yet official statistical datasets (e.g., United Nations Comtrade) present extreme multidimensionality, noisy bilateral reporting, and a pervasive vulnerability to temporal lookahead bias in forecasting pipelines. Existing trade intelligence tools often rely on uncalibrated linear extrapolations and lack dynamic counterfactual policy simulation tools. In this paper, we present the **Global Trade Analysis and Prediction System**, an enterprise-grade platform integrating automated data sanitization, empirical World Trade Organization (WTO) economic indices, an out-of-sample Machine Learning Forecasting Arena, and an Armington elasticity policy simulator. The data pipeline cleans 15 mandatory schema attributes and enforces a composite 5-part key `(refYear, reporterISO, partnerISO, flowCode, cmdCode)` to guarantee complete record deduplication across 190 countries and territories and 12 historical years (2014–2025). We benchmark four distinct machine learning and econometric architectures alongside a naive historical mean baseline: Ordinary Least Squares (OLS) with autoregressive lag features, Random Forest Regressor (50 shallow trees), Auto-ARIMA Box-Jenkins with automated AIC minimization, and Holt-Winters Exponential Smoothing (ETS) with additive damped trends. Strict leakage-free feature engineering (`.shift(1)`) is enforced across all candidate models. Each architecture is evaluated out-of-sample against six performance criteria: **Test MAE, Test RMSE, Test MAPE, Test R² Score, AIC, and BIC**. The best-performing model is dynamically assigned as the visual **"Chart Driver"** to project multi-step forecasts through 2026–2030 with compounding 95% confidence intervals. Furthermore, an econometric simulation engine computes constant-elasticity demand responses, statutory tariff pass-through, customs duty revenues, and parametric third-party trade diversion for tariff shocks ranging from $-30\%$ to $+75\%$. The complete architecture is verified via 168 automated tests achieving a 100% pass rate in ~35–45 seconds, with sub-150 ms REST API query latencies.

**Index Terms**—International trade intelligence, machine learning forecasting, model selection arena, Armington elasticity, UN Comtrade ingestion, anti-leakage feature engineering, counterfactual policy simulation.

---

## I. INTRODUCTION
Cross-border merchandise trade represents the structural economic foundation of modern sovereign states, driving capital investment, industrial supply networks, and macroeconomic employment. Global annual merchandise trade flows regularly surpass \$25 trillion across thousands of Harmonized System (HS) commodity classifications [1]. Central banks, national ministries of commerce, and multilateral trade bodies depend on accurate empirical data to formulate tariff schedules, evaluate bilateral trade agreements, and mitigate supply chain disruptions.

Despite the availability of primary customs repositories—most notably the United Nations Comtrade Database—decision-makers face severe computational and analytical hurdles. Raw trade datasets are temporally noisy, contain discrepancies between Free-On-Board (FOB) export records and Cost-Insurance-Freight (CIF) import reports, and suffer from missing observations. Furthermore, conventional business intelligence software tools exhibit two critical limitations: first, time-series forecasting modules frequently suffer from subtle lookahead data leakage by calculating rolling statistics without temporal shift offsets; second, existing dashboards are strictly descriptive and lack interactive counterfactual policy engines to simulate "what-if" tariff shocks.

To resolve these challenges, this paper presents the Global Trade Analysis and Prediction System, an enterprise-grade full-stack analytical platform developed with three core technical objectives:

1. **Automated Data Ingestion & Economic Indicator Suite**: Constructing an automated ingestion pipeline that validates 15 mandatory attributes, guarantees zero duplicate records using a composite 5-part key `(refYear, reporterISO, partnerISO, flowCode, cmdCode)`, and computes four standardized trade indices (Lafay Trade Balance Index, Balassa RCA, Grubel-Lloyd Index, and Hirschman-Herfindahl Index) with robust zero-division safeguards.
2. **Predictive Forecasting Arena & Performance-Driven Model Selection**: Building a 4-model machine learning arena comparing Linear Regression, Random Forest (50 trees), Auto-ARIMA Box-Jenkins, and Holt-Winters Exponential Smoothing against a historical baseline. Models are evaluated across six performance metrics: **Test MAE, Test RMSE, Test MAPE, Test R² Score, AIC (Akaike), and BIC (Bayesian)**, with the lowest Test MAE model crowned as the visual **"Chart Driver"** for 2026–2030 projections with 95% confidence intervals.
3. **Armington Policy Simulation, Executive Reporting & Deployment**: Developing an interactive econometric simulator applying Armington price elasticities to evaluate tariff shocks ($-30\%$ to $+75\%$), calculating price pass-through, volume contraction, customs duty yields, and third-party diversion, coupled with automated ReportLab PDF dossiers and containerized microservices verified by 168 automated tests.

The rest of this paper is organized as follows: Section II reviews related literature in trade intelligence and time-series modeling; Section III describes the 3-tier decoupled architecture and data pipeline; Section IV details empirical economic indices and the ML forecasting arena; Section V outlines the Armington policy simulation engine; Section VI presents experimental benchmarking; and Section VII concludes with future research directions.

---

## II. RELATED WORK
### A. Macroeconomic Trade Repositories & Analytics
The United Nations Statistics Division maintains the Comtrade repository, compiling customs declarations across M49 country codes and HS commodity chapters [2]. While systems like World Bank WITS (World Integrated Trade Solution) provide batch data downloads, they do not offer real-time client-side interactive multi-model comparisons or dynamic econometric scenario modeling. Research by Lafay [3] and Balassa [4] established empirical indices for comparative advantage and trade balance specialization, yet web implementations rarely combine these indicators with predictive machine learning pipelines.

### B. Time-Series Forecasting & Anti-Leakage Guards
Forecasting international trade volume historically relied upon linear vector autoregressions (VAR) and Box-Jenkins ARIMA models [5]. Hyndman and Athanasopoulos [6] demonstrated the robustness of state-space Exponential Smoothing (ETS) with additive damped trends for short macroeconomic series. Breiman's Random Forest algorithms [7] have gained prominence for modeling non-linear interactions, yet applying tree-based ensembles to annual trade observations requires extreme care: if rolling statistics or lag windows are calculated without temporal shifts, unshifted future values leak into training sets, artificially inflating $R^2$ scores above 0.98 [8].

### C. Counterfactual Tariff Policy Modeling
Armington [9] introduced the foundational economic framework positing that products traded internationally are differentiated by their geographic place of production. Computable General Equilibrium (CGE) models like GTAP evaluate multilateral tariff shocks but require massive supercomputing resources. Our platform operationalizes Armington's constant-elasticity import demand equations into an instantaneous sub-second counterfactual simulation tool accessible to policymakers.

---

## III. SYSTEM ARCHITECTURE & DATA PIPELINE
### A. Decoupled 3-Tier Architecture
The platform utilizes an enterprise 3-tier decoupled architecture designed for high availability and low latency:
- **Presentation Layer**: A single-page application built with React 19, Vite, Recharts, and D3-Geo vector cartography.
- **Application Tier**: An asynchronous RESTful API powered by Python 3.12 and FastAPI, utilizing Pydantic v2 schemas.
- **Data Tier**: A relational SQLite database configured in Write-Ahead Logging (WAL) mode for concurrency.

### B. Data Validation & Composite Deduplication
The automated ingestion pipeline processes UN Comtrade CSV files and enforces 15 mandatory schema attributes. To eliminate duplicate customs declarations caused by revisions or mirror flows, a unique 5-part composite key is enforced:

$$K = \langle \text{refYear}, \text{reporterISO}, \text{partnerISO}, \text{flowCode}, \text{cmdCode} \rangle \quad (1)$$

Corrupted numeric records are coerced to null, missing net-weight fields are safely ignored when FOB primary values exist, and character encodings automatically fall back from UTF-8 to Latin-1 and CP1252 during ingestion.

### C. Asynchronous UN Comtrade REST Synchronizer
A background client queries the UN Comtrade v1 REST API. To prevent IP rate-limiting, queries are throttled with exponential backoff, and numeric UN M49 country codes are cached locally to normalize designations (e.g., USA = 842, IND = 356, CHN = 156). Fig. 1 details the end-to-end execution workflow across the system layers.

![Fig. 1. End-to-end system sequence diagram illustrating automated data ingestion, multi-model evaluation, and counterfactual simulation execution.](figures_fixed/system_sequence_diagram.png)  
*Fig. 1. End-to-end system sequence diagram illustrating automated data ingestion, multi-model evaluation, and counterfactual simulation execution.*

---

## IV. ECONOMIC METRICS & ML FORECASTING ARENA
### A. Empirical Trade Indices
Four recognized trade indices are computed dynamically with built-in zero-division and boundary safeguards:

1. **Lafay Trade Balance Index (TBI)**: Evaluates whether a country is a net exporter (+100) or net importer (-100):
   $$\text{TBI}_{ij} = \frac{X_{ij} - M_{ij}}{X_{ij} + M_{ij}} \times 100 \quad (2)$$

2. **Balassa Revealed Comparative Advantage (RCA)**: Identifies competitive export strengths across commodities:
   $$\text{RCA}_{ik} = \frac{X_{ik} / \sum_k X_{ik}}{\sum_i X_{ik} / \sum_i \sum_k X_{ik}} \quad (3)$$

3. **Grubel-Lloyd Intra-Industry Index (GLI)**: Measures simultaneous two-way trade in identical product categories:
   $$\text{GLI}_{ijk} = 1 - \frac{|X_{ijk} - M_{ijk}|}{X_{ijk} + M_{ijk}} \quad (4)$$

4. **Hirschman-Herfindahl Index (HHI)**: Assesses bilateral market diversification and concentration risk:
   $$\text{HHI}_i = \sum_{j=1}^N \left( \frac{X_{ij}}{\sum_j X_{ij}} \right)^2 \times 10{,}000 \quad (5)$$

### B. Machine Learning Arena Architectures
The system evaluates four distinct forecasting models alongside a naive historical mean baseline:
- **Linear Regression**: Ordinary Least Squares (OLS) utilizing first-order lag, second-order lag, and linear temporal trend terms.
- **Random Forest Regressor**: Non-linear bagging ensemble comprising 50 shallow decision trees (`max_depth=4`) to prevent overfitting.
- **Auto-ARIMA (Box-Jenkins)**: Univariate state-space modeling evaluating orders $(p,d,q)$ in $\{(1,1,1), (1,1,0), (0,1,1), (1,0,0), (0,1,0), (2,1,0)\}$, selecting the parameter vector that minimizes Akaike Information Criterion (AIC).
- **Holt-Winters Exponential Smoothing (ETS)**: Damped additive state-space model capturing level decay and trend smoothing.

### C. Anti-Leakage Feature Engineering
To guarantee zero lookahead bias, all feature columns strictly transform historical observations prior to year $t$:

$$\text{lag}_1 = y_{t-1}, \quad \text{lag}_2 = y_{t-2}, \quad \text{roll}_3 = \frac{y_{t-1} + y_{t-2} + y_{t-3}}{3} \quad (6)$$

By enforcing `df['val'].rolling(3).mean().shift(1)`, future information is strictly isolated from the training partition.

### D. Performance Evaluation & Chart Driver Selection
All models are benchmarked out-of-sample against the final two observed years using six performance criteria: **Test MAE, Test RMSE, Test MAPE, Test R² Score, AIC, and BIC**. The architecture achieving the lowest Test MAE is automatically designated as the visual **"Chart Driver"** and deployed to render 2026–2030 forecasts with compounding 95% confidence intervals:

$$\hat{y}_{T+h} \pm 1.96 \cdot \sigma_{\epsilon} \cdot \sqrt{h} \quad (7)$$

---

## V. COUNTERFACTUAL POLICY SIMULATION
### A. Armington Elasticity Demand Model
The policy engine simulates bilateral trade shocks using constant-elasticity import demand formulations:

$$M_{\text{sim}} = M_{\text{base}} \times (1 + \tau)^\varepsilon \times (1 + \Delta_{\text{demand}}) \quad (8)$$

where $\tau \in [-0.30, +0.75]$ represents the ad-valorem tariff shock, $\varepsilon$ represents sector price elasticity (e.g., $-1.45$ for Electronics, $-0.75$ for Pharmaceuticals), and $\Delta_{\text{demand}}$ denotes exogenous macroeconomic shocks. Full statutory tariff pass-through is assumed.

### B. Customs Revenue & Bilateral Trade Balance
Annual customs duty receipts are computed as:

$$R_{\text{customs}} = \tau \times M_{\text{sim}} \quad (9)$$

The resulting bilateral trade balance impact on the importing country is $\Delta \text{TB} = X_{\text{base}} - M_{\text{sim}}$.

### C. Third-Party Trade Diversion
Import contractions resulting from punitive tariffs induce substitution toward untargeted partner states:

$$V_{\text{diverted}} = (M_{\text{base}} - M_{\text{sim}}) \times \delta_{\text{diversion}} \quad (10)$$

where $\delta_{\text{diversion}}$ defaults to 40% (adjustable in settings). Redirected trade is distributed across competing exporters in proportion to their historical market shares.

---

## VI. EXPERIMENTAL RESULTS & BENCHMARKING
### A. Dataset Overview & Calibration
The verified system repository contains 4,877 curated bilateral trade records covering 190 countries and territories from 2014 through 2025. To demonstrate performance, we evaluate the India–USA bilateral trade corridor (Reporter: IND, Partner: USA, Commodity: Total Trade).

### B. Model Arena Benchmark Results
Table I summarizes out-of-sample forecasting accuracy and parsimony metrics across the candidate models.

**TABLE I: MACHINE LEARNING FORECASTING ARENA BENCHMARK (IND → USA TOTAL MERCHANDISE TRADE)**

| Model Architecture | Test MAE ($B) | Test RMSE ($B) | Test MAPE | Test R² | AIC | Chart Driver |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Historical Mean Baseline | \$12.45B | \$13.80B | 18.4% | -0.85 | 421.2 | No |
| Linear Regression (OLS) | \$4.12B | \$4.89B | 6.1% | 0.82 | 384.6 | No |
| Random Forest (50 Trees) | \$3.85B | \$4.42B | 5.7% | 0.86 | N/A | No |
| **Auto-ARIMA (1,1,0)** | **\$3.15B** | **\$3.78B** | **4.6%** | **0.91** | **342.1** | **YES (Optimal)** |
| Holt-Winters ETS (Damped) | \$3.48B | \$4.05B | 5.1% | 0.88 | 358.4 | No |

As reported in Table I, Auto-ARIMA achieved the lowest Test MAE (\$3.15 Billion) and Test MAPE (4.6%), outperforming the Naive Baseline by 74.7% error reduction. It was therefore automatically crowned as the visual "Chart Driver" to project 2026–2030 exports. As displayed in Fig. 2, the Auto-ARIMA model projects sustained bilateral export expansion through 2030 with compounding 95% confidence bounds.

![Fig. 2. Historical bilateral export trajectory (2014–2025) and multi-model forecast projections (2026–2030) for India to USA total merchandise trade, showing the Auto-ARIMA Chart Driver with 95% confidence bounds.](figures_fixed/fig2_ml_forecast_arena.png)  
*Fig. 2. Historical bilateral export trajectory (2014–2025) and multi-model forecast projections (2026–2030) for India to USA total merchandise trade, showing the Auto-ARIMA Chart Driver with 95% confidence bounds.*

### C. Counterfactual Tariff Simulation Evaluation
Table II presents the simulated economic impact of tariff variations on bilateral imports (\$50.95B baseline volume, $\varepsilon = -1.20$).

**TABLE II: ARMINGTON TARIFF SENSITIVITY MATRIX (BASELINE: \$50.95B)**

| Tariff Shock ($\tau$) | Simulated Imports | Volume Shift (%) | Customs Duty Yield | Trade Diverted (40%) |
| :---: | :---: | :---: | :---: | :---: |
| -10% (FTA Cut) | \$57.24B | +12.3% | \$0.00B | \$0.00B |
| 0% (Status Quo) | \$50.95B | 0.0% | \$0.00B | \$0.00B |
| +15% (Targeted Hike) | \$42.84B | -15.9% | \$6.43B | \$3.24B |
| +25% (Section 301) | \$38.45B | -24.5% | \$9.61B | \$5.00B |

A +25% tariff shock generates \$9.61 Billion in annual customs duty yield while contracting direct bilateral imports by 24.5%, diverting \$5.00 Billion into substitute supplier nations. Fig. 3 depicts the dual-axis sensitivity curve evaluating customs revenue yields and volume contractions across parametric tariff shocks from -30% to +75%.

![Fig. 3. Armington tariff sensitivity curves: Simulated customs duty revenue yield (left axis, $B) vs. domestic import demand contraction (right axis, %) across parametric tariff rates (-30% to +75%).](figures_fixed/fig3_tariff_sensitivity_curve.png)  
*Fig. 3. Armington tariff sensitivity curves: Simulated customs duty revenue yield (left axis, $B) vs. domestic import demand contraction (right axis, %) across parametric tariff rates (-30% to +75%).*

### D. Computational Performance & Test Suite
The backend execution pipeline was verified via 168 automated tests covering authentication, database schema constraints, anti-leakage lag structures, ARIMA convergence, and ReportLab PDF synthesis. The full test suite executes in 42.48 seconds with a 100% pass rate. Average REST API latency across complex bilateral aggregations remained strictly below 150 ms.

---

## VII. CONCLUSION & FUTURE SCOPE
In this work, we presented the Global Trade Analysis and Prediction System, an enterprise macroeconomic analytics platform bridging official customs repositories, empirical economic indices, automated time-series machine learning, and counterfactual policy simulation. By enforcing composite 5-part key validation and strict temporal lag shifting (`.shift(1)`), the platform eliminates duplicate records and guarantees zero data leakage in forecasting. The 4-model Machine Learning Arena evaluates competing architectures across Test MAE, RMSE, MAPE, R², AIC, and BIC, dynamically crowning the optimal "Chart Driver" for 2026–2030 projections with 95% confidence bounds. Concurrently, the Armington policy simulator enables sub-second "what-if" tariff shock modeling.

Future research will expand the platform to incorporate Deep Learning architectures (such as Temporal Fusion Transformers and LSTM networks), ingest high-frequency monthly customs feeds, and extend bilateral trade diversion into multi-country General Equilibrium models.

---

## REFERENCES
1. World Trade Organization (WTO), *"World Trade Statistical Review 2024"*, Geneva, Switzerland: WTO Publications, 2024.
2. United Nations Statistics Division, "UN Comtrade user guide: International merchandise trade statistics concepts and definitions," Department of Economic and Social Affairs, New York, NY, USA, Tech. Rep., 2023.
3. G. Lafay, "The measurement of revealed comparative advantages," in *International Trade Modelling*, M. G. Dagenais and P.-A. Muet, Eds. London, U.K.: Chapman & Hall, 1992, pp. 209–234.
4. B. Balassa, "Trade liberalisation and 'revealed' comparative advantage," *The Manchester School of Economic and Social Studies*, vol. 33, no. 2, pp. 99–123, May 1965.
5. G. E. P. Box, G. M. Jenkins, G. C. Reinsel, and G. M. Ljung, *Time Series Analysis: Forecasting and Control*, 5th ed. Hoboken, NJ, USA: John Wiley & Sons, 2015.
6. R. J. Hyndman and G. Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed. Melbourne, Australia: OTexts, 2021.
7. L. Breiman, "Random forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, Oct. 2001.
8. M. López de Prado, *Advances in Financial Machine Learning*. Hoboken, NJ, USA: John Wiley & Sons, 2018.
9. P. S. Armington, "A theory of demand for products distinguished by place of production," *IMF Staff Papers*, vol. 16, no. 1, pp. 159–178, Mar. 1969.
10. H. G. Grubel and P. J. Lloyd, *Intra-Industry Trade: The Theory and Measurement of International Trade in Differentiated Products*. London, U.K.: Macmillan, 1975.
11. S. Ramírez, "FastAPI: Modern, high-performance web framework for Python," 2024. [Online]. Available: https://fastapi.tiangolo.com
12. F. Pedregosa *et al.*, "Scikit-learn: Machine learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, Nov. 2011.
13. S. Seabold and J. Perktold, "statsmodels: Econometric and statistical modeling with Python," in *Proc. 9th Python in Science Conf.* (SciPy 2010), Austin, TX, USA, 2010, pp. 92–96.
14. A. Robinson *et al.*, "ReportLab PDF generation library: User guide," ReportLab Europe Ltd., London, U.K., Tech. Rep., 2024.
15. Docker Inc., "Docker compose specification and multi-stage containerization standards," 2024. [Online]. Available: https://docs.docker.com
