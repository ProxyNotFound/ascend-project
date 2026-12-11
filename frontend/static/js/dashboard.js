import Chart from "chart.js/auto";

const dataElement = document.querySelector("#weekly-review-data");

if (dataElement) {
  const data = JSON.parse(dataElement.textContent);
  const color = "#A855F7";

  [
    ["weekly-task-chart", "Tugas selesai", data.tasks, color],
    ["weekly-habit-chart", "Konsistensi (%)", data.habits, "#818CF8"],
    ["weekly-xp-chart", "XP", data.xp, "#C084FC"],
  ].forEach(([canvasId, label, values, backgroundColor]) => {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    new Chart(canvas, {
      type: "bar",
      data: {
        labels: data.labels,
        datasets: [{
          label,
          data: values,
          backgroundColor,
          borderRadius: 3,
          maxBarThickness: 36,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          y: {
            beginAtZero: true,
            ...(canvasId === "weekly-habit-chart" ? { max: 100 } : {}),
            ticks: { precision: 0, color: "#8976A2" },
            grid: { color: "rgba(137, 118, 162, 0.18)" },
          },
          x: {
            ticks: { color: "#8976A2" },
            grid: { display: false },
          },
        },
      },
    });
  });
}
