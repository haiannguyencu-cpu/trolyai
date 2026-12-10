import inspect
import random
import time
from datetime import datetime

import streamlit as st

from core.worldx_engine import WorldXEngine

# ================= CẤU HÌNH TRANG (phải là lệnh st đầu tiên) =================
st.set_page_config(
    page_title="WorldX AI Assistant",
    page_icon="✨",
    layout="centered",
)

# ================= BẢNG MÀU =================
BG = "#82BAFF"
HEADER_BG = "#DBEAFE"
TEXT_PRIMARY = "#0F172A"
PRIMARY = "#2563EB"
CYAN_ACCENT = "#0284C7"
CYAN_SOFT = "#E0F2FE"
AI_BG = "#F0F9FF"
AI_BORDER = "#BAE6FD"
BORDER = "#BFDBFE"
STATUS_ONLINE_BG, STATUS_ONLINE_TEXT = "#CCFBF1", "#0F766E"
STATUS_BUSY_BG, STATUS_BUSY_TEXT = "#E0E7FF", "#4338CA"

GREETINGS = [
    "Xin chào! Mình là WorldX AI. Bạn muốn khám phá điều gì về Việt Nam hôm nay?",
    "Chào bạn! Hôm nay chúng ta cùng tìm hiểu về lịch sử, văn hóa hay địa danh nào của Việt Nam nhé?",
    "Rất vui được gặp bạn! Hãy đặt bất kỳ câu hỏi nào về đất nước và con người Việt Nam.",
    "Chào mừng bạn đến với WorldX AI! Bạn đang quan tâm tới vùng miền, di sản hay ẩm thực Việt Nam?",
    "Xin chào! Mình đã sẵn sàng đồng hành cùng bạn khám phá vẻ đẹp Việt Nam. Bạn muốn bắt đầu từ đâu?",
]

RESET_GREETINGS = [
    "Đã làm mới cuộc trò chuyện! Bạn muốn khám phá chủ đề nào tiếp theo?",
    "Trang giấy mới đã sẵn sàng. Hãy hỏi mình bất cứ điều gì về Việt Nam nhé!",
    "Cuộc trò chuyện đã được đặt lại. Hôm nay bạn muốn tìm hiểu về địa danh hay lịch sử nào?",
]

QUICK_PROMPTS = [
    "🍜 Đặc sản nổi bật của 3 miền Việt Nam",
    "🏯 Tóm tắt lịch sử Hoàng thành Thăng Long",
    "🏞️ Top 5 di sản UNESCO đẹp nhất Việt Nam",
    "🎭 Nguồn gốc nghệ thuật Nhã nhạc cung đình Huế",
]

# ================= CSS =================
st.markdown(
    f"""
    <style>
    .stApp {{ background: {BG}; }}
    header[data-testid="stHeader"] {{ background: transparent; }}

    .wx-logo {{
        width: 44px; height: 44px; border-radius: 14px; background: {CYAN_ACCENT};
        color: #fff; font-size: 22px; font-weight: 700;
        display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    }}
    .wx-title {{ color: #1E3A8A; font-size: 20px; font-weight: 700; line-height: 1.2; margin: 0; }}
    .wx-sub {{ color: {CYAN_ACCENT}; font-size: 12px; font-weight: 700; margin: 0; }}
    .wx-badge {{
        display: inline-block; padding: 5px 12px; border-radius: 20px;
        font-size: 12px; font-weight: 700; border: 1px solid; white-space: nowrap;
    }}

    div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 22px; }}

    [data-testid="stChatMessage"] {{
        background: {AI_BG}; border: 1.5px solid {AI_BORDER};
        border-radius: 18px; padding: 10px 14px; color: {TEXT_PRIMARY};
        margin-right: 12%;
    }}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
        background: {PRIMARY}; border: none; flex-direction: row-reverse;
        margin-right: 0; margin-left: 12%;
    }}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) * {{
        color: #FFFFFF !important;
    }}

    .stButton > button {{
        border-radius: 12px; font-weight: 700; border: 1px solid {BORDER};
        background: #EFF6FF; color: #1E40AF;
    }}
    .stButton > button:hover {{ background: {HEADER_BG}; border-color: #93C5FD; color: #1E40AF; }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ================= STATE =================
def init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": random.choice(GREETINGS),
                "time": datetime.now().strftime("%H:%M"),
            }
        ]


def get_engine():
    """Khởi tạo engine lần đầu khi cần (giao diện đã hiện trước), mỗi phiên một engine."""
    if "engine" not in st.session_state:
        with st.spinner("Đang khởi động WorldX AI..."):
            st.session_state.engine = WorldXEngine()
    return st.session_state.engine


def clear_chat():
    st.session_state.pop("engine", None)  # tạo lại engine để xóa ngữ cảnh cũ
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": random.choice(RESET_GREETINGS),
            "time": datetime.now().strftime("%H:%M"),
        }
    ]


def send_quick_prompt(text: str):
    st.session_state.pending_prompt = text


init_state()


# ================= HUY HIỆU TRẠNG THÁI =================
def status_html(busy: bool) -> str:
    if busy:
        return (
            f'<span class="wx-badge" style="background:{STATUS_BUSY_BG};'
            f'color:{STATUS_BUSY_TEXT};border-color:#C7D2FE;">⏳ Đang phản hồi...</span>'
        )
    return (
        f'<span class="wx-badge" style="background:{STATUS_ONLINE_BG};'
        f'color:{STATUS_ONLINE_TEXT};border-color:#99F6E4;">● Sẵn sàng</span>'
    )


# ================= GỌI ENGINE (STREAMING) =================
def stream_answer(engine, text: str):
    """Generator trả về từng đoạn văn bản, tương thích các kiểu engine như bản gốc."""
    if hasattr(engine, "ask_stream"):
        for chunk in engine.ask_stream(text):
            if chunk:
                yield str(chunk)
        return

    sig = inspect.signature(engine.ask)
    if "stream" in sig.parameters:
        result = engine.ask(text, stream=True)
        if not isinstance(result, str) and hasattr(result, "__iter__"):
            for chunk in result:
                if chunk:
                    yield str(chunk)
            return
    else:
        result = engine.ask(text)
        if inspect.isgenerator(result):
            for chunk in result:
                if chunk:
                    yield str(chunk)
            return

    # Trả về chuỗi hoàn chỉnh -> giả lập hiệu ứng gõ chữ
    full = str(result)
    for i in range(0, len(full), 2):
        yield full[i : i + 2]
        time.sleep(0.012)


# ================= HIỂN THỊ 1 TIN NHẮN =================
def render_message(msg: dict):
    is_user = msg["role"] == "user"
    avatar = "🧑" if is_user else "✨"
    name = "Bạn" if is_user else "WorldX AI"

    with st.chat_message(msg["role"], avatar=avatar):
        st.caption(f"**{name}  •  {msg['time']}**")
        st.markdown(msg["content"])
        if not is_user:
            # Khối code của Streamlit có sẵn nút sao chép ở góc phải
            with st.popover("📋 Sao chép"):
                st.code(msg["content"], language=None)


# ================= HEADER =================
with st.container(border=True):
    c1, c2, c3 = st.columns([6, 2.4, 1.8], vertical_alignment="center")
    with c1:
        st.markdown(
            """
            <div style="display:flex;gap:12px;align-items:center;">
                <div class="wx-logo">✦</div>
                <div>
                    <p class="wx-title">WorldX AI Assistant</p>
                    <p class="wx-sub">Khám phá lịch sử, văn hóa &amp; địa lý Việt Nam đầy màu sắc</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        status_slot = st.empty()
        status_slot.markdown(status_html(False), unsafe_allow_html=True)
    with c3:
        st.button("↺ Làm mới", on_click=clear_chat, use_container_width=True)

# ================= NHẬN INPUT =================
typed = st.chat_input("Nhập câu hỏi khám phá Việt Nam tại đây...")
prompt = typed or st.session_state.pop("pending_prompt", None)

# ================= KHUNG CHAT =================
chat_area = st.container(height=520, border=True)

with chat_area:
    for m in st.session_state.messages:
        render_message(m)

    # Gợi ý chủ đề: chỉ hiện khi chưa có tin nhắn nào của người dùng
    has_user_msg = any(m["role"] == "user" for m in st.session_state.messages)
    if not has_user_msg and prompt is None:
        st.markdown(
            f"<p style='color:{CYAN_ACCENT};font-weight:700;font-size:13px;margin:8px 0 4px;'>"
            "✨ Chủ đề gợi ý nổi bật:</p>",
            unsafe_allow_html=True,
        )
        cols = st.columns(2)
        for idx, text in enumerate(QUICK_PROMPTS):
            with cols[idx % 2]:
                st.button(
                    text,
                    key=f"quick_{idx}",
                    on_click=send_quick_prompt,
                    args=(text,),
                    use_container_width=True,
                )

    # ================= XỬ LÝ CÂU HỎI MỚI =================
    if prompt:
        user_msg = {
            "role": "user",
            "content": prompt.strip(),
            "time": datetime.now().strftime("%H:%M"),
        }
        st.session_state.messages.append(user_msg)
        render_message(user_msg)

        status_slot.markdown(status_html(True), unsafe_allow_html=True)

        with st.chat_message("assistant", avatar="✨"):
            st.caption(f"**WorldX AI  •  {datetime.now().strftime('%H:%M')}**")
            try:
                engine = get_engine()
                with st.spinner("Đang suy nghĩ..."):
                    gen = stream_answer(engine, user_msg["content"])
                    first = next(gen, "")

                def full_stream():
                    if first:
                        yield first
                    yield from gen

                answer = st.write_stream(full_stream())
            except Exception as e:
                answer = f"Xin lỗi, đã có lỗi xảy ra: {e}"
                st.markdown(answer)

        if not isinstance(answer, str):
            answer = "".join(map(str, answer))

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
                "time": datetime.now().strftime("%H:%M"),
            }
        )
        status_slot.markdown(status_html(False), unsafe_allow_html=True)
        st.rerun()  # vẽ lại để tin nhắn mới có nút "Sao chép"

st.caption("Nhấn Enter để gửi  •  WorldX AI luôn sẵn sàng giải đáp cùng bạn")