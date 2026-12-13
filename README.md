# Royal AI

Bilgisayarınızda **tamamen çevrimdışı** çalışan, karanlık temalı yapay zekâ sohbet uygulaması.
Qwen3 modelini (GGUF) kendi makinenizde çalıştırır; sohbetleriniz hiçbir sunucuya gönderilmez.

![Royal AI](tools/onizleme_karsilama.png)

---

## Özellikler

- **Yerel AI motoru:** llama.cpp (`llama-server`) — harici program, Ollama, Python eklentisi gerekmez.
- **Otomatik model indirme:** İlk açılışta `models/` klasörü kontrol edilir; model yoksa
  Hugging Face üzerinden **Qwen3-4B-Instruct** veya **Qwen3-8B-Instruct** (Q4_K_M) ilerleme
  çubuğuyla indirilir.
- **Donanım algılama:** NVIDIA GPU varsa tüm katmanlar GPU'ya (`-ngl 99`), yoksa CPU'ya yüklenir.
- **Sohbet arayüzü:** Solda sohbet geçmişi, ortada akışlı (streaming) yanıtlar, kod bloklarında
  sözdizimi vurgulama ve **Kopyala** düğmesi, "Yeniden dene", yanıtı durdurma.
- **Karşılama ekranı:** Boş sohbette hazır öneri kartları (kod yaz, özet çıkar, çevir, fikir ver).
- **Kalıcı geçmiş:** Sohbetler `chats/` klasöründe JSON olarak saklanır.
- **Kimlik:** Asistana "seni kim yarattı?" diye sorulduğunda **"Beni Onlyany_ yarattı"** yanıtını verir.
- **Ayarlar:** Model seçimi, özel GGUF dosyası, GPU/CPU modu, bağlam uzunluğu, yaratıcılık,
  sistem komutu.
- **Dark tema:** Mor/altın "Royal" paleti, modern balonlar ve cam görünümlü paneller.

---

## Kurulum (son kullanıcı)

**Yol A — Kurulum paketi (önerilir):** `ROYAL AI SETUP.exe` dosyasına çift tıklayın.
Türkçe sihirbaz sizi yönlendirir; program `Program Files\Royal AI` klasörüne kurulur,
masaüstü ve başlat menüsü kısayolları oluşturulur. Kaldırma: **Ayarlar → Uygulamalar**
(veya Denetim Masası → Programlar) → Royal AI → Kaldır.

**Yol B — Taşınabilir klasör:** `dist\BenimAI` klasörünü kopyalayın ve
`BenimAI.exe` dosyasına çift tıklayın.

İlk açılışta model yoksa kurulum ekranı açılır → modeli seçin → **Modeli indir ve başla**.
Model `%APPDATA%\Royal AI\models` klasörüne iner; sohbetler de orada saklanır.

### İndirilen model boyutları

| Model | Dosya | Boyut | Önerilen donanım |
|-------|-------|-------|------------------|
| Qwen3 4B Instruct | `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` | ~2.5 GB | 8 GB RAM veya 4 GB VRAM |
| Qwen3 8B Instruct | `Qwen3-8B-Q4_K_M.gguf` | ~5.0 GB | 16 GB RAM veya 8 GB VRAM |

---

## Geliştirici kurulumu

```bat
:: Python 3.12 önerilir (hazır wheel'ler ve PyInstaller uyumu için)
python -m venv .venv312
.venv312\Scripts\activate
pip install -r requirements.txt

:: uygulamayı çalıştır
python main.py
```

`bin/llama/` klasöründe `llama-server.exe` ve DLL'ler bulunmalıdır
(llama.cpp resmi sürümü, Windows CUDA 12.4 build'i).

---

## Derleme — iki adım

### 1) Uygulama (build.bat)

```bat
build.bat
```

- Python 3.12 venv'ini (`.venv312`) otomatik bulur, eksik paketleri kurar.
- `PyInstaller --onedir --name BenimAI` ile `dist\BenimAI\` klasörünü üretir.
- llama.cpp ikilileri (`bin\llama\*.exe`, `*.dll`), CUDA kütüphaneleri, ikon ve Pygments
  sözdizimi dosyaları paketin içine eklenir. `--collect-all llama_cpp` gibi toplama
  anahtarları da betikte hazırdır (llama_cpp kurulu değilse PyInstaller bunu sorun etmez).

### 2) Kurulum paketi (installer.iss)

```bat
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

Çıktı: **`dist\setup\ROYAL AI SETUP.exe`** (~685 MB, model ağırlıkları hariç)

Kurulum paketinin yaptıkları:
- Türkçe sihirbaz, lisans sayfası, kurulum yeri seçimi
- `C:\Program Files\Royal AI` klasörüne kurulum (`BenimAI.exe`)
- Masaüstü (varsayılan açık) + Başlat menüsü + isteğe bağlı hızlı başlat kısayolları
- **Denetim Masası → Programlar** listesine kayıt ve `unins000.exe` ile tam kaldırma
- Kaldırırken "sohbet geçmişi silinsin mi?" seçeneği
- Kurulum sonunda "Royal AI'yi çalıştır" onayı

> Model ağırlıkları kurulum paketine **dahil edilmez**: uygulama ilk açılışta modeli
> `%APPDATA%\Royal AI\models` klasörüne indirir. Böylece paket 3 GB yerine ~685 MB kalır.

### Yalnızca taşınabilir sürüm

`dist\BenimAI` klasörünü olduğu gibi kopyalayın; `BenimAI.exe` doğrudan çalışır.

---

## Klasör yapısı

```
Royal AI/
├─ build.bat             # PyInstaller --onedir derlemesi
├─ installer.iss         # Inno Setup kurulum betiği
├─ LICENSE.txt           # Son kullanıcı lisansı
├─ requirements.txt
├─ main.py               # giriş noktası
├─ assets/               # ikon
├─ bin/llama/            # llama-server.exe + CUDA DLL'leri
├─ models/               # .gguf modeller (indirilen)
├─ royal_ai/
│  ├─ main_window.py     # pencere, akış yönetimi, ayarlar diyaloğu
│  ├─ llama_server.py    # llama-server süreç yönetimi + SSE akışı
│  ├─ hardware.py        # GPU/CPU algılama
│  ├─ model_manager.py   # model kataloğu + ilerlemeli indirme
│  ├─ chat_store.py      # sohbet geçmişi (JSON)
│  ├─ markdown_render.py # markdown + sözdizimi vurgulama
│  ├─ theme.py           # karanlık tema
│  └─ widgets/
│     ├─ chat_screen.py  # sohbet ekranı
│     ├─ chat_bubble.py  # mesaj balonları, kod blokları
│     ├─ setup_screen.py # kurulum/indirme ekranı
│     └─ workers.py      # arka plan iş parçacıkları
├─ dist/BenimAI/         # derlenmiş uygulama (onedir)
├─ dist/setup/           # ROYAL AI SETUP.exe
└─ chats/, logs/         # (kurulu sürümde %APPDATA%\Royal AI altında)
```

---

## Gereksinimler

- Windows 10/11 (64-bit)
- 8 GB RAM (4B model), 16 GB RAM / 8 GB VRAM (8B model)
- GPU hızlandırma için NVIDIA sürücüsü (CUDA Toolkit gerekmez, kütüphaneler uygulamayla gelir)
- GPU yoksa otomatik olarak CPU moduna geçer

## Sorun giderme

| Sorun | Çözüm |
|-------|-------|
| "Model yüklenemedi" | Ayarlar → Hızlandırma → **CPU** seçip yeniden deneyin |
| Yanıtlar yavaş | Daha küçük model (Qwen3 4B) seçin, GPU modunu açın |
| İndirme yarıda kaldı | Tekrar açın; indirme kaldığı yerden devam eder |
| Model dosyası bozuk | `models/` klasöründen silin, uygulamayı yeniden açın |

## Lisans

Model ağırlıkları Apache-2.0 (Qwen3), llama.cpp MIT lisanslıdır.

---

## Web sitesi ve tarayıcıdan sohbet

`site/` klasörü Vercel'e hazır statik bir sitedir:

- **Ana sayfa:** three.js sahnesi, özellikler, 3 adımlı kurulum, SSS, indirme.
- **`/chat`:** tarayıcıdan gerçek sohbet. Uygulama açıkken `127.0.0.1` üzerinde
  küçük bir köprü sunucu (`royal_ai/web_server.py`) çalışır; site oraya bağlanır.
  Model ve mesajlar kullanıcının bilgisayarından çıkmaz.

Yayınlama adımları: [`site/README.md`](site/README.md)

```bat
cd site
npx vercel --prod
```
