/**
 * Notifications API — thin wrapper around /notifications endpoints.
 */

import axiosClient from "./axiosClient.js";

export const notificationApi = {
  /** Fetch a page of notifications. */
  async list({ unreadOnly = false, limit = 30, offset = 0, type = null } = {}) {
    const params = { unread_only: unreadOnly, limit, offset };
    if (type) params.type = type;
    const { data } = await axiosClient.get("/notifications", { params });
    return data; // { items, total, unread_count }
  },

  /** Just the unread count — cheap polling endpoint. */
  async unreadCount() {
    const { data } = await axiosClient.get("/notifications/unread-count");
    return data.count;
  },

  async markRead(id) {
    const { data } = await axiosClient.patch(`/notifications/${id}/read`);
    return data;
  },

  async markAllRead() {
    const { data } = await axiosClient.post("/notifications/read-all");
    return data.updated;
  },

  async deleteOne(id) {
    const { data } = await axiosClient.delete(`/notifications/${id}`);
    return data;
  },

  async clearAll() {
    const { data } = await axiosClient.delete("/notifications");
    return data.deleted;
  },
};