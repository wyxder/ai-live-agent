import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services import transcriber


class FakeResponse:
    def __init__(self, payload=None, status_code=200):
        self.status_code = status_code
        self._payload = payload
        self.text = json.dumps(payload, ensure_ascii=False) if payload is not None else ""

    def json(self):
        return self._payload


def make_client_class(handlers):
    """构造替换 httpx.AsyncClient 的假客户端。

    handlers: {(method, url): callable}，按 HTTP 方法和 URL 精确路由，
    并把所有调用记录到 FakeClient.calls 供断言。
    """

    class FakeClient:
        calls = []

        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url, json=None, headers=None):
            type(self).calls.append(("POST", url, json, headers))
            return handlers[("POST", url)](url, json=json, headers=headers)

        async def put(self, url, content=None, headers=None):
            type(self).calls.append(("PUT", url, content, headers))
            return handlers[("PUT", url)](url, content=content, headers=headers)

        async def get(self, url, headers=None):
            type(self).calls.append(("GET", url, None, headers))
            return handlers[("GET", url)](url, headers=headers)

    return FakeClient


UPLOAD_REQUEST_URL = "https://mediakit.example.com/api/v1/tools-sync/request-media-upload-url"
ASR_URL = "https://mediakit.example.com/api/v1/tools/asr-subtitles"
TASK_QUERY_URL = "https://mediakit.example.com/api/v1/tasks"
UPLOAD_URL = "https://tos-upload.example.com/temp-path?Signature=fake"

UPLOAD_RESULT = {
    "success": True,
    "task_id": "amk-tool-request-media-upload-url-1",
    "task_type": "request-media-upload-url",
    "result": {
        "file_id": "mediakit://fake-file-id-abc123",
        "method": "PUT",
        "upload_headers": [{"key": "X-Custom-Auth", "value": "token-1"}],
        "upload_url": UPLOAD_URL,
    },
    "request_id": "req-1",
}


class VolcTranscriberTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp_root = Path(self._tmp.name)
        self.audio_path = tmp_root / "audio.mp3"
        self.audio_bytes = b"fake mp3 content"
        self.audio_path.write_bytes(self.audio_bytes)

        self._originals = {
            key: getattr(transcriber.settings, key)
            for key in (
                "volc_api_key",
                "volc_asr_url",
                "volc_upload_url_request_url",
                "volc_task_query_url",
                "volc_asr_poll_interval_seconds",
            )
        }
        transcriber.settings.volc_api_key = "volc-key"
        transcriber.settings.volc_asr_url = ASR_URL
        transcriber.settings.volc_upload_url_request_url = UPLOAD_REQUEST_URL
        transcriber.settings.volc_task_query_url = TASK_QUERY_URL
        transcriber.settings.volc_asr_poll_interval_seconds = 0.5

    def tearDown(self):
        for key, value in self._originals.items():
            setattr(transcriber.settings, key, value)
        self._tmp.cleanup()

    def _patch_client(self, handlers):
        client_cls = make_client_class(handlers)
        self._client_cls = client_cls
        self._original_client = transcriber.httpx.AsyncClient
        transcriber.httpx.AsyncClient = client_cls
        return client_cls

    def _restore_client(self):
        transcriber.httpx.AsyncClient = self._original_client

    def _base_handlers(self, submit_payload, upload_status=200):
        """标准三步流程 handlers：申请上传 -> PUT 上传 -> 提交转写。"""

        def request_upload(url, json, headers):
            self.assertEqual(json, {})
            self.assertEqual(headers["Authorization"], "Bearer volc-key")
            return FakeResponse(UPLOAD_RESULT)

        def do_upload(url, content, headers):
            self.assertEqual(url, UPLOAD_URL)
            self.assertEqual(content, self.audio_bytes)  # 纯二进制上传
            self.assertEqual(headers["X-Custom-Auth"], "token-1")  # upload_headers 透传
            self.assertEqual(headers["Content-Type"], "audio/mpeg")  # 按扩展名推断
            return FakeResponse(status_code=upload_status)

        def submit_asr(url, json, headers):
            self.assertEqual(json["video_url"], "mediakit://fake-file-id-abc123")
            self.assertEqual(json["language"], "cmn-Hans-CN")
            self.assertTrue(json["enable_speaker_info"])
            return FakeResponse(submit_payload)

        return {
            ("POST", UPLOAD_REQUEST_URL): request_upload,
            ("PUT", UPLOAD_URL): do_upload,
            ("POST", ASR_URL): submit_asr,
        }

    async def test_local_upload_then_sync_subtitles(self):
        # 官方响应格式：顶层 result.subtitles，字段 start_time/end_time/subtitle_text/speaker
        submit_payload = {
            "status": "succeeded",
            "result": {
                "duration": 12.0,
                "subtitles": [
                    {"start_time": 0.5, "end_time": 2.8, "subtitle_text": " 大家好 ", "speaker": "speaker_0"},
                    {"start_time": 3.0, "end_time": 4.0, "subtitle_text": ""},  # 空文本应被跳过
                    {"start_time": "00:00:10.500", "end_time": "00:00:12.000", "subtitle_text": "欢迎光临"},
                ],
            },
        }

        handlers = self._base_handlers(submit_payload)
        self._patch_client(handlers)
        try:
            result = await transcriber.VolcASRTranscriber().transcribe(str(self.audio_path))
        finally:
            self._restore_client()

        # start_time 为秒数；"00:00:10.500" 字符串也应正确解析；按 start 排序
        self.assertEqual(
            result,
            [
                {"start": 0.5, "end": 2.8, "text": "大家好", "speaker": "speaker_0"},
                {"start": 10.5, "end": 12.0, "text": "欢迎光临"},
            ],
        )
        # 恰好三步：申请、上传、提交（无轮询 GET）
        methods = [call[0] for call in self._client_cls.calls]
        self.assertEqual(methods, ["POST", "PUT", "POST"])

    async def test_local_upload_then_async_task_polling(self):
        submit_payload = {"status": "queued", "result": {"task_id": "task-001"}}
        poll_responses = [
            FakeResponse({"status": "running"}),
            FakeResponse(
                {
                    "status": "succeeded",
                    "result": {
                        "duration": 3.0,
                        "subtitles": [
                            {"start_time": 1.0, "end_time": 3.0, "subtitle_text": "第一段", "speaker": "speaker_1"},
                        ],
                    },
                }
            ),
        ]

        def poll(url, headers):
            self.assertTrue(url.endswith("/task-001"))
            return poll_responses.pop(0)

        handlers = self._base_handlers(submit_payload)
        handlers[("GET", f"{TASK_QUERY_URL}/task-001")] = poll

        self._patch_client(handlers)
        try:
            result = await transcriber.VolcASRTranscriber().transcribe(str(self.audio_path))
        finally:
            self._restore_client()

        self.assertEqual(result, [{"start": 1.0, "end": 3.0, "text": "第一段", "speaker": "speaker_1"}])
        self.assertEqual(poll_responses, [])

    async def test_upload_http_error_raises(self):
        handlers = self._base_handlers(submit_payload={"status": "queued"}, upload_status=403)
        self._patch_client(handlers)
        try:
            with self.assertRaises(RuntimeError):
                await transcriber.VolcASRTranscriber().transcribe(str(self.audio_path))
        finally:
            self._restore_client()

    async def test_upload_url_request_bad_response_raises(self):
        def request_upload(url, json, headers):
            return FakeResponse({"success": False, "error": {"code": "AuthenticationFailed"}})

        handlers = {("POST", UPLOAD_REQUEST_URL): request_upload}
        self._patch_client(handlers)
        try:
            with self.assertRaises(RuntimeError):
                await transcriber.VolcASRTranscriber().transcribe(str(self.audio_path))
        finally:
            self._restore_client()


if __name__ == "__main__":
    unittest.main()
