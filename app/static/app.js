const state = {
  chart: null,
  history: [],
};

const chartForm = document.getElementById("chart-form");
const predictBtn = document.getElementById("predict-btn");
const predictionOutput = document.getElementById("prediction-output");
const chartStatus = document.getElementById("chart-status");
const chartSummary = document.getElementById("chart-summary");
const chartGrid = document.getElementById("chart-grid");
const planetTable = document.getElementById("planet-table");
const chatForm = document.getElementById("chat-form");
const chatQuestion = document.getElementById("chat-question");
const chatSubmit = chatForm.querySelector("button");
const chatLog = document.getElementById("chat-log");

chartForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(chartForm);
  const payload = Object.fromEntries(formData.entries());
  setChartLoading(true);

  try {
    const response = await fetch("/api/generate-chart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error("Unable to generate chart. Please check your inputs.");
    }

    state.chart = await response.json();
    state.history = [];
    renderChart(state.chart);
    predictionOutput.classList.add("empty-state");
    predictionOutput.innerHTML = '<div>Chart ready. Generate predictions to continue.</div>';
    predictBtn.disabled = false;
    chatSubmit.disabled = false;
    chatLog.innerHTML = "";
    chartStatus.textContent = `Chart generated for ${state.chart.input.name}. Location source: ${state.chart.location.source}.`;
  } catch (error) {
    chartStatus.textContent = error.message;
    chartSummary.classList.add("empty-state");
    chartSummary.textContent = "We could not generate the chart yet.";
  } finally {
    setChartLoading(false);
  }
});

predictBtn.addEventListener("click", async () => {
  if (!state.chart) {
    return;
  }

  predictBtn.disabled = true;
  predictionOutput.classList.add("empty-state");
  predictionOutput.innerHTML = '<div>Reading the chart and preparing your guidance...</div>';

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chart: state.chart }),
    });

    if (!response.ok) {
      throw new Error("Prediction request failed.");
    }

    const prediction = await response.json();
    renderPrediction(prediction);
  } catch (error) {
    predictionOutput.classList.add("empty-state");
    predictionOutput.innerHTML = `<div>${error.message}</div>`;
  } finally {
    predictBtn.disabled = false;
  }
});

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.chart) {
    return;
  }

  const question = chatQuestion.value.trim();
  if (!question) {
    return;
  }

  appendChatBubble("You", question, "user");
  state.history.push({ role: "user", content: question });
  chatQuestion.value = "";
  chatSubmit.disabled = true;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chart: state.chart,
        question,
        history: state.history,
      }),
    });

    if (!response.ok) {
      throw new Error("Chat request failed.");
    }

    const answer = await response.json();
    state.history.push({ role: "assistant", content: answer.answer });
    appendChatBubble("AstroAI", answer.answer, "assistant");
  } catch (error) {
    appendChatBubble("AstroAI", error.message, "assistant");
  } finally {
    chatSubmit.disabled = false;
  }
});

function setChartLoading(isLoading) {
  const submitBtn = chartForm.querySelector("button");
  submitBtn.disabled = isLoading;
  if (isLoading) {
    chartStatus.textContent = "Generating your chart...";
  }
}

function renderChart(chart) {
  chartSummary.classList.remove("empty-state");
  chartSummary.textContent = chart.summary;
  chartGrid.classList.remove("hidden");
  planetTable.classList.remove("hidden");

  chartGrid.innerHTML = `
    <article class="mini-card">
      <h3>Ascendant</h3>
      <strong>${chart.ascendant}</strong>
      <span>Lagna and first-house tone</span>
    </article>
    <article class="mini-card">
      <h3>Sun Sign</h3>
      <strong>${chart.sun_sign}</strong>
      <span>Core drive and confidence</span>
    </article>
    <article class="mini-card">
      <h3>Moon Sign</h3>
      <strong>${chart.moon_sign}</strong>
      <span>Emotions and instinct</span>
    </article>
  `;

  const planetRows = Object.entries(chart.planets)
    .map(([planet, details]) => {
      return `
        <div class="planet-list">
          <div class="planet-row">
            <div><strong>${capitalize(planet)}</strong>${details.sign}</div>
            <div><strong>House</strong>${details.house}</div>
            <div><strong>Degree</strong>${details.degree}&deg;</div>
          </div>
        </div>
      `;
    })
    .join("");

  planetTable.innerHTML = planetRows;
}

function renderPrediction(prediction) {
  predictionOutput.classList.remove("empty-state");
  const sections = [
    ["Overview", prediction.overview],
    ["Career", prediction.career],
    ["Relationships", prediction.relationships],
    ["Finance", prediction.finance],
    ["Health", prediction.health],
    ["Daily Horoscope", prediction.daily_horoscope],
  ];

  predictionOutput.innerHTML = sections
    .map(
      ([title, text]) => `
        <article class="prediction-card">
          <h3>${title}</h3>
          <p>${text}</p>
        </article>
      `,
    )
    .join("");

  predictionOutput.innerHTML += `
    <article class="prediction-card">
      <h3>Prediction Source</h3>
      <p>${prediction.model_used}</p>
    </article>
  `;
}

function appendChatBubble(label, text, role) {
  const wrapper = document.createElement("article");
  wrapper.className = `chat-bubble ${role}`;
  wrapper.innerHTML = `<div class="chat-label">${label}</div><p>${text}</p>`;
  chatLog.appendChild(wrapper);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function capitalize(value) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}
