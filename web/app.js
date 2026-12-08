const chatLog = document.getElementById("chatLog");
const cmdForm = document.getElementById("cmdForm");
const cmdInput = document.getElementById("cmdInput");
const micBtn = document.getElementById("micBtn");
const statusText = document.getElementById("statusText");
const orbWrap = document.getElementById("orbWrap");
const taskList = document.getElementById("taskList");
const browserVoiceToggle = document.getElementById("browserVoiceToggle");
const serverVoiceToggle = document.getElementById("serverVoiceToggle");

function appendMessage(sender, text) {
  const div = document.createElement("div");
  div.className = `msg ${sender}`;
  div.textContent = text;
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function pickHinataVoice() {
  const voices = window.speechSynthesis ? window.speechSynthesis.getVoices() : [];
  return (
    voices.find((v) => /ana|aria|jenny|nanami|zira|hazel|samantha|female|google us english/i.test(v.name)) ||
    voices.find((v) => v.lang.startsWith("en")) ||
    null
  );
}

if ("speechSynthesis" in window) {
  window.speechSynthesis.onvoiceschanged = () => pickHinataVoice();
}

function speakInBrowser(text) {
  if (!browserVoiceToggle.checked || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  const voice = pickHinataVoice();
  if (voice) utter.voice = voice;
  // Soft, gentle Hinata-style pitch and cadence
  utter.pitch = 1.38;
  utter.rate = 0.92;
  utter.volume = 0.92;
  window.speechSynthesis.speak(utter);
}

async function refreshTasks() {
  try {
    const res = await fetch("/api/tasks");
    const data = await res.json();
    taskList.innerHTML = "";
    if (!data.tasks || data.tasks.length === 0) {
      const li = document.createElement("li");
      li.textContent = "No tasks yet, sensei.";
      taskList.appendChild(li);
      return;
    }
    for (const t of data.tasks) {
      const li = document.createElement("li");
      if (t.done) li.classList.add("done");
      const span = document.createElement("span");
      span.textContent = `#${t.id} ${t.title}`;
      li.appendChild(span);
      if (!t.done) {
        const doneBtn = document.createElement("button");
        doneBtn.className = "chip";
        doneBtn.textContent = "Done";
        doneBtn.onclick = () => sendCommand(`complete task ${t.id}`);
        li.appendChild(doneBtn);
      }
      taskList.appendChild(li);
    }
  } catch {
    // ignore transient errors
  }
}

async function sendCommand(command) {
  const clean = command.trim();
  if (!clean) return;
  appendMessage("user", clean);

  try {
    const res = await fetch("/api/command", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        command: clean,
        speak: serverVoiceToggle.checked,
      }),
    });
    const data = await res.json();
    appendMessage("sunday", data.reply);
    speakInBrowser(data.reply);

    if (data.woke_up) {
      orbWrap.classList.add("awake");
      statusText.textContent = "Awake · Wassap sensei!";
      setTimeout(() => orbWrap.classList.remove("awake"), 2500);
    }
    refreshTasks();
  } catch (err) {
    appendMessage("sunday", `Something went wrong, sensei: ${err.message}`);
  }
}

cmdForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const value = cmdInput.value;
  cmdInput.value = "";
  sendCommand(value);
});

document.querySelectorAll(".chip[data-cmd]").forEach((btn) => {
  btn.addEventListener("click", () => sendCommand(btn.dataset.cmd));
});

// Continuous Web Speech API listener for "Hey Sunday"
let recognition = null;
let listening = false;
let awakeForNext = false;

function initVoice() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    micBtn.disabled = true;
    micBtn.textContent = "Voice not supported in this browser";
    return;
  }

  recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.lang = "en-US";

  recognition.onresult = (event) => {
    const last = event.results[event.results.length - 1];
    if (!last.isFinal) return;
    const transcript = last[0].transcript.trim();
    const lower = transcript.toLowerCase();

    if (lower.includes("hey sunday")) {
      awakeForNext = true;
      sendCommand(transcript);
    } else if (awakeForNext) {
      awakeForNext = false;
      sendCommand(transcript);
    }
  };

  recognition.onerror = (event) => {
    const err = event.error || "unknown";
    if (err === "no-speech") return;
    statusText.textContent = `Mic issue: ${err}`;
    if (err === "not-allowed" || err === "service-not-allowed") {
      listening = false;
      micBtn.classList.remove("active");
      micBtn.textContent = 'Start Voice ("Hey Sunday")';
      orbWrap.classList.remove("listening");
      appendMessage(
        "sunday",
        "U-um, sensei... I don't have microphone permission in this browser. Please allow mic access in the address bar and try again!"
      );
    } else if (err === "audio-capture") {
      listening = false;
      micBtn.classList.remove("active");
      micBtn.textContent = 'Start Voice ("Hey Sunday")';
      orbWrap.classList.remove("listening");
      appendMessage(
        "sunday",
        "U-um, sensei... no working microphone was detected. Check Windows Sound Settings (make sure your real mic, not AudioRelay Virtual Mic, is set as Default)."
      );
    }
  };

  recognition.onend = () => {
    if (listening) {
      try { recognition.start(); } catch {}
    }
  };
}

micBtn.addEventListener("click", async () => {
  if (!recognition) initVoice();
  if (!recognition) return;

  listening = !listening;
  if (listening) {
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop());
      } catch (err) {
        listening = false;
        statusText.textContent = `Mic blocked: ${err.name || err.message}`;
        appendMessage(
          "sunday",
          `U-um, sensei... I couldn't access your microphone (${err.name || err.message}). Please allow mic permission in your browser and check your Windows default recording device.`
        );
        return;
      }
    }
    try {
      recognition.start();
    } catch {}
    micBtn.classList.add("active");
    micBtn.textContent = "Listening... (Click to Stop)";
    orbWrap.classList.add("listening");
    statusText.textContent = 'Listening for "Hey Sunday"...';
  } else {
    recognition.stop();
    micBtn.classList.remove("active");
    micBtn.textContent = 'Start Voice ("Hey Sunday")';
    orbWrap.classList.remove("listening");
    statusText.textContent = 'Standby · Say "Hey Sunday"';
  }
});

appendMessage(
  "sunday",
  'Online and ready, sensei! Say "Hey Sunday" to wake me up, or type any link or task below.'
);
refreshTasks();
