const fs = require("fs");
const path = require("path");

const safeTrim = (v) => String(v || "").trim();

const loadEnvFiles = () => {
  let dotenv;
  let dotenvExpand;
  try {
    dotenv = require("dotenv");
    dotenvExpand = require("dotenv-expand");
  } catch (e) {
    return;
  }

  const appDirectory = fs.realpathSync(process.cwd());
  const resolveApp = (relativePath) => path.resolve(appDirectory, relativePath);

  const nodeEnv = safeTrim(process.env.NODE_ENV) || "development";

  const dotenvFiles = [
    `${resolveApp(".env")}.${nodeEnv}.local`,
    `${resolveApp(".env")}.${nodeEnv}`,
    nodeEnv !== "test" ? `${resolveApp(".env")}.local` : null,
    resolveApp(".env"),
  ].filter(Boolean);

  dotenvFiles.forEach((dotenvFile) => {
    if (fs.existsSync(dotenvFile)) {
      dotenvExpand(dotenv.config({ path: dotenvFile }));
    }
  });
};

const getFrontendUrl = () => {
  const host = safeTrim(process.env.HOST) || "localhost";
  const port = safeTrim(process.env.PORT) || "3000";
  const isHttps = safeTrim(process.env.HTTPS).toLowerCase() === "true";
  const proto = isHttps ? "https" : "http";
  return `${proto}://${host}:${port}`;
};

const summarizeEnv = (name, value, { secret = false } = {}) => {
  const v = safeTrim(value);
  if (!v) return `${name}=MISSING`;
  if (secret) return `${name}=PRESENT`;
  return `${name}=${v}`;
};

const main = () => {
  loadEnvFiles();

  const frontendUrl = getFrontendUrl();

  const apiBase = safeTrim(process.env.REACT_APP_API_BASE_URL);
  const treasurerBase = safeTrim(process.env.REACT_APP_TREASURER_BASE_URL);
  const wsUrl = safeTrim(process.env.REACT_APP_NEXUS_WS_URL);

  const missing = [];
  if (!apiBase) missing.push("REACT_APP_API_BASE_URL");
  if (!treasurerBase) missing.push("REACT_APP_TREASURER_BASE_URL");
  if (!wsUrl) missing.push("REACT_APP_NEXUS_WS_URL");

  const lines = [
    "\n=== Admin Panel Startup ===",
    summarizeEnv("NODE_ENV", process.env.NODE_ENV),
    `FRONTEND_URL=${frontendUrl}`,
    `ADMIN_LOGIN=${frontendUrl}/admin/login`,
    `ADMIN_DIAGNOSTICS=${frontendUrl}/admin/diagnostics`,
    "",
    "=== Backend Endpoints (REACT_APP_*) ===",
    summarizeEnv("REACT_APP_API_BASE_URL", apiBase),
    summarizeEnv("REACT_APP_TREASURER_BASE_URL", treasurerBase),
    summarizeEnv("REACT_APP_FILE_BASE_URL", process.env.REACT_APP_FILE_BASE_URL),
    summarizeEnv("REACT_APP_NEXUS_WS_URL", wsUrl),
    summarizeEnv("REACT_APP_ALLOW_DEV_AUTH_BYPASS", process.env.REACT_APP_ALLOW_DEV_AUTH_BYPASS),
    summarizeEnv("REACT_APP_MAPBOX_BASE_URL", process.env.REACT_APP_MAPBOX_BASE_URL),
    summarizeEnv("REACT_APP_MAPBOX_STYLE", process.env.REACT_APP_MAPBOX_STYLE),
    summarizeEnv("REACT_APP_MAPBOX_TOKEN", process.env.REACT_APP_MAPBOX_TOKEN, { secret: true }),
  ];

  process.stdout.write(`${lines.join("\n")}\n`);

  if (missing.length) {
    process.stderr.write(
      `\nERROR: Missing required env var(s): ${missing.join(", ")}\n` +
        "Set them in your shell or in a .env / .env.development file, then re-run npm start.\n\n"
    );
    process.exit(1);
  }
};

main();
