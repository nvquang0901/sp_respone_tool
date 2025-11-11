import streamlit as st
import asyncio
import aiohttp
import random
import json
import pandas as pd
import ssl
import io

# ========== Streamlit UI ==========
st.set_page_config(page_title="SP Query Tool", page_icon="🧠", layout="centered")
st.title("Chat Support Respone Tool")

# Mapping giữa nhãn hiển thị và domain thật
domain_options = {
    "https://web-sit.aibuddy.vn/chat": "https://fastapi-sit.aibuddy.vn",
    "https://web.test.aibuddy.vn/chat": "https://fastapi.test.aibuddy.vn"    
}

env_choice = st.selectbox("Chọn môi trường để test:", list(domain_options.keys()))
base_domain = domain_options[env_choice]

CHAT_API = f"{base_domain}/api/chat/chat"

# ========== Hàm gửi Chat ==========
async def send_chat(session, i, prompt):
    history = json.dumps([
        {"role": "assistant", "content": "Xin chào! Tôi là AI Buddy của bạn. Tôi có thể giúp bạn học tập và trả lời các câu hỏi. Bạn cũng có thể gửi file âm thanh hoặc ảnh cho tôi. Bạn cần hỗ trợ gì hôm nay"},
        {"role": "user", "content": prompt}
    ])
    class_name = random.randint(1, 12)
    form = aiohttp.FormData()
    form.add_field("user_id", f"user_{i}")
    form.add_field("conversation_id", f"conv_{i}")
    form.add_field("query", prompt)
    form.add_field("class_name", str(class_name))
    form.add_field("history", history)

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    async with session.post(CHAT_API, data=form, ssl=ssl_context) as resp:
        try:
            res = await resp.json()
        except Exception:
            text = await resp.text()
            res = {"error": text}

    return res.get("reply", "")

# ========== Main workflow ==========
async def evaluate(prompts, progress_placeholder):
    results = []

    progress_bar = st.progress(0)
    total = len(prompts)

    async with aiohttp.ClientSession(headers={"Accept-Encoding": "gzip, deflate"}) as session:
        for i, prompt in enumerate(prompts, start=1):
            progress_placeholder.write(f"🟢 Đang gửi câu {i}/{total}: **{prompt[:50]}...**")
            reply = await send_chat(session, i, prompt)
            results.append({
                "Index": i,
                "Prompt": prompt,
                "Reply": reply
            })

            # Cập nhật progress bar
            progress_bar.progress(i / total)

    df = pd.DataFrame(results)
    return df

# ========== Nhập câu hỏi ==========
st.markdown("### 📝 Nhập danh sách câu hỏi:")
input_mode = st.radio("Chọn cách nhập:", ["Nhập thủ công", "Upload file .txt"])

if input_mode == "Nhập thủ công":
    text_input = st.text_area("Nhập mỗi câu hỏi 1 dòng:")
    prompts = [p.strip() for p in text_input.split("\n") if p.strip()]
else:
    uploaded = st.file_uploader("Tải file .txt (mỗi dòng 1 câu hỏi):", type=["txt"])
    if uploaded:
        prompts = uploaded.read().decode("utf-8").splitlines()
        st.success(f"✅ Đã đọc {len(prompts)} câu hỏi từ file")
    else:
        prompts = []

# ========== Chạy đánh giá ==========
if st.button("🚀 Bắt đầu đánh giá", disabled=len(prompts) == 0 or base_domain == ""):
    progress_placeholder = st.empty()
    
    df_results = asyncio.run(evaluate(prompts, progress_placeholder))
    
    st.success(f"✅ Hoàn tất đánh giá {len(prompts)} câu hỏi")
    st.dataframe(df_results, use_container_width=True)

    # ================== Xuất CSV chuẩn tiếng Việt ==================
    # flatten JSON Reply: chỉ lấy nội dung reply
    df_csv = df_results.copy()
    df_csv["Reply"] = df_csv["Reply"].astype(str)  # đảm bảo Unicode

    # Tạo CSV trong memory buffer với utf-8-sig
    
    df_results["Reply"] = df_results["Reply"].astype(str)

    # Tạo file Excel trong memory
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_results.to_excel(writer, index=False, sheet_name="Chat Results")
    buffer.seek(0)

    st.download_button(
        "⬇️ Tải file Excel",
        data=buffer,
        file_name="chat_respone_results.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )