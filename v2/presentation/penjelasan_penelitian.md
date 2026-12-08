# Penjelasan Penelitian untuk Presentasi

**Judul paper:** *LLM-Drafted Updates of a Bitemporal Payroll Tax Knowledge Base Under Retroactive Regulations to Meet Payday Deadlines*

**Penulis:** Obi Kastanya, Mahathir Muhammad, Ratih Nur Esti Anggraini (Departemen Informatika, ITS)

**Sumber penjelasan ini:** paper di folder `v2/paper` (versi 8 Desember 2026). Semua angka di sini diambil dari paper itu.

Dokumen ini disusun berurutan. Setiap istilah dijelaskan saat pertama kali muncul. Daftar istilah lengkap ada di bagian akhir.

---

## Daftar isi

1. [Inti penelitian dalam satu menit](#1-inti-penelitian-dalam-satu-menit)
2. [Masalahnya: aturan pajak gaji sering berubah mendadak](#2-masalahnya-aturan-pajak-gaji-sering-berubah-mendadak)
3. [Kenapa software gaji biasa lambat mengikuti](#3-kenapa-software-gaji-biasa-lambat-mengikuti)
4. [Lapisan kedua: kebijakan perusahaan](#4-lapisan-kedua-kebijakan-perusahaan)
5. [Ide solusinya](#5-ide-solusinya)
6. [Celah penelitian, pertanyaan penelitian, dan kontribusi](#6-celah-penelitian-pertanyaan-penelitian-dan-kontribusi)
7. [Cara kerja sistem secara rinci](#7-cara-kerja-sistem-secara-rinci)
8. [Cara sistem diuji](#8-cara-sistem-diuji)
9. [Hasil penelitian](#9-hasil-penelitian)
10. [Makna hasil](#10-makna-hasil)
11. [Keterbatasan yang harus diakui](#11-keterbatasan-yang-harus-diakui)
12. [Kesimpulan](#12-kesimpulan)
13. [Persiapan tanya jawab](#13-persiapan-tanya-jawab)
14. [Daftar istilah](#14-daftar-istilah)

---

## 1. Inti penelitian dalam satu menit

Setiap bulan perusahaan harus menghitung gaji dan memotong pajak penghasilan karyawannya. Di Indonesia aturan pajak itu sering berubah, dan perubahannya sering diumumkan hanya beberapa hari sebelum berlaku. Bahkan ada aturan yang berlaku mundur ke bulan-bulan yang sudah dibayar.

Software gaji biasa menuliskan aturan pajak langsung di kode program. Setiap ada aturan baru, programmer harus mengubah kode, lalu kode itu diuji dan dirilis. Proses ini bisa makan waktu berminggu-minggu, sehingga aturan baru sering terlambat masuk ke perhitungan gaji.

Penelitian ini membuat sistem yang menyimpan aturan pajak sebagai **data**, bukan sebagai kode. Saat aturan baru terbit:

1. sebuah model bahasa besar (AI seperti ChatGPT) **menyusun draf** perubahan data itu,
2. enam pemeriksaan otomatis **menguji** draf tersebut,
3. seorang engineer di divisi SDM **menyetujui** atau menolaknya.

Penelitian ini lalu menguji apakah cara ini membuat slip gaji lebih sering benar pada hari gajian, dibandingkan cara lama yang menunggu programmer.

**Lima hal yang paling penting diingat:**

| # | Temuan | Angka kunci |
|---|---|---|
| 1 | Aturan pajak 2023–2026 memberi waktu sangat sempit | median 26 hari (gajian tanggal 25), 4 hari (gajian tanggal 1) |
| 2 | Sistem menyusun draf dalam hitungan menit | median 6 menit per dokumen, biaya sekitar USD 0,24 per dokumen |
| 3 | Pada hari gajian, sistem setidaknya tidak lebih buruk dari kode | 0,962 slip benar vs 0,940 untuk kode; belum terbukti lebih unggul |
| 4 | Sistem andal untuk aturan umum, tidak andal untuk kebijakan perusahaan | 15 dari 15 perubahan parameter benar; 11 dari 17 usulan kebijakan perusahaan salah tanpa terdeteksi |
| 5 | Penyimpanan dengan dua tanggal membuat koreksi mundur tepat | 270 skenario unggah terlambat, payroll lama tidak pernah berubah |

---

## 2. Masalahnya: aturan pajak gaji sering berubah mendadak

### 2.1 Apa itu PPh 21 dan payroll

- **Payroll** adalah proses menghitung dan membayar gaji karyawan setiap bulan.
- **PPh 21** (Pajak Penghasilan Pasal 21) adalah pajak atas penghasilan karyawan. Pajak ini **dipotong oleh perusahaan** dari gaji, lalu disetorkan ke negara. Jadi perusahaan wajib menghitungnya dengan benar setiap bulan.
- **Slip gaji (payslip)** adalah rincian gaji seorang karyawan untuk satu bulan: penghasilan kotor, pajak yang dipotong, iuran, dan gaji bersih yang diterima (*take-home pay*).
- **Payday (hari gajian)** adalah tanggal gaji dihitung dan dibayar. Di paper, payday utama adalah tanggal 25.

### 2.2 Bagaimana PPh 21 dihitung (sederhananya)

Penghitungan PPh 21 untuk karyawan tetap dimulai dari **penghasilan bruto bulanan**. Bruto berarti penghasilan kotor sebelum potongan. Isinya gaji pokok, tunjangan tetap, pembayaran tidak rutin seperti THR dan bonus, natura, serta premi asuransi yang dibayar perusahaan.

- **THR** adalah Tunjangan Hari Raya.
- **Natura** adalah fasilitas berbentuk barang atau kenikmatan, misalnya mobil dinas atau rumah. Natura dikenai pajak sejak Juli 2023.

**Sampai 2023**, perusahaan memakai **metode disetahunkan**:

1. Penghasilan sebulan dikalikan menjadi setahun.
2. Hasilnya dikurangi biaya jabatan, iuran pensiun karyawan, dan **PTKP** (Penghasilan Tidak Kena Pajak). PTKP adalah batas penghasilan yang bebas pajak, besarnya tergantung status keluarga.
3. Sisanya dikenai **tarif progresif Pasal 17**, yaitu lima lapisan tarif dari 5% sampai 35%. Makin besar penghasilan, makin tinggi tarifnya.

**Sejak Januari 2024**, berlaku **TER** (Tarif Efektif Rata-rata):

- Dari Januari sampai November, pajak dihitung dengan cara sederhana: **bruto × satu tarif**.
- Tarifnya dibaca dari tabel TER, berdasarkan besar penghasilan dan **kategori A, B, atau C**. Kategori ditentukan dari status PTKP.
- Di bulan Desember, perusahaan menghitung ulang pajak setahun dengan tarif Pasal 17, lalu memotong sisa kekurangannya.

**Contoh dari paper.** Seorang karyawan menikah dengan satu tanggungan (status **K/1**) bergaji Rp15.000.000 per bulan di tahun 2024.

| Bulan | Yang terjadi | PPh 21 dipotong |
|---|---|---|
| Januari | Bruto Rp15.561.000 (gaji + premi kecelakaan kerja 0,24% + kematian 0,30% + kesehatan 4%). TER 6%. | Rp933.660 |
| Maret | THR satu bulan gaji membuat bruto naik, sehingga tarif TER naik ke 12% | Rp3.667.320 |
| Desember | Pajak setahun dihitung ulang dengan Pasal 17, dikurangi semua yang sudah dipotong | Rp186.480 |

Contoh ini menunjukkan bahwa satu perhitungan saja sudah melibatkan banyak aturan: tabel TER, premi BPJS, batas upah iuran pensiun, dan biaya jabatan. Setiap aturan itu bisa berubah.

### 2.3 Seberapa sering aturannya berubah

Antara 2023 dan 2026 ada **13 peristiwa regulasi** (diberi kode E01–E13) yang mengubah cara menghitung PPh 21 karyawan tetap.

- 7 di antaranya terjadi pada tahun 2025 saja.
- **Tidak ada satu pun yang terbit lebih dari 5 hari sebelum berlaku.**
- **5 di antaranya berlaku surut (retroaktif)**, artinya mulai berlaku sebelum tanggal terbitnya. Bulan-bulan yang sudah dibayar harus dikoreksi.

Beberapa contoh penting:

| Kode | Aturan | Isi | Catatan |
|---|---|---|---|
| E03 | PP 58/2023 | Tarif TER | Terbit 27 Des 2023, berlaku 1 Jan 2024 |
| E06 | PMK 10/2025 | **DTP** untuk industri padat karya | Terbit 4 Feb 2025, berlaku mundur ke 1 Jan 2025 |
| E07 | PP 7/2025 | Keringanan premi kecelakaan kerja 50% | Retroaktif |
| E09 | PP 36/2025 | Perpanjangan keringanan premi | Retroaktif |
| E13 | PER-11/PJ/2025 | Pembulatan ke rupiah terdekat | Terbit Mei 2025, berlaku mundur ke Januari 2025 |
| E01, E05, E08, E12 | Surat BPJS | Batas upah iuran pensiun tahunan | Rutin tiap tahun |

**Istilah penting:**
- **PP** = Peraturan Pemerintah. **PMK** = Peraturan Menteri Keuangan. **PER** = Peraturan Direktur Jenderal Pajak.
- **DTP** (Ditanggung Pemerintah): pajak karyawan dibayar oleh pemerintah, sehingga karyawan menerima tambahan uang tunai sebesar pajaknya. DTP hanya berlaku untuk sektor usaha tertentu, yang ditentukan dari **KLU** (Klasifikasi Lapangan Usaha).
- **BPJS** adalah badan penyelenggara jaminan sosial. Iurannya ikut memengaruhi bruto dan potongan pajak.

### 2.4 Tiga tanggal yang menentukan tenggat

Paper memakai tiga tanggal untuk setiap perubahan aturan:

1. **Tanggal terbit (issue date):** aturan diumumkan.
2. **Awal berlaku (start of validity):** aturan mulai berlaku secara hukum. Untuk aturan retroaktif, tanggal ini lebih awal dari tanggal terbit.
3. **Hari gajian (payday).**

**Tenggat payroll (payroll deadline)** adalah hari gajian pertama yang jatuh pada atau setelah tanggal terbit **dan** awal berlaku. Jarak dari tanggal terbit ke tenggat itu adalah seluruh waktu yang dimiliki perusahaan untuk memperbarui sistemnya.

Hasil perhitungan untuk 13 peristiwa:

| Hari gajian | Median waktu tersedia | Rentang |
|---|---|---|
| Tanggal 25 | **26 hari** | 3–29 hari |
| Tanggal 7 | **8 hari** | |
| Tanggal 1 | **4 hari** | |

Kenapa gajian tanggal 1 paling sempit? Kebanyakan aturan berlaku tanggal 1 setelah terbit 1–5 hari sebelumnya. Perusahaan yang menggaji tanggal 25 masih punya hampir sebulan. Perusahaan yang menggaji tanggal 1 hanya punya beberapa hari itu.

Contoh ekstrem: aturan pembulatan PER-11/PJ/2025 hanya menyisakan **3 hari** sebelum gajian Mei 2025, padahal mencakup 4 bulan yang sudah dibayar.

### 2.5 Masalah tambahan dari aturan retroaktif

Aturan retroaktif menimbulkan masalah pencatatan:

- Kalau sistem hanya menyimpan "aturan berlaku kapan", sistem tidak bisa menunjukkan berapa pajak yang **seharusnya** dipotong di bulan Januari **dengan pengetahuan yang ada saat itu**. Padahal ini dibutuhkan untuk audit.
- Kalau sistem menimpa aturan lama dengan yang baru, sistem tidak bisa menghitung **berapa koreksi** yang harus dibayar untuk bulan-bulan yang sudah lewat.

Solusinya adalah menyimpan **dua tanggal** untuk setiap aturan. Ini dijelaskan di bagian 7.

---

## 3. Kenapa software gaji biasa lambat mengikuti

Software gaji umumnya menulis aturan pajak langsung di kode program atau spreadsheet. Akibatnya setiap perubahan aturan harus menunggu programmer membaca aturan, mengubah kode, lalu kode itu diuji dan dirilis. Di dalam perusahaan, staf payroll dan pajak biasanya juga menguji perubahan sebelum dipakai. Tahap ini disebut **UAT** (*user acceptance testing*). Paper tidak mengukurnya, tetapi tahap ini pasti menambah waktu.

**Bukti dari kalkulator PPh 21 open-source di GitHub.** *Open-source* berarti kodenya terbuka untuk umum, dan *commit* adalah catatan perubahan kode yang bertanggal.

| Kalkulator | Perubahan aturan | Hari setelah aturan terbit |
|---|---|---|
| Modul pajak Odoo | TER | 26 |
| pph21 (kalkulator baru) | TER | 29 |
| pajakin | TER | 915 |
| Library PPH21 | TER | belum juga, lebih dari 1.077 |
| Library PPH21 | Lapisan tarif UU HPP (UU 7/2021) | 1.840 |
| PPh21Counter (Excel) | Pembulatan | −4 (dibuat sebelum aturan terbit, mengikuti perilaku sistem Coretax) |
| Semua di atas | DTP 2025 dan keringanan premi PP 7/2025 | belum pernah |

Pembanding di paper memakai angka **26 hari**, yaitu yang tercepat. Dengan 26 hari pun, kode tetap **melewatkan 5 dari 13 tenggat** untuk gajian tanggal 25 dan **12 dari 13** untuk gajian tanggal 1.

---

## 4. Lapisan kedua: kebijakan perusahaan

Aturan negara hanya separuh cerita. Setiap perusahaan punya aturan sendiri yang tertulis di:

- **PKB** (Perjanjian Kerja Bersama, *collective labor agreement*): perjanjian antara perusahaan dan serikat pekerja.
- **Peraturan perusahaan.**

Isinya misalnya rumus THR, lembur, tunjangan, perhitungan gaji untuk bulan tidak penuh (prorata), dan apakah perusahaan menanggung pajak karyawan. Menanggung pajak dengan memberi tunjangan pajak disebut **gross-up**.

Kebijakan perusahaan membaca nilai dari aturan negara, tetapi tidak boleh melanggar aturan yang wajib. Selain itu, sebagian aturan negara hanya berlaku untuk jenis perusahaan tertentu:

- DTP hanya untuk KLU tertentu.
- Keringanan premi PP 7/2025 hanya untuk perusahaan padat karya dengan minimal 50 pekerja.

Jadi **benar atau salahnya slip gaji tergantung pada tiga hal sekaligus: aturan negara, profil perusahaan, dan kebijakan internal perusahaan.**

---

## 5. Ide solusinya

### 5.1 Sistem berbasis pengetahuan

**KBS** (*Knowledge-Based System*, sistem berbasis pengetahuan) adalah sistem yang memisahkan dua hal:

- **Basis pengetahuan (*knowledge base*, KB):** kumpulan aturan dan fakta yang disimpan sebagai data.
- **Mesin inferensi (*inference engine*):** program tetap yang membaca aturan dari KB lalu menjalankannya.

Analoginya seperti buku resep dan juru masak. Kalau resep berubah, cukup ganti halaman bukunya, juru masaknya tidak perlu dilatih ulang. Dengan KBS, perubahan aturan pajak menjadi **perubahan data**, bukan perubahan kode.

### 5.2 Peran AI

**LLM** (*Large Language Model*, model bahasa besar) adalah AI yang memahami dan menulis teks, seperti ChatGPT atau Claude.

Paper menekankan dua hal tentang LLM:

- LLM **tidak andal untuk menghitung pajak secara langsung**. Ini didukung penelitian lain.
- Tetapi LLM **cukup baik untuk menerjemahkan teks hukum menjadi aturan terstruktur**.

Karena itu, di sistem ini **LLM tidak pernah menghitung pajak**. LLM hanya menyusun draf perubahan KB. Perhitungan tetap dilakukan mesin inferensi yang pasti (deterministik).

### 5.3 Peran manusia

Setiap usulan perubahan diperiksa oleh **HC software engineer**: software engineer di divisi Human Capital (SDM) yang memelihara sistem gaji perusahaan. Orang ini paham data payroll sekaligus aturan pajak.

---

## 6. Celah penelitian, pertanyaan penelitian, dan kontribusi

### 6.1 Tiga celah dari penelitian sebelumnya

1. **Penelitian LLM untuk pajak hanya melihat satu titik waktu.** Penelitian sebelumnya mengubah hukum pajak menjadi aturan, atau menjawab pertanyaan pajak, pada satu keadaan hukum saja. Penelitian terdekat (Gogani-Khiabani dkk.) memperbarui program pajak AS untuk satu tahun saja, tanpa menguji rangkaian perubahan berturut-turut dan tanpa memeriksa periode lama.
2. **Model hukum yang memperhatikan waktu tidak dijalankan bersama kebijakan perusahaan.** Sudah ada penyimpanan bitemporal dan graf hukum berversi, tetapi aturannya tidak dieksekusi. Sistem payroll yang ada juga tidak memisahkan kebijakan perusahaan dari regulasi.
3. **Evaluasi hanya menilai satu aturan secara terpisah.** Tidak ada yang mengukur slip gaji yang benar-benar diterbitkan perusahaan di setiap hari gajian saat perubahan datang satu per satu.

### 6.2 Tiga pertanyaan penelitian (RQ)

- **RQ1, ketepatan waktu dan akurasi:** Bisakah update yang disusun LLM dan disetujui engineer masuk ke payroll sebelum tenggat, tanpa menurunkan akurasi slip gaji dibandingkan pemeliharaan lewat kode?
- **RQ2, keandalan dan pengaman:** Jenis perubahan apa yang bisa disusun dengan andal, dan pemeriksaan apa yang melindungi dari kesalahan diam?
- **RQ3, koreksi mundur dan audit:** Apakah penyimpanan dua lapisan dengan dua tanggal menghasilkan koreksi mundur yang tepat dan menjaga payroll lama tetap bisa direproduksi bila aturan dicatat terlambat?

### 6.3 Tiga kontribusi

1. **Basis pengetahuan dua lapisan dan bitemporal** untuk aturan pajak payroll yang bisa dieksekusi.
2. **Pipeline update LLM dengan gerbang pemeriksaan**, dirancang untuk direview engineer.
3. **Evaluasi berantai per hari gajian** pada aliran dokumen nyata dari lima perusahaan.

Paper juga mengakui bahwa setiap bahan dasarnya sudah ada di penelitian lain (penyimpanan bitemporal, LLM untuk pajak, pemilihan draf, abstain). **Kebaruannya ada pada gabungan semuanya dan cara evaluasinya**, bukan pada satu komponen.

---

## 7. Cara kerja sistem secara rinci

Sistem punya dua jalur:

- **Jalur update:** berjalan saat ada aturan atau kebijakan baru. Hanya jalur ini yang memakai LLM.
- **Jalur perhitungan:** berjalan setiap kali payroll dihitung. Jalur ini sepenuhnya deterministik, artinya input yang sama selalu memberi hasil yang sama.

### 7.1 Knowledge graph

**Knowledge graph** (graf pengetahuan) menyimpan informasi sebagai jaringan hubungan, misalnya "aturan X berasal dari pasal Y di dokumen Z". Teknologinya adalah standar web semantik:

- **RDF** dan **OWL**: format untuk menyimpan fakta dan definisi konsep.
- **SHACL**: aturan validasi bentuk data, seperti "setiap aturan wajib punya tanggal berlaku".
- **SPARQL**: bahasa query untuk mencari data di graf, mirip SQL untuk database.
- **Ontologi**: daftar jenis benda dan hubungannya. Di sini isinya dokumen, pasal, kutipan, aturan, parameter, tabel, kebijakan perusahaan, peristiwa perubahan, dan update.
- Kosakata standar yang dipakai ulang: **ELI** (identitas dokumen hukum), **OWL-Time** (interval waktu), dan **PROV-O** (asal-usul data, yaitu update mana yang membuat sebuah elemen).

Rumus perhitungan disimpan sebagai data di dalam aturan. Contohnya, aturan pembulatan baru cukup menambah versi baru dari parameter `pph_round_mode`. Setiap update yang disetujui disimpan dalam **named graph** (kelompok data bernama) sendiri, sehingga keadaan lama KB bisa dilihat kembali tanpa memulihkan backup.

### 7.2 Dua lapisan

| Lapisan | Isi | Siapa pemakainya |
|---|---|---|
| **Lapisan regulasi** | Aturan negara, beserta syarat penerapannya (misalnya KLU yang berhak DTP, jumlah karyawan minimal) | Sama untuk semua perusahaan |
| **Lapisan perusahaan** | Kebijakan internal satu perusahaan (PKB, peraturan perusahaan) | Satu perusahaan saja |

Setiap aturan punya **modalitas**:
- **wajib** (*mandatory*): selalu menang;
- **default**: berlaku kecuali perusahaan punya aturan sendiri;
- **opsional**: hanya berlaku bila perusahaan memilihnya.

Setiap perusahaan punya instalasi sendiri. Semua instalasi mulai dari lapisan regulasi yang sama.

### 7.3 Bitemporal: dua tanggal untuk setiap aturan

Ini konsep terpenting di paper. **Bitemporal** berarti setiap elemen data menyimpan dua tanggal:

1. **Tanggal berlaku (*valid time*):** periode aturan berlaku secara hukum.
2. **Tanggal pencatatan (*recording date* atau *knowledge date*):** kapan aturan itu dimasukkan ke KB, atau kapan sistem "mengetahuinya".

Saat menghitung, sistem bisa diminta: "hitung gaji bulan X **seperti yang diketahui pada tanggal ω**". Sistem lalu hanya memakai data yang sudah tercatat sampai tanggal ω.

**Contoh dari paper (Karyawan B).** Karyawan lajang tanpa tanggungan (TK/0), gaji Rp8.000.000, bekerja di perusahaan padat karya yang berhak DTP menurut PMK 10/2025.

| Pertanyaan | Jawaban sistem |
|---|---|
| PPh 21 Januari 2025, **seperti diketahui pada 31 Januari** | Tidak ada DTP, karena PMK 10/2025 belum terbit |
| PPh 21 Januari 2025, **seperti diketahui pada 10 Februari** | Rp125.448 ditanggung pemerintah dan dibayarkan tunai ke karyawan |

Kedua jawaban tetap tersimpan selamanya. **Selisih keduanya adalah koreksi yang harus dibayar untuk Januari.**

Analogi sederhananya: buku catatan yang tidak pernah dihapus, hanya ditambah. Setiap baris diberi stempel "berlaku untuk bulan apa" dan "dicatat tanggal berapa".

### 7.4 Mesin inferensi

Mesin menghitung satu karyawan untuk satu tahun pajak. Ia bekerja mundur dari fakta yang diminta, misalnya PPh 21 bulan Maret, lalu menghitung semua fakta yang dibutuhkan untuk itu. Setiap hasil disimpan supaya tidak dihitung dua kali.

Bila beberapa aturan berlaku untuk fakta yang sama, mesin memakai **asas hukum**:

| Asas | Artinya |
|---|---|
| **Lex superior** | Aturan yang lebih tinggi menang. Urutannya: regulasi wajib, aturan perusahaan, regulasi opsional yang dipilih, lalu default. |
| **Lex specialis** | Aturan yang lebih khusus menang atas aturan umum. |
| **Lex posterior** | Aturan yang lebih baru menang, berdasarkan awal berlaku lalu tanggal pencatatan. |

Bila tetap ada konflik yang tidak bisa diputuskan, mesin **berhenti dan memberi error**, bukan menebak.

Detail lain:
- **Gross-up**: tunjangan pajak bergantung pada pajak yang mau ditutupinya, jadi mesin menghitungnya secara berulang sampai nilainya stabil (disebut *least fixed point*).
- **Aritmetika eksak**: semua hitungan uang harus tepat sampai rupiah. Bila ada hasil yang bukan rupiah bulat, mesin memberi error, bukan membulatkan diam-diam.

**Koreksi mundur tanpa kode khusus.** Bila sebuah update dicatat pada tanggal ω₁ setelah payroll sudah berjalan pada ω₀, mesin cukup menghitung setiap karyawan dua kali, pada ω₀ dan ω₁. Selisih per bulan menjadi laporan koreksi. Payroll lama pada ω₀ tetap bisa direproduksi karena tidak ada data yang ditimpa.

### 7.5 Pipeline update dengan LLM

Saat dokumen baru masuk, pipeline mengubahnya menjadi **paling banyak satu usulan update**:

1. **Kunci teks.** Teks dokumen dikunci dengan **hash SHA-256**, semacam sidik jari digital, supaya ketahuan bila teksnya berubah. Lalu teks dipotong per pasal.
2. **Pemetaan.** Model kecil yang murah memberi label setiap potongan: *core* (disimpan utuh), *general* (diringkas), atau *none* (dibuang).
3. **Cek relevansi.** Model penyusun memutuskan apakah dokumen benar-benar mengubah perhitungan PPh 21, dan keputusan itu harus didukung kutipan asli. Dokumen yang tidak relevan berhenti di sini.
4. **Tiga draf.** Bila relevan, model menulis **tiga draf update terpisah** dalam format **JSON** (format data terstruktur). Setiap elemen draf harus disertai kutipan pasal yang mendasarinya.
5. **Enam gerbang (gate).** Setiap draf diuji, dan pengujian berhenti di kegagalan pertama.
6. **Satu putaran perbaikan (*repair*).** Draf yang gagal dikembalikan ke model beserta pesan kesalahannya, untuk diperbaiki sekali.
7. **Pemilihan (konsensus).** Draf yang lolos dijalankan pada kasus uji. Draf yang hasilnya sama persis dikelompokkan. Dari kelompok terbesar, satu draf dipilih sebagai usulan.
8. **Abstain.** Bila tidak ada draf yang lolos, atau dua kelompok terbesar sama besar, sistem **abstain**: tidak mengusulkan apa pun, dan dokumen diserahkan ke engineer untuk ditulis manual.

**Enam gerbang pemeriksaan:**

| Gerbang | Yang diperiksa | Contoh kegagalan | Kegagalan pertama (dari 354 draf) |
|---|---|---|---|
| **G1** | Format JSON, bisa diterapkan ke KB, lolos aturan SHACL | Tanggal berlaku wajib tidak diisi | 39 |
| **G6** | Setiap input yang dibaca aturan **benar-benar ada di data payroll perusahaan** | Aturan membaca atribut karyawan yang dikarang-karang | **96** |
| **G2** | Kutipan ada persis di dokumen; setiap angka dan tanggal baru ada di kutipannya | Tanggal akhir berlaku yang tidak didukung kutipan | 9 |
| **G3** | Rumus, ketergantungan antar-aturan, rujukan | Aturan membaca tabel yang belum berlaku | 2 |
| **G4** | **Uji regresi**: KB sebelum dan sesudah update dijalankan pada ±250 kasus buatan; ditolak bila muncul error baru atau ada perubahan sebelum tanggal berlaku | Fasilitas pajak yang mengubah bulan-bulan sebelum awal berlakunya | 5 |
| **G5** | Elemen yang tidak berdampak pada kasus mana pun | Tidak menolak, hanya memberi **peringatan** ke reviewer | – |

Catatan: gerbang statis (G1, G6, G2, G3) dijalankan lebih dulu karena tidak perlu menjalankan mesin. G4 dan G5 harus menjalankan mesin pada kasus uji, jadi ditaruh di akhir. Itu sebabnya G6 berada di urutan kedua walaupun nomornya 6.

### 7.6 Review oleh engineer

Di layar review, engineer melihat:
- usulan update dan kutipan aslinya,
- hasil pemeriksaan gerbang,
- **slip gaji sebelum dan sesudah** untuk sekumpulan skenario tetap,
- kebijakan perusahaan yang terdampak.

Engineer bisa menyetujui, mengedit, menolak, atau mengembalikan usulan untuk diperbaiki. Bila sistem abstain, engineer menulis update sendiri.

Paper berpendapat review ini bisa menggantikan UAT pada perubahan kode, karena usulan sudah diuji pada ±250 kasus dan dampaknya terlihat di slip gaji. Ini adalah **asumsi** yang tidak diukur.

---

## 8. Cara sistem diuji

### 8.1 Data

| Data | Jumlah | Keterangan |
|---|---|---|
| Regulasi uji | 13 | Semua perubahan PPh 21 2023–2026, 5 retroaktif |
| **Pengecoh (*distractor*)** | 20 | Regulasi nyata yang **tidak** mengubah PPh 21 (misalnya pajak lain), untuk menguji apakah sistem bisa mengabaikannya |
| Perusahaan nyata | 5 | Perusahaan A (garmen), B (tekstil), C (alas kaki), D (jasa penerbangan), E (konstruksi), dari 5 sektor dan 4 provinsi |
| PKB | 6 | PKB publik kelima perusahaan (B punya dua: 2021 dan 2024) |
| Perusahaan fiktif | 10 | Kebijakan buatan, untuk kombinasi profil yang tidak ada di perusahaan nyata |
| **Unit prospektif** | 80 | Perubahan aturan "masa depan" buatan: 50 regulasi, 30 kebijakan perusahaan |
| Langkah rantai | 224 | Dokumen yang diproses di tujuh rantai |
| Slip gaji perusahaan nyata | 26.328 | |
| Slip gaji simulasi | 66.374 | |

**Kenapa ada unit prospektif?** Tiga belas regulasi terlalu sedikit untuk uji statistik. Unit prospektif dibuat seperti dokumen hukum asli (kop, menimbang, pasal, lampiran tabel) dan sengaja diberi **jebakan**, misalnya rujukan silang, pengecualian, aturan peralihan, atau angka yang tersembunyi di lampiran. Unit ini dibuat dengan model Claude Sonnet, bukan model utama.

**Data karyawan sintetis.** Data karyawan asli tidak boleh dipakai karena rahasia. Jadi setiap perusahaan diberi **panel sintetis**: sekitar 150 karyawan aktif per tahun, termasuk yang masuk dan keluar di tengah tahun. Gaji diambil dari data upah BPS sesuai sektor dan provinsi, dan komponen gaji mengikuti PKB perusahaan. Satu slip gaji = satu karyawan × satu bulan.

### 8.2 Acuan (kunci jawaban)

Setiap dokumen uji punya **update acuan** dalam **KB acuan**. Slip gaji yang benar dihitung dari KB acuan itu.

- Update acuan disusun dengan bantuan asisten AI, lalu dicek penulis terhadap kutipan pasal.
- **Seorang praktisi pajak memeriksa 262 baris perhitungan** untuk dokumen nyata dan menyetujui semuanya tanpa koreksi.
- Acuan untuk 80 unit prospektif hanya dicek secara mekanis.

**Pemeriksaan ke sumber luar**, untuk memastikan mesinnya benar:
- **665 dari 679 nilai** cocok dengan 26 contoh hitungan resmi di dalam regulasi. Semua selisih ada di contoh resmi yang aritmetikanya sendiri tidak pas.
- Dibandingkan dengan **kalkulator resmi DJP**: cocok di 15 dari 20 kasus bulanan. Lima selisih itu masing-masing Rp1, karena kalkulator DJP membuang pecahan, padahal PER-11/PJ/2025 mewajibkan pembulatan. Untuk 15 kasus akhir tahun, semua 90 nilai cocok.
- Tabel TER cocok dengan dua kalkulator open-source di semua 240 titik penghasilan uji.

### 8.3 Tiga mode pengujian

1. **Mode isolasi.** Setiap dokumen diterapkan ke KB acuan yang benar tepat sebelum dokumen itu. Jadi setiap draf dinilai sendiri-sendiri, tanpa terpengaruh kesalahan sebelumnya. Ke-13 regulasi nyata dijalankan dua kali.
2. **Mode berantai (*chained*).** Setiap perusahaan nyata menjalani lini waktunya sendiri. Dimulai dari tanggal instalasi, semua dokumen masuk berurutan sesuai tanggal terbit. Update yang diterima tetap ada di KB untuk dokumen berikutnya, **sehingga kesalahan bisa terbawa ke depan**. Ada juga 2 **rantai simulasi** untuk 10 perusahaan fiktif. Di sana setiap regulasi disusun sekali lalu dipakai 5 perusahaan, seperti penyedia lapisan regulasi terpusat.
3. **Mode unggah terlambat (*late upload*).** Menguji koreksi mundur. Lima regulasi retroaktif dicatat 1, 2, dan 3 bulan terlambat, setelah payroll yang terdampak sudah ditutup. Hal yang sama dilakukan untuk 30 unit kebijakan dan PKB 2024 Perusahaan B. Ditambah 162 skenario keterlambatan yang lebih panjang (sampai 6 bulan). **Total 270 skenario.**

### 8.4 Kondisi reviewer (simulasi)

**Tidak ada manusia yang mereview selama pengujian.** Engineer disimulasikan dalam tiga kondisi:

| Kondisi | Perilaku engineer simulasi | Gunanya |
|---|---|---|
| **Reviewer** | Menyetujui **semua** usulan tanpa edit. Bila sistem abstain, menulis update acuan yang benar 26 hari setelah terbit. | Kasus terburuk untuk kesalahan yang lolos |
| **Reviewer cermat (*careful*)** | Menolak usulan yang slip review-nya berbeda dari acuan, lalu menulis update yang benar 26 hari kemudian | Batas atas: apa yang bisa ditangkap dari slip review. Tidak realistis karena engineer asli tidak punya kunci jawaban. |
| **Tanpa reviewer** | KB tidak diubah setiap kali sistem abstain | Meniru otomatisasi penuh tanpa manusia |

### 8.5 Pembanding: update lewat kode

Sistem dibandingkan dengan **update berbasis kode** simulasi: seorang developer memperbarui kode kalkulator **tanpa bug** dan menghitung ulang bulan-bulan yang lewat, **26 hari** setelah aturan terbit.

Pembanding ini sengaja **menguntungkan cara lama**, karena:
- diasumsikan tidak pernah salah,
- tidak memperhitungkan waktu UAT.

Dalam simulasi, update yang disetujui langsung berlaku pada tanggal terbit. Karena keterlambatan persetujuan dan keterlambatan kode hanyalah asumsi, keduanya **divariasikan**: persetujuan 0–14 hari dan kode 0–60 hari.

### 8.6 Baseline untuk satu update

Untuk melihat bagian mana dari pipeline yang benar-benar mencegah kesalahan, beberapa cara memilih draf dibandingkan, semuanya dari kumpulan draf yang sama:

| Kode | Cara memilih |
|---|---|
| Sistem | Tiga draf, enam gerbang, repair, konsensus, bisa abstain |
| **B2** | Draf pertama yang lolos semua gerbang, tanpa konsensus |
| **B3** | Draf pertama yang hanya lolos G1 dan G2 |
| **B4** | Voting mayoritas **tanpa gerbang**, meniru penelitian terdekat (Gogani-Khiabani dkk.) |
| Batas atas | Dihitung benar bila ada **satu saja** draf lolos yang benar |

Ada juga **ablasi**, yaitu percobaan dengan mematikan satu gerbang atau putaran repair untuk melihat dampaknya.

### 8.7 Ukuran keberhasilan

- **Benar (*correct*):** semua nilai, laporan konflik, dan error sama dengan acuan pada semua kasus uji.
- **Kesalahan diam (*silent error*):** update diterapkan tetapi hasilnya berbeda dari acuan, **meskipun hanya 1 rupiah**. Disebut "diam" karena tidak ada peringatan, kesalahannya lolos begitu saja. Ini jenis kesalahan paling berbahaya.
- **Abstain:** sistem menolak mengusulkan. Ini aman, karena manusia yang akan mengerjakan.
- **SER** (*silent-error rate*): proporsi dokumen yang berakhir dengan kesalahan diam.
- **Risiko per usulan (*selective risk*):** proporsi usulan yang salah. Inilah risiko yang dihadapi reviewer.
- **Akurasi slip gaji:** proporsi slip yang sama persis (sampai rupiah) dengan acuan, pada semua komponen: bruto, PPh 21, DTP, gaji bersih. Diukur dua kali:
  - **pada hari gajian**: apa yang benar-benar diterima karyawan;
  - **di akhir jendela uji (31 Desember 2026)**: setelah semua koreksi mundur masuk, apakah pembukuan akhirnya benar.

### 8.8 Statistik yang dipakai (penjelasan awam)

- **Interval kepercayaan 95% (*95% confidence interval*):** rentang tempat nilai sebenarnya kemungkinan besar berada. Bila interval selisih mencakup angka 0, kita **tidak bisa menyimpulkan** ada perbedaan nyata.
- **Bootstrap:** cara menghitung interval dengan mengambil sampel ulang data secara acak ribuan kali (di sini 10.000 kali).
- **Non-inferioritas (*non-inferiority*):** uji untuk menunjukkan bahwa cara baru **tidak lebih buruk** dari cara lama lebih dari batas toleransi tertentu. Bukan untuk menunjukkan bahwa cara baru lebih baik.
- **Margin non-inferioritas −0,01:** sistem dianggap "tidak lebih buruk" bila batas bawah interval selisihnya di atas −0,01, yaitu tidak lebih dari 1 poin persen lebih buruk. Ini setara 263 slip gaji.
- **Leave-one-company-out:** analisis diulang dengan membuang satu perusahaan setiap kali, untuk melihat apakah hasilnya hanya bergantung pada satu perusahaan.
- **Clopper–Pearson:** cara menghitung interval untuk proporsi.
- **McNemar:** uji untuk membandingkan dua metode pada data yang sama.
- **Cohen's kappa (κ):** ukuran kesepakatan antara dua run atau dua model. 1 = sepakat sempurna, 0 = sepakat karena kebetulan saja.

### 8.9 Model AI yang dipakai

- Penyusun draf: `gpt-6.1-sol` dengan penalaran tinggi.
- Pemetaan dokumen: `gpt-5.4-mini`.
- Pembanding sensitivitas: Claude Sonnet 5.5, yang mengulang 39 dokumen nyata dan 20 unit prospektif.
- Prompt dan gerbang hanya dikembangkan dengan regulasi 2012–2022 dan 4 kebijakan sintetis. Jadi semua dokumen uji **belum pernah dilihat** selama pengembangan.

---

## 9. Hasil penelitian

### 9.1 Tenggat dan waktu proses (RQ1)

**Berapa tenggat yang dilewatkan kode:**

| Hari gajian | Median hari tersedia | Kode 7 hari | 14 hari | 21 hari | 26 hari |
|---|---|---|---|---|---|
| Tanggal 25 | 26 | 1 | 1 | 2 | **5** |
| Tanggal 1 | 4 | 9 | 10 | 10 | **12** |
| Tanggal 7 | 8 | 3 | 12 | 13 | **13** |

Contoh: pada gajian tanggal 25, kode 26 hari melewatkan E06, E07, E09, E11, dan E13.

**Waktu proses sistem** (138 dokumen di 5 rantai nyata):
- 58 dokumen dinilai tidak relevan, 3 abstain sebelum drafting, 77 dibuatkan draf.
- Untuk 77 dokumen yang dibuatkan draf: **median 6,0 menit** waktu model, dan 90% selesai di bawah 34 menit.
- Untuk semua 138 dokumen: median 1,8 menit. Hanya 6 dokumen yang lebih dari 1 jam, dan yang paling lama 3 jam.
- Gerbang pemeriksaan menambah median sekitar 2 menit, paling lama 7 menit.

**Penting untuk dipahami:** "menit" di sini adalah **waktu model menyusun draf**. Tenggat baru terpenuhi kalau engineer sudah menyetujui. Dokumen yang membuat sistem abstain tetap ditulis engineer 26 hari kemudian.

**Seberapa cepat engineer harus menyetujui:**
- Gajian tanggal 25: menunda persetujuan sampai **3 hari tidak mengubah satu slip pun**. Menunda 7–14 hari menurunkan keunggulan dari +0,022 menjadi +0,015.
- Gajian tanggal 1: menunda 3 hari menurunkan keunggulan dari +0,011 menjadi +0,001.
- Gajian tanggal 7: dari +0,028 menjadi +0,017.
- Jadi perusahaan yang menggaji di awal bulan harus menyetujui dalam 1–2 hari.

### 9.2 Akurasi slip gaji pada hari gajian (RQ1)

**Hasil utama:**

| Perusahaan | Slip | Tanpa reviewer | **Reviewer** | Reviewer cermat | **Kode 26 hari** |
|---|---|---|---|---|---|
| A (garmen) | 7.026 | 0,566 | **0,978** | 0,994 | 0,953 |
| B (tekstil) | 6.747 | 0,061 | **0,961** | 0,954 | 0,930 |
| C (alas kaki) | 5.039 | 0,268 | **0,945** | 0,967 | 0,922 |
| D (penerbangan) | 4.558 | 0,239 | **0,969** | 0,969 | 0,969 |
| E (konstruksi) | 2.958 | 0,000 | **0,949** | 0,949 | 0,918 |
| **Gabungan** | **26.328** | 0,259 | **0,962** | 0,969 | **0,940** |

Cara membaca: 0,962 artinya 96,2% slip gaji sama persis dengan acuan.

- Sistem unggul di 4 perusahaan dan seri di Perusahaan D. Di D tidak ada regulasi yang mengubah slip secara berbeda di antara kedua cara.
- Selisih gabungan **+0,022**, atau **591 slip** lebih banyak yang benar.
- Bila hanya bulan-bulan yang terdampak perubahan aturan yang dihitung (22.384 slip), hasilnya 0,956 vs 0,929.

**Dari mana selisih 591 slip itu:**

| Peristiwa | Untung/rugi slip | Penjelasan |
|---|---|---|
| E07 keringanan premi | +284 | Sistem benar, kode terlambat |
| E09 perpanjangan keringanan | +424 | Sistem benar, kode terlambat |
| E13 pembulatan | +200 | Sistem benar, kode terlambat |
| E06 DTP 2025 | **−294** | Draf sistem salah di Perusahaan A dan C |
| E11 DTP 2026 | −23 | +28 di A dan B, tetapi −51 di C karena mewarisi kesalahan E06 |
| **Total** | **+591** | |

Jadi keuntungan datang dari **tiga aturan retroaktif yang sederhana**, dan kerugian datang dari **fasilitas pajak dengan syarat kelayakan (DTP)**.

**Apakah selisih ini bermakna secara statistik?** Ini bagian yang harus dijelaskan dengan hati-hati:

- Interval 95% selisih: **−0,006 sampai +0,051**.
- Batas bawah −0,006 **di atas** margin −0,01. Artinya sistem **tidak lebih buruk** dari kode (lolos uji non-inferioritas).
- Tetapi interval itu **mencakup 0**. Artinya **belum terbukti sistem lebih unggul**.
- Bila Perusahaan B dibuang, batas bawah turun menjadi **−0,015**, di bawah margin. Jadi hasilnya bergantung pada perusahaan padat karya yang mendapat keringanan PP 7/2025.

**Kalimat aman untuk presentasi:** *"Pada hari gajian, sistem tidak lebih buruk dari pembaruan kode 26 hari, dengan titik estimasi lebih baik 2,2 poin persen, tetapi keunggulannya belum terbukti secara statistik."*

**Hari gajian lain:**
- Tanggal 7: selisih **+0,028** (728 slip), sistem setara atau lebih baik di semua perusahaan.
- Tanggal 1: selisih **+0,011** (291 slip). Perusahaan C sedikit tertinggal, karena E09 memberi 27 hari sebelum gajian tanggal 1 sehingga kode sempat mengejar.

### 9.3 Akurasi di akhir jendela uji

Di sini cara lama unggul:

- Kode: **1,000**. Ini pasti, karena kode diasumsikan tidak pernah salah.
- Sistem dengan reviewer yang menyetujui semua: **0,979**. Ada **562 slip yang tetap salah**, karena kesalahan yang lolos review tidak pernah diperbaiki.
- Besar kesalahannya: Rp1,3 juta di PPh 21, Rp92,7 juta di pajak DTP, Rp183,3 juta di gaji bersih. Jadi kesalahan lebih banyak memengaruhi uang yang diterima karyawan daripada pajak yang disetor.
- Dengan reviewer cermat: **0,996**, dan 1,000 di empat perusahaan.

**Tanpa reviewer**, akurasi anjlok ke **0,000–0,566**. Penyebabnya, sistem abstain pada semua PKB, sehingga lapisan perusahaan kosong. Ini bukti bahwa **manusia tetap wajib ada**.

### 9.4 Jenis perubahan yang bisa disusun dengan andal (RQ2)

Hasil mode isolasi pada 80 unit prospektif, dikelompokkan per **jenis perubahan** (T1–T10):

| Kode | Jenis perubahan | Contoh nyata | Benar / abstain / salah diam |
|---|---|---|---|
| T1 | Satu nilai parameter (batas upah, tarif, plafon) | E01, E05, E07, E08, E12 | **10 / 0 / 0** |
| T2 | Tabel tarif baru atau diubah | E03 | 5 / 1 / 0 |
| T3 | Klasifikasi penghasilan | E02, E04 | 5 / 1 / 0 |
| T4 | **Fasilitas baru dengan syarat kelayakan** | E06, E11 | 2 / 3 / **2** |
| T5 | Cakupan fasilitas | E10 | 5 / 1 / 0 |
| T6 | **Masa berlaku aturan** | E09 | 1 / 2 / **1** |
| T7 | Perubahan metode hitung | E03, E04 | 3 / 0 / 0 |
| T8 | Pencabutan tanpa pengganti | – | 0 / 3 / 0 |
| T9 | Prosedur hitung, misalnya pembulatan | E13 | 4 / 0 / 1 |
| T10 | **Kebijakan perusahaan** | PKB | 6 / 13 / **11** |
| | **Total** | | **41 / 24 / 15** |

**Kesimpulan per jenis:**
- **Aturan umum yang berlaku sama untuk semua perusahaan → andal.** Semua 15 perubahan parameter benar (10 prospektif + 5 nyata). Di luar T4 dan T6, dari 39 unit regulasi: 32 benar, 6 abstain, hanya 1 salah diam.
- **Aturan yang efeknya tergantung perusahaan → tidak andal.** Terutama T4 (fasilitas dengan syarat), T6 (masa berlaku), dan T10 (kebijakan perusahaan). Pada T10, 5 kesalahan terjadi karena perubahan disimpan dengan identitas kebijakan baru, sehingga perubahannya tidak pernah terpakai.

**Risiko yang dihadapi reviewer per usulan:**
- Usulan regulasi: **4 dari 39 salah** (0,10; interval 0,03–0,24).
- Usulan kebijakan perusahaan: **11 dari 17 salah** (0,65; interval 0,38–0,86).
- Pada ruang uji yang diperbesar: 5/39 dan 15/17.
- SER keseluruhan: **0,19** (batas atas 0,27). Tingkat abstain: **0,30**.

**Dokumen nyata (mode isolasi):**
- 9 dari 13 regulasi benar, 2 abstain, 2 salah diam (E06 dan E10, keduanya DTP).
- Run ulang sepakat pada 12 dari 13 (κ = 0,84).
- Semua 20 pengecoh **tidak mengubah satu slip pun**: 13 dinilai tidak relevan, 5 abstain, 2 update tanpa efek.
- Sistem **abstain pada semua 6 PKB**.

**Analisis penyebab 26 kesalahan diam** (dengan bantuan asisten AI): 16 kesalahan sistem, 5 pasal yang punya dua tafsiran yang sama-sama masuk akal, 5 perbandingan berantai yang rusak. Tidak ditemukan kesalahan jelas di acuan.

### 9.5 Apa yang membuat update aman (RQ2)

| Pilihan | Benar / abstain / salah diam (80 unit prospektif) |
|---|---|
| **Sistem** | 41 / 24 / **15** |
| B2, draf pertama yang lolos semua gerbang | 43 / 23 / 14 |
| B3, hanya G1 dan G2 | 39 / 28 / 13 |
| **B4, voting mayoritas tanpa gerbang** | 41 / 15 / **24** |
| B2 tanpa repair | 40 / 29 / **11** |
| Sistem tanpa gerbang apa pun | 42 / 14 / 24 |
| Sistem tanpa G6 | 42 / 16 / 22 |
| Sistem tanpa repair | 39 / 29 / 12 |

**Temuan:**
1. **Gerbang adalah pengaman utama.** Tanpa gerbang (B4), kesalahan diam naik dari 15 ke 24. Sebagian besar selisihnya di lapisan perusahaan (18 vs 11). B4 juga menyetujui 2 PKB nyata yang salah, padahal sistem abstain.
2. **G6 sendirian mencegah 7 dari 9 kesalahan** yang dicegah semua gerbang bersama. Semua 7 itu adalah draf yang membaca atribut karyawan yang tidak ada di data payroll. Artinya **bahaya terbesar dari LLM di sini adalah mengarang input**, bukan salah mengutip angka.
3. **Tiga draf dan konsensus tidak banyak menambah keamanan.** B2 (draf pertama yang lolos) hasilnya setara dengan sistem.
4. **Putaran repair justru menambah kesalahan.** Tanpa repair, kesalahan diam turun dari 15 ke 12 (sistem) dan dari 14 ke 11 (B2), dengan sedikit lebih banyak abstain.
5. Implikasi praktis: pipeline **satu draf + gerbang, tanpa repair** bisa memotong panggilan model sekitar tiga kali lipat dengan keamanan setara. Kekurangannya, sinyal "draf tidak sepakat" hilang.

Dari 354 draf awal di mode isolasi, 151 gagal di gerbang pada percobaan pertama, dan 31 lolos setelah repair.

### 9.6 Sinyal di layar review

Tanpa kunci jawaban pun, dua sinyal di layar review bisa membantu engineer:
1. **Tiga draf tidak sepakat.**
2. **Peringatan G5**: ada elemen atau tanggal berlaku yang tidak mengubah kasus mana pun.

Aturan sederhana "tolak usulan yang punya salah satu sinyal itu":
- Di 53 usulan rantai nyata: menangkap **9 dari 9** usulan yang salah, dengan 4 alarm palsu dari 44 usulan lain.
- Di rantai simulasi (data uji terpisah): menangkap **6 dari 10**, dengan 7 alarm palsu dari 30. Empat yang lolos semuanya kebijakan perusahaan yang tidak menunjukkan sinyal apa pun.

Akurasi slip dengan aturan ini tidak bisa dihitung dari rekaman, karena usulan-usulan berikutnya disusun di atas KB yang berisi usulan yang (dalam skenario ini) ditolak.

### 9.7 Koreksi mundur dan payroll lama (RQ3)

**Regulasi retroaktif dicatat 1–3 bulan terlambat** (15 skenario, 3.276 bulan-karyawan berubah):

| Peristiwa | Laporan koreksi vs acuan (terlambat 1/2/3 bulan) |
|---|---|
| E06 DTP 2025 | ✗ ✗ ✗ (drafnya memang salah) |
| E07 keringanan premi | ✓ ✓ ✓ |
| E09 perpanjangan | ✓ ✓ ✓ |
| E10 DTP pariwisata | ✓ ✓ ✗ (drafnya memang salah) |
| E13 pembulatan | ✓ ✓ ✓ (termasuk 1.041 bulan-karyawan yang dikoreksi) |

- Untuk draf yang benar, laporan koreksi **cocok sampai rupiah** di semua 9 skenario.
- Di **semua 15 skenario**, payroll lama (seperti diketahui sebelum unggahan) **tidak pernah berubah**.

**Kebijakan perusahaan dicatat terlambat:**
- 93 skenario: payroll lama tetap utuh di **semua 93**. Sebanyak 3.159 bulan-karyawan yang sudah dibayar dikoreksi.
- 162 skenario tambahan, terlambat sampai 6 bulan: payroll lama utuh di **semua**, dan 37.177 bulan-karyawan dikoreksi.

**Yang harus dibedakan:** **mekanisme penyimpanan selalu benar**, tetapi **koreksinya hanya tepat bila drafnya benar**. Untuk 90 skenario kebijakan yang disusun sistem, laporan cocok 22, abstain 39, dan berbeda 29. Empat dari 22 yang "cocok" itu sebenarnya draf salah yang kebetulan tidak mengubah bulan mana pun.

### 9.8 Beban kerja dan biaya

Dari 138 dokumen di lima perusahaan nyata:
- **12** harus ditulis engineer: 6 PKB dan 6 regulasi yang membuat sistem abstain.
- **111** cukup disetujui atau tidak perlu apa-apa: 38 usulan benar, 4 usulan salah diam, 58 dokumen tidak relevan, 11 usulan tanpa efek.
- 15 abstain terjadi pada dokumen yang memang tidak perlu perubahan.
- **Total biaya API: USD 33,07, atau sekitar USD 0,24 per dokumen.**

### 9.9 Kapan sistem layak dipakai

Grafik sensitivitas (gajian tanggal 25):

| Lama kode | Selisih sistem − kode |
|---|---|
| 7 atau 14 hari | −0,014 (kode unggul) |
| 18–21 hari | mulai positif |
| 26 hari | +0,022 |
| 60 hari | +0,073 |

**Titik impasnya sekitar 3 minggu.** Bila kode bisa diperbarui di bawah 3 minggu, kode unggul. Bila lebih lama, sistem unggul. Pada 26 hari, keunggulan 591 slip akan hilang bila kode salah pada 2,2% slip (sekitar 1 dari 45).

Data GitHub di bagian 3 menunjukkan sebagian besar keterlambatan kode nyata ada **di atas** 3 minggu.

### 9.10 Rantai simulasi: di mana sistem kalah

Di dua rantai simulasi, sistem juga menyusun sebagian besar kebijakan perusahaan fiktif:
- Simulasi A: 0,911 vs **0,977** untuk kode.
- Simulasi B: 0,828 vs **0,985** untuk kode.

**Sistem kalah.** Ini memperkuat kesimpulan bahwa kebijakan perusahaan sebaiknya tetap ditulis engineer.

### 9.11 Model kedua (Claude Sonnet 5.5)

- Pada 39 dokumen nyata, Sonnet lebih jarang abstain (6 vs 13) tetapi lebih sering salah diam (7 vs 2).
- Pada 20 unit prospektif, kedua model sama-sama membuat 6 kesalahan diam.
- Sonnet tidak lebih unggul pada unit yang dibuat oleh keluarga modelnya sendiri, jadi tidak ada bukti bias dari pembuat soal.
- Pelajaran: kebiasaan abstain sangat menentukan keamanan.

---

## 10. Makna hasil

1. **Keunggulan utamanya adalah kecepatan.** Perubahan KB adalah data yang sudah diuji gerbang, jadi bisa disetujui di hari yang sama. Kode harus ditulis, diuji, dan dirilis.
2. **Keuntungan datang dari aturan retroaktif yang sederhana.** Membayar benar pada hari gajian menghindarkan pertanyaan karyawan, koreksi di luar jadwal, dan pembetulan SPT.
3. **Kecepatan punya harga.** Usulan salah yang lolos review terbawa ke depan dan tetap salah sampai akhir. Sistem menukar "slip yang terlambat benar" dengan "slip yang salah", dan pertukaran itu hanya menguntungkan bila update yang salah lebih jarang daripada tenggat yang terlewat.
4. **Pembagian kerja yang disarankan:** otomatiskan aturan negara yang berlaku umum, dan biarkan engineer menangani kebijakan perusahaan serta aturan dengan syarat kelayakan.
5. **Kode tambalan tidak menyimpan riwayat.** Kalkulator open-source yang diperiksa tidak menerima periode pajak sebagai input. Satu library menimpa batas tarif lamanya sehingga tidak bisa lagi menghitung tahun sebelum 2022. Satu kalkulator menyimpan dua tarif TER yang salah sejak Januari 2024 tanpa ketahuan.

---

## 11. Keterbatasan yang harus diakui

Bagian ini penting dikuasai, karena penguji biasanya bertanya ke sini.

1. **Cakupan sempit.** Lima perusahaan nyata, satu negara, satu jenis pajak. Data karyawan sintetis, bukan payroll asli.
2. **Satu run per rantai.** Variasi antar-run untuk rantai tidak diukur. Hanya mode isolasi yang diulang (κ = 0,84).
3. **Model mungkin sudah "melihat" regulasinya.** Data latih model mungkin memuat regulasi 2023–2026.
4. **Manusia hanya disimulasikan.** Reviewer menyetujui semua usulan, update tulisan engineer dianggap benar, dan keterlambatan hanya diasumsikan.
5. **Angka 26 hari berasal dari kalkulator open-source**, bukan dari vendor atau tim HCIS perusahaan.
6. **Biaya USD 0,24 per dokumen belum termasuk waktu engineer.**
7. **Belum ada pembanding "LLM yang langsung menambal kode".** Tanpa itu, belum bisa dipisahkan apakah keuntungan datang dari representasi KB atau hanya dari kecepatan LLM. Ini kritik terberat dari review.
8. **Acuan tidak sepenuhnya independen.** Keluarga asisten AI yang sama ikut membuat kode sistem, acuan, dan unit prospektif, dan mesin yang sama menghitung slip sistem maupun acuan. Kesalahan yang sama di kedua pihak akan terhitung "benar". Ini dimitigasi dengan pemeriksaan praktisi (262 baris) dan sumber luar, tetapi acuan unit prospektif hanya dicek mekanis.
9. **Batas teknis.** Perubahan yang butuh fungsi hitung baru atau atribut payroll baru tidak bisa ditangani. Seberapa sering gerbang menolak update yang sebenarnya benar juga belum terukur. Dokumen palsu yang berisi kutipan palsu bisa lolos pemeriksaan kutipan.

---

## 12. Kesimpulan

- **RQ1:** Draf tersedia dalam hitungan menit. Pada hari gajian, sistem tidak lebih buruk dari kode 26 hari (0,962 vs 0,940, interval −0,006 sampai 0,051), tetapi belum terbukti lebih unggul. Sistem layak bila kode butuh lebih dari sekitar 3 minggu.
- **RQ2:** Aturan negara yang umum disusun dengan andal. Kebijakan perusahaan dan fasilitas dengan syarat kelayakan tidak andal. Gerbang, terutama G6, adalah pengaman utama, bukan konsensus tiga draf.
- **RQ3:** Penyimpanan bitemporal menjaga payroll lama tetap utuh di semua 270 skenario dan menghasilkan koreksi yang tepat bila drafnya benar.
- **Model penerapan yang disarankan:** LLM menyusun update aturan negara yang umum, sedangkan HC software engineer mereview setiap usulan dan memelihara kebijakan perusahaan.
- **Pekerjaan lanjutan:** mengukur review oleh engineer sungguhan, mengulang rantai beberapa kali dengan lebih banyak perusahaan, dan melatih pipeline menyusun PKB.

---

## 13. Persiapan tanya jawab

**T: Kenapa tidak langsung minta AI menghitung pajaknya?**
J: Penelitian lain menunjukkan LLM tidak andal menghitung pajak. Di sistem ini LLM hanya menulis draf aturan. Perhitungan dilakukan mesin deterministik yang hasilnya selalu sama dan bisa dilacak ke pasal sumbernya.

**T: Apakah sistemnya terbukti lebih baik dari cara biasa?**
J: Belum. Terbukti tidak lebih buruk (non-inferior) pada hari gajian, dengan estimasi lebih baik 2,2 poin persen. Tetapi interval kepercayaannya mencakup nol, jadi keunggulannya belum terbukti. Di akhir tahun, kode yang sempurna tetap lebih akurat (1,000 vs 0,979).

**T: Kenapa pembandingnya 26 hari?**
J: Itu waktu tercepat kalkulator open-source untuk mengadopsi TER. Pembanding ini sengaja menguntungkan kode, karena diasumsikan tanpa bug dan tanpa UAT. Analisis sensitivitas juga menguji 0–60 hari: sistem unggul bila kode lebih lama dari sekitar 3 minggu.

**T: Data karyawannya asli?**
J: Tidak. Data gaji asli bersifat rahasia. Dokumen perusahaan (PKB) asli, tetapi karyawannya sintetis, dibuat dari data upah BPS sesuai sektor dan provinsi.

**T: Siapa yang menentukan jawaban benar?**
J: KB acuan yang disusun dengan bantuan AI dan dicek penulis. Seorang praktisi pajak memeriksa 262 baris perhitungan dokumen nyata dan menyetujui semuanya. Mesin juga dicek terhadap contoh resmi di regulasi (665 dari 679 nilai cocok) dan kalkulator resmi DJP. Kelemahannya: acuan tidak sepenuhnya independen dari sistem.

**T: Kenapa sistem abstain pada semua PKB?**
J: Sistem abstain bila tidak ada draf yang lolos gerbang atau bila draf yang lolos tidak sepakat. Itulah yang terjadi pada keenam PKB. Paper tidak merinci lebih jauh, tetapi PKB memang dokumen panjang dengan banyak aturan khusus perusahaan, jenis yang paling sulit bagi sistem (lihat T10). Abstain itu aman, karena engineer yang menulisnya. Voting tanpa gerbang (B4) malah menyetujui 2 PKB yang salah.

**T: Apa itu kesalahan diam dan kenapa berbahaya?**
J: Update yang diterapkan tetapi hasilnya berbeda dari yang benar, tanpa peringatan apa pun. Berbahaya karena tidak ada yang tahu, sehingga slip gaji salah terus sampai ada yang memeriksa.

**T: Gerbang mana yang paling penting?**
J: G6, yang memastikan aturan hanya membaca data yang benar-benar ada di payroll perusahaan. G6 sendirian mencegah 7 dari 9 kesalahan yang dicegah semua gerbang.

**T: Apa bedanya dengan LLM yang langsung mengubah kode program?**
J: Eksperimen langsungnya belum dilakukan, dan ini diakui sebagai keterbatasan. Secara struktural, KB menyimpan dua tanggal untuk setiap aturan, sehingga periode lama bisa dihitung ulang dan koreksi mundur otomatis. Kalkulator open-source yang diperiksa tidak bisa melakukan itu. Setiap angka di draf juga dicek ke kutipan pasal (G2), dan engineer melihat dampaknya di slip gaji, bukan membaca kode.

**T: Apakah ini bisa dipakai di perusahaan sungguhan?**
J: Untuk aturan negara yang umum (tarif, batas upah, pembulatan), hasilnya menjanjikan, dengan syarat setiap usulan direview. Untuk kebijakan perusahaan, belum. Efektivitas review oleh manusia sungguhan juga belum diukur.

**T: Berapa biayanya?**
J: Sekitar USD 0,24 per dokumen untuk API model, total USD 33,07 untuk lima perusahaan. Waktu engineer belum termasuk.

**T: Kenapa hasil tanpa Perusahaan B berbeda?**
J: Keuntungan terkonsentrasi di perusahaan padat karya (A, B, C) yang mendapat keringanan premi PP 7/2025. Tanpa B, batas bawah interval turun ke −0,015, di bawah margin. Jadi hasilnya sensitif terhadap komposisi perusahaan.

---

## 14. Daftar istilah

| Istilah | Arti sederhana |
|---|---|
| **Abstain** | Sistem menolak membuat usulan karena tidak yakin; dokumen diserahkan ke manusia |
| **Ablasi** | Percobaan dengan mematikan satu komponen untuk melihat pengaruhnya |
| **Acuan (*reference*)** | Kunci jawaban: KB yang dianggap benar untuk menilai hasil sistem |
| **Bitemporal** | Menyimpan dua tanggal untuk setiap data: kapan berlaku dan kapan dicatat |
| **Bootstrap** | Cara menghitung ketidakpastian dengan sampling ulang data ribuan kali |
| **BPJS** | Badan penyelenggara jaminan sosial (kesehatan dan ketenagakerjaan) |
| **Bruto** | Penghasilan kotor sebelum potongan |
| **Commit** | Catatan perubahan kode bertanggal di sistem versi seperti Git/GitHub |
| **Deterministik** | Selalu memberi hasil yang sama untuk input yang sama |
| **Distractor (pengecoh)** | Dokumen yang tidak relevan, dimasukkan untuk menguji apakah sistem bisa mengabaikannya |
| **DTP** | Ditanggung Pemerintah: pajak karyawan dibayar negara |
| **Gate (gerbang)** | Pemeriksaan otomatis yang harus dilewati setiap draf |
| **Gross-up** | Perusahaan memberi tunjangan pajak sebesar pajak karyawan |
| **HC software engineer** | Software engineer di divisi SDM yang memelihara sistem gaji |
| **HCIS** | *Human Capital Information System*, sistem informasi SDM |
| **Interval kepercayaan 95%** | Rentang tempat nilai sebenarnya kemungkinan besar berada |
| **JSON** | Format teks untuk data terstruktur |
| **KB (*knowledge base*)** | Basis pengetahuan: kumpulan aturan yang disimpan sebagai data |
| **KBS** | Sistem berbasis pengetahuan: KB + mesin inferensi |
| **Knowledge date (ω)** | Tanggal "sejauh yang diketahui sistem pada tanggal itu" |
| **Knowledge graph** | Basis pengetahuan berbentuk jaringan hubungan antar-fakta |
| **KLU** | Klasifikasi Lapangan Usaha |
| **Lex superior / specialis / posterior** | Asas hukum: aturan lebih tinggi, lebih khusus, atau lebih baru yang menang |
| **LLM** | Model bahasa besar, seperti ChatGPT atau Claude |
| **Margin non-inferioritas** | Batas toleransi "tidak lebih buruk"; di sini −0,01 |
| **Mesin inferensi** | Program tetap yang menjalankan aturan dari KB |
| **Mode berantai** | Pengujian di mana update tetap tersimpan dan kesalahan bisa terbawa |
| **Mode isolasi** | Pengujian setiap dokumen sendiri-sendiri di atas KB yang benar |
| **Named graph** | Kelompok data bernama di dalam knowledge graph |
| **Natura** | Fasilitas berbentuk barang atau kenikmatan |
| **Non-inferioritas** | Tidak lebih buruk dari pembanding melebihi batas toleransi |
| **Ontologi** | Definisi jenis-jenis benda dan hubungannya |
| **Open-source** | Kode program yang terbuka untuk umum |
| **OWL, RDF** | Standar web semantik untuk menyimpan fakta dan konsep |
| **Panel sintetis** | Data karyawan buatan yang realistis |
| **Payday** | Hari gajian |
| **Payroll** | Proses penghitungan dan pembayaran gaji |
| **Payroll deadline** | Hari gajian pertama yang wajib sudah memakai aturan baru |
| **PKB** | Perjanjian Kerja Bersama |
| **PMK, PP, PER** | Peraturan Menteri Keuangan, Peraturan Pemerintah, Peraturan Dirjen Pajak |
| **PPh 21** | Pajak penghasilan karyawan yang dipotong perusahaan |
| **PROV-O, ELI, OWL-Time** | Kosakata standar untuk asal-usul data, identitas dokumen hukum, dan waktu |
| **PTKP** | Penghasilan Tidak Kena Pajak |
| **Repair** | Satu putaran perbaikan draf oleh model setelah gagal di gerbang |
| **Retroaktif** | Berlaku surut ke periode sebelum aturan terbit |
| **RQ** | *Research question*, pertanyaan penelitian |
| **SER** | *Silent-error rate*, proporsi dokumen dengan kesalahan diam |
| **SHA-256** | Sidik jari digital sebuah teks |
| **SHACL** | Aturan validasi bentuk data di knowledge graph |
| **Silent error (kesalahan diam)** | Update salah yang lolos tanpa peringatan |
| **SPARQL** | Bahasa query untuk knowledge graph |
| **TER** | Tarif Efektif Rata-rata, cara potong PPh 21 bulanan sejak 2024 |
| **THR** | Tunjangan Hari Raya |
| **UAT** | *User acceptance testing*, pengujian oleh pengguna sebelum rilis |
| **Unit prospektif** | Perubahan aturan "masa depan" buatan untuk memperbanyak data uji |
