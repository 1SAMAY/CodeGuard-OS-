const { app, BrowserWindow, Menu, Tray, dialog, nativeImage, net, protocol, shell } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const nodeNet = require("net");
const path = require("path");
const { pathToFileURL } = require("url");

const APP_HOST = "codeguard-os";
const DEFAULT_API_PORT = Number(process.env.CODEGUARD_API_PORT || 8765);

let mainWindow = null;
let tray = null;
let backendProcess = null;
let appLogPath = null;
let isQuitting = false;
let restartAttempts = 0;
let apiPort = DEFAULT_API_PORT;
let apiBaseUrl = `http://127.0.0.1:${apiPort}`;

protocol.registerSchemesAsPrivileged([
  {
    scheme: "app",
    privileges: {
      standard: true,
      secure: true,
      supportFetchAPI: true,
      corsEnabled: true,
      stream: true
    }
  }
]);

function getUserDataRoot() {
  return path.join(app.getPath("documents"), "CodeGuard OS");
}

function ensureDirectory(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function ensureUserDataFolders() {
  const root = getUserDataRoot();
  for (const folder of ["data", "uploads", "reports", "logs", "cache", "settings"]) {
    ensureDirectory(path.join(root, folder));
  }
  appLogPath = path.join(root, "logs", "app.log");
  log(`User data root: ${root}`);
  return root;
}

function log(message) {
  const line = `${new Date().toISOString()} ${message}\n`;
  if (appLogPath) {
    try {
      fs.appendFileSync(appLogPath, line, "utf8");
    } catch {
      process.stderr.write(line);
    }
  } else {
    process.stderr.write(line);
  }
}

function getResourcePath(...segments) {
  if (app.isPackaged) {
    return path.join(process.resourcesPath, ...segments);
  }
  return path.join(__dirname, "..", "build-resources", ...segments);
}

function getAssetPath(fileName) {
  return path.join(__dirname, "..", "assets", fileName);
}

function getFrontendDir() {
  return getResourcePath("frontend");
}

function getBackendExecutable() {
  const executable = process.platform === "win32" ? "codeguard-backend.exe" : "codeguard-backend";
  return getResourcePath("backend", executable);
}

function setApiPort(port) {
  apiPort = port;
  apiBaseUrl = `http://127.0.0.1:${apiPort}`;
  process.env.CODEGUARD_API_PORT = String(apiPort);
  process.env.CODEGUARD_API_BASE_URL = apiBaseUrl;
}

function isPortAvailable(port) {
  return new Promise((resolve) => {
    const server = nodeNet.createServer();
    server.once("error", () => resolve(false));
    server.once("listening", () => {
      server.close(() => resolve(true));
    });
    server.listen(port, "127.0.0.1");
  });
}

async function chooseApiPort() {
  for (let offset = 0; offset < 100; offset += 1) {
    const candidate = DEFAULT_API_PORT + offset;
    if (await isPortAvailable(candidate)) {
      setApiPort(candidate);
      log(`Using backend port: ${apiPort}`);
      return;
    }
  }

  throw new Error("No available local scanner port found.");
}

function healthCheck() {
  return new Promise((resolve, reject) => {
    const request = http.get(`${apiBaseUrl}/health`, { timeout: 1000 }, (response) => {
      response.resume();
      if (response.statusCode && response.statusCode >= 200 && response.statusCode < 500) {
        resolve();
      } else {
        reject(new Error(`Health returned ${response.statusCode}`));
      }
    });

    request.on("timeout", () => {
      request.destroy(new Error("Health check timed out"));
    });
    request.on("error", reject);
  });
}

async function waitForBackend(timeoutMs = 5000) {
  const startedAt = Date.now();
  let lastError = null;

  while (Date.now() - startedAt < timeoutMs) {
    try {
      await healthCheck();
      return;
    } catch (error) {
      lastError = error;
      await new Promise((resolve) => setTimeout(resolve, 250));
    }
  }

  throw lastError || new Error("Backend did not become healthy.");
}

function buildBackendEnv(userDataRoot) {
  return {
    ...process.env,
    APP_NAME: "CodeGuard OS",
    APP_VERSION: app.getVersion(),
    CODEGUARD_DESKTOP: "1",
    CODEGUARD_API_PORT: String(apiPort),
    CODEGUARD_USER_DATA_DIR: userDataRoot,
    CODEGUARD_API_BASE_URL: apiBaseUrl,
    SQLITE_PATH: path.join(userDataRoot, "data", "codeguard.db"),
    UPLOAD_DIR: path.join(userDataRoot, "uploads"),
    REPORT_DIR: path.join(userDataRoot, "reports"),
    LOG_DIR: path.join(userDataRoot, "logs"),
    CACHE_DIR: path.join(userDataRoot, "cache"),
    SETTINGS_DIR: path.join(userDataRoot, "settings"),
    ALLOWED_ORIGINS: "app://codeguard-os,null,http://localhost:3000,http://127.0.0.1:3000",
    PYTHONUNBUFFERED: "1"
  };
}

function startBackend(userDataRoot) {
  if (backendProcess && !backendProcess.killed) {
    return;
  }

  const backendPath = getBackendExecutable();
  if (!fs.existsSync(backendPath)) {
    throw new Error(`Backend executable not found: ${backendPath}`);
  }

  log(`Starting backend: ${backendPath}`);
  backendProcess = spawn(backendPath, [], {
    cwd: path.dirname(backendPath),
    env: buildBackendEnv(userDataRoot),
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe"]
  });

  backendProcess.stdout.on("data", (data) => log(`backend stdout: ${data.toString().trim()}`));
  backendProcess.stderr.on("data", (data) => log(`backend stderr: ${data.toString().trim()}`));
  backendProcess.on("error", (error) => log(`Backend process error: ${error.message}`));
  backendProcess.on("exit", (code, signal) => {
    log(`Backend exited with code=${code} signal=${signal}`);
    backendProcess = null;

    if (!isQuitting) {
      restartBackend(userDataRoot);
    }
  });
}

function restartBackend(userDataRoot) {
  restartAttempts += 1;
  if (restartAttempts > 3) {
    dialog
      .showMessageBox({
        type: "error",
        title: "Unable to start scanner",
        message: "Unable to start scanner.",
        detail: "Reason:\n\nBackend failed to initialize.\n\nRetry?",
        buttons: ["Retry", "Exit"],
        defaultId: 0,
        cancelId: 1
      })
      .then(({ response }) => {
        if (response === 0) {
          restartAttempts = 0;
          startBackend(userDataRoot);
        } else {
          app.quit();
        }
      });
    return;
  }

  setTimeout(() => {
    try {
      startBackend(userDataRoot);
    } catch (error) {
      log(`Backend restart failed: ${error.message}`);
      restartBackend(userDataRoot);
    }
  }, 1000);
}

function stopBackend() {
  if (!backendProcess) {
    return;
  }

  log("Stopping backend");
  const child = backendProcess;
  backendProcess = null;
  child.kill();
}

function registerFrontendProtocol() {
  protocol.handle("app", async (request) => {
    const url = new URL(request.url);
    if (url.host !== APP_HOST) {
      return new Response("Not found", { status: 404 });
    }

    const frontendDir = getFrontendDir();
    const pathname = decodeURIComponent(url.pathname || "/");
    const relativePath = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
    const candidates = [
      path.join(frontendDir, relativePath),
      path.join(frontendDir, relativePath, "index.html"),
      path.join(frontendDir, `${relativePath}.html`),
      path.join(frontendDir, "index.html")
    ];

    const filePath = candidates.find((candidate) => {
      try {
        return fs.statSync(candidate).isFile();
      } catch {
        return false;
      }
    });

    if (!filePath) {
      log(`Frontend file not found for ${request.url}`);
      return new Response("Not found", { status: 404 });
    }

    return net.fetch(pathToFileURL(filePath).toString());
  });
}

function createMenu() {
  const template = [
    {
      label: "File",
      submenu: [
        {
          label: "Open Logs",
          click: () => {
            if (appLogPath) {
              shell.showItemInFolder(appLogPath);
            }
          }
        },
        { type: "separator" },
        { role: "quit" }
      ]
    },
    {
      label: "View",
      submenu: [
        { role: "reload" },
        { role: "togglefullscreen" }
      ]
    },
    {
      label: "Help",
      submenu: [
        {
          label: "About CodeGuard OS",
          click: () => {
            dialog.showMessageBox({
              type: "info",
              title: "About CodeGuard OS",
              message: "CodeGuard OS",
              detail: `Version ${app.getVersion()}\nLocal desktop security scanner.`
            });
          }
        }
      ]
    }
  ];

  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

function createTray() {
  const icon = nativeImage.createFromPath(getAssetPath("icon.ico"));
  tray = new Tray(icon);
  tray.setToolTip("CodeGuard OS");
  tray.setContextMenu(
    Menu.buildFromTemplate([
      {
        label: "Show CodeGuard OS",
        click: () => {
          if (mainWindow) {
            mainWindow.show();
            mainWindow.focus();
          }
        }
      },
      { type: "separator" },
      {
        label: "Quit",
        click: () => {
          isQuitting = true;
          app.quit();
        }
      }
    ])
  );
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 960,
    minHeight: 640,
    title: "CodeGuard OS",
    icon: getAssetPath("icon.ico"),
    show: false,
    backgroundColor: "#f7f7f4",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  });

  mainWindow.once("ready-to-show", () => {
    mainWindow.show();
  });

  mainWindow.webContents.on("did-fail-load", (_event, code, description, url) => {
    log(`Frontend failed to load ${url}: ${code} ${description}`);
  });

  mainWindow.webContents.on("console-message", (_event, level, message, line, sourceId) => {
    if (level >= 2) {
      log(`Frontend console ${level}: ${message} (${sourceId}:${line})`);
    }
  });

  mainWindow.webContents.on("render-process-gone", (_event, details) => {
    log(`Frontend renderer exited: ${details.reason}`);
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  mainWindow.loadURL(`app://${APP_HOST}/`);
}

async function showStartupFailure(error, userDataRoot) {
  log(`Startup failed: ${error.stack || error.message}`);
  const { response } = await dialog.showMessageBox({
    type: "error",
    title: "Unable to start scanner",
    message: "Unable to start scanner.",
    detail: `Reason:\n\n${error.message}\n\nRetry?`,
    buttons: ["Retry", "Exit"],
    defaultId: 0,
    cancelId: 1
  });

  if (response === 0) {
    await boot(userDataRoot);
  } else {
    app.quit();
  }
}

async function boot(existingUserDataRoot) {
  const userDataRoot = existingUserDataRoot || ensureUserDataFolders();
  log("Application startup");

  try {
    await chooseApiPort();
    startBackend(userDataRoot);
    await waitForBackend();
    restartAttempts = 0;
    createWindow();
  } catch (error) {
    await showStartupFailure(error, userDataRoot);
  }
}

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => {
  isQuitting = true;
  stopBackend();
  log("Application shutdown");
});

process.on("uncaughtException", (error) => {
  log(`Unhandled exception: ${error.stack || error.message}`);
});

process.on("unhandledRejection", (reason) => {
  log(`Unhandled rejection: ${reason instanceof Error ? reason.stack : String(reason)}`);
});

const gotSingleInstanceLock = app.requestSingleInstanceLock();

if (!gotSingleInstanceLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) {
        mainWindow.restore();
      }
      mainWindow.show();
      mainWindow.focus();
    }
  });

  app.whenReady().then(async () => {
    registerFrontendProtocol();
    createMenu();
    createTray();
    await boot();
  });
}
