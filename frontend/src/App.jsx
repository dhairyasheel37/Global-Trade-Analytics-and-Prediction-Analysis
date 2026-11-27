import React, { Suspense, lazy } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AdminRoute } from "./components/AdminRoute";
import { AppLayout } from "./components/layout/AppLayout";

// Lazy-loaded pages for route-level code splitting
const LoginPage = lazy(() => import("./pages/LoginPage").then((m) => ({ default: m.LoginPage })));
const DashboardPage = lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const GlobalMapPage = lazy(() => import("./pages/GlobalMapPage").then((m) => ({ default: m.GlobalMapPage })));
const TradeAnalysisPage = lazy(() => import("./pages/TradeAnalysisPage").then((m) => ({ default: m.TradeAnalysisPage })));
const ProductAnalysisPage = lazy(() => import("./pages/ProductAnalysisPage").then((m) => ({ default: m.ProductAnalysisPage })));
const CountryAnalysisPage = lazy(() => import("./pages/CountryAnalysisPage").then((m) => ({ default: m.CountryAnalysisPage })));
const CountryComparisonPage = lazy(() => import("./pages/CountryComparisonPage").then((m) => ({ default: m.CountryComparisonPage })));
const TradeBalancePage = lazy(() => import("./pages/TradeBalancePage").then((m) => ({ default: m.TradeBalancePage })));
const EconomicMetricsPage = lazy(() => import("./pages/EconomicMetricsPage").then((m) => ({ default: m.EconomicMetricsPage })));
const PredictionPage = lazy(() => import("./pages/PredictionPage").then((m) => ({ default: m.PredictionPage })));
const ScenarioSimulatorPage = lazy(() => import("./pages/ScenarioSimulatorPage").then((m) => ({ default: m.ScenarioSimulatorPage })));
const TradeToolkitPage = lazy(() => import("./pages/TradeToolkitPage").then((m) => ({ default: m.TradeToolkitPage })));
const AlertsPage = lazy(() => import("./pages/AlertsPage").then((m) => ({ default: m.AlertsPage })));
const DataManagementPage = lazy(() => import("./pages/DataManagementPage").then((m) => ({ default: m.DataManagementPage })));
const ReportsPage = lazy(() => import("./pages/ReportsPage").then((m) => ({ default: m.ReportsPage })));
const AboutPage = lazy(() => import("./pages/AboutPage").then((m) => ({ default: m.AboutPage })));

const RouteFallback = () => (
  <div
    style={{
      minHeight: "60vh",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      color: "#94a3b8",
      fontSize: "14px",
      fontFamily: "system-ui, sans-serif",
    }}
  >
    Loading analytics module...
  </div>
);

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Suspense fallback={<RouteFallback />}>
          <Routes>
            {/* Public Login Route */}
            <Route path="/login" element={<LoginPage />} />

            {/* Protected Application Routes wrapped in AppLayout */}
            <Route
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route path="/" element={<DashboardPage />} />
              <Route path="/map" element={<GlobalMapPage />} />
              <Route path="/trade-analysis" element={<TradeAnalysisPage />} />
              <Route path="/country-analysis" element={<CountryAnalysisPage />} />
              <Route path="/country-comparison" element={<CountryComparisonPage />} />
              <Route path="/product-analysis" element={<ProductAnalysisPage />} />
              <Route path="/trade-balance" element={<TradeBalancePage />} />
              <Route path="/economic-metrics" element={<EconomicMetricsPage />} />
              <Route path="/prediction" element={<PredictionPage />} />
              <Route path="/scenario-simulator" element={<ScenarioSimulatorPage />} />
              <Route path="/toolkit" element={<TradeToolkitPage />} />
              <Route path="/alerts" element={<AlertsPage />} />

              <Route path="/admin" element={<Navigate to="/data-management" replace />} />
              <Route
                path="/data-management"
                element={
                  <AdminRoute>
                    <DataManagementPage />
                  </AdminRoute>
                }
              />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/about" element={<AboutPage />} />
            </Route>

            {/* Catch-all Redirect */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
