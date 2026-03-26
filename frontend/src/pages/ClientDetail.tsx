import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import {
  bulkCreateItems,
  createItem,
  deleteItem,
  getClient,
  getClientLogs,
  getItems,
  triggerSearch,
} from "../api/client";
import SendLogTable from "../components/SendLogTable";
import StatsCard from "../components/StatsCard";
import type { ClientWithStats, MonitoredItem, SendLog } from "../types";

type Tab = "items" | "logs";

export default function ClientDetail() {
  const { id } = useParams<{ id: string }>();
  const [client, setClient] = useState<ClientWithStats | null>(null);
  const [items, setItems] = useState<MonitoredItem[]>([]);
  const [logs, setLogs] = useState<SendLog[]>([]);
  const [tab, setTab] = useState<Tab>("items");
  const [searching, setSearching] = useState(false);
  const [searchMsg, setSearchMsg] = useState("");

  // Add item form
  const [showAddForm, setShowAddForm] = useState(false);
  const [newType, setNewType] = useState<string>("processo");
  const [newValue, setNewValue] = useState("");
  const [bulkMode, setBulkMode] = useState(false);

  const load = () => {
    if (!id) return;
    getClient(id).then(setClient).catch(console.error);
    getItems(id).then(setItems).catch(console.error);
    getClientLogs(id).then(setLogs).catch(console.error);
  };

  useEffect(load, [id]);

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id) return;

    if (bulkMode) {
      const values = newValue
        .split("\n")
        .map((v) => v.trim())
        .filter(Boolean);
      await bulkCreateItems(id, { item_type: newType, values });
    } else {
      await createItem(id, { item_type: newType, value: newValue.trim() });
    }
    setNewValue("");
    setShowAddForm(false);
    load();
  };

  const handleDelete = async (itemId: string) => {
    await deleteItem(itemId);
    load();
  };

  const handleSearch = async () => {
    if (!id) return;
    setSearching(true);
    setSearchMsg("");
    try {
      const result = await triggerSearch(id);
      setSearchMsg(result.message);
      load();
    } catch (err: any) {
      setSearchMsg("Erro: " + (err.response?.data?.detail || err.message));
    } finally {
      setSearching(false);
    }
  };

  if (!client) return <p className="text-gray-500">Carregando...</p>;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{client.name}</h1>
          <p className="text-gray-500 text-sm">{client.email}</p>
        </div>
        <button
          onClick={handleSearch}
          disabled={searching}
          className="bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
        >
          {searching ? "Buscando..." : "Buscar Agora"}
        </button>
      </div>

      {searchMsg && (
        <div className="bg-blue-50 border border-blue-200 rounded-md p-3 mb-4 text-sm text-blue-800">
          {searchMsg}
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
        <StatsCard label="Processos" value={client.total_processos} color="blue" />
        <StatsCard label="Termos" value={client.total_termos} color="green" />
        <StatsCard label="Pessoas" value={client.total_pessoas} color="yellow" />
        <StatsCard label="Envios" value={client.total_sends} color="blue" />
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200 mb-4">
        <div className="flex gap-4">
          {(["items", "logs"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`pb-2 text-sm font-medium border-b-2 transition-colors ${
                tab === t
                  ? "border-blue-600 text-blue-600"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
            >
              {t === "items" ? `Itens Monitorados (${items.length})` : `Historico de Envios (${logs.length})`}
            </button>
          ))}
        </div>
      </div>

      {/* Items tab */}
      {tab === "items" && (
        <div className="bg-white rounded-lg shadow">
          <div className="p-4 border-b border-gray-200 flex justify-between items-center">
            <h3 className="font-semibold text-gray-800">Itens Monitorados</h3>
            <button
              onClick={() => setShowAddForm(!showAddForm)}
              className="bg-green-600 text-white px-3 py-1.5 rounded text-sm hover:bg-green-700"
            >
              {showAddForm ? "Cancelar" : "Adicionar"}
            </button>
          </div>

          {showAddForm && (
            <form onSubmit={handleAddItem} className="p-4 bg-gray-50 border-b">
              <div className="flex gap-3 items-end flex-wrap">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">
                    Tipo
                  </label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value)}
                    className="border border-gray-300 rounded px-2 py-1.5 text-sm"
                  >
                    <option value="processo">Processo</option>
                    <option value="termo">Termo</option>
                    <option value="pessoa">Pessoa</option>
                  </select>
                </div>
                <div className="flex-1">
                  <label className="block text-xs font-medium text-gray-600 mb-1">
                    {bulkMode ? "Valores (1 por linha)" : "Valor"}
                  </label>
                  {bulkMode ? (
                    <textarea
                      value={newValue}
                      onChange={(e) => setNewValue(e.target.value)}
                      rows={5}
                      className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm"
                      placeholder="Um valor por linha..."
                    />
                  ) : (
                    <input
                      type="text"
                      value={newValue}
                      onChange={(e) => setNewValue(e.target.value)}
                      required
                      className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm"
                      placeholder="Numero do processo, termo ou nome..."
                    />
                  )}
                </div>
                <label className="flex items-center gap-1 text-xs text-gray-600">
                  <input
                    type="checkbox"
                    checked={bulkMode}
                    onChange={(e) => setBulkMode(e.target.checked)}
                  />
                  Bulk
                </label>
                <button
                  type="submit"
                  className="bg-blue-600 text-white px-3 py-1.5 rounded text-sm hover:bg-blue-700"
                >
                  Salvar
                </button>
              </div>
            </form>
          )}

          <table className="min-w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-2 text-left font-medium text-gray-600">
                  Tipo
                </th>
                <th className="px-4 py-2 text-left font-medium text-gray-600">
                  Valor
                </th>
                <th className="px-4 py-2 text-left font-medium text-gray-600">
                  Tribunal
                </th>
                <th className="px-4 py-2 text-right font-medium text-gray-600">
                  Acoes
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {items.slice(0, 100).map((item) => (
                <tr key={item.id} className="hover:bg-gray-50">
                  <td className="px-4 py-2">
                    <span
                      className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${
                        item.item_type === "processo"
                          ? "bg-blue-100 text-blue-800"
                          : item.item_type === "termo"
                          ? "bg-green-100 text-green-800"
                          : "bg-yellow-100 text-yellow-800"
                      }`}
                    >
                      {item.item_type}
                    </span>
                  </td>
                  <td className="px-4 py-2 font-mono text-xs">{item.value}</td>
                  <td className="px-4 py-2 text-gray-500">
                    {item.tribunal || "Todos"}
                  </td>
                  <td className="px-4 py-2 text-right">
                    <button
                      onClick={() => handleDelete(item.id)}
                      className="text-red-600 hover:text-red-800 text-xs"
                    >
                      Remover
                    </button>
                  </td>
                </tr>
              ))}
              {items.length > 100 && (
                <tr>
                  <td
                    colSpan={4}
                    className="px-4 py-2 text-center text-gray-400 text-xs"
                  >
                    Mostrando 100 de {items.length} itens
                  </td>
                </tr>
              )}
              {!items.length && (
                <tr>
                  <td
                    colSpan={4}
                    className="px-4 py-8 text-center text-gray-400"
                  >
                    Nenhum item monitorado.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Logs tab */}
      {tab === "logs" && (
        <div className="bg-white rounded-lg shadow p-4">
          <SendLogTable logs={logs} />
        </div>
      )}
    </div>
  );
}
