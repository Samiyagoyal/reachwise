import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ToastProvider } from "./components/Toasts";
import { DashboardPage } from "./pages/DashboardPage";
import { ContactsPage } from "./pages/ContactsPage";
import { QueuePage } from "./pages/QueuePage";
import { ImportPage } from "./pages/ImportPage";
import { api } from "./api";

export default function App() {
  const [lastSynced, setLastSynced] = useState<string | undefined>();

  useEffect(() => {
    api.dashboard().then((d) => setLastSynced(d.last_synced_at));
  }, []);

  return (
    <BrowserRouter>
      <ToastProvider>
      <AppShell lastSynced={lastSynced}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/contacts" element={<ContactsPage />} />
          <Route path="/queue" element={<QueuePage />} />
          <Route path="/import" element={<ImportPage />} />
        </Routes>
      </AppShell>
      </ToastProvider>
    </BrowserRouter>
  );
}
