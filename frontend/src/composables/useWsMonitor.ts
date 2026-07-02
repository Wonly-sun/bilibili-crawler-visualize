import { ref, onUnmounted } from "vue";
import type { WsEnvelope } from "@/api/types";

export function useWsMonitor(bvidRef: () => string | null, onMessage: (env: WsEnvelope) => void) {
  const ws = ref<WebSocket | null>(null);
  const connected = ref(false);
  const reconnecting = ref(false);
  let pingTimer: number | null = null;
  let reconnectTimer: number | null = null;
  let backoff = 0;
  let manualClose = false;

  function clearTimers() {
    if (pingTimer) { clearInterval(pingTimer); pingTimer = null; }
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null; }
  }

  function scheduleReconnect() {
    if (manualClose) return;
    reconnecting.value = true;
    const delays = [0, 2000, 5000, 15000, 30000];
    const wait = delays[Math.min(backoff, delays.length - 1)];
    backoff++;
    reconnectTimer = window.setTimeout(connect, wait);
  }

  function connect() {
    const bvid = bvidRef();
    if (!bvid) return;
    manualClose = false;
    try {
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const url = `${proto}://${window.location.host}/ws/monitor/${bvid}`;
      ws.value = new WebSocket(url);
    } catch (e) {
      scheduleReconnect();
      return;
    }

    ws.value.onopen = () => {
      connected.value = true;
      reconnecting.value = false;
      backoff = 0;
      // 心跳
      pingTimer = window.setInterval(() => {
        try {
          ws.value?.send(JSON.stringify({ type: "ping" }));
        } catch {}
      }, 25000);
    };

    ws.value.onmessage = (ev) => {
      try {
        const env = JSON.parse(ev.data) as WsEnvelope;
        onMessage(env);
      } catch (e) {
        console.warn("ws parse error", e);
      }
    };

    ws.value.onclose = () => {
      connected.value = false;
      clearTimers();
      scheduleReconnect();
    };

    ws.value.onerror = () => {
      try { ws.value?.close(); } catch {}
    };
  }

  function disconnect() {
    manualClose = true;
    clearTimers();
    if (ws.value) {
      try { ws.value.send(JSON.stringify({ type: "leave" })); } catch {}
      try { ws.value.close(); } catch {}
      ws.value = null;
    }
  }

  onUnmounted(disconnect);

  return { ws, connected, reconnecting, connect, disconnect };
}