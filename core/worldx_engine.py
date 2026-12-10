import os
from core.llm import LLMRouter


class WorldXEngine:

    def __init__(self):
        gemini_key = os.getenv("GEMINI_API_KEY", "AQ.Ab8RN6LvNSXP5F-c4T3x9o0RiRgLMvPeK_eu2eGQII3CDJvHKg")
        groq_key = os.getenv("GROQ_API_KEY", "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")
        self.llm = LLMRouter(gemini_key, groq_key)

    # ================= NORMAL =================
    def ask(self, question: str) -> str:
        return self.llm.ask(question)

    # ================= STREAM THẬT =================
    def ask_stream(self, question: str, callback=None):
        generator = self.llm.ask_stream(question)

        if callback is not None:
            buffer = ""
            for chunk in generator:
                buffer += chunk
                callback(buffer)
            return buffer

        return generator





import os
import inspect
from core.llm import LLMRouter


# Thứ tự ưu tiên: Cân bằng nhất -> Thông minh nhất -> Siêu nhanh
GROQ_FALLBACK_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]


class WorldXEngine:

    def __init__(self):
        gemini_key = os.getenv("GEMINI_API_KEY", "AQ.Ab8RN6LvNSXP5F-c4T3x9o0RiRgLMvPeK_eu2eGQII3CDJvHKg")
        groq_key = os.getenv("GROQ_API_KEY") or os.getenv("API") or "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"

        self.gemini_key = gemini_key
        self.groq_key = groq_key
        self.models = GROQ_FALLBACK_MODELS
        self.current_model = self.models[0]

        # Khởi tạo router mặc định với model đầu tiên
        self.llm = self._build_router(self.current_model)

    def _build_router(self, model_name: str):
        """Tạo hoặc cập nhật LLMRouter với model chỉ định."""
        sig = inspect.signature(LLMRouter.__init__)
        if "groq_model" in sig.parameters:
            return LLMRouter(self.gemini_key, self.groq_key, groq_model=model_name)
        if "model" in sig.parameters:
            return LLMRouter(self.gemini_key, self.groq_key, model=model_name)

        router = LLMRouter(self.gemini_key, self.groq_key)
        self._apply_model_to_router(router, model_name)
        return router

    def _apply_model_to_router(self, router, model_name: str):
        """Gán tên model vào mọi thuộc tính phổ biến của LLMRouter nếu có."""
        for attr in ("groq_model", "model", "default_model", "model_name"):
            if hasattr(router, attr):
                setattr(router, attr, model_name)

    # ================= LỌC THẺ <think> CỦA QWEN KHI STREAM =================
    def _clean_stream(self, raw_generator):
        in_think = False
        buffer = ""

        for chunk in raw_generator:
            if not chunk:
                continue
            buffer += str(chunk)

            while True:
                if not in_think:
                    start_idx = buffer.find("<think>")
                    if start_idx != -1:
                        if start_idx > 0:
                            yield buffer[:start_idx]
                        buffer = buffer[start_idx + 7:]
                        in_think = True
                    else:
                        safe_len = max(0, len(buffer) - 7)
                        if safe_len > 0:
                            yield buffer[:safe_len]
                            buffer = buffer[safe_len:]
                        break
                else:
                    end_idx = buffer.find("</think>")
                    if end_idx != -1:
                        buffer = buffer[end_idx + 8:].lstrip("\n")
                        in_think = False
                    else:
                        if len(buffer) > 8:
                            buffer = buffer[-8:]
                        break

        if not in_think and buffer:
            yield buffer

    # ================= STREAM THẬT CÓ TỰ ĐỘNG DỰ PHÒNG =================
    def _stream_with_fallback(self, question: str):
        last_error = None

        for model_name in self.models:
            has_yielded = False
            try:
                self.current_model = model_name
                self._apply_model_to_router(self.llm, model_name)

                # Nếu LLMRouter hỗ trợ truyền trực tiếp model vào ask_stream
                sig = inspect.signature(self.llm.ask_stream)
                if "model" in sig.parameters:
                    raw_gen = self.llm.ask_stream(question, model=model_name)
                elif "groq_model" in sig.parameters:
                    raw_gen = self.llm.ask_stream(question, groq_model=model_name)
                else:
                    # Tạo lại router nhẹ nếu router cũ khóa cứng model trong __init__
                    self.llm = self._build_router(model_name)
                    raw_gen = self.llm.ask_stream(question)

                for clean_chunk in self._clean_stream(raw_gen):
                    if clean_chunk:
                        has_yielded = True
                        yield clean_chunk

                # Nếu model trả về có nội dung hợp lệ -> kết thúc thành công
                if has_yielded:
                    return

            except Exception as e:
                last_error = e
                # Nếu đã lỡ xuất một phần chữ ra màn hình rồi mới đứt kết nối thì không lặp lại từ đầu
                if has_yielded:
                    yield f"\n\n⚠️ [Kết nối bị gián đoạn trên {model_name}: {e}]"
                    return
                print(f"[WorldXEngine] Model {model_name} lỗi ({e}), đang chuyển sang model dự phòng...")
                continue

        yield f"Xin lỗi, tất cả các model AI hiện đều bận hoặc gặp sự cố. Chi tiết: {last_error}"

    # ================= NORMAL =================
    def ask(self, question: str) -> str:
        return "".join(self._stream_with_fallback(question))

    # ================= STREAM THẬT =================
    def ask_stream(self, question: str, callback=None):
        gen = self._stream_with_fallback(question)

        if callback is not None:
            buffer = ""
            for chunk in gen:
                buffer += chunk
                callback(buffer)
            return buffer

        return gen

    # ================= XÓA LỊCH SỬ HỘI THOẠI =================
    def reset(self):
        if hasattr(self.llm, "reset"):
            self.llm.reset()
        elif hasattr(self.llm, "clear_history"):
            self.llm.clear_history()
        elif hasattr(self.llm, "history") and isinstance(self.llm.history, list):
            self.llm.history.clear()