export const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL ||
  `${typeof window !== "undefined" ? window.location.origin : ""}/api/v1`;

export const TREASURER_BASE_URL =
  process.env.REACT_APP_TREASURER_BASE_URL || API_BASE_URL;

export const FILE_BASE_URL =
  process.env.REACT_APP_FILE_BASE_URL || "/images/";

export const SUPPORT_SERVICE_BASE_URL = (() => {
  if (process.env.REACT_APP_SUPPORT_SERVICE_BASE_URL) {
    return process.env.REACT_APP_SUPPORT_SERVICE_BASE_URL;
  }
  try {
    const url = new URL(API_BASE_URL);
    url.port = "8020";
    url.pathname = "";
    return url.toString().replace(/\/$/, "");
  } catch {
    return API_BASE_URL.replace(/\/api\/v1\/?$/, "");
  }
})();

export const AXIOS_TIMEOUT_MS = 30000;
