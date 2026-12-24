/**
 * Auth API — login, register, current user.
 */

import axiosClient from "./axiosClient.js";

export const authApi = {
  /**
   * Register a new faculty (creates a PENDING registration).
   *
   * Payload fields:
   *   salutation, first_name, last_name, gender, email, password
   *
   * Returns: { message, email, status, note }
   */
  async register({ salutation, first_name, last_name, gender, email, password }) {
    const { data } = await axiosClient.post("/auth/register", {
      salutation,
      first_name,
      last_name,
      gender,
      email,
      password,
    });
    return data;
  },

  /**
   * Login → returns { access_token, token_type, user }
   */
  async login({ email, password }) {
    const { data } = await axiosClient.post("/auth/login", {
      email,
      password,
    });
    return data;
  },

  /**
   * Get the currently authenticated user.
   */
  async me() {
    const { data } = await axiosClient.get("/auth/me");
    return data.user;
  },

  /** Change the current user's password */
  async changePassword({ currentPassword, newPassword }) {
    const { data } = await axiosClient.post("/auth/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
    });
    return data;
  },
};
