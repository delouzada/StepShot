from __future__ import annotations

import json
import threading
import time
from collections import defaultdict
from typing import Any, Callable

import websocket
from websocket import WebSocketConnectionClosedException, WebSocketTimeoutException


class ChromeCdpClient:
    def __init__(self, logger=None, debug_callback=None) -> None:
        self.logger = logger
        self.debug_callback = debug_callback
        self.ws = None
        self.listen_thread: threading.Thread | None = None
        self.command_id = 0
        self.pending: dict[int, dict[str, Any]] = {}
        self.pending_events: dict[int, threading.Event] = {}
        self.handlers: dict[str, list[Callable[[dict[str, Any]], None]]] = defaultdict(list)
        self.raw_event_handlers: list[Callable[[dict[str, Any]], None]] = []
        self._lock = threading.Lock()
        self._running = False
        self.command_timeout_seconds = 15

    @property
    def is_connected(self) -> bool:
        return self.ws is not None and self._running

    def connect(self, websocket_url: str) -> None:
        self.close()
        self._debug(f"Conectando WebSocket CDP: {websocket_url}")
        try:
            self.ws = websocket.create_connection(websocket_url, timeout=3, suppress_origin=True)
            self.ws.settimeout(1.0)
            self._debug("Handshake WebSocket concluído.")
        except Exception as exc:
            message = str(exc)
            self._debug(f"Falha no handshake WebSocket: {message}")
            if "Handshake status 403" in message or "Rejected an incoming WebSocket connection" in message:
                raise RuntimeError(
                    "Chrome/Edge rejeitou a conexão CDP. "
                    "Tente iniciar o navegador com "
                    "--remote-allow-origins=http://localhost:9222 "
                    "ou --remote-allow-origins=*."
                ) from exc
            raise
        self._running = True
        self.listen_thread = threading.Thread(target=self._listen, daemon=True)
        self.listen_thread.start()

    def close(self) -> None:
        self._running = False
        self._debug("Fechando conexão CDP.")
        for event in self.pending_events.values():
            event.set()
        self.pending_events.clear()
        self.pending.clear()
        if self.ws is not None:
            try:
                self.ws.close()
            except Exception:
                pass
        self.ws = None

    def send_command(self, method: str, params: dict | None = None, timeout_seconds: int | None = None) -> dict:
        if not self.ws or not self._running:
            raise RuntimeError("CDP não conectado.")
        with self._lock:
            self.command_id += 1
            command_id = self.command_id
        payload = {"id": command_id, "method": method, "params": params or {}}
        waiter = threading.Event()
        self.pending_events[command_id] = waiter
        self._debug(f"CDP -> #{command_id} {method} params={params or {}}")
        try:
            self.ws.send(json.dumps(payload))
        except WebSocketConnectionClosedException as exc:
            self.pending_events.pop(command_id, None)
            self._debug(f"Falha enviando #{command_id}: conexão fechada.")
            raise RuntimeError("Conexão CDP fechada.") from exc
        effective_timeout = timeout_seconds or self.command_timeout_seconds
        if not waiter.wait(timeout=effective_timeout):
            # Dá uma pequena janela extra para respostas que chegaram logo após o timeout do waiter.
            grace_deadline = time.time() + 2
            while time.time() < grace_deadline:
                if command_id in self.pending:
                    break
                time.sleep(0.05)
            if command_id in self.pending:
                response = self.pending.pop(command_id, {})
                self.pending_events.pop(command_id, None)
                if "error" in response:
                    self._debug(f"CDP <- #{command_id} erro tardio={response['error']}")
                    raise RuntimeError(response["error"])
                self._debug(f"CDP <- #{command_id} ok após grace period")
                return response.get("result", {})
            self.pending_events.pop(command_id, None)
            self.pending.pop(command_id, None)
            self._debug(f"Timeout aguardando resposta de #{command_id} {method} ({effective_timeout}s)")
            raise TimeoutError(f"Timeout aguardando resposta de {method}")
        response = self.pending.pop(command_id, {})
        self.pending_events.pop(command_id, None)
        if not self._running and not response:
            self._debug(f"Conexão encerrada enquanto aguardava #{command_id} {method}")
            raise RuntimeError("Conexão CDP encerrada durante a espera da resposta.")
        if "error" in response:
            self._debug(f"CDP <- #{command_id} erro={response['error']}")
            raise RuntimeError(response["error"])
        self._debug(f"CDP <- #{command_id} ok")
        return response.get("result", {})

    def add_event_handler(self, method: str, handler: Callable[[dict[str, Any]], None]) -> None:
        self.handlers[method].append(handler)

    def add_raw_event_handler(self, handler: Callable[[dict[str, Any]], None]) -> None:
        self.raw_event_handlers.append(handler)

    def _listen(self) -> None:
        while self._running and self.ws is not None:
            try:
                raw_message = self.ws.recv()
                if not raw_message:
                    continue
                message = json.loads(raw_message)
                if "id" in message:
                    self.pending[message["id"]] = message
                    if message["id"] in self.pending_events:
                        self.pending_events[message["id"]].set()
                    self._debug(f"Evento de resposta recebido para #{message['id']}")
                    continue
                if "method" not in message:
                    continue
                self._debug_cdp_event(message)
                for handler in self.raw_event_handlers:
                    try:
                        handler(message)
                    except Exception as exc:
                        if self.logger:
                            self.logger.exception("Erro em raw handler CDP: %s", exc)
                for handler in self.handlers.get(message["method"], []):
                    try:
                        handler(message.get("params", {}))
                    except Exception as exc:
                        if self.logger:
                            self.logger.exception("Erro em handler CDP: %s", exc)
            except WebSocketTimeoutException:
                continue
            except WebSocketConnectionClosedException as exc:
                self._debug(f"Conexão CDP fechada pelo socket: {exc}")
                if self._running and self.logger:
                    self.logger.warning("Conexão CDP fechada: %s", exc)
                break
            except Exception as exc:
                self._debug(f"Leitura CDP interrompida: {exc}")
                if self._running and self.logger:
                    self.logger.exception("Leitura CDP interrompida: %s", exc)
                break
        self._running = False
        self.ws = None
        for event in self.pending_events.values():
            event.set()
        self._debug("Loop de leitura CDP encerrado.")

    def _debug(self, message: str) -> None:
        if self.debug_callback:
            self.debug_callback(message)

    def _debug_cdp_event(self, message: dict[str, Any]) -> None:
        method = message.get("method", "")
        params = message.get("params", {})
        formatter = getattr(self, f"_format_{method.replace('.', '_')}", None)
        if formatter:
            formatted = formatter(params)
            if formatted:
                self._debug(formatted)
                return
        self._debug(f"EVENT {method}")

    def _format_Network_requestWillBeSent(self, params: dict[str, Any]) -> str:
        request = params.get("request", {})
        method = request.get("method", "GET")
        url = request.get("url", "")
        resource_type = params.get("type", "?")
        request_id = params.get("requestId", "?")
        lines = [f"REQ [{request_id}] {method} {resource_type} {url}"]
        headers = request.get("headers") or {}
        if headers:
            lines.append(f"HEADERS > {self._json_preview(headers)}")
        post_data = request.get("postData")
        if post_data:
            lines.append(f"POST DATA {self._shorten(post_data, 1200)}")
        lines.append(f"CURL > {self._build_debug_curl(method, url, headers, post_data)}")
        return "\n".join(lines)

    def _format_Network_requestWillBeSentExtraInfo(self, params: dict[str, Any]) -> str:
        request_id = params.get("requestId", "?")
        headers = params.get("headers") or {}
        associated_cookies = params.get("associatedCookies") or []
        lines = [f"EVENT Network.requestWillBeSentExtraInfo [{request_id}]"]
        if headers:
            lines.append(f"HEADERS > {self._json_preview(headers)}")
        if associated_cookies:
            lines.append(f"COOKIES > {len(associated_cookies)} associado(s)")
        return "\n".join(lines)

    def _format_Network_responseReceived(self, params: dict[str, Any]) -> str:
        response = params.get("response", {})
        request_id = params.get("requestId", "?")
        status = response.get("status", "?")
        mime_type = response.get("mimeType", "?")
        url = response.get("url", "")
        return f"RES [{request_id}] {status} {mime_type} {url}"

    def _format_Network_responseReceivedExtraInfo(self, params: dict[str, Any]) -> str:
        request_id = params.get("requestId", "?")
        status = params.get("statusCode", "?")
        headers = params.get("headers") or {}
        lines = [f"EVENT Network.responseReceivedExtraInfo [{request_id}] status={status}"]
        if headers:
            lines.append(f"HEADERS < {self._json_preview(headers)}")
        return "\n".join(lines)

    def _format_Network_loadingFinished(self, params: dict[str, Any]) -> str:
        request_id = params.get("requestId", "?")
        encoded_length = params.get("encodedDataLength")
        return f"EVENT Network.loadingFinished [{request_id}] bytes={encoded_length}"

    def _format_Network_loadingFailed(self, params: dict[str, Any]) -> str:
        request_id = params.get("requestId", "?")
        error_text = params.get("errorText", "falha desconhecida")
        canceled = params.get("canceled", False)
        return f"Erro request [{request_id}] {error_text} canceled={canceled}"

    def _build_debug_curl(self, method: str, url: str, headers: dict[str, Any], post_data: str | None) -> str:
        parts = [f"curl -X {method!s}"]
        for key, value in headers.items():
            safe_value = str(value).replace('"', '\\"')
            parts.append(f'-H "{key}: {safe_value}"')
        if post_data:
            parts.append(f'--data-raw "{self._escape_curl_body(post_data)}"')
        parts.append(f'"{url}"')
        return self._shorten(" ".join(parts), 1600)

    def _escape_curl_body(self, value: str) -> str:
        return self._shorten(value.replace("\\", "\\\\").replace('"', '\\"'), 1200)

    def _json_preview(self, value: Any) -> str:
        return self._shorten(json.dumps(value, ensure_ascii=False, separators=(", ", ": ")), 1400)

    def _shorten(self, value: str, limit: int) -> str:
        if len(value) <= limit:
            return value
        head = value[: limit - 80]
        tail = value[-40:]
        return f"{head} ... {tail}"
