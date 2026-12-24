import axiosClient from "./axiosClient.js";

export const facultyApi = {
  // ---------- Active faculty ----------
  async list() {
    const { data } = await axiosClient.get("/faculty");
    return data;
  },

  async getOne(id) {
    const { data } = await axiosClient.get(`/faculty/${id}`);
    return data;
  },

  // ---------- Deleted faculty (admin) ----------
  async listDeleted() {
    const { data } = await axiosClient.get("/faculty/deleted");
    return data;
  },

  // ---------- Metrics ----------
  async getAllMetrics() {
    const { data } = await axiosClient.get("/faculty/metrics");
    return data;
  },

  async getMetrics(id) {
    const { data } = await axiosClient.get(`/faculty/${id}/metrics`);
    return data;
  },

  async getHistory(id, limit = 50) {
    const { data } = await axiosClient.get(
      `/faculty/${id}/history?limit=${limit}`
    );
    return data;
  },

  // ---------- Mutations (admin) ----------
  async update(id, payload) {
    const { data } = await axiosClient.patch(`/faculty/${id}`, payload);
    return data;
  },

  async remove(id) {
    const { data } = await axiosClient.delete(`/faculty/${id}`);
    return data;
  },

  async restore(id) {
    const { data } = await axiosClient.post(`/faculty/${id}/restore`);
    return data;
  },

  // ---------- Fetch from external sources ----------
  async fetchAll() {
    const { data } = await axiosClient.post("/faculty/fetch-all");
    return data;
  },

  async fetchOne(id) {
    const { data } = await axiosClient.post(`/faculty/${id}/fetch`);
    return data;
  },

  /** GET /faculty/{id}/analytics — year-wise analytics for charts */
  async getAnalytics(id) {
    const { data } = await axiosClient.get(`/faculty/${id}/analytics`);
    return data;
  },
};