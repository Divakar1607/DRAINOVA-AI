import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import EnterpriseShell from "./components/EnterpriseShell";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import AIBlockagePage from "./pages/AIBlockagePage";
import AnalyticsPage from "./pages/AnalyticsPage";
import AssistantPage from "./pages/AssistantPage";
import AuthPage from "./pages/AuthPage";
import DigitalTwinPage from "./pages/DigitalTwinPage";
import DrainageMonitoring from "./pages/DrainageMonitoring";
import EmergencyPage from "./pages/EmergencyPage";
import FloodForecastPage from "./pages/FloodForecastPage";
import GisMapPage from "./pages/GisMapPage";
import MaintenancePage from "./pages/MaintenancePage";
import OverviewDashboard from "./pages/OverviewDashboard";
import ReportsPage from "./pages/ReportsPage";
import RootCausePage from "./pages/RootCausePage";
import SensorHealthPage from "./pages/SensorHealthPage";
import SettingsPage from "./pages/SettingsPage";
import SimulatorPage from "./pages/SimulatorPage";
import UsersPage from "./pages/UsersPage";
import WeatherPage from "./pages/WeatherPage";

function ProtectedRoutes() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-charcoal-950 flex items-center justify-center text-emerald-300 text-sm">
        Initializing DRAINOVA AI...
      </div>
    );
  }
  if (!user) return <AuthPage />;

  return (
    <EnterpriseShell>
      <Routes>
        <Route path="/" element={<OverviewDashboard />} />
        <Route path="/monitoring" element={<DrainageMonitoring />} />
        <Route path="/blockage" element={<AIBlockagePage />} />
        <Route path="/forecasting" element={<FloodForecastPage />} />
        <Route path="/root-cause" element={<RootCausePage />} />
        <Route path="/maintenance" element={<MaintenancePage />} />
        <Route path="/gis-map" element={<GisMapPage />} />
        <Route path="/digital-twin" element={<DigitalTwinPage />} />
        <Route path="/simulator" element={<SimulatorPage />} />
        <Route path="/emergency" element={<EmergencyPage />} />
        <Route path="/sensors" element={<SensorHealthPage />} />
        <Route path="/weather" element={<WeatherPage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/users" element={<UsersPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </EnterpriseShell>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <ProtectedRoutes />
      </AuthProvider>
    </ToastProvider>
  );
}
