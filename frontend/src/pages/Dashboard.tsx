import { useEffect, useState } from "react";
import { getAllLogs, getDashboardStats } from "../api/client";
import SendLogTable from "../components/SendLogTable";
import StatsCard from "../components/StatsCard";
import type { DashboardStats, SendLog } from "../types";

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [logs, setLogs] = useState<SendLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getDashboardStats(), getAllLogs()])
      .then(([s, l]) => {
        setStats(s);
        setLogs(l);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-gray-500">Carregando...</p>;

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Dashboard</h1>

      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatsCard label="Clientes Ativos" value={stats.total_clients} color="blue" />
          <StatsCard label="Itens Monitorados" value={stats.total_items} color="green" />
          <StatsCard label="Envios Hoje" value={stats.sends_today} color="yellow" />
          <StatsCard
            label="Falhas Hoje"
            value={stats.sends_failed_today}
            color="red"
          />
        </div>
      )}

      <div className="bg-white rounded-lg shadow p-4">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">
          Ultimos Envios
        </h2>
        <SendLogTable logs={logs.slice(0, 20)} />
      </div>
    </div>
  );
}
