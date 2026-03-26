import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ClientDetail from "./pages/ClientDetail";
import ClientList from "./pages/ClientList";
import Dashboard from "./pages/Dashboard";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/clients" element={<ClientList />} />
          <Route path="/clients/:id" element={<ClientDetail />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
