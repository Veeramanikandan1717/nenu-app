import { Route, Routes } from "react-router";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Header } from "./components/layout/Header";
import { DashboardPage } from "./pages/DashboardPage";
import { TransactionsPage } from "./pages/TransactionsPage";

export default function App() {
  return (
    <div className="min-h-screen">
      <Header />
      <ErrorBoundary>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/transactions" element={<TransactionsPage />} />
          <Route path="*" element={<DashboardPage />} />
        </Routes>
      </ErrorBoundary>
    </div>
  );
}
