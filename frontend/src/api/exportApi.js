import axiosClient from "./axiosClient.js";

export const exportApi = {
  async downloadExcel() {
    return _downloadBlob("/export/excel", "citation_report");
  },

  async downloadAnalytics() {
    return _downloadBlob("/export/analytics", "analytics");
  },

  async downloadDepartmentRd() {
    return _downloadBlob("/export/department-rd", "department_rd");
  },
};

async function _downloadBlob(endpoint, prefix) {
  const response = await axiosClient.get(endpoint, {
    responseType: "blob",
  });

  const disposition = response.headers["content-disposition"] || "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match?.[1] || `${prefix}_${Date.now()}.xlsx`;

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
}