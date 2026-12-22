/* Grafik pemasukan per bulan dan okupansi kamar di dashboard pemilik.
   Data dibaca dari window.KOS_GRAFIK (daftar {periode, total})
   dan window.KOS_OKUPANSI ({terisi, kosong}) yang diisi template
   dashboard_pemilik.html. */

(function () {
  if (typeof Chart === "undefined") {
    return;
  }

  var NAMA_BULAN = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
  ];

  function formatRupiah(nilai) {
    var angka = Number(nilai || 0);
    return "Rp" + angka.toLocaleString("id-ID");
  }

  function formatRupiahRingkas(nilai) {
    var angka = Number(nilai || 0);
    if (angka >= 1000000) {
      var juta = angka / 1000000;
      var teksJuta = Number.isInteger(juta)
        ? String(juta)
        : juta.toFixed(1).replace(".", ",");
      return "Rp" + teksJuta + " jt";
    }
    if (angka >= 1000) {
      return "Rp" + Math.round(angka / 1000).toLocaleString("id-ID") + " rb";
    }
    return "Rp" + angka;
  }

  function formatPeriodeLabel(periode) {
    if (!periode || typeof periode !== "string") {
      return String(periode || "");
    }
    var bagian = periode.split("-");
    if (bagian.length === 2) {
      var indeksBulan = parseInt(bagian[1], 10) - 1;
      if (indeksBulan >= 0 && indeksBulan < 12) {
        return NAMA_BULAN[indeksBulan] + " " + bagian[0];
      }
    }
    return periode;
  }

  function gambarPillLabel(ctx, x, y, teks) {
    ctx.save();
    ctx.font = '700 11px "Plus Jakarta Sans", Inter, sans-serif';
    var lebarTeks = ctx.measureText(teks).width;
    var padX = 8;
    var tinggi = 22;
    var lebar = lebarTeks + padX * 2;
    var kiri = x - lebar / 2;
    var atas = y - tinggi - 12;

    if (atas < 4) {
      atas = y + 12;
    }

    var radius = tinggi / 2;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(kiri, atas, lebar, tinggi, radius);
    } else {
      ctx.moveTo(kiri + radius, atas);
      ctx.arcTo(kiri + lebar, atas, kiri + lebar, atas + tinggi, radius);
      ctx.arcTo(kiri + lebar, atas + tinggi, kiri, atas + tinggi, radius);
      ctx.arcTo(kiri, atas + tinggi, kiri, atas, radius);
      ctx.arcTo(kiri, atas, kiri + lebar, atas, radius);
      ctx.closePath();
    }

    ctx.fillStyle = "rgba(255, 255, 255, 0.96)";
    ctx.shadowColor = "rgba(15, 118, 110, 0.14)";
    ctx.shadowBlur = 8;
    ctx.shadowOffsetY = 2;
    ctx.fill();

    ctx.shadowColor = "transparent";
    ctx.lineWidth = 1;
    ctx.strokeStyle = "rgba(13, 148, 136, 0.35)";
    ctx.stroke();

    ctx.fillStyle = "#0f766e";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(teks, x, atas + tinggi / 2 + 0.5);
    ctx.restore();
  }

  var valueLabelsPlugin = {
    id: "kosValueLabels",
    afterDatasetsDraw: function (chart) {
      var meta = chart.getDatasetMeta(0);
      if (!meta || !meta.data || !meta.data.length) {
        return;
      }
      var dataset = chart.data.datasets[0];
      var area = chart.chartArea;
      var ctx = chart.ctx;

      meta.data.forEach(function (titik, idx) {
        var nilai = dataset.data[idx];
        var teks = formatRupiah(nilai);
        var posX = titik.x;
        var marginPinggir = 48;
        if (posX < area.left + marginPinggir) {
          posX = area.left + marginPinggir;
        } else if (posX > area.right - marginPinggir) {
          posX = area.right - marginPinggir;
        }
        gambarPillLabel(ctx, posX, titik.y, teks);
      });
    },
  };

  var emptyLineStatePlugin = {
    id: "kosEmptyLineState",
    afterDraw: function (chart) {
      var dataPoints = (chart.data.datasets[0] && chart.data.datasets[0].data) || [];
      if (dataPoints.length > 0) {
        return;
      }
      var area = chart.chartArea;
      if (!area) {
        return;
      }
      var ctx = chart.ctx;
      ctx.save();
      ctx.font = '600 13px "Plus Jakarta Sans", Inter, sans-serif';
      ctx.fillStyle = "#64748b";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(
        "Belum ada pemasukan lunas tercatat",
        (area.left + area.right) / 2,
        (area.top + area.bottom) / 2
      );
      ctx.restore();
    },
  };

  var canvasPemasukan = document.getElementById("grafik-pemasukan");
  if (canvasPemasukan) {
    var data = window.KOS_GRAFIK || [];
    var nilaiDaftar = data.map(function (row) {
      return Number(row.total || 0);
    });
    var maksNilai = nilaiDaftar.length
      ? Math.max.apply(null, nilaiDaftar)
      : 550000;
    var batasAtas = Math.max(
      800000,
      Math.ceil((maksNilai * 1.4) / 200000) * 200000
    );

    new Chart(canvasPemasukan, {
      type: "line",
      data: {
        labels: data.map(function (row) {
          return formatPeriodeLabel(row.periode);
        }),
        datasets: [
          {
            label: "Pemasukan",
            data: nilaiDaftar,
            borderColor: "#0d9488",
            borderWidth: 3,
            backgroundColor: function (context) {
              var chart = context.chart;
              var area = chart.chartArea;
              if (!area) {
                return "rgba(13, 148, 136, 0.14)";
              }
              var grad = chart.ctx.createLinearGradient(
                0,
                area.top,
                0,
                area.bottom
              );
              grad.addColorStop(0, "rgba(13, 148, 136, 0.24)");
              grad.addColorStop(0.7, "rgba(13, 148, 136, 0.08)");
              grad.addColorStop(1, "rgba(13, 148, 136, 0.01)");
              return grad;
            },
            pointBackgroundColor: "#0d9488",
            pointBorderColor: "#ffffff",
            pointBorderWidth: 3,
            pointRadius: 6,
            pointHoverRadius: 8,
            pointHoverBackgroundColor: "#0f766e",
            pointHoverBorderColor: "#ffffff",
            fill: true,
            tension: 0.35,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        layout: {
          padding: {
            top: 32,
            right: 22,
            left: 6,
            bottom: 4,
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#0f172a",
            titleFont: {
              family: "Plus Jakarta Sans, sans-serif",
              size: 12,
              weight: "600",
            },
            bodyFont: {
              family: "Inter, sans-serif",
              size: 12,
            },
            padding: 10,
            cornerRadius: 10,
            displayColors: false,
            callbacks: {
              title: function (items) {
                if (!items.length) {
                  return "";
                }
                var row = data[items[0].dataIndex];
                return row ? "Periode " + row.periode : items[0].label;
              },
              label: function (ctx) {
                return "Pemasukan Lunas: " + formatRupiah(ctx.parsed.y);
              },
            },
          },
        },
        scales: {
          x: {
            offset: data.length <= 2,
            grid: {
              display: false,
            },
            border: {
              color: "#e2e8f0",
            },
            ticks: {
              color: "#475569",
              font: {
                family: "Plus Jakarta Sans, sans-serif",
                size: 12,
                weight: "600",
              },
              padding: 8,
            },
          },
          y: {
            beginAtZero: true,
            suggestedMax: batasAtas,
            border: {
              display: false,
            },
            grid: {
              color: "rgba(148, 163, 184, 0.22)",
              tickBorderDash: [4, 4],
            },
            ticks: {
              maxTicksLimit: 5,
              color: "#64748b",
              font: {
                family: "Inter, sans-serif",
                size: 11,
              },
              padding: 8,
              callback: function (value) {
                return formatRupiahRingkas(value);
              },
            },
          },
        },
      },
      plugins: [valueLabelsPlugin, emptyLineStatePlugin],
    });
  }

  var canvasOkupansi = document.getElementById("grafik-okupansi");
  if (canvasOkupansi) {
    var okupansi = window.KOS_OKUPANSI || { terisi: 0, kosong: 0 };
    var terisi = Number(okupansi.terisi || 0);
    var kosong = Number(okupansi.kosong || 0);
    var total = terisi + kosong;

    var donutCenterTextPlugin = {
      id: "kosDonutCenterText",
      afterDraw: function (chart) {
        var area = chart.chartArea;
        if (!area) {
          return;
        }
        var ctx = chart.ctx;
        var tengahX = (area.left + area.right) / 2;
        var tengahY = (area.top + area.bottom) / 2;

        ctx.save();
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        ctx.font = '800 28px "Plus Jakarta Sans", "Nunito", sans-serif';
        ctx.fillStyle = "#0f172a";
        ctx.fillText(terisi + "/" + total, tengahX, tengahY - 7);

        ctx.font = '600 11px "Plus Jakarta Sans", Inter, sans-serif';
        ctx.fillStyle = "#64748b";
        ctx.fillText("Kamar Terisi", tengahX, tengahY + 15);
        ctx.restore();
      },
    };

    new Chart(canvasOkupansi, {
      type: "doughnut",
      data: {
        labels: ["Terisi", "Kosong"],
        datasets: [
          {
            data: [terisi, kosong],
            backgroundColor: ["#0d9488", "#e2e8f0"],
            hoverBackgroundColor: ["#0f766e", "#cbd5e1"],
            borderColor: "#ffffff",
            borderWidth: 3,
            borderRadius: 6,
            hoverOffset: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        cutout: "72%",
        plugins: {
          legend: {
            display: false,
          },
          tooltip: {
            backgroundColor: "#0f172a",
            titleFont: {
              family: "Plus Jakarta Sans, sans-serif",
              size: 12,
              weight: "600",
            },
            bodyFont: {
              family: "Inter, sans-serif",
              size: 12,
            },
            padding: 10,
            cornerRadius: 10,
            callbacks: {
              label: function (ctx) {
                var jumlah = ctx.parsed || 0;
                var persen = total
                  ? Math.round((jumlah / total) * 1000) / 10
                  : 0;
                return ctx.label + ": " + jumlah + " kamar (" + persen + "%)";
              },
            },
          },
        },
      },
      plugins: [donutCenterTextPlugin],
    });
  }
})();
