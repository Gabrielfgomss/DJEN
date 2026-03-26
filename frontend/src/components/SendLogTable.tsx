import type { SendLog } from "../types";

interface Props {
  logs: SendLog[];
}

export default function SendLogTable({ logs }: Props) {
  if (!logs.length) {
    return <p className="text-gray-500 text-sm py-4">Nenhum envio registrado.</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-2 text-left font-medium text-gray-600">Data</th>
            <th className="px-4 py-2 text-left font-medium text-gray-600">Tipo</th>
            <th className="px-4 py-2 text-left font-medium text-gray-600">Periodo</th>
            <th className="px-4 py-2 text-right font-medium text-gray-600">Linhas</th>
            <th className="px-4 py-2 text-right font-medium text-gray-600">Matches</th>
            <th className="px-4 py-2 text-left font-medium text-gray-600">Email</th>
            <th className="px-4 py-2 text-left font-medium text-gray-600">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200">
          {logs.map((log) => (
            <tr key={log.id} className="hover:bg-gray-50">
              <td className="px-4 py-2 whitespace-nowrap">
                {new Date(log.executed_at).toLocaleString("pt-BR")}
              </td>
              <td className="px-4 py-2">
                <span
                  className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${
                    log.job_type === "daily"
                      ? "bg-blue-100 text-blue-800"
                      : log.job_type === "historical"
                      ? "bg-purple-100 text-purple-800"
                      : "bg-gray-100 text-gray-800"
                  }`}
                >
                  {log.job_type}
                </span>
              </td>
              <td className="px-4 py-2 whitespace-nowrap">
                {log.date_range_start}
                {log.date_range_start !== log.date_range_end &&
                  ` a ${log.date_range_end}`}
              </td>
              <td className="px-4 py-2 text-right">{log.total_rows}</td>
              <td className="px-4 py-2 text-right">{log.items_matched}</td>
              <td className="px-4 py-2 text-gray-500">{log.email_sent_to}</td>
              <td className="px-4 py-2">
                <span
                  className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${
                    log.email_status === "sent"
                      ? "bg-green-100 text-green-800"
                      : "bg-red-100 text-red-800"
                  }`}
                >
                  {log.email_status === "sent" ? "Enviado" : "Falha"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
