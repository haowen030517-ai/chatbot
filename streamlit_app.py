import streamlit as st
from openai import OpenAI, OpenAIError

# 页面标题和说明
st.title("💬 聊天机器人")
st.write(
    "这是一个用 Streamlit 和 OpenAI 做的简单聊天机器人。"
    "在左侧输入你的 OpenAI API Key 后，就可以开始聊天。"
)

# 侧边栏设置
with st.sidebar:
    st.header("设置")

    # 优先读取 Streamlit secrets，没有时让用户手动输入
    try:
        saved_api_key = st.secrets.get("OPENAI_API_KEY", "")
    except Exception:
        saved_api_key = ""

    openai_api_key = st.text_input(
        "OpenAI API Key",
        value=saved_api_key,
        type="password",
        help="API Key 只会用来调用 OpenAI，不会显示在聊天记录里。",
    )

    model = st.selectbox(
        "选择模型",
        ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
        index=0,
        help="gpt-4o-mini 速度快、价格低，适合日常学习和测试。",
    )

    system_prompt = st.text_area(
        "系统提示词",
        value="你是一个友好、耐心的中文助手，回答要清楚、简洁，适合初学者理解。",
        help="这里可以设定机器人的性格和回答风格。",
    )

    if st.button("清空聊天记录"):
        st.session_state.messages = []
        st.rerun()

if not openai_api_key:
    st.info("请先在左侧输入 OpenAI API Key。", icon="🗝️")
else:
    client = OpenAI(api_key=openai_api_key)

    # 保存聊天记录，避免页面刷新后消失
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 显示已有聊天记录
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 聊天输入框
    if prompt := st.chat_input("你想聊什么？"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 只发送最近 20 条消息，避免历史太长导致请求变慢、变贵
        recent_messages = st.session_state.messages[-20:]
        messages_for_api = [
            {"role": "system", "content": system_prompt},
            *[
                {"role": message["role"], "content": message["content"]}
                for message in recent_messages
            ],
        ]

        try:
            stream = client.chat.completions.create(
                model=model,
                messages=messages_for_api,
                stream=True,
            )

            with st.chat_message("assistant"):
                response = st.write_stream(stream)

            st.session_state.messages.append(
                {"role": "assistant", "content": response}
            )

        except OpenAIError as error:
            # 出错时移除刚才的问题，方便用户修正后重新发送
            st.session_state.messages.pop()
            st.error(
                "调用 OpenAI 时出错了，请检查 API Key、账户额度和网络后重试。"
                f"\n\n错误信息：{error}"
            )
