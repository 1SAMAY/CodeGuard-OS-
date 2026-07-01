const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("codeguard", {
  apiBaseUrl: process.env.CODEGUARD_API_BASE_URL || "http://127.0.0.1:8765"
});
