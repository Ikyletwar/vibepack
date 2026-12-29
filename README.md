# 🤖 VibePack

**Codebase-to-Prompt Context Generator** — Alat CLI interaktif berbasis Python untuk mengemas struktur direktori dan isi kode sumber proyek Anda menjadi satu file Markdown (`_project_context.md`) yang siap ditempel ke prompt AI (ChatGPT, Claude, Gemini, dll.).

![VibePack CLI Preview](assets/preview.png)

## ✨ Fitur Utama

- **Seleksi Folder Interaktif:** Pilih direktori aktif saat ini atau masukkan path proyek mana saja, lalu centang sub-folder spesifik yang ingin disertakan.
- **Smart Ignore (`.gitignore` Aware):** Otomatis mematuhi aturan `.gitignore` proyek Anda serta melewati direktori dependensi (`node_modules`, `.git`, `venv`, `build`, `dist`), file *lock*, dan file biner.
- **Keamanan Kredensial (`.env` Masking):** Otomatis menyensor nilai variabel sensitif di dalam file `.env` dan `.env.*` menjadi `KEY=***REDACTED***` sebelum dikemas.
- **Deteksi File Besar:** Memberikan peringatan konfirmasi jika ditemukan file berukuran di atas `100 KB` agar kuota token AI Anda tidak cepat habis.
- **Estimasi Token & Top-5 Breakdown:** Menghitung estimasi total token dan menampilkan tabel 5 file dengan konsumsi token terbesar.
- **Auto-Copy ke Clipboard:** Langsung menyalin hasil konteks ke clipboard setelah proses pengemasan selesai.

## 🚀 Instalasi

Pastikan Anda sudah menginstal Python 3.11+ dan [`uv`](https://docs.astral.sh/uv/) (atau `pip`).

```bash
# Clone repositori ini (ganti <USERNAME> dengan username GitHub Anda)
git clone https://github.com/<USERNAME>/vibepack.git
cd vibepack

# Instal sebagai global CLI tool menggunakan uv
uv tool install .
```

## 💻 Cara Penggunaan

Masuk ke folder proyek mana pun di terminal, lalu jalankan:

```bash
vibepack
```

Ikuti petunjuk interaktif di layar untuk memilih folder. Hasil akhir akan disimpan sebagai `_project_context.md` di dalam root direktori proyek tersebut.

## 🛠️ Dependencies

- [`questionary`](https://github.com/tmbo/questionary) — Antarmuka prompt interaktif di terminal
- [`rich`](https://github.com/Textualize/rich) — Tampilan panel, tabel, dan *progress bar*
- [`pathspec`](https://github.com/cpburnz/python-pathspec) — Pencocokan pola `.gitignore`
- [`pyperclip`](https://github.com/asweigart/pyperclip) — Integrasi *clipboard* lintas platform
