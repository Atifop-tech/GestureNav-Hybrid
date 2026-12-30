const URL_ = "ws://127.0.0.1:8765";
const ACTIONS = { BACK: "goBack", FORWARD: "goForward" };
const $ = (id) => document.getElementById(id);
let socket = null;
let retry = null;
let delay = 1000;
let wanted = false;

function show(state, message) {
  $("state").textContent = state;
  $("state").className = state === "Online" ? "online" : "";
  $("message").textContent = message;
  $("toggle").textContent = wanted ? "Disconnect" : "Connect";
}

async function navigate(command) {
  try {
    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    if (!tab) throw new Error("No active tab");
    await chrome.tabs[ACTIONS[command]](tab.id);
    $("result").textContent = `${command} done.`;
    return true;
  } catch (error) {
    $("result").textContent = `${command} not possible: ${error.message}`;
    return false;
  }
}

function connect() {
  clearTimeout(retry);
  const ws = new WebSocket(URL_);
  socket = ws;
  show("Connecting", "Looking for the Python controller.");
  ws.onopen = () => {
    delay = 1000;
    show("Online", "Connected to the Python controller.");
  };
  ws.onmessage = async (event) => {
    if (ws !== socket) return;
    let data;
    try { data = JSON.parse(event.data); } catch { data = null; }
    if (data?.type !== "command" || !Object.hasOwn(ACTIONS, data.command)) {
      $("result").textContent = "Ignored an invalid message.";
      return;
    }
    $("last").textContent = data.command;
    const ok = await navigate(data.command);
    if (ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "result", command: data.command, ok }));
    }
  };
  ws.onclose = (event) => {
    if (ws !== socket) return;
    if (event.code === 4000) {
      wanted = false;
      show("Offline", "Another GestureNav panel took over. Connect to use this one.");
    } else {
      show("Offline", `Controller not reachable. Retrying in ${delay / 1000} s; check that controller.py is running.`);
      retry = setTimeout(connect, delay);
      delay = Math.min(delay * 2, 15000);
    }
  };
}

$("toggle").onclick = () => {
  wanted = !wanted;
  clearTimeout(retry);
  delay = 1000;
  if (wanted) {
    connect();
  } else {
    const old = socket;
    socket = null;
    old?.close();
    show("Offline", "Disconnected.");
  }
};
$("back").onclick = () => navigate("BACK");
$("forward").onclick = () => navigate("FORWARD");
