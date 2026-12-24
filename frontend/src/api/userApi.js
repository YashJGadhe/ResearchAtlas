import axiosClient from "./axiosClient.js";

export const userApi = {
  async list() {
    const { data } = await axiosClient.get("/users");
    return data;
  },

  async listDeleted() {
    const { data } = await axiosClient.get("/users/deleted");
    return data;
  },

  async getOne(id) {
    const { data } = await axiosClient.get(`/users/${id}`);
    return data;
  },

  // NEW — dashboard stats
  async getStats() {
    const { data } = await axiosClient.get("/users/stats");
    return data;
  },

  async update(id, payload) {
    const { data } = await axiosClient.patch(`/users/${id}`, payload);
    return data;
  },

  async remove(id) {
    const { data } = await axiosClient.delete(`/users/${id}`);
    return data;
  },

  async restore(id) {
    const { data } = await axiosClient.post(`/users/${id}/restore`);
    return data;
  },

  /** Admin: reset a user's password to a temporary one */
  async resetPassword(id) {
    const { data } = await axiosClient.post(`/users/${id}/reset-password`);
    return data;
  },

  /** Create the CSE service admin account (idempotent) */
  async createServiceAdmin() {
    const { data } = await axiosClient.post("/users/create-service-admin");
    return data;
  },

};