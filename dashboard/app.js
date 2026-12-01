/* Dashboard Live Horor — memanggil endpoint JSON server Python. */
const $ = (id) => document.getElementById(id);

async function panggil(url, metode = "GET", data = null) {
  const opsi = { method: metode, headers: { "Content-Type": "application/json" } };
  if (data) opsi.body = JSON.stringify(data);
  const resp = await fetch(url, opsi);
  return resp.json();
}

function tampilPesan(teks) {
  $("pesan").textContent = teks;
}

async function muatEpisode() {
  try {
    const data = await panggil("/api/episodes");
    const pilih = $("episode");
    pilih.innerHTML = "";
    (Array.isArray(data) ? data : []).forEach((ep) => {
      const opt = document.createElement("option");
      opt.value = ep.id;
      opt.textContent = ep.judul + " (" + ep.serial + ", " + ep.durasi_menit + " mnt)";
      pilih.appendChild(opt);
    });
  } catch (e) {
    tampilPesan("Gagal memuat episode: " + e.message);
  }
}

async function muatStatus() {
  try {
    const s = await panggil("/api/status");
    const badge = $("status-live");
    badge.textContent = s.status_live || "idle";
    badge.className = "badge " + (s.status_live || "");
    $("status-platform").textContent = s.platform_aktif
      ? "• " + s.platform_aktif + (s.episode_aktif ? " • " + s.episode_aktif : "")
      : "";
    $("stat-antrean").textContent = s.antrean_komentar ?? 0;
    $("jadwal-berikutnya").textContent =
      (s.scheduler && s.scheduler.jadwal_berikutnya) || "-";
    if (s.pesan_error) tampilPesan(s.pesan_error);
    const st = await panggil("/api/stats");
    $("stat-penonton").textContent = st.penonton_maks ?? "-";
    $("stat-komentar").textContent = st.jumlah_komentar ?? 0;
    $("stat-diamond").textContent = st.diamond_tiktok ?? 0;
    $("stat-usd").textContent = "$" + (st.estimasi_usd ?? 0);
    $("stat-durasi").textContent = (st.durasi_menit ?? 0) + " mnt";
    const logs = await panggil("/api/logs");
    if (logs.logs && logs.logs.length) {
      $("log").textContent = logs.logs.join("\n");
    }
  } catch (e) {
    // Server mungkin baru start — diam saja, coba lagi next poll.
  }
}

$("btn-start").addEventListener("click", async () => {
  tampilPesan("Menyiapkan suara + video, mohon tunggu...");
  $("btn-start").disabled = true;
  try {
    const hasil = await panggil("/api/start", "POST", {
      platform: $("platform").value,
      episode_id: $("episode").value,
      visual: $("visual").value,
    });
    tampilPesan(hasil.ok ? "LIVE berjalan!" : "Gagal: " + (hasil.error || "cek log"));
  } catch (e) {
    tampilPesan("Gagal menghubungi server: " + e.message);
  }
  $("btn-start").disabled = false;
});

$("btn-pause").addEventListener("click", async () => {
  const hasil = await panggil("/api/pause", "POST", {});
  tampilPesan(hasil.ok ? "Live dijeda." : "Tidak ada live yang dijeda.");
});

$("btn-stop").addEventListener("click", async () => {
  await panggil("/api/stop", "POST", {});
  tampilPesan("Live dihentikan.");
});

$("btn-kirim-komentar").addEventListener("click", async () => {
  const teks = $("komentar-teks").value.trim();
  if (!teks) return;
  await panggil("/api/comment", "POST", {
    username: $("komentar-nama").value.trim() || "penonton",
    teks,
  });
  $("komentar-teks").value = "";
  tampilPesan("Komentar dikirim ke AI.");
});

$("btn-simpan-jadwal").addEventListener("click", async () => {
  const mentah = $("jadwal-baru").value.trim();
  if (!mentah) return;
  const daftar = mentah.split(",").map((w) => ({
    waktu: w.trim(),
    platform: $("platform").value,
    episode_id: $("episode").value,
  }));
  const hasil = await panggil("/api/schedule", "POST", { jadwal: daftar });
  tampilPesan(hasil.ok ? "Jadwal disimpan (" + hasil.disimpan + " entri)." : "Gagal menyimpan jadwal.");
});

muatEpisode();
muatStatus();
setInterval(muatStatus, 5000);
