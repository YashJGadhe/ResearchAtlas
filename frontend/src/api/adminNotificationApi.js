/**
 * Admin notification API — quota, scheduler, manual scan, history.
 */

import axiosClient from "./axiosClient.js";

export const adminNotificationApi = {
  // ---------- Quota ----------
  async quota() {
    const { data } = await axiosClient.get("/admin/notifications/quota");
    return data;
  },

  async resetQuota(source = null) {
    const { data } = await axiosClient.post(
      "/admin/notifications/quota/reset",
      { source }
    );
    return data;
  },

  // ---------- Scheduler ----------
  async schedulerStatus() {
    const { data } = await axiosClient.get(
      "/admin/notifications/scheduler/status"
    );
    return data;
  },

  async triggerScan({ sources, facultyId = null }) {
    const { data } = await axiosClient.post("/admin/notifications/scan", {
      sources,
      faculty_id: facultyId,
    });
    return data;
  },

  async stats() {
    const { data } = await axiosClient.get("/admin/notifications/stats");
    return data;
  },

  // ---------- Notification History ----------
  async history({
    type,
    userId,
    emailStatus,
    read,
    dateFrom,
    dateTo,
    search,
    limit = 50,
    offset = 0,
  } = {}) {
    const params = { limit, offset };
    if (type) params.type = type;
    if (userId) params.user_id = userId;
    if (emailStatus) params.email_status = emailStatus;
    if (read !== undefined && read !== null) params.read = read;
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    if (search) params.search = search;
    const { data } = await axiosClient.get("/admin/notifications/history", {
      params,
    });
    return data;
  },

  async historyStats(days = 30) {
    const { data } = await axiosClient.get(
      `/admin/notifications/history/stats?days=${days}`
    );
    return data;
  },

  async recipientHistory(userId, limit = 30) {
    const { data } = await axiosClient.get(
      `/admin/notifications/history/recipient/${userId}?limit=${limit}`
    );
    return data;
  },

  async resendNotifications(notificationIds) {
    const { data } = await axiosClient.post(
      "/admin/notifications/history/resend",
      { notification_ids: notificationIds }
    );
    return data;
  },

  /**
   * Export the filtered notification history as a multi-sheet Excel.
   *
   * Uses `responseType: "blob"` because the response is a binary XLSX
   * file. The browser download is triggered manually here.
   *
   * Returns the filename (parsed from Content-Disposition, or a fallback).
   */
  async exportHistory({
    type,
    userId,
    emailStatus,
    read,
    dateFrom,
    dateTo,
    search,
  } = {}) {
    const params = {};
    if (type) params.type = type;
    if (userId) params.user_id = userId;
    if (emailStatus) params.email_status = emailStatus;
    if (read !== undefined && read !== null) params.read = read;
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    if (search) params.search = search;

    const res = await axiosClient.get(
      "/admin/notifications/history/export",
      { params, responseType: "blob" }
    );

    // ---- Extract filename from Content-Disposition ----
    // Header format: attachment; filename="notification_history_YYYYMMDD_HHMM.xlsx"
    const cd = res.headers?.["content-disposition"] || "";
    let filename = "notification_history.xlsx";
    const match = /filename="?([^";]+)"?/.exec(cd);
    if (match && match[1]) filename = match[1].trim();

    // ---- Trigger the browser download ----
    const blob = new Blob([res.data], {
      type:
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);

    return filename;
  },
};