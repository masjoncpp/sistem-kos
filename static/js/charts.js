/* Grafik pemasukan per bulan dan okupansi kamar di dashboard pemilik.
   Data dibaca dari window.KOS_GRAFIK (daftar {periode, total})
   dan window.KOS_OKUPANSI ({terisi, kosong}) yang diisi template
   dashboard_pemilik.html. */

(function () {
  if (typeof Chart === "undefined") {
    return;
  }

  function formatRupiah(nilai) {
    var angka = Number(nilai || 0);
    return "Rp" + angka.toLocaleString("id-ID");
  }

  var canvasPemasukan = document.getElementById("grafik-pemasukan");
  if (canvasPemasukan) {
    var data = window.KOS_GRAFIK || [];
    new Chart(canvasPemasukan, {
      type: "line",
      data: {
        labels: data.map(function (row) {
          return row.periode;
        }),
        datasets: [
          {
            label: "Pemasukan",
            data: data.map(function (row) {
              return row.total;
            }),
            borderColor: "#0d9488",
            backgroundColor: "rgba(13, 148, 136, 0.12)",
            pointBackgroundColor: "#0d9488",
            pointRadius: 4,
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
          tooltip: {
            callbacks: {
              label: function (ctx) {
                return "Pemasukan: " + formatRupiah(ctx.parsed.y);
              },
            },
          },
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              callback: function (value) {
                return formatRupiah(value);
              },
            },
          },
        },
      },
    });
  }

  var canvasOkupansi = document.getElementById("grafik-okupansi");
  if (canvasOkupansi) {
    var okupansi = window.KOS_OKUPANSI || { terisi: 0, kosong: 0 };
    var total = (okupansi.terisi || 0) + (okupansi.kosong || 0);
    new Chart(canvasOkupansi, {
      type: "doughnut",
      data: {
        labels: ["Terisi", "Kosong"],
        datasets: [
          {
            data: [okupansi.terisi || 0, okupansi.kosong || 0],
            backgroundColor: ["#0d9488", "#f59e0b"],
            borderColor: "#ffffff",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              boxWidth: 12,
              font: { family: "Plus Jakarta Sans, sans-serif", size: 12 },
            },
          },
          tooltip: {
            callbacks: {
              label: function (ctx) {
                var jumlah = ctx.parsed || 0;
                var persen = total ? Math.round((jumlah / total) * 1000) / 10 : 0;
                return ctx.label + ": " + jumlah + " kamar (" + persen + "%)";
              },
            },
          },
        },
      },
    });
  }
})();
