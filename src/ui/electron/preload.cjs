const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('poe2Companion', {
  request: (method, params) => ipcRenderer.invoke('backend:request', { method, params }),
  onHotkey: (callback) => {
    const listener = () => {
      callback();
    };
    ipcRenderer.on('hotkey:pressed', listener);
    return () => {
      ipcRenderer.removeListener('hotkey:pressed', listener);
    };
  },
});
