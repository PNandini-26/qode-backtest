import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

export async function runBacktest(payload) {
  const res = await api.post("/api/backtest/run", payload);
  return res.data;
}

export async function getHistory(limit = 20) {
  const res = await api.get(`/api/backtest/history?limit=${limit}`);
  return res.data;
}

export async function getFilterFields() {
  const res = await api.get("/api/meta/filter-fields");
  return res.data;
}

export async function getCompanies() {
  const res = await api.get("/api/meta/companies");
  return res.data;
}

export async function getDbStats() {
  const res = await api.get("/api/meta/stats");
  return res.data;
}

export function exportCsvUrl(runId) {
  return `${API_BASE_URL}/api/backtest/${runId}/export/csv`;
}

export function exportExcelUrl(runId) {
  return `${API_BASE_URL}/api/backtest/${runId}/export/excel`;
}
