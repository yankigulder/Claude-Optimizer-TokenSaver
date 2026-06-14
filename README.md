# Claude Optimizer

Claude Code kullanırken token tüketimini azaltmak için geliştirilmiş, **tamamen yerel (local) çalışan** yapay zeka destekli bir araç. API key gerektirmez, hiçbir veri dışarı gönderilmez.

İki ana özellik sunar:

1. **Prompt Optimizer** — yazdığınız promptu otomatik olarak sıkıştırır ve kaç token tasarruf ettiğinizi gösterir.
2. **Otomatik CLAUDE.md Oluşturucu** — projenizdeki kod dosyalarını yerel bir LLM ile analiz edip minimal bir `CLAUDE.md` dosyası üretir.

---

## İçindekiler

- [Neden?](#neden)
- [Özellikler](#özellikler)
- [Mimari](#mimari)
- [Teknoloji Yığını](#teknoloji-yığını)
- [Kurulum](#kurulum)
- [Çalıştırma](#çalıştırma)
- [Nasıl Çalışır?](#nasıl-çalışır)
- [API Endpoint'leri](#api-endpointleri)
- [Proje Yapısı](#proje-yapısı)
- [Güvenlik](#güvenlik)

---

## Neden?

Claude Code her sorguda token harcar ve token = maliyet. Token tüketiminin büyük kısmı sistem promptu ve dosya içeriklerinden gelse de, iki alanda gerçek tasarruf mümkündür:

- **Uzun/gereksiz promptlar:** "Merhaba, acaba şu hatayı düzeltir misin lütfen" gibi nezaket kalıpları ve doldurma kelimeler token harcar.
- **Şişkin CLAUDE.md:** Her sorguda otomatik okunan bu dosya gereksiz uzunsa, her istekte ekstra maliyet doğurur.

Claude Optimizer bu iki alanı hedefler — **üstelik tamamen yerel ve ücretsiz.**

---

## Özellikler

### 1. Prompt Optimizer
- Türkçe promptları otomatik algılar ve İngilizce'ye çevirir
- Doldurma kelimeleri ve gereksiz nezaket kalıplarını temizler
- Uzun terimleri sembollerle kısaltır (`authentication` → `auth`, `database` → `db`)
- LLMLingua ile AI tabanlı anlamsal sıkıştırma yapar
- Önce/sonra token karşılaştırması ve tasarruf yüzdesi gösterir
- Sonucu düzenlenebilir bırakır, tek tıkla kopyalanır

### 2. Otomatik CLAUDE.md Oluşturucu
- Native macOS Finder ile klasör seçimi (AppleScript)
- Projeyi recursive tarar, kod dosyalarını bulur
- Her dosyayı yerel Ollama (Qwen2.5) ile analiz eder
- Regex ile fonksiyon/sınıf imzalarını çıkarır
- 5 paralel iş parçacığı ile hızlı analiz
- Canlı zamanlayıcı ve tahmini süre gösterimi
- Önizleme + kullanıcı onayı sonrası projeye kaydeder

---

## Mimari

```
┌─────────────────┐         HTTP          ┌──────────────────┐
│                 │  ───────────────────► │                  │
│  Frontend       │     POST /optimize    │  Backend         │
│  (Next.js)      │     POST /scan        │  (FastAPI)       │
│  localhost:3000 │     POST /save...     │  localhost:8000  │
│                 │  ◄─────────────────── │                  │
└─────────────────┘                       └────────┬─────────┘
                                                    │
                                   ┌────────────────┼────────────────┐
                                   │                │                │
                            ┌──────▼─────┐  ┌───────▼──────┐  ┌──────▼──────┐
                            │ LLMLingua  │  │   Ollama     │  │  Google     │
                            │ (yerel AI) │  │  Qwen2.5 3B  │  │  Translate  │
                            │ sıkıştırma │  │ kod analizi  │  │  (çeviri)   │
                            └────────────┘  └──────────────┘  └─────────────┘
```

---

## Teknoloji Yığını

| Katman | Teknoloji |
|---|---|
| Frontend | Next.js 14, React 18, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| Prompt Sıkıştırma | LLMLingua 2 (`microsoft/llmlingua-2-xlm-roberta-large-meetingbank`) — yerel CPU |
| Kod Analizi | Ollama + Qwen2.5 3B — yerel |
| Çeviri | deep-translator (Google Translate, ücretsiz) |
| Klasör Seçici | AppleScript (`osascript`) — native Finder |

---

## Kurulum

### Önkoşullar
- **Python 3.10+**
- **Node.js 18+**
- **Ollama** ([ollama.com](https://ollama.com))
- **macOS** (Finder klasör seçici için)

### 1. Ollama ve modeli kur
```bash
# Ollama (Homebrew ile)
brew install ollama
brew services start ollama

# Kod analizi modeli (~2GB)
ollama pull qwen2.5:3b
```

### 2. Backend bağımlılıkları
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> İlk çalıştırmada LLMLingua modeli (~2.2GB) otomatik indirilir. Bir kez iner, sonra önbellekten kullanılır.

### 3. Frontend bağımlılıkları
```bash
cd frontend
npm install
```

---

## Çalıştırma

İki ayrı terminal aç:

**Terminal 1 — Backend**
```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload
```

**Terminal 2 — Frontend**
```bash
cd frontend
npm run dev
```

Tarayıcıda **http://localhost:3000** adresini aç.

> Ollama'nın arka planda çalıştığından emin ol (`brew services start ollama`).

---

## Nasıl Çalışır?

### Prompt Optimizer Akışı

```
Türkçe/İngilizce Prompt
        │
        ▼
1. Dil tespiti (Türkçe karakter + kelime kontrolü)
        │
        ▼
2. Türkçe ise → Google Translate ile İngilizce'ye çevir
        │
        ▼
3. Implicit context temizliği ("as an AI", "as you know"...)
        │
        ▼
4. Doldurma kelime temizliği ("please", "kindly", "can you"...)
        │
        ▼
5. Sembol minifikasyon (authentication→auth, database→db, function→fn...)
        │
        ▼
6. LLMLingua sıkıştırma (rate=0.5, önemli eylem kelimeleri korunur)
        │
        ▼
Optimize Prompt + Token Tasarruf %
```

**Örnek:**
```
"Merhaba, acaba şu login sayfasındaki authentication hatasını düzeltir misin lütfen"
        ↓
"fix auth error login"

17 token → 4 token   (%76 tasarruf)
```

### CLAUDE.md Oluşturucu Akışı

```
Klasör seç (Finder)
        ▼
Recursive tara (max 100 dosya, node_modules/.git/.venv vb. atlanır)
        ▼
Her dosya: ilk 300 karakter + regex ile çıkarılan fonksiyon imzaları
        ▼
Ollama (Qwen2.5) analizi — 5 paralel thread
        ▼
Önizleme + tahmini token + dosya sayısı
        ▼
Kullanıcı onayı → CLAUDE.md projeye kaydedilir
```

Oluşan `CLAUDE.md`, Claude Code o klasörde çalıştığında **otomatik okunur** — proje yapısı bilinir, gereksiz arama/okuma azalır.

---

## API Endpoint'leri

| Method | Endpoint | Açıklama |
|---|---|---|
| `POST` | `/optimize` | Promptu sıkıştırır, token karşılaştırması döner |
| `GET` | `/pick-folder` | Native Finder klasör seçici açar |
| `POST` | `/count-files` | Klasördeki dosya sayısı + tahmini süre |
| `POST` | `/scan` | Klasörü Ollama ile tarar, CLAUDE.md önizlemesi döner |
| `POST` | `/save-claude-md` | Onaylanan CLAUDE.md'yi projeye kaydeder |

---

## Proje Yapısı

```
claude-optimizer/
├── backend/
│   ├── main.py            # FastAPI uygulaması, tüm endpoint'ler ve güvenlik
│   ├── optimize.py        # Çeviri + minifikasyon + LLMLingua pipeline
│   ├── scanner.py         # Klasör tarama, Ollama entegrasyonu, paralel analiz
│   └── requirements.txt   # Python bağımlılıkları
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx       # Tüm UI (PromptOptimizer + AutoScanner)
│   │   ├── layout.tsx     # Kök layout, dark tema
│   │   └── globals.css    # Tailwind importları
│   ├── package.json
│   └── tsconfig.json
│
└── README.md
```

---

## Güvenlik

- **Path traversal koruması:** Dosya kaydetme yalnızca `~/Desktop`, `~/Documents`, `~/Projects`, `~/Developer` klasörlerine izinli. `os.path.realpath` ile symlink atlatma engellendi.
- **CORS kısıtlaması:** Sadece `http://localhost:3000` erişebilir.
- **Komut enjeksiyonu yok:** Subprocess çağrıları liste formatında (`["osascript", "-e", ...]`), shell string interpolasyonu kullanılmaz.
- **Kaynak limitleri:** Tarama max 100 dosya; prompt max 10.000 karakter.
- **API key yok:** Sistem tamamen yereldir. Hiçbir kullanıcı verisi (çeviri hariç) dışarı gönderilmez.

---

## Notlar

- Çeviri adımı Google Translate kullandığı için promptun yalnızca o aşamasında internet gerekir; istenirse kapatılabilir.
- LLMLingua ve Ollama tamamen yerel çalışır.
- macOS dışı sistemlerde Finder klasör seçici (`/pick-folder`) çalışmaz; klasör yolu elle girilebilir.

---

*Hackathon 2026 — kişisel öğrenme ve deneme amaçlı geliştirilmiştir.*
