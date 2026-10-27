"""Speech transcription service — 火山引擎 / Groq 云端 ASR。"""

import asyncio
import logging
import os
import subprocess
import urllib.parse
from abc import ABC, abstractmethod

import httpx

from app.config import settings
from app.services.ffmpeg_tools import require_command

logger = logging.getLogger(__name__)

def _get_audio_duration(audio_path: str) -> float:
    """Read audio duration in seconds via ffprobe."""
    ffprobe_bin = require_command("ffprobe", "detect audio duration")
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed to read audio duration: {result.stderr}")
    return float(result.stdout.strip())


def _split_audio(
    audio_path: str,
    chunk_seconds: int,
    known_duration: float | None = None,
) -> list[tuple[str, float]]:
    """
    Split long audio into multiple chunks.

    Returns:
        [(chunk_path, offset_seconds), ...]
    """
    duration = known_duration if known_duration and known_duration > 0 else _get_audio_duration(audio_path)
    if duration <= chunk_seconds:
        return [(audio_path, 0.0)]

    ffmpeg_bin = require_command(
        "ffmpeg",
        "split audio for cloud ASR",
    )

    base, ext = os.path.splitext(audio_path)
    chunks: list[tuple[str, float]] = []
    start = 0.0

    while start < duration:
        chunk_idx = len(chunks)
        chunk_path = f"{base}_chunk{chunk_idx:03d}{ext}"
        end = min(start + chunk_seconds, duration)

        cmd = [
            ffmpeg_bin,
            "-y",
            "-ss",
            str(start),
            "-to",
            str(end),
            "-i",
            audio_path,
            "-c",
            "copy",
            chunk_path,
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        chunks.append((chunk_path, start))
        logger.info("Audio chunk %s: %.0fs -> %.0fs -> %s", chunk_idx, start, end, chunk_path)
        start = end

    logger.info("Split audio into %s chunks (total %.0fs)", len(chunks), duration)
    return chunks


class BaseTranscriber(ABC):
    """Base transcriber."""

    @abstractmethod
    async def transcribe(
        self,
        audio_path: str,
        audio_duration: float | None = None,
    ) -> list[dict]:
        """Return timestamped transcript segments."""


class GroqASRTranscriber(BaseTranscriber):
    """Use Groq Whisper transcription with segment timestamps."""

    TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

    def __init__(self):
        self.model = settings.groq_asr_model
        logger.info("GroqASRTranscriber initialized: model=%s", self.model)

    def _get_api_key(self) -> str:
        api_key = settings.groq_api_key.strip()
        if not api_key:
            raise RuntimeError("未配置 Groq API Key。请在 .env 中设置 GROQ_API_KEY。")
        return api_key

    async def _transcribe_single(self, audio_path: str) -> list[dict]:
        api_key = self._get_api_key()

        file_size_mb = os.path.getsize(audio_path) / 1024 / 1024
        logger.info(
            "Groq ASR uploading %.1f MB audio: %s, model=%s",
            file_size_mb,
            os.path.basename(audio_path),
            self.model,
        )

        with open(audio_path, "rb") as file_obj:
            audio_data = file_obj.read()

        data = {
            "model": self.model,
            "response_format": "verbose_json",
            "timestamp_granularities[]": "segment",
        }
        headers = {"Authorization": f"Bearer {api_key}"}

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, read=600.0, write=600.0)
        ) as client:
            response = await client.post(
                self.TRANSCRIPTION_URL,
                data=data,
                files={"file": (os.path.basename(audio_path), audio_data, "audio/mpeg")},
                headers=headers,
            )

        if response.status_code != 200:
            error_detail = response.text[:500]
            logger.error(
                "Groq ASR HTTP error: status_code=%s, body=%s",
                response.status_code,
                error_detail,
            )
            raise RuntimeError(f"Groq ASR request failed (HTTP {response.status_code}): {error_detail}")

        payload = response.json()
        segments = payload.get("segments") or []
        result = []
        for segment in segments:
            text = segment.get("text", "").strip()
            if not text:
                continue
            result.append(
                {
                    "start": float(segment.get("start", 0.0)),
                    "end": float(segment.get("end", 0.0)),
                    "text": text,
                }
            )

        logger.info("Groq ASR chunk transcribed: %s segments", len(result))
        return result

    async def transcribe(
        self,
        audio_path: str,
        audio_duration: float | None = None,
    ) -> list[dict]:
        chunk_minutes = max(1, settings.groq_asr_chunk_minutes)
        chunk_seconds = chunk_minutes * 60
        if audio_duration:
            logger.info("Groq ASR using known audio duration from task metadata: %.1fs", audio_duration)

        chunks = _split_audio(audio_path, chunk_seconds, known_duration=audio_duration)
        logger.info("Audio split into %s chunk(s) for Groq ASR", len(chunks))

        all_segments = []
        for index, (chunk_path, offset) in enumerate(chunks, start=1):
            logger.info("Groq transcribing chunk %s/%s (offset=%.0fs)", index, len(chunks), offset)
            segments = await self._transcribe_single(chunk_path)

            for seg in segments:
                seg["start"] += offset
                seg["end"] += offset

            all_segments.extend(segments)

            if chunk_path != audio_path and os.path.exists(chunk_path):
                os.remove(chunk_path)

        all_segments.sort(key=lambda item: item["start"])
        logger.info("Groq ASR total: %s segments from %s", len(all_segments), audio_path)
        return all_segments


class VolcASRTranscriber(BaseTranscriber):
    """火山引擎 MediaKit asr-subtitles（本地上传模式，mediakit:// 协议）。

    官方流程（docs/多源媒体输入与本地上传）：
    1. POST tools-sync/request-media-upload-url（空 body）申请 file_id + 预签名 upload_url；
    2. PUT upload_url 上传本地音频二进制（Raw Binary，严禁 multipart）；
    3. 用 mediakit://{file_id} 作为 video_url 提交 asr-subtitles，拿到 task_id；
    4. 轮询 GET /api/v1/tasks/{task_id}（官方任务查询接口，与提交地址不同）直到 status=completed。
    因此服务端无需公网地址，音频不出本机即可上云转写。
    """

    _DONE_STATES = {"succeeded", "success", "completed", "finished", "done"}
    _FAILED_STATES = {"failed", "error"}
    _MAX_UPLOAD_BYTES = 5 * 1024**3  # 火山上传单文件上限 5GB

    # Content-Type 必须与文件实际类型匹配（服务端硬性要求）
    _AUDIO_CONTENT_TYPES = {
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".m4a": "audio/mp4",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
    }

    def __init__(self):
        self.api_url = settings.volc_asr_url.rstrip("/")
        self.upload_url_request_url = settings.volc_upload_url_request_url.rstrip("/")
        self.task_query_url = settings.volc_task_query_url.rstrip("/")
        self.language = settings.volc_asr_language
        self.enable_speaker_info = settings.volc_asr_enable_speaker_info
        self.poll_interval = max(0.5, settings.volc_asr_poll_interval_seconds)
        self.timeout = max(10.0, settings.volc_asr_timeout_seconds)
        logger.info(
            "VolcASRTranscriber initialized: url=%s, task_query_url=%s, language=%s, speaker_info=%s",
            self.api_url,
            self.task_query_url,
            self.language,
            self.enable_speaker_info,
        )

    def _get_api_key(self) -> str:
        api_key = settings.volc_api_key.strip()
        if not api_key:
            raise RuntimeError("未配置火山引擎 API Key。请在 .env 中设置 VOLC_API_KEY。")
        return api_key

    async def _request_upload(
        self, client: httpx.AsyncClient, headers: dict
    ) -> dict:
        """步骤 1：申请上传地址，返回 result（file_id / upload_url / upload_headers / method）。"""
        response = await client.post(
            self.upload_url_request_url, json={}, headers=headers
        )
        if response.status_code != 200:
            self._raise_http_error("request-upload-url", response)
        payload = response.json()
        result = payload.get("result") if isinstance(payload, dict) else None
        if (
            not isinstance(result, dict)
            or not result.get("file_id")
            or not result.get("upload_url")
        ):
            raise RuntimeError(
                f"火山 ASR 申请上传地址失败，响应: {str(payload)[:500]}"
            )
        return result

    async def _upload_audio(
        self,
        client: httpx.AsyncClient,
        upload: dict,
        audio_path: str,
    ) -> None:
        """步骤 2：PUT 预签名地址上传本地音频（纯二进制流，禁止 multipart）。"""
        upload_headers: dict[str, str] = {}
        for item in upload.get("upload_headers") or []:
            if isinstance(item, dict) and item.get("key"):
                upload_headers[str(item["key"])] = str(item.get("value", ""))
        if "Content-Type" not in upload_headers:
            ext = os.path.splitext(audio_path)[1].lower()
            upload_headers["Content-Type"] = self._AUDIO_CONTENT_TYPES.get(
                ext, "application/octet-stream"
            )

        with open(audio_path, "rb") as file_obj:
            audio_data = file_obj.read()

        response = await client.put(
            upload["upload_url"], content=audio_data, headers=upload_headers
        )
        if response.status_code // 100 != 2:
            self._raise_http_error("upload", response)
        logger.info("Volc ASR uploaded: %s", os.path.basename(audio_path))

    async def transcribe(
        self,
        audio_path: str,
        audio_duration: float | None = None,
    ) -> list[dict]:
        api_key = self._get_api_key()
        headers = {"Authorization": f"Bearer {api_key}"}

        file_size = os.path.getsize(audio_path)
        file_size_mb = file_size / 1024 / 1024
        if file_size > self._MAX_UPLOAD_BYTES:
            raise RuntimeError(
                f"音频 {file_size_mb:.1f} MB 超过火山本地上传 5GB 限制: {audio_path}"
            )
        logger.info(
            "Volc ASR local upload: %s (%.1f MB)", os.path.basename(audio_path), file_size_mb
        )

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, read=600.0, write=600.0)
        ) as client:
            # 步骤 1+2：申请上传地址并上传本地音频，得到 mediakit://file_id
            upload = await self._request_upload(client, headers)
            await self._upload_audio(client, upload, audio_path)

            # 步骤 3：用 mediakit://file_id 提交转写任务
            payload = {
                "video_url": upload["file_id"],
                "language": self.language,
                "enable_speaker_info": self.enable_speaker_info,
            }
            response = await client.post(self.api_url, json=payload, headers=headers)
            if response.status_code != 200:
                self._raise_http_error("submit", response)
            result_payload = response.json()

            # 异步任务模式：响应里只有任务 ID，轮询到完成再取字幕
            task_id = self._extract_task_id(result_payload)
            if task_id and self._find_subtitles(result_payload) is None:
                logger.info("Volc ASR task created: %s, polling...", task_id)
                result_payload = await self._poll_until_done(client, task_id, headers)

        subtitles = self._find_subtitles(result_payload)
        if not subtitles:
            raise RuntimeError(
                f"火山 ASR 未返回字幕内容，原始响应: {str(result_payload)[:500]}"
            )

        segments = self._normalize_subtitles(subtitles)
        segments.sort(key=lambda item: item["start"])
        logger.info("Volc ASR total: %s segments from %s", len(segments), audio_path)
        return segments

    async def _poll_until_done(
        self,
        client: httpx.AsyncClient,
        task_id: str,
        headers: dict,
    ) -> dict:
        url = f"{self.task_query_url}/{urllib.parse.quote(task_id)}"
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.timeout
        attempt = 0

        while True:
            attempt += 1
            await asyncio.sleep(self.poll_interval)

            response = await client.get(url, headers=headers)
            if response.status_code != 200:
                self._raise_http_error("poll", response)
            payload = response.json()

            if self._find_subtitles(payload):
                return payload

            state = self._task_state(payload)
            if state in self._FAILED_STATES:
                raise RuntimeError(f"火山 ASR 任务失败: {str(payload)[:500]}")
            if state in self._DONE_STATES:
                raise RuntimeError(
                    f"火山 ASR 任务已完成但未返回字幕内容: {str(payload)[:500]}"
                )
            if loop.time() > deadline:
                raise RuntimeError(
                    f"火山 ASR 任务轮询超时（{self.timeout:.0f}s）: task_id={task_id}"
                )
            if attempt % 10 == 0:
                logger.info("Volc ASR polling task %s (state=%s)...", task_id, state)

    @staticmethod
    def _payload_containers(payload) -> list[dict]:
        """火山 OpenAPI 风格：结果可能包在 result / data / data.result 里，逐层查找。

        实际响应（见官方文档）：{"result": {"duration": ..., "subtitles": [...]}, ...}
        """
        containers: list[dict] = []
        if isinstance(payload, dict):
            containers.append(payload)
            result = payload.get("result")
            if isinstance(result, dict):
                containers.append(result)
            data = payload.get("data")
            if isinstance(data, dict):
                containers.append(data)
                data_result = data.get("result")
                if isinstance(data_result, dict):
                    containers.append(data_result)
        return containers

    @classmethod
    def _extract_task_id(cls, payload) -> str | None:
        for container in cls._payload_containers(payload):
            for key in ("task_id", "taskId", "id"):
                value = container.get(key)
                if value:
                    return str(value)
        return None

    @classmethod
    def _task_state(cls, payload) -> str | None:
        for container in cls._payload_containers(payload):
            for key in ("status", "state"):
                value = container.get(key)
                if value is not None:
                    return str(value).lower()
        return None

    @classmethod
    def _find_subtitles(cls, payload) -> list[dict] | None:
        for container in cls._payload_containers(payload):
            for key in ("subtitles", "segments", "cues", "items", "results"):
                value = container.get(key)
                if isinstance(value, list) and value:
                    return value
        # 顶层（或 data 字段）本身就是字幕数组的情况
        data = payload.get("data") if isinstance(payload, dict) else None
        if isinstance(data, list) and data:
            return data
        if isinstance(payload, list) and payload:
            return payload
        return None

    @staticmethod
    def _parse_timestamp(value) -> float:
        """兼容秒数（int/float）与 HH:MM:SS.mmm / MM:SS.mmm 字符串。"""
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            text = value.strip()
            if ":" in text:
                parts = text.split(":")
                seconds = float(parts[-1])
                minutes = int(parts[-2]) if len(parts) >= 2 else 0
                hours = int(parts[-3]) if len(parts) >= 3 else 0
                return hours * 3600 + minutes * 60 + seconds
            return float(text)
        return 0.0

    @classmethod
    def _normalize_subtitles(cls, subtitles: list[dict]) -> list[dict]:
        segments = []
        for item in subtitles:
            if not isinstance(item, dict):
                continue
            text = ""
            for key in ("subtitle_text", "text", "caption", "content", "sentence"):
                value = item.get(key)
                if isinstance(value, str) and value.strip():
                    text = value.strip()
                    break
            if not text:
                continue
            # 官方字段为 start_time/end_time/subtitle_text（秒数），同时兼容 start/end 别名
            segment = {
                "start": cls._parse_timestamp(
                    item.get("start_time", item.get("start", item.get("begin", 0.0)))
                ),
                "end": cls._parse_timestamp(item.get("end_time", item.get("end", 0.0))),
                "text": text,
            }
            for key in ("speaker", "speaker_id", "spk"):
                value = item.get(key)
                if value is not None:
                    segment["speaker"] = str(value)
                    break
            segments.append(segment)
        return segments

    @staticmethod
    def _raise_http_error(step: str, response: httpx.Response) -> None:
        error_detail = response.text[:500]
        logger.error(
            "Volc ASR %s HTTP error: status_code=%s, body=%s",
            step,
            response.status_code,
            error_detail,
        )
        raise RuntimeError(
            f"火山 ASR {step} 请求失败 (HTTP {response.status_code}): {error_detail}"
        )


def get_transcriber() -> BaseTranscriber:
    """按 ASR_PROVIDER 返回对应的转录器（volc=火山引擎 / groq）。"""
    provider = settings.asr_provider.strip().lower()
    if provider == "volc":
        return VolcASRTranscriber()
    if provider == "groq":
        return GroqASRTranscriber()
    raise RuntimeError(
        f"未知的 ASR 提供方: {settings.asr_provider!r}"
        f"（ASR_PROVIDER 仅支持 volc / groq）"
    )
