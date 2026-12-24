import axiosClient from "./axiosClient.js";

export const adminRegistrationApi = {
  /** List pending registrations */
  async list(status = "pending") {
    const { data } = await axiosClient.get("/admin/registrations", {
      params: { status },
    });
    return data;
  },

  /** Count of pending registrations */
  async countPending() {
    const { data } = await axiosClient.get("/admin/registrations/count");
    return data.pending;
  },

  /** Get one registration */
  async getOne(id) {
    const { data } = await axiosClient.get(`/admin/registrations/${id}`);
    return data;
  },

  /** Suggest matching faculty records */
  async suggest(id) {
    const { data } = await axiosClient.get(`/admin/registrations/${id}/suggest`);
    return data;
  },

  /** Approve (link to existing faculty OR create new) */
  async approve(id, { matched_faculty_id, create_new_faculty }) {
    const body = { create_new_faculty: !!create_new_faculty };
    if (matched_faculty_id) body.matched_faculty_id = matched_faculty_id;
    const { data } = await axiosClient.post(
      `/admin/registrations/${id}/approve`,
      body
    );
    return data;
  },

  /** Reject */
  async reject(id, reason = null) {
    const { data } = await axiosClient.post(
      `/admin/registrations/${id}/reject`,
      { reason }
    );
    return data;
  },
};