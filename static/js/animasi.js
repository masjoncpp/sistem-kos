/* Animasi antarmuka Sistem Kos Fase 6.
   Berisi scroll reveal, count-up KPI, toast, dan animasi buka/tutup
   panel formulir. Semua efek hanya memakai transform dan opacity.
   Tanpa JavaScript, konten tetap tampil normal karena keadaan
   tersembunyi hanya berlaku saat class "js" ada di elemen html. */

(function () {
  "use strict";

  var akar = document.documentElement;
  akar.classList.add("js");

  var kurangiGerak =
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function tampilkanSemuaReveal() {
    var semua = document.querySelectorAll(".reveal");
    for (var i = 0; i < semua.length; i += 1) {
      semua[i].classList.add("reveal-visible");
    }
  }

  function siap() {
    window.__kosAnimasiSiap = true;
  }

  /* ---------- Scroll reveal ---------- */

  function aturDelayReveal() {
    var semua = document.querySelectorAll(".reveal");
    for (var i = 0; i < semua.length; i += 1) {
      var el = semua[i];
      if (el.style.getPropertyValue("--delay")) {
        continue;
      }
      var indeks = 0;
      var saudara = el.parentElement
        ? el.parentElement.children
        : [];
      for (var j = 0; j < saudara.length; j += 1) {
        if (saudara[j] === el) {
          break;
        }
        if (saudara[j].classList && saudara[j].classList.contains("reveal")) {
          indeks += 1;
        }
      }
      el.style.setProperty("--delay", String((indeks % 4) * 90) + "ms");
    }
  }

  function pasangReveal() {
    var semua = document.querySelectorAll(".reveal");
    if (!semua.length) {
      return;
    }
    if (kurangiGerak || typeof IntersectionObserver !== "function") {
      tampilkanSemuaReveal();
      return;
    }
    aturDelayReveal();
    var pengamat = new IntersectionObserver(
      function (entri) {
        entri.forEach(function (item) {
          if (item.isIntersecting) {
            item.target.classList.add("reveal-visible");
            pengamat.unobserve(item.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
    );
    for (var i = 0; i < semua.length; i += 1) {
      pengamat.observe(semua[i]);
    }
  }

  /* ---------- Count-up KPI ---------- */

  function formatAngka(nilai, format) {
    var angka = Math.round(Number(nilai) || 0);
    if (format === "rupiah") {
      return "Rp" + angka.toLocaleString("id-ID");
    }
    return angka.toLocaleString("id-ID");
  }

  function hitungNaik(el) {
    var target = parseFloat(el.getAttribute("data-count-up-value") || "0");
    var format = el.getAttribute("data-count-up-format") || "angka";
    var asli = el.innerHTML;
    var angkaEl = el.querySelector("[data-count-up-angka]");

    if (!isFinite(target) || target <= 0 || kurangiGerak) {
      return;
    }

    var mulai = null;
    var durasi = 800;

    function langkah(waktu) {
      if (mulai === null) {
        mulai = waktu;
      }
      var maju = Math.min(1, (waktu - mulai) / durasi);
      var halus = 1 - Math.pow(1 - maju, 3);
      var nilaiKini = Math.round(target * halus);
      if (angkaEl) {
        angkaEl.textContent = formatAngka(nilaiKini, format);
      } else {
        el.textContent = formatAngka(nilaiKini, format);
      }
      if (maju < 1) {
        window.requestAnimationFrame(langkah);
      } else {
        /* Kembalikan teks asli dari server supaya nilai akhir
           persis sama tanpa selisih pembulatan. */
        el.innerHTML = asli;
      }
    }

    window.requestAnimationFrame(langkah);
  }

  function pasangCountUp() {
    var semua = document.querySelectorAll("[data-count-up]");
    if (!semua.length) {
      return;
    }
    if (kurangiGerak || typeof IntersectionObserver !== "function") {
      return;
    }
    var pengamat = new IntersectionObserver(
      function (entri) {
        entri.forEach(function (item) {
          if (item.isIntersecting) {
            hitungNaik(item.target);
            pengamat.unobserve(item.target);
          }
        });
      },
      { threshold: 0.4 }
    );
    for (var i = 0; i < semua.length; i += 1) {
      pengamat.observe(semua[i]);
    }
  }

  /* ---------- Bilah okupansi ---------- */

  function pasangBilah() {
    var semua = document.querySelectorAll("[data-bar-fill]");
    for (var i = 0; i < semua.length; i += 1) {
      (function (el) {
        var skala = Number(el.getAttribute("data-bar-fill") || 0);
        if (!isFinite(skala)) {
          skala = 0;
        }
        skala = Math.max(0, Math.min(1, skala));
        el.style.setProperty("--bar-scale", String(skala));
        if (kurangiGerak) {
          return;
        }
        if (typeof IntersectionObserver !== "function") {
          el.classList.add("bar-fill-aktif");
          return;
        }
        var pengamat = new IntersectionObserver(
          function (entri) {
            entri.forEach(function (item) {
              if (item.isIntersecting) {
                item.target.classList.add("bar-fill-aktif");
                pengamat.unobserve(item.target);
              }
            });
          },
          { threshold: 0.3 }
        );
        pengamat.observe(el);
      })(semua[i]);
    }
  }

  /* ---------- Toast pesan Django ---------- */

  function tutupToast(toast) {
    if (!toast || toast.classList.contains("toast-keluar")) {
      return;
    }
    toast.classList.add("toast-keluar");
    window.setTimeout(function () {
      if (toast.parentNode) {
        toast.parentNode.removeChild(toast);
      }
    }, 240);
  }

  function pasangToast() {
    var daftar = document.querySelectorAll("[data-toast]");
    for (var i = 0; i < daftar.length; i += 1) {
      (function (toast) {
        var tombol = toast.querySelector("[data-toast-tutup]");
        if (tombol) {
          tombol.addEventListener("click", function () {
            tutupToast(toast);
          });
        }
        window.setTimeout(function () {
          tutupToast(toast);
        }, 6000);
      })(daftar[i]);
    }
  }

  /* ---------- Baris baru berkedip dan baris hover ---------- */

  function pasangBarisBaru() {
    var daftar = document.querySelectorAll("[data-baris-baru]");
    for (var i = 0; i < daftar.length; i += 1) {
      daftar[i].classList.add("flash-row");
    }
  }

  /* ---------- Animasi buka dan tutup panel formulir ---------- */

  function pasangModal() {
    var daftar = document.querySelectorAll("[data-animasi-modal]");
    if (!daftar.length || typeof MutationObserver !== "function") {
      return;
    }
    var sedangTutup = [];

    function buka(el) {
      el.classList.remove("modal-out");
      el.classList.add("modal-in");
    }

    function tutup(el) {
      if (kurangiGerak) {
        return;
      }
      if (sedangTutup.indexOf(el) !== -1) {
        return;
      }
      sedangTutup.push(el);
      el.classList.remove("hidden");
      el.classList.remove("modal-in");
      el.classList.add("modal-out");

      var selesai = false;
      function akhiri() {
        if (selesai) {
          return;
        }
        selesai = true;
        el.removeEventListener("animationend", akhiri);
        el.classList.add("hidden");
        el.classList.remove("modal-out");
        var posisi = sedangTutup.indexOf(el);
        if (posisi !== -1) {
          sedangTutup.splice(posisi, 1);
        }
      }
      el.addEventListener("animationend", akhiri);
      window.setTimeout(akhiri, 260);
    }

    var pengamat = new MutationObserver(function (mutasi) {
      mutasi.forEach(function (m) {
        if (m.attributeName !== "class") {
          return;
        }
        var el = m.target;
        if (el.classList.contains("hidden")) {
          if (el.classList.contains("modal-in")) {
            tutup(el);
          }
        } else {
          buka(el);
        }
      });
    });

    for (var i = 0; i < daftar.length; i += 1) {
      pengamat.observe(daftar[i], {
        attributes: true,
        attributeFilter: ["class"],
      });
      if (!daftar[i].classList.contains("hidden")) {
        buka(daftar[i]);
      }
    }
  }

  /* ---------- Jalankan ---------- */

  try {
    pasangReveal();
    pasangCountUp();
    pasangBilah();
    pasangToast();
    pasangBarisBaru();
    pasangModal();
    siap();
  } catch (galat) {
    /* Bila animasi gagal, tampilkan semua konten apa adanya. */
    akar.classList.remove("js");
    tampilkanSemuaReveal();
    if (window.console && window.console.warn) {
      window.console.warn("Animasi dinonaktifkan:", galat);
    }
  }
})();
