/**
 * Barrel file — import everything from one place.
 *
 *   import { authApi, facultyApi, exportApi } from "../api";
 */

export { default as axiosClient, tokenStorage } from "./axiosClient.js";
export { authApi } from "./authApi.js";
export { facultyApi } from "./facultyApi.js";
export { exportApi } from "./exportApi.js";