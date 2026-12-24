import axiosClient from "./axiosClient.js";

export const profileApi = {
  /** Get the current faculty's profile */
  async getMe() {
    const { data } = await axiosClient.get("/profile/me");
    return data;
  },

  /** Update LinkedIn URL and/or academic identifiers */
  async updateMe({ linkedin_url, identifiers }) {
    const payload = {};
    if (linkedin_url !== undefined) payload.linkedin_url = linkedin_url;
    if (identifiers !== undefined) payload.identifiers = identifiers;

    const { data } = await axiosClient.patch("/profile/me", payload);
    return data;
  },
};