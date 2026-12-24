import axiosClient from "./axiosClient.js";

export const snapshotApi = {
  /**
   * Take a snapshot for the given year+month (or current month).
   */
  async take({ year, month } = {}) {
    const body = {};
    if (year != null) body.year = year;
    if (month != null) body.month = month;

    const { data } = await axiosClient.post("/snapshot/take", body);
    return data;
  },

  /**
   * List all snapshots (oldest first).
   */
  async list() {
    const { data } = await axiosClient.get("/snapshot/list");
    return data;
  },

  /**
   * Download the multi-sheet Monthly R&D Excel.
   */
  async downloadMonthlyRd() {
    const response = await axiosClient.get("/export/monthly-rd", {
      responseType: "blob",
    });

    const disposition = response.headers["content-disposition"] || "";
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match?.[1] || `monthly_rd_${Date.now()}.xlsx`;

    const blob = new Blob([response.data], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => window.URL.revokeObjectURL(url), 1000);

    return filename;
  },
};