# Royal AI — Web Sitesi

Statik tanıtım + indirme sitesi. **Vercel**'de olduğu gibi çalışır (build adımı yok).

```
site/
├─ index.html        # tek sayfa (hero + three.js sahne, özellikler, SSS, indirme)
├─ style.css
├─ main.js           # three.js sahnesi, parçacıklar, reveal animasyonları
├─ vercel.json       # header/cache/redirect ayarları
├─ version.json      # sürüm + SHA-256 (site otomatik okur)
├─ downloads/
│  └─ ROYAL-AI-SETUP.exe   # indirilecek dosya
└─ copy-download.mjs # yeni setup'ı kopyalar + hash günceller
```

## Yerelde çalıştırma

```bat
cd site
npx serve . -l 4173
:: http://localhost:4173
```

## Vercel'e yayınlama (GitHub üzerinden — önerilen)

1. Bu `site` klasörünü GitHub deposuna gönder:
   ```bat
   git init
   git add .
   git commit -m "Royal AI site"
   git branch -M main
   git remote add origin https://github.com/efegamereissss-cell/RoyalAi.git
   git push -u origin main
   ```
2. [vercel.com/new](https://vercel.com/new) → **Import Git Repository** → `RoyalAi`
3. Ayarlar:
   - **Framework Preset:** Other
   - **Root Directory:** `site`
   - **Build Command:** boş bırak
   - **Output Directory:** `.`
4. **Deploy**. Sonraki her `git push` otomatik yayınlanır.

### CLI ile (tek komut)

```bat
cd site
npx vercel --prod
```

## Yeni sürüm yayınlarken

```bat
cd site
node copy-download.mjs ..\dist\setup\ROYAL AI SETUP.exe
git add version.json downloads/ROYAL-AI-SETUP.exe
git commit -m "v1.0.1"
git push
```

## Notlar

- `downloads/ROYAL-AI-SETUP.exe` 685 MB. Vercel'in **statik dosya limiti 100 MB**
  olduğu için büyük dosya ya **GitHub Releases** üzerinden verilmeli ya da
  `version.json` içindeki `file` alanı Releases bağlantısına çevrilmelidir.
  README'nin devamındaki "Büyük dosya" bölümüne bak.
