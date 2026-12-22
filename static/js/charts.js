/* Grafik pemasukan per bulan di dashboard pemilik.
   Data dibaca dari window.KOS_GRAFIK yang diisi template
   dashboard_pemilik.html sebagai daftar {periode, total}. */

(function () {
  var canvas = document.getElementById("grafik-pemasukan");
  if (!canvas || typeof Chart === "undefined") {
    return;
  }
  var data = window.KOS_GRAFIK || [];
  new Chart(canvas, {
    type: "line",
    data: {
      labels: data.map(function (row) {
        return row.periode;
      }),
      datasets: [
        {
          label: "Pemasukan (Rp)",
          data: data.map(function (row) {
            return row.total;
          }),
          borderColor: "#0d9488",
          backgroundColor: "rgba(13, 148, 136, 0.12)",
          fill: true,
          tension: 0.3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        y: { beginAtZero: true },
      },
    },
  });
})();
