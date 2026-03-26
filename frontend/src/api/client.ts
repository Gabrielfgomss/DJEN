import axios from "axios";
import type {
  Client,
  ClientWithStats,
  DashboardStats,
  MonitoredItem,
  Schedule,
  SearchResponse,
  SendLog,
} from "../types";

const api = axios.create({ baseURL: "/api" });

// Clients
export const getClients = () => api.get<Client[]>("/clients").then((r) => r.data);
export const getClient = (id: string) =>
  api.get<ClientWithStats>(`/clients/${id}`).then((r) => r.data);
export const createClient = (data: { name: string; email: string }) =>
  api.post<Client>("/clients", data).then((r) => r.data);
export const updateClient = (id: string, data: Partial<Client>) =>
  api.put<Client>(`/clients/${id}`, data).then((r) => r.data);
export const deleteClient = (id: string) => api.delete(`/clients/${id}`);

// Monitored Items
export const getItems = (clientId: string) =>
  api.get<MonitoredItem[]>(`/clients/${clientId}/items`).then((r) => r.data);
export const createItem = (
  clientId: string,
  data: { item_type: string; value: string; tribunal?: string }
) => api.post<MonitoredItem>(`/clients/${clientId}/items`, data).then((r) => r.data);
export const bulkCreateItems = (
  clientId: string,
  data: { item_type: string; values: string[]; tribunal?: string }
) => api.post(`/clients/${clientId}/items/bulk`, data).then((r) => r.data);
export const deleteItem = (id: string) => api.delete(`/items/${id}`);

// Send Logs
export const getClientLogs = (clientId: string) =>
  api.get<SendLog[]>(`/clients/${clientId}/logs`).then((r) => r.data);
export const getAllLogs = () => api.get<SendLog[]>("/logs").then((r) => r.data);

// Dashboard
export const getDashboardStats = () =>
  api.get<DashboardStats>("/dashboard/stats").then((r) => r.data);

// Search
export const triggerSearch = (clientId: string, targetDate?: string) =>
  api
    .post<SearchResponse>(`/search/trigger/${clientId}`, {
      target_date: targetDate,
    })
    .then((r) => r.data);
export const historicalSearch = (
  clientId: string,
  dateStart: string,
  dateEnd: string
) =>
  api
    .post<SearchResponse>("/search/historical", {
      client_id: clientId,
      date_start: dateStart,
      date_end: dateEnd,
    })
    .then((r) => r.data);

// Schedules
export const getSchedules = (clientId: string) =>
  api.get<Schedule[]>(`/clients/${clientId}/schedules`).then((r) => r.data);
export const createSchedule = (
  clientId: string,
  data: { cron_expression: string }
) =>
  api
    .post<Schedule>(`/clients/${clientId}/schedules`, data)
    .then((r) => r.data);
export const deleteSchedule = (id: string) => api.delete(`/schedules/${id}`);
