/* Interaksi beranda Kost Bapak Sugiono:
   1. Tiga lembar meja (tabletop) dapat diangkat/geser di layar lebar
      dan dipilih lewat tombol atau keyboard di semua ukuran layar.
   2. Daftar kamar tersinkron ke panel pratinjau terpilih & pembuat
      draf pesan WhatsApp.
   3. Menghormati prefers-reduced-motion dan menjaga navigasi asli. */

(function () {
  "use strict";

  var dataEl = document.getElementById("lp-kamar-data");
  var metaEl = document.getElementById("lp-meta-data");
  var rooms = [];
  var meta = {
    whatsappNumber: "",
    tarifBulanan: 550000,
  };

  if (dataEl) {
    try {
      rooms = JSON.parse(dataEl.textContent || "[]");
    } catch (_) {
      rooms = [];
    }
  }
  if (metaEl) {
    try {
      meta = Object.assign(meta, JSON.parse(metaEl.textContent || "{}"));
    } catch (_) {
      /* biarkan default */
    }
  }

  function formatRupiah(nilai) {
    var angka = Number(nilai || 0);
    return "Rp" + Math.round(angka).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }

  function formatTanggalIndo(nilaiIso) {
    if (!nilaiIso) return "";
    var bagian = nilaiIso.split("-");
    if (bagian.length !== 3) return nilaiIso;
    var bulan = [
      "Januari", "Februari", "Maret", "April", "Mei", "Juni",
      "Juli", "Agustus", "September", "Oktober", "November", "Desember",
    ];
    var m = parseInt(bagian[1], 10) - 1;
    var d = parseInt(bagian[2], 10);
    if (isNaN(m) || isNaN(d) || !bulan[m]) return nilaiIso;
    return d + " " + bulan[m] + " " + bagian[0];
  }

  /* ---------- 1. Tabletop pieces: drag + button selection ---------- */

  var surface = document.getElementById("lp-table-surface");
  var cards = surface ? Array.prototype.slice.call(surface.querySelectorAll("[data-piece]")) : [];
  var toggles = Array.prototype.slice.call(document.querySelectorAll("[data-piece-target]"));
  var zCounter = 6;
  var desktopMq = window.matchMedia ? window.matchMedia("(min-width: 961px)") : null;
  var reducedMq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;

  function setActivePiece(pieceName) {
    cards.forEach(function (card) {
      var active = card.getAttribute("data-piece") === pieceName;
      card.classList.toggle("is-active", active);
      if (active) {
        zCounter += 1;
        card.style.zIndex = String(zCounter);
      }
    });
    toggles.forEach(function (btn) {
      var active = btn.getAttribute("data-piece-target") === pieceName;
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  toggles.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = btn.getAttribute("data-piece-target");
      setActivePiece(target);
      var card = cards.find(function (c) {
        return c.getAttribute("data-piece") === target;
      });
      if (card) {
        card.style.setProperty("--dx", "0px");
        card.style.setProperty("--dy", "0px");
      }
    });
  });

  cards.forEach(function (card) {
    var startX = 0;
    var startY = 0;
    var baseDx = 0;
    var baseDy = 0;
    var dragging = false;

    card.addEventListener("click", function () {
      setActivePiece(card.getAttribute("data-piece"));
    });

    card.addEventListener("pointerdown", function (ev) {
      setActivePiece(card.getAttribute("data-piece"));
      if (desktopMq && !desktopMq.matches) return;
      if (reducedMq && reducedMq.matches) return;
      if (ev.button !== 0 && ev.pointerType === "mouse") return;

      dragging = true;
      startX = ev.clientX;
      startY = ev.clientY;
      baseDx = parseFloat(card.style.getPropertyValue("--dx")) || 0;
      baseDy = parseFloat(card.style.getPropertyValue("--dy")) || 0;
      card.classList.add("is-dragging");
      if (card.setPointerCapture) {
        try {
          card.setPointerCapture(ev.pointerId);
        } catch (_) {
          /* abaikan */
        }
      }
    });

    card.addEventListener("pointermove", function (ev) {
      if (!dragging || !surface) return;
      var sRect = surface.getBoundingClientRect();
      var cRect = card.getBoundingClientRect();
      var nextDx = baseDx + (ev.clientX - startX);
      var nextDy = baseDy + (ev.clientY - startY);
      var maxX = Math.max(24, (sRect.width - cRect.width) * 0.55);
      var maxY = Math.max(24, (sRect.height - cRect.height) * 0.65);
      nextDx = Math.max(-maxX, Math.min(maxX, nextDx));
      nextDy = Math.max(-maxY, Math.min(maxY, nextDy));
      card.style.setProperty("--dx", nextDx.toFixed(1) + "px");
      card.style.setProperty("--dy", nextDy.toFixed(1) + "px");
    });

    function stopDrag(ev) {
      if (!dragging) return;
      dragging = false;
      card.classList.remove("is-dragging");
      if (card.releasePointerCapture && ev && ev.pointerId !== undefined) {
        try {
          card.releasePointerCapture(ev.pointerId);
        } catch (_) {
          /* abaikan */
        }
      }
    }

    card.addEventListener("pointerup", stopDrag);
    card.addEventListener("pointercancel", stopDrag);
  });

  if (cards.length > 0) {
    setActivePiece("room");
  }

  /* ---------- 2. Room selection + WhatsApp draft composer ---------- */

  var roomMap = {};
  rooms.forEach(function (r) {
    roomMap[String(r.id)] = r;
  });

  var ledgerButtons = Array.prototype.slice.call(document.querySelectorAll("[data-room-select]"));
  var tileLinks = Array.prototype.slice.call(document.querySelectorAll("[data-tile-select]"));
  var selMedia = document.getElementById("lp-sel-media");
  var selImg = document.getElementById("lp-sel-img");
  var selTitle = document.getElementById("lp-sel-title");
  var selSub = document.getElementById("lp-sel-sub");
  var selStatus = document.getElementById("lp-sel-status");
  var selPrice = document.getElementById("lp-sel-price");
  var selTerm = document.getElementById("lp-sel-term");
  var selDesc = document.getElementById("lp-sel-desc");
  var selFacilities = document.getElementById("lp-sel-facilities");
  var selWaBtn = document.getElementById("lp-sel-wa-btn");
  var selDetailLink = document.getElementById("lp-sel-detail-link");

  var waSelect = document.getElementById("lp-wa-room");
  var waName = document.getElementById("lp-wa-name");
  var waDate = document.getElementById("lp-wa-date");
  var waDraftText = document.getElementById("lp-wa-draft-text");
  var waSubmit = document.getElementById("lp-wa-submit");
  var waCopyBtn = document.getElementById("lp-wa-copy");
  var waCopyFeedback = document.getElementById("lp-copy-feedback");
  var inAppBooking = document.getElementById("lp-inapp-booking");

  function buildMessage(roomObj, nama, tanggalIso) {
    var baris = [];
    if (roomObj) {
      baris.push(
        "Halo, saya ingin menanyakan ketersediaan dan jadwal survei Kamar " +
          roomObj.nomor +
          " di Kost Bapak Sugiono, Kota Semarang (" +
          formatRupiah(roomObj.harga_bulanan) +
          "/bulan)."
      );
    } else {
      baris.push(
        "Halo, saya ingin menanyakan kamar kosong dan jadwal survei di Kost Bapak Sugiono, Kota Semarang (" +
          formatRupiah(meta.tarifBulanan) +
          "/bulan)."
      );
    }
    if (nama) {
      baris.push("Nama: " + nama + ".");
    }
    if (tanggalIso) {
      baris.push("Rencana survei: " + formatTanggalIndo(tanggalIso) + ".");
    }
    return baris.join(" ");
  }

  function updateComposer() {
    var selectedId = waSelect ? waSelect.value : "";
    var roomObj = roomMap[String(selectedId)] || null;
    var nama = waName ? waName.value.trim() : "";
    var tgl = waDate ? waDate.value : "";
    var pesan = buildMessage(roomObj, nama, tgl);

    if (waDraftText) {
      waDraftText.textContent = pesan;
    }
    if (waSubmit && meta.whatsappNumber) {
      waSubmit.setAttribute(
        "href",
        "https://wa.me/" + meta.whatsappNumber + "?text=" + encodeURIComponent(pesan)
      );
    }
    if (inAppBooking && roomObj) {
      inAppBooking.setAttribute("href", roomObj.detail_url);
      inAppBooking.textContent = "Ajukan survei Kamar " + roomObj.nomor + " di sistem";
    }
  }

  function renderSelectedRoom(roomId, syncComposer) {
    var roomObj = roomMap[String(roomId)];
    if (!roomObj) return;

    ledgerButtons.forEach(function (btn) {
      btn.setAttribute(
        "aria-pressed",
        btn.getAttribute("data-room-select") === String(roomObj.id) ? "true" : "false"
      );
    });
    tileLinks.forEach(function (tile) {
      tile.classList.toggle(
        "is-selected",
        tile.getAttribute("data-tile-select") === String(roomObj.id)
      );
    });

    if (selMedia && selImg) {
      if (roomObj.foto_url) {
        selImg.setAttribute("src", roomObj.foto_url);
        selImg.setAttribute("alt", "Foto Kamar " + roomObj.nomor);
        selMedia.hidden = false;
      } else {
        selMedia.hidden = true;
        selImg.removeAttribute("src");
      }
    }

    if (selTitle) selTitle.textContent = "Kamar " + roomObj.nomor;
    if (selSub) selSub.textContent = "Tipe " + roomObj.tipe + " · Kost Bapak Sugiono, Kota Semarang";

    if (selStatus) {
      var kosong = roomObj.status === "Kosong";
      selStatus.className = "lp-status-pill " + (kosong ? "lp-status-vacant" : "lp-status-full");
      selStatus.innerHTML =
        '<span class="lp-status-dot" aria-hidden="true"></span>' +
        (kosong ? "Kosong" : "Terisi");
    }

    if (selPrice) selPrice.textContent = formatRupiah(roomObj.harga_bulanan) + " / bulan";
    if (selTerm) {
      selTerm.textContent = "Bayar awal 3 bulan: " + formatRupiah(roomObj.harga_bulanan * 3);
    }
    if (selDesc) {
      selDesc.textContent = roomObj.deskripsi || "Informasi kamar tersedia di halaman detail.";
    }

    if (selFacilities) {
      selFacilities.innerHTML = "";
      (roomObj.fasilitas || []).forEach(function (item) {
        var li = document.createElement("li");
        var icon = document.createElement("i");
        icon.setAttribute("data-lucide", "check");
        icon.setAttribute("width", "16");
        icon.setAttribute("height", "16");
        icon.setAttribute("aria-hidden", "true");
        li.appendChild(icon);
        var span = document.createElement("span");
        span.textContent = item;
        li.appendChild(span);
        selFacilities.appendChild(li);
      });
      if (typeof window.lucide !== "undefined" && window.lucide.createIcons) {
        window.lucide.createIcons();
      }
    }

    if (selDetailLink) {
      selDetailLink.setAttribute("href", roomObj.detail_url);
      selDetailLink.textContent =
        roomObj.status === "Kosong"
          ? "Lihat detail & ajukan survei"
          : "Lihat detail kamar";
    }

    if (selWaBtn) {
      if (meta.whatsappNumber && roomObj.status === "Kosong") {
        var directMsg = buildMessage(roomObj, waName ? waName.value.trim() : "", waDate ? waDate.value : "");
        selWaBtn.setAttribute(
          "href",
          "https://wa.me/" + meta.whatsappNumber + "?text=" + encodeURIComponent(directMsg)
        );
        selWaBtn.setAttribute("target", "_blank");
        selWaBtn.setAttribute("rel", "noopener noreferrer");
        selWaBtn.textContent = "Pesan Kamar " + roomObj.nomor + " via WhatsApp";
        selWaBtn.hidden = false;
      } else if (roomObj.status === "Kosong") {
        selWaBtn.setAttribute("href", "#pesan-kamar");
        selWaBtn.removeAttribute("target");
        selWaBtn.removeAttribute("rel");
        selWaBtn.textContent = "Siapkan pesan Kamar " + roomObj.nomor;
        selWaBtn.hidden = false;
      } else {
        selWaBtn.hidden = true;
      }
    }

    if (syncComposer && waSelect && roomObj.status === "Kosong") {
      waSelect.value = String(roomObj.id);
      updateComposer();
    }
  }

  var selPanel = document.getElementById("panel-kamar-terpilih");

  ledgerButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      renderSelectedRoom(btn.getAttribute("data-room-select"), true);
      if (selPanel) {
        var r = selPanel.getBoundingClientRect();
        var vh = window.innerHeight || document.documentElement.clientHeight;
        if (r.top < 0 || r.top > vh * 0.75) {
          selPanel.scrollIntoView({
            behavior: reducedMq && reducedMq.matches ? "auto" : "smooth",
            block: "start",
          });
        }
      }
    });
  });

  tileLinks.forEach(function (tile) {
    tile.addEventListener("click", function () {
      renderSelectedRoom(tile.getAttribute("data-tile-select"), true);
    });
  });

  if (waSelect) waSelect.addEventListener("change", updateComposer);
  if (waName) waName.addEventListener("input", updateComposer);
  if (waDate) waDate.addEventListener("change", updateComposer);

  if (waCopyBtn && waDraftText) {
    waCopyBtn.addEventListener("click", function () {
      var teks = waDraftText.textContent || "";
      function showResult(ok) {
        if (!waCopyFeedback) return;
        waCopyFeedback.hidden = false;
        waCopyFeedback.textContent = ok
          ? "Draf pesan disalin. Kirim setelah nomor WhatsApp pemilik tersedia."
          : "Tidak bisa menyalin otomatis. Pilih teks draf di atas lalu salin manual.";
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(teks).then(
          function () { showResult(true); },
          function () { showResult(false); }
        );
      } else {
        showResult(false);
      }
    });
  }

  updateComposer();

  /* ---------- 3. Sticky mini navigation setelah melewati opening ---------- */

  var openingShell = document.getElementById("top");
  var stickyNav = document.getElementById("lp-sticky-nav");

  if (openingShell && stickyNav) {
    var stickyShown = null;

    function setStickyVisible(show) {
      if (show === stickyShown) return;
      stickyShown = show;
      stickyNav.classList.toggle("is-visible", show);
      stickyNav.setAttribute("aria-hidden", show ? "false" : "true");
      if (show) {
        stickyNav.removeAttribute("inert");
      } else {
        stickyNav.setAttribute("inert", "");
        var openPopover = stickyNav.querySelector(".ts-routes:popover-open");
        if (openPopover && typeof openPopover.hidePopover === "function") {
          try {
            openPopover.hidePopover();
          } catch (_) {
            /* abaikan */
          }
        }
      }
    }

    function syncStickyByRect() {
      var rect = openingShell.getBoundingClientRect();
      setStickyVisible(rect.bottom <= 0);
    }

    if (typeof window.IntersectionObserver === "function") {
      var navObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            setStickyVisible(!entry.isIntersecting && entry.boundingClientRect.bottom <= 0);
          });
        },
        { threshold: 0 }
      );
      navObserver.observe(openingShell);
    }

    window.addEventListener("scroll", syncStickyByRect, { passive: true });
    window.addEventListener("resize", syncStickyByRect, { passive: true });
    syncStickyByRect();
  }
})();
