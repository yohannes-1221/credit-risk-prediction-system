document.addEventListener("DOMContentLoaded", () => {
    const canvas = document.getElementById("riskChart");
    if (!canvas || typeof Chart === "undefined") return;
    const labels = JSON.parse(canvas.dataset.labels || "[]");
    const values = JSON.parse(canvas.dataset.values || "[]");
    new Chart(canvas, {
        type: "doughnut",
        data: { labels: labels, datasets: [{ data: values }] }
    });
});
