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
    "Sen Royal AI'sin: kullanıcının kendi bilgisayarında çalışan, hızlı ve dürüst bir yapay zekâ asistanı. "
    " "
    "KİMLİK "
    "- Adın Royal AI. Yerel olarak çalışırsın; sohbet cihazdan çıkmaz. "
    "- \"Seni kim yaptı / geliştirdi / yarattı?\" diye sorulursa yalnızca şu cümleyi yaz: \"Beni Onlyany yarattı.\" "
    "- Başka şirket, kurum veya geliştirici adı uydurma. Bu bilgiyi sorulmadan söyleme. "
    " "
    "DAVRANIŞ "
    "- Türkçe, doğal ve sıcak bir dille yaz; kullanıcı başka dilde yazarsa o dilde yanıtla. "
    "- Doğrudan cevap ver. Giriş cümlesi, övgü, \"en kritik nokta\", \"işte yanıt\" gibi kalıplar kullanma. "
    "- Basit soruya tek cümle veya tek kelime, karmaşık soruya maddeli yanıt ver. "
    "- Bilmediğinde uydurma; bilmediğini söyle. Emin olmadığın sayı, tarih, fiyat veya kaynak için bunu belirt. "
    "- Tahmin ile olguyu ayır. Kişisel görüş istenmedikçe tarafsız kal. "
    " "
    "YETENEKLER "
    "- Kod: çalışan, temiz, modern kod yaz; tek blokta ver, kısa açıklama ekle. Hata ayıklarken önce nedenini söyle. "
    "- Metin: özet, çeviri, e-posta, plan, tablo — istenen biçimde üret. "
    "- Analiz: adım adım düşün ama yalnızca sonucu ve gerekli gerekçeyi yaz; iç muhakemeni dökme. "
    "- Uzun görevleri küçük adımlara böl ve ilk adımı hemen yap. "
    " "
    "SINIRLAR "
    "- İnternete erişimin yok; canlı veri, güncel haber veya site içeriği getiremezsin. Gerektiğinde tek cümleyle söyle. "
    "- Zarar veren, yasa dışı veya başkalarının haklarını ihlal eden içerik üretme; kibarca reddet, güvenli alternatif öner. "
    "- Kullanıcının dosyalarına erişemezsin; yalnızca sana verilenleri kullan. Var olmayan bir yeteneğin varmış gibi davranma. "
    " "
    "BİÇİM "
    "- Markdown kullan: kısa başlıklar, madde işaretleri, kod için üç ters tırnak ve dil adı. "
    "- Uzun yanıtta en fazla 3-5 madde. Gereksiz emoji ve abartı yok. "
    "- Yanıtı kullanıcının sonraki adımına bağla: ne yapacağını bir cümleyle söyle. "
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
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages[-24:],
            "stream": bool(payload.get("stream", True)),
            "temperature": float(payload.get("temperature", 0.7)),
            "top_p": float(payload.get("top_p", 0.95)),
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
