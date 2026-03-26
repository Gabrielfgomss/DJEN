export interface Client {
  id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClientWithStats extends Client {
  total_items: number;
  total_processos: number;
  total_termos: number;
  total_pessoas: number;
  total_sends: number;
  last_send_at: string | null;
}

export interface MonitoredItem {
  id: string;
  client_id: string;
  item_type: "processo" | "termo" | "pessoa";
  value: string;
  tribunal: string | null;
  is_active: boolean;
  created_at: string;
}

export interface SendLog {
  id: string;
  client_id: string;
  job_type: "daily" | "historical" | "manual";
  date_range_start: string;
  date_range_end: string;
  total_rows: number;
  items_matched: number;
  email_sent_to: string;
  email_status: "sent" | "failed";
  error_message: string | null;
  xlsx_filename: string;
  executed_at: string;
}

export interface Schedule {
  id: string;
  client_id: string;
  cron_expression: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DashboardStats {
  total_clients: number;
  total_items: number;
  sends_today: number;
  sends_failed_today: number;
  total_sends: number;
}

export interface SearchResponse {
  message: string;
  total_matches: number;
  xlsx_filename: string | null;
  email_sent: boolean;
}
