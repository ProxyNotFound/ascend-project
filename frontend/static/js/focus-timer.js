const root = document.querySelector("#focus-timer");

if (root) {
  const form = document.querySelector("#focus-start-form");
const csrfField = document.querySelector("#focus-csrf [name='csrfmiddlewaretoken']");
  const typeField = form.querySelector('[name="session_type"]');
  const durationField = form.querySelector('[name="duration_minutes"]');
  const tokenField = form.querySelector('[name="client_token"]');
  const clock = document.querySelector("#focus-clock");
  const label = document.querySelector("#focus-session-label");
  const taskLabel = document.querySelector("#focus-session-task");
  const feedback = document.querySelector("#focus-feedback");
  const startButton = document.querySelector("#focus-start");
  const pauseButton = document.querySelector("#focus-pause");
  const resumeButton = document.querySelector("#focus-resume");
  const resetButton = document.querySelector("#focus-reset");
  const storageKey = "ascend-focus-session";
  let session = null;
  let remaining = 25 * 60;
  let interval = null;
  let completing = false;

  function createToken() {
    return crypto.randomUUID
      ? crypto.randomUUID()
      : "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
          const random = Math.random() * 16 | 0;
          return (char === "x" ? random : (random & 3 | 8)).toString(16);
        });
  }

  function csrfToken() {
    return csrfField.value;
  }

  async function send(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: {
        "X-CSRFToken": csrfToken(),
        ...(options.headers || {}),
      },
      credentials: "same-origin",
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Permintaan timer gagal.");
    return result;
  }

  function displayClock(seconds) {
    const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
    const rest = (seconds % 60).toString().padStart(2, "0");
    clock.textContent = `${minutes}:${rest}`;
  }

  function stopCountdown() {
    if (interval) window.clearInterval(interval);
    interval = null;
  }

  function updateButtons(status) {
    startButton.classList.toggle("hidden", Boolean(session));
    pauseButton.classList.toggle("hidden", status !== "active");
    resumeButton.classList.toggle("hidden", status !== "paused");
    resetButton.classList.toggle("hidden", !session);
    typeField.disabled = Boolean(session);
    durationField.disabled = Boolean(session);
    form.querySelector('[name="task"]').disabled = Boolean(session);
  }

  function setSession(state) {
    stopCountdown();
    if (state?.status !== "active" || !state) completing = false;
    session = state;
    if (!state) {
      localStorage.removeItem(storageKey);
      label.textContent = "Siap fokus?";
      taskLabel.textContent = "Pilih tipe sesi dan durasinya.";
      remaining = Number(durationField.value || 25) * 60;
      updateButtons("");
      displayClock(remaining);
      return;
    }

    localStorage.setItem(storageKey, tokenField.value);
    remaining = state.remaining_seconds;
    label.textContent = state.status === "paused"
      ? "Sesi dijeda"
      : `${state.session_type.replaceAll("_", " ")}${state.status === "completed" ? " selesai" : ""}`;
    taskLabel.textContent = state.task || "Sesi tanpa tugas terkait";
    updateButtons(state.status);
    displayClock(remaining);
    if (state.status === "active") {
      interval = window.setInterval(() => {
        remaining = Math.max(remaining - 1, 0);
        displayClock(remaining);
        if (remaining === 0) complete();
      }, 1000);
    } else if (state.status === "completed") {
      localStorage.removeItem(storageKey);
      session = null;
      updateButtons("");
    }
  }

  async function refreshState() {
    const token = localStorage.getItem(storageKey);
    if (!token) {
      setSession(null);
      return;
    }
    tokenField.value = token;
    const url = new URL(root.dataset.stateUrl, window.location.origin);
    url.searchParams.set("token", token);
    const result = await send(url);
    if (result.session) {
      setSession(result.session);
    } else {
      localStorage.removeItem(storageKey);
      setSession(null);
    }
  }

  async function action(name) {
    if (!session) return;
    const url = root.dataset.actionUrl.replace("/0/pause/", `/${session.id}/${name}/`);
    const result = await send(url, { method: "POST" });
    setSession(result.session);
  }

  async function complete() {
    if (!session || completing) return;
    completing = true;
    stopCountdown();
    try {
      await action("complete");
      feedback.textContent = "Sesi fokus tersimpan.";
      window.location.reload();
    } catch (error) {
      feedback.textContent = error.message;
      await refreshState();
    } finally {
      completing = false;
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    feedback.textContent = "";
    tokenField.value = createToken();
    try {
      const result = await send(root.dataset.startUrl, {
        method: "POST",
        body: new FormData(form),
      });
      setSession(result.session);
    } catch (error) {
      feedback.textContent = error.message;
    }
  });

  typeField.addEventListener("change", () => {
    const defaults = { focus: 25, short_break: 5, long_break: 15 };
    durationField.value = defaults[typeField.value] || 25;
    remaining = Number(durationField.value) * 60;
    displayClock(remaining);
  });

  durationField.addEventListener("input", () => {
    if (!session) {
      remaining = Number(durationField.value || 25) * 60;
      displayClock(remaining);
    }
  });

  pauseButton.addEventListener("click", () => action("pause").catch((error) => {
    feedback.textContent = error.message;
  }));
  resumeButton.addEventListener("click", () => action("resume").catch((error) => {
    feedback.textContent = error.message;
  }));
  resetButton.addEventListener("click", async () => {
    try {
      await action("cancel");
      tokenField.value = createToken();
      setSession(null);
    } catch (error) {
      feedback.textContent = error.message;
    }
  });

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && session?.status === "active") {
      refreshState().catch((error) => {
        feedback.textContent = error.message;
      });
    }
  });

  displayClock(remaining);
  refreshState().catch((error) => {
    feedback.textContent = error.message;
  });
}
