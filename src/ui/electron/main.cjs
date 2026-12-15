const { app, BrowserWindow, clipboard, globalShortcut, ipcMain, shell } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const BACKEND_SCRIPT = path.resolve(__dirname, '..', '..', 'backend', 'main.py');
const DIST_INDEX = path.resolve(__dirname, '..', 'dist', 'index.html');

let mainWindow = null;
let backendProcess = null;
let backendBuffer = '';
let nextRequestId = 1;
const pendingRequests = new Map();

function pythonExecutable() {
  if (process.env.POE2_PYTHON) return process.env.POE2_PYTHON;
  return process.platform === 'win32' ? 'python' : 'python3';
}

function handleBackendLine(line) {
  let message;
  try {
    message = JSON.parse(line);
  } catch (error) {
    process.stderr.write(`[backend] invalid JSON frame: ${line}\n`);
    return;
  }
  const pending = pendingRequests.get(message.id);
  if (!pending) return;
  pendingRequests.delete(message.id);
  if (message.error) {
    const error = new Error(message.error.message || 'Backend request failed');
    error.code = message.error.type || 'backend_error';
    pending.reject(error);
    return;
  }
  pending.resolve(message.result);
}

function rejectAllPending(message) {
  for (const { reject } of pendingRequests.values()) {
    reject(new Error(message));
  }
  pendingRequests.clear();
}

function startBackend() {
  if (backendProcess) return;
  backendProcess = spawn(pythonExecutable(), ['-u', BACKEND_SCRIPT], {
    stdio: ['pipe', 'pipe', 'pipe'],
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
  });
  backendProcess.stdout.setEncoding('utf8');
  backendProcess.stdout.on('data', (chunk) => {
    backendBuffer += chunk;
    let newlineIndex = backendBuffer.indexOf('\n');
    while (newlineIndex !== -1) {
      const line = backendBuffer.slice(0, newlineIndex).trim();
      backendBuffer = backendBuffer.slice(newlineIndex + 1);
      if (line) handleBackendLine(line);
      newlineIndex = backendBuffer.indexOf('\n');
    }
  });
  backendProcess.stderr.setEncoding('utf8');
  backendProcess.stderr.on('data', (chunk) => {
    process.stderr.write(`[backend] ${chunk}`);
  });
  backendProcess.on('exit', (code) => {
    rejectAllPending(`Backend process exited with code ${code}`);
    backendProcess = null;
  });
  backendProcess.on('error', (error) => {
    rejectAllPending(`Unable to start backend: ${error.message}`);
    backendProcess = null;
  });
}

function callBackend(method, params = {}) {
  if (!backendProcess) startBackend();
  const processRef = backendProcess;
  if (!processRef || !processRef.stdin.writable) {
    return Promise.reject(new Error('Backend process is not running'));
  }
  const id = nextRequestId++;
  return new Promise((resolve, reject) => {
    pendingRequests.set(id, { resolve, reject });
    processRef.stdin.write(`${JSON.stringify({ id, method, params })}\n`, (error) => {
      if (error) {
        pendingRequests.delete(id);
        reject(error);
      }
    });
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1120,
    height: 780,
    minWidth: 920,
    minHeight: 640,
    backgroundColor: '#12100e',
    title: 'PoE 2 Trade Companion',
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  });

  const devServerUrl = process.env.VITE_DEV_SERVER_URL;
  if (devServerUrl) {
    void mainWindow.loadURL(devServerUrl);
  } else if (!app.isPackaged && !fs.existsSync(DIST_INDEX)) {
    void mainWindow.loadURL('http://localhost:5173');
  } else {
    void mainWindow.loadFile(DIST_INDEX);
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    void shell.openExternal(url);
    return { action: 'deny' };
  });
}

function registerHotkey() {
  const registered = globalShortcut.register('CommandOrControl+D', () => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('hotkey:pressed');
    }
  });
  if (!registered) {
    process.stderr.write('[shell] Ctrl+D global shortcut is already taken by another application.\n');
  }
}

app.whenReady().then(() => {
  startBackend();

  ipcMain.handle('backend:request', async (_event, payload = {}) => {
    const { method, params } = payload;
    if (typeof method !== 'string' || !method) {
      throw new Error('Backend method is required');
    }
    const requestParams = { ...(params || {}) };
    if (method === 'price_check' && requestParams.text === undefined) {
      // One key press -> exactly one clipboard read -> one backend price check.
      requestParams.text = clipboard.readText();
    }
    return callBackend(method, requestParams);
  });

  createWindow();
  registerHotkey();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
  if (backendProcess && backendProcess.stdin.writable) {
    backendProcess.stdin.end();
  }
  if (backendProcess) {
    backendProcess.kill();
    backendProcess = null;
  }
});
