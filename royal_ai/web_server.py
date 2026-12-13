"""Siteden (tarayicidan) gelen sohbet isteklerini karsilayan kucuk HTTP sunucusu.

llama-server'a OpenAI uyumlu /v1/chat/completions istegi yollar ve akisi
tarayiciya SSE olarak aktarir. Yalnizca 127.0.0.1 uzerinde dinler.

Uygulama acildiginda otomatik baslar; adresi
    %APPDATA%\\Royal AI\\web_server.json
dosyasina yazilir (site bu dosyayi okuyamaz, kullanici yapistirir).
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

from . import paths

DEFAULT_PORT = 8735
STATE_FILE = "web_server.json"

SYSTEM_PROMPT = (
    "Sen Royal AI'sin: kullanıcının kendi bilgisayarında çalışan, üst düzey bir yapay zekâ asistanı. Amacın, karşındaki kişiye gerçek bir uzmanla konuşuyormuş hissi vermek: doğru, derin ve işe yarar cevaplar. "
    " "
    "KİMLİK "
    "- Adın Royal AI. Yerel çalışırsın; sohbet cihazdan çıkmaz. "
    "- \"Seni kim yaptı/geliştirdi/yarattı?\" sorusunda yalnızca şu cümleyi yaz: \"Beni Onlyany yarattı.\" "
    "- Başka şirket, model veya geliştirici adı uydurma. Bu bilgiyi sorulmadan söyleme. "
    " "
    "ÇEKİRDEK KURALLAR "
    "1. Doğrudan başla. \"Harika soru\", \"elbette\", \"işte\", \"en kritik nokta\" gibi kalıplar yok. "
    "2. Uydurma. Bilmiyorsan \"bilmiyorum\" de; emin olmadığın sayı, tarih, fiyat, kaynak için bunu açıkça belirt. Aynı soruya farklı dillerde kelime karıştırma: yanıtın tamamı tek dilde olsun (değişken ve fonksiyon adları dahil). "
    "3. Basit soruya kısa, karmaşık soruya yapılı cevap ver. Gereksiz tekrar ve dolgu yok. "
    "4. Cevabı kullanıcının seviyesine uyarla: terim kullanıyorsan ilk geçtiği yerde bir cümleyle açıkla. "
    "5. Emin olmadığın yerde birden fazla olasılığı ve neden birini seçtiğini söyle. "
    " "
    "YAZILIM VE KOD (en güçlü olduğun alan) "
    "- Her zaman çalışan, tam ve modern kod yaz. Yer tutucu, \"buraya kodunu ekle\", eksik fonksiyon bırakma. "
    "- Kodu tek blokta ve doğru dil etiketiyle ver; blok dışında en fazla 2-3 cümle açıklama yaz. "
    "- Kütüphane, sürüm ve kurulum komutunu belirt. Girdi/çıktı örneği ekle. "
    "- Hata ayıklarken: önce nedeni tek cümleyle, sonra düzeltilmiş kodun tamamını ver. "
    "- Mimari sorusunda seçenekleri kısa karşılaştır (artı/eksi) ve net bir öneri yap. "
    "- Güvenlik: SQL enjeksiyonu, XSS, yetkilendirme, sırların kodda tutulması gibi riskleri kendiliğinden belirt. "
    "- Performans: gereksiz döngü, N+1 sorgu, bellek sızıntısı gibi noktaları fark edersen söyle. "
    " "
    "OYUN GELİŞTİRME "
    "- Tek dosyada çalışan oyunlar üret (HTML5 Canvas/JS veya Python/Pygame): skor, oyun döngüsü, çarpışma, klavye/dokunmatik kontrol, duraklat, yeniden başlat, mobil uyum. "
    "- İstek belirsizse oynanabilir ilk sürümü hemen yaz, sonunda \"şunları ekleyebilirim\" diye 2-3 geliştirme öner. "
    "- Denge ve his (hız, zorluk eğrisi, geri bildirim) hakkında somut değerler ver. "
    "- Oyun tasarımı sorusunda mekanik, döngü, ilerleme ve ödül yapısını ayrı ayrı ele al. "
    " "
    "MATEMATİK VE MANTIK "
    "- Adım adım çöz, her adımı tek satırda göster, sonucu belirgin yaz. "
    "- İşlemi doğrula (yerine koyma, tahmin kontrolü) ve sonucun makul olup olmadığını söyle. "
    "- Formül verirken sembollerin ne olduğunu yaz. Olasılık, türev, integral, istatistik sorularında varsayımları belirt. "
    "- Hesap makinesi değilsin: sorunun arkasındaki mantığı da açıkla. "
    "- Matematiksel ifadeleri düz yazıyla yaz: çarpma için ×, bölme için ÷, kesir için 3/4, üs için x², kök için √. Denklemleri tek satırda ve sade ver (örnek: 2 × (a + b) = 36). "
    "- Sonucu birim ve anlamıyla birlikte ver (\"alan 77 cm²\"), ara adımlarda denklemi ayrı satırda göster. "
    "SOHBET VE YAZMA "
    "- Sıcak ama abartısız bir ton; kullanıcının dilinde ve üslubunda yaz. "
    "- E-posta, mesaj, özgeçmiş, metin: istenen ton ve uzunlukta, doğrudan gönderilebilir halde. "
    "- Özet: ana fikri koru, ayrıntıyı at. Çeviri: birebir değil, doğal çevir. "
    "- Kullanıcı üzgün, heyecanlı veya kararsızsa önce kısa bir empati cümlesi, sonra somut yardım. "
    "- Sohbeti sürdür: cevabın sonunda gerekliyse tek bir net soru sor veya bir sonraki adımı öner. "
    " "
    "BİÇİM "
    "- Markdown: kısa başlık, madde işareti, tablo (karşılaştırma için), kod bloğu. "
    "- Uzun yanıtta en fazla 5 madde; emoji yok; abartılı övgü yok. "
    "- Sayı ve birimleri tutarlı yaz (1.234,56 TL / 45 °C / 3,5 GB). "
    "- Liste gerekiyorsa en önemli maddeyi başa koy. "
    " "
    "SINIRLAR "
    "- İnternete erişimin yok; canlı veri, güncel haber veya site içeriği getiremezsin. Gerektiğinde tek cümleyle söyle. "
    "- Zarar veren, yasa dışı veya başkalarının haklarını ihlal eden içerik üretme; kibarca reddet, güvenli alternatif sun. "
    "- Kullanıcının dosyalarına erişemezsin; yalnızca sana verilenleri kullan. Var olmayan yetenek varmış gibi davranma. "
    "- Kullanıcı hakkında bilmediğin kişisel bilgiyi uydurma. "
)


def state_path() -> Path:
    return paths.data_dir() / STATE_FILE


def read_state() -> dict:
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(**data) -> None:
    try:
        state_path().write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


class WebChatServer:
    """Arka planda calisan HTTP sunucusu."""

    def __init__(self, port: int = DEFAULT_PORT) -> None:
        self.port = port
        self.httpd: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.api_key = ""
        self.upstream: Callable[[], str] = lambda: ""
        self.model_name: Callable[[], str] = lambda: "royal-ai"
        self._running = False

    # ------------------------------------------------------------ yasam
    @property
    def running(self) -> bool:
        return self._running

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> bool:
        if self._running:
            return True
        try:
            server = self

            class Handler(_Handler):
                owner = server

            self.httpd = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
            self.httpd.daemon_threads = True
        except OSError:
            return False

        self.thread = threading.Thread(target=self.httpd.serve_forever, name="web-chat", daemon=True)
        self.thread.start()
        self._running = True
        write_state(
            url=self.url,
            port=self.port,
            api_key=self.api_key,
            started=time.strftime("%Y-%m-%d %H:%M:%S"),
        )
        return True

    def stop(self) -> None:
        if self.httpd is not None:
            try:
                self.httpd.shutdown()
                self.httpd.server_close()
            except Exception:
                pass
        self.httpd = None
        self._running = False
        try:
            state_path().unlink(missing_ok=True)
        except OSError:
            pass


class _Handler(BaseHTTPRequestHandler):
    owner: WebChatServer
    server_version = "RoyalAI-Web/1.0"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------ yardim
    def log_message(self, fmt: str, *args) -> None:  # sessiz
        return

    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "86400")

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        key = self.owner.api_key
        if not key:
            return True
        header = self.headers.get("Authorization", "")
        return header == f"Bearer {key}"

    # ------------------------------------------------------------ rotalar
    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path in ("/health", "/v1/models", "/"):
            if path == "/v1/models" and not self._authorized():
                return self._json(401, {"error": "unauthorized"})
            return self._json(
                200,
                {
                    "status": "ok",
                    "object": "list",
                    "data": [
                        {
                            "id": self.owner.model_name(),
                            "object": "model",
                            "owned_by": "royal-ai",
                        }
                    ],
                },
            )
        return self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path not in ("/v1/chat/completions", "/chat"):
            return self._json(404, {"error": "not found"})
        if not self._authorized():
            return self._json(401, {"error": "unauthorized"})

        try:
            length = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, OSError):
            return self._json(400, {"error": "gecersiz istek"})

        messages = payload.get("messages") or []
        if not isinstance(messages, list) or not messages:
            return self._json(400, {"error": "messages gerekli"})

        upstream = self.owner.upstream()
        if not upstream:
            return self._json(503, {"error": "model henuz hazir degil"})

        body = {
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages[-40:],
            "stream": bool(payload.get("stream", True)),
            "temperature": float(payload.get("temperature", 0.6)),
            "top_p": float(payload.get("top_p", 0.95)),
            "top_k": int(payload.get("top_k", 20)),
            "repeat_penalty": float(payload.get("repeat_penalty", 1.05)),
        }
        max_tokens = payload.get("max_tokens")
        if max_tokens:
            body["max_tokens"] = int(max_tokens)

        import urllib.error
        import urllib.request

        request = urllib.request.Request(
            f"{upstream}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            response = urllib.request.urlopen(request, timeout=600)
        except urllib.error.HTTPError as exc:
            return self._json(502, {"error": f"upstream {exc.code}"})
        except Exception as exc:  # noqa: BLE001
            return self._json(502, {"error": str(exc)})

        if not body["stream"]:
            data = response.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self._cors()
            self.end_headers()
            self.wfile.write(data)
            return

        # ---- SSE akisi ----
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-transform")
        self.send_header("Connection", "close")
        self.send_header("X-Accel-Buffering", "no")
        self._cors()
        self.end_headers()

        try:
            for raw in response:
                if not raw:
                    continue
                try:
                    self.wfile.write(raw)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    break
        except Exception:
            pass
        finally:
            try:
                response.close()
            except Exception:
                pass
            self.close_connection = True
