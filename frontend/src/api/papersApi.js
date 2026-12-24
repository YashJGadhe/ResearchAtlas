import axiosClient from "./axiosClient.js";

const XLSX_MIME =
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

/**
 * Extract the filename from a Content-Disposition header, then trigger
 * a browser download of the given blob.
 */
function triggerDownload(response, fallbackName) {
  const disposition = response.headers["content-disposition"] || "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match?.[1] || fallbackName;

  const blob = new Blob([response.data], { type: XLSX_MIME });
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

export const papersApi = {
  // ---------- Reads ----------
  async facultyList() {
    const { data } = await axiosClient.get("/papers/faculty-list");
    return data;
  },

  async listForFaculty(facultyId) {
    const { data } = await axiosClient.get(
      `/papers?faculty_id=${encodeURIComponent(facultyId)}`
    );
    return data;
  },

  /**
   * All papers across all active faculty (admin only).
   * @param {"faculty"|"publication"} groupBy - "publication" collapses
   *   cross-faculty co-authored papers into one row.
   */
  async listAllPapers(groupBy = "faculty") {
    const params = groupBy === "publication" ? { group_by: "publication" } : {};
    const { data } = await axiosClient.get("/papers/all", { params });
    return data;
  },

  // ---------- Fetches (admin only) ----------
  async fetchPapers(facultyId, sources = ["orcid"], force = false) {
    const { data } = await axiosClient.post("/papers/fetch", {
      faculty_id: facultyId,
      sources,
      force,
    });
    return data;
  },

  /**
   * Bulk-fetch papers for all active faculty.
   * Long-running — may take 2-5 minutes. Blocks until complete.
   */
  async fetchAllPapers({ sources, force = false, skipRecentHours = 24 } = {}) {
    const { data } = await axiosClient.post(
      "/papers/fetch-all",
      {
        sources,
        force,
        skip_recent_hours: skipRecentHours,
      },
      {
        // Override the default 2-minute timeout — full fetch may run longer
        timeout: 600_000, // 10 minutes
      }
    );
    return data;
  },

  // ---------- Deletes (admin only) ----------
  async clearPapers(facultyId) {
    const { data } = await axiosClient.delete(
      `/papers?faculty_id=${encodeURIComponent(facultyId)}`
    );
    return data;
  },

  /** Delete all papers for one faculty (admin only) */
  async deleteFacultyPapers(facultyId) {
    const { data } = await axiosClient.delete("/papers", {
      params: { faculty_id: facultyId },
    });
    return data; // { deleted: N }
  },

  // ---------- Exports (admin only) ----------
  /** Download filtered papers for one faculty as a multi-sheet Excel. */
  async exportPapers({ facultyId, papers, columns, filters }) {
    const response = await axiosClient.post(
      "/papers/export",
      {
        faculty_id: facultyId,
        papers,
        columns,
        filters,
      },
      { responseType: "blob" }
    );
    return triggerDownload(response, `papers_${Date.now()}.xlsx`);
  },

  /** Download all papers (filtered) as a multi-sheet Excel. */
  async exportAllPapers({ papers, columns, filters }) {
    const response = await axiosClient.post(
      "/papers/export-all",
      { papers, columns, filters },
      { responseType: "blob" }
    );
    return triggerDownload(response, `all_papers_${Date.now()}.xlsx`);
  },

  async exportRd1() {
    const response = await axiosClient.get("/export/rd1", {
      responseType: "blob",
    });
    return triggerDownload(response, `rd1_report_${Date.now()}.xlsx`);
  },

  /**
   * Download IEEE citations as a Word document.
   * Respects the same filters as the Papers page.
   *
   * @param {object} params
   * @param {object} params.filters       — current filter object
   * @param {string|null} params.facultyId — null for all faculty
   * @param {boolean} params.includeAlphabetical
   * @returns {string} the downloaded filename
   */
  async exportIeeeCitations({ filters = {}, facultyId = null, includeAlphabetical = false } = {}) {
    const res = await axiosClient.post(
      "/export/ieee-citations",
      {
        filters,
        faculty_id: facultyId,
        include_alphabetical: includeAlphabetical,
      },
      { responseType: "blob" }
    );

    // Extract filename from Content-Disposition
    const cd = res.headers?.["content-disposition"] || "";
    let filename = "ieee_citations.docx";
    const m = /filename="?([^";]+)"?/.exec(cd);
    if (m && m[1]) filename = m[1].trim();

    // Trigger download
    const blob = new Blob([res.data], {
      type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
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
  
  /** Bulk delete by filters (admin only) */
  async deleteBulk({ facultyId = null, filters }) {
    const { data } = await axiosClient.post("/papers/delete-bulk", {
      faculty_id: facultyId,
      filters,
      confirm: "DELETE",
    });
    return data;
  },
};