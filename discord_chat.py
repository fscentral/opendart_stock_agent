"""
Discord 스타일 채팅 인터페이스 Streamlit 앱
"""
import streamlit as st
from datetime import datetime
import json
import os

# 페이지 설정
st.set_page_config(
    page_title="25-2차 포스코그룹 AI활용전문가 과정",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 다크 테마 CSS
DISCORD_CSS = """
<style>
    /* 전체 배경 */
    .stApp {
        background-color: #36393f;
        color: #dcddde;
    }
    
    /* 메인 컨테이너 */
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
        background-color: #36393f;
    }
    
    /* 사이드바 스타일 */
    [data-testid="stSidebar"] {
        background-color: #2f3136;
        color: #dcddde;
    }
    
    [data-testid="stSidebar"] .css-1d391kg {
        background-color: #2f3136;
    }
    
    /* 채널 목록 스타일 */
    .channel-item {
        padding: 6px 8px;
        margin: 2px 0;
        border-radius: 4px;
        cursor: pointer;
        color: #96989d;
        font-size: 16px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    .channel-item:hover {
        background-color: #3c3f44;
        color: #dcddde;
    }
    
    .channel-item.active {
        background-color: #393c43;
        color: #ffffff;
    }
    
    .channel-icon {
        font-size: 20px;
    }
    
    /* 채팅 메시지 스타일 */
    .message-container {
        padding: 8px 16px;
        margin: 4px 0;
        border-radius: 4px;
        background-color: transparent;
    }
    
    .message-container:hover {
        background-color: #32353b;
    }
    
    .message-header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 4px;
    }
    
    .message-author {
        font-weight: 600;
        color: #ffffff;
        font-size: 16px;
    }
    
    .message-timestamp {
        color: #72767d;
        font-size: 12px;
    }
    
    .message-content {
        color: #dcddde;
        font-size: 15px;
        line-height: 1.375;
        word-wrap: break-word;
    }
    
    .message-reactions {
        display: flex;
        gap: 4px;
        margin-top: 4px;
    }
    
    .reaction {
        background-color: #2f3136;
        border: 1px solid #202225;
        border-radius: 4px;
        padding: 2px 6px;
        font-size: 12px;
        color: #b9bbbe;
        cursor: pointer;
    }
    
    .reaction:hover {
        background-color: #393c43;
    }
    
    /* 날짜 구분선 */
    .date-separator {
        text-align: center;
        margin: 20px 0;
        color: #72767d;
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    /* 입력 필드 스타일 */
    .message-input-container {
        background-color: #40444b;
        border-radius: 8px;
        padding: 12px;
        margin-top: 16px;
    }
    
    /* 사용자 목록 스타일 */
    .user-item {
        padding: 4px 8px;
        margin: 2px 0;
        border-radius: 4px;
        color: #96989d;
        font-size: 14px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    .user-status {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #43b581;
    }
    
    .user-status.offline {
        background-color: #747f8d;
    }
    
    /* 활동 아이템 스타일 */
    .activity-item {
        padding: 4px 8px;
        margin: 2px 0;
        color: #96989d;
        font-size: 12px;
    }
    
    /* 헤더 스타일 */
    .channel-header {
        background-color: #36393f;
        border-bottom: 1px solid #202225;
        padding: 16px;
        margin-bottom: 16px;
    }
    
    .channel-title {
        color: #ffffff;
        font-size: 20px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    /* Streamlit 기본 요소 스타일 오버라이드 */
    .stTextInput > div > div > input {
        background-color: #40444b;
        color: #dcddde;
        border: none;
    }
    
    .stButton > button {
        background-color: #5865f2;
        color: #ffffff;
        border: none;
        border-radius: 4px;
    }
    
    .stButton > button:hover {
        background-color: #4752c4;
    }
    
    /* 스크롤바 스타일 */
    ::-webkit-scrollbar {
        width: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #2f3136;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #202225;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: #1a1c1f;
    }
</style>
"""

# 샘플 데이터
SAMPLE_CHANNELS = {
    "이벤트": [],
    "일반": [],
    "채팅 채널": [
        {"name": "전체_공지", "icon": "📢", "type": "text"},
        {"name": "전체_운영문의", "icon": "🔊", "type": "text", "active": True},
        {"name": "전체_학습문의", "icon": "💬", "type": "text"},
        {"name": "전체_자유", "icon": "💬", "type": "text"},
        {"name": "채널입장알림", "icon": "🔔", "type": "text"},
    ],
    "본학습": [],
    "스터디": [
        {"name": "파이썬-기초다지기-월요일-수...", "icon": "💬", "type": "text"},
        {"name": "llm-및-에이전트-기초-초급-월...", "icon": "💬", "type": "text"},
        {"name": "머신러닝·딥러닝-기본", "icon": "💬", "type": "text"},
        {"name": "llm-기반-에이전트-실전·응용-...", "icon": "💬", "type": "text"},
        {"name": "컴퓨터-비전-기본·실습-목요일", "icon": "💬", "type": "text"},
        {"name": "자율학습", "icon": "💬", "type": "text"},
    ]
}

SAMPLE_MESSAGES = [
    {
        "author": "백인준(사무계)",
        "timestamp": "2025-11-10 16:16",
        "content": "과제 제안서 순차 코칭 및 코치 배정 관련해서 문의드립니다.",
        "reactions": []
    },
    {
        "author": "이다은 (팀스파르타 운영진)",
        "timestamp": "2025-11-10 16:16",
        "content": "멘토링은 순차적으로 진행되고 있으며, 오늘 작성 완료하신 분들께 프로세스 안내 드릴 예정입니다.",
        "reactions": []
    },
    {
        "author": "백인준(사무계)",
        "timestamp": "2025-11-10 16:35",
        "content": "감사합니다.",
        "reactions": []
    },
    {
        "author": "윤성민(사무계)",
        "timestamp": "2025-11-10 22:13",
        "content": "Notion 대시보드 로그인 관련 문의드립니다. 개인 Notion으로 리다이렉트되어 미니프로젝트/제안서 편집 연결이 안 됩니다.",
        "reactions": []
    },
    {
        "author": "이다은(팀스파르타 운영진)",
        "timestamp": "2025-11-10 22:16",
        "content": "현재 사용 중인 Notion 계정(이메일 주소) 알려주시면 확인해드리겠습니다.",
        "reactions": []
    },
    {
        "author": "윤성민(사무계)",
        "timestamp": "2025-11-10 22:16",
        "content": "scv0317@gmail.com",
        "reactions": []
    },
    {
        "author": "이다은(팀스파르타 운영진)",
        "timestamp": "2025-11-10 22:20",
        "content": "https://www.notion.so/teamsparta/28b2dc3ef5148016b9f5fa1911c450fc?source=copy_link\n이 링크로 접속해보시겠어요?",
        "reactions": []
    },
    {
        "author": "허진혁(기술계)",
        "timestamp": "2025-11-18 15:18",
        "content": "사내망 사용할 곳이 있나요?",
        "reactions": []
    },
    {
        "author": "안서희(인재창조원)",
        "timestamp": "2025-11-18 15:20",
        "content": "입학식 진행했던 러닝센터 건물에 있습니다. Wi-Fi(SE-BU-WLAN)에 포스코 계정으로 연결하시고, 2-3층 라운지에 공용 PC가 있습니다. 사내망은 내부 PC로만 연결 가능합니다.",
        "reactions": ["👍", "😊"]
    },
]

SAMPLE_USERS = {
    "온라인": [
        {"name": "강수혁(기술계 코치)", "status": "online", "activity": None},
        {"name": "사무계 강사 조예찬", "status": "online", "activity": None},
        {"name": "이승호(기술계)", "status": "online", "activity": None},
        {"name": "임대건(기술계 코치)", "status": "online", "activity": "Comet"},
        {"name": "콥스랩-류태선", "status": "online", "activity": None},
    ],
    "오프라인": [
        {"name": "RyanPo", "status": "offline"},
        {"name": "강민우(기술계)", "status": "offline"},
        {"name": "강요섭(사무계)", "status": "offline"},
        {"name": "강형근(사무계)", "status": "offline"},
        {"name": "고미송(사무계코치)", "status": "offline"},
        {"name": "권민지", "status": "offline"},
    ]
}

SAMPLE_ACTIVITIES = [
    {"user": "윤주성(사무계)", "activity": "Wordle", "icon": "🟩", "time": "2일 전"},
    {"user": "임대건(기술계 코치)", "activity": "Comet", "icon": "🔵", "time": "43:08:02 연속 57일"},
    {"user": "윤주성(사무계)", "activity": "Comet", "icon": "🔵", "time": "2일 전", "popular": True},
]


def init_session_state():
    """세션 상태 초기화"""
    if 'messages' not in st.session_state:
        st.session_state.messages = SAMPLE_MESSAGES.copy()
    if 'selected_channel' not in st.session_state:
        st.session_state.selected_channel = "전체_운영문의"
    if 'users' not in st.session_state:
        st.session_state.users = SAMPLE_USERS.copy()


def render_channel_list():
    """채널 목록 렌더링"""
    st.markdown("### 25-2차 포스코그룹 AI활용전문가...")
    st.markdown("---")
    
    for category, channels in SAMPLE_CHANNELS.items():
        if channels:
            st.markdown(f"**{category}**")
            for channel in channels:
                is_active = channel.get("active", False) or channel["name"] == st.session_state.selected_channel
                active_class = "active" if is_active else ""
                icon = channel.get("icon", "💬")
                
                if st.button(
                    f"{icon} {channel['name']}",
                    key=f"channel_{channel['name']}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary"
                ):
                    st.session_state.selected_channel = channel["name"]
                    st.rerun()


def render_message(message, index):
    """메시지 렌더링"""
    author = message.get("author", "Unknown")
    timestamp = message.get("timestamp", "")
    content = message.get("content", "")
    reactions = message.get("reactions", [])
    
    col1, col2 = st.columns([0.95, 0.05])
    
    with col1:
        st.markdown(f"""
        <div class="message-container">
            <div class="message-header">
                <span class="message-author">{author}</span>
                <span class="message-timestamp">{timestamp}</span>
            </div>
            <div class="message-content">{content}</div>
            {f'<div class="message-reactions">' + ''.join([f'<span class="reaction">{r}</span>' for r in reactions]) + '</div>' if reactions else ''}
        </div>
        """, unsafe_allow_html=True)
    
    # 날짜 구분선 (첫 메시지이거나 날짜가 바뀔 때)
    if index == 0 or (index > 0 and SAMPLE_MESSAGES[index-1].get("timestamp", "").split()[0] != timestamp.split()[0]):
        date_str = datetime.strptime(timestamp.split()[0], "%Y-%m-%d").strftime("%Y년 %m월 %d일")
        st.markdown(f'<div class="date-separator">{date_str}</div>', unsafe_allow_html=True)


def render_user_list():
    """사용자 목록 렌더링"""
    # 활동 섹션
    st.markdown("### 활동 - 3")
    for activity in SAMPLE_ACTIVITIES:
        activity_text = f"{activity['user']} - {activity['activity']}"
        if activity.get('popular'):
            activity_text += " (인기)"
        st.markdown(f"<div class='activity-item'>{activity['icon']} {activity_text} {activity['time']}</div>", unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 온라인 사용자
    st.markdown("### 온라인 - 5")
    for user in SAMPLE_USERS["온라인"]:
        status_class = "user-status"
        activity_text = f" - {user['activity']}" if user.get('activity') else ""
        st.markdown(f"""
        <div class="user-item">
            <div class="{status_class}"></div>
            <span>{user['name']}{activity_text}</span>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 오프라인 사용자
    st.markdown("### 오프라인 - 65")
    for user in SAMPLE_USERS["오프라인"][:10]:  # 처음 10명만 표시
        st.markdown(f"""
        <div class="user-item">
            <div class="user-status offline"></div>
            <span>{user['name']}</span>
        </div>
        """, unsafe_allow_html=True)


def main():
    """메인 함수"""
    st.markdown(DISCORD_CSS, unsafe_allow_html=True)
    init_session_state()
    
    # 레이아웃: 왼쪽 사이드바, 중앙 채팅, 오른쪽 사이드바
    col1, col2, col3 = st.columns([0.2, 0.6, 0.2])
    
    # 왼쪽 사이드바 - 채널 목록
    with col1:
        render_channel_list()
        
        # 하단 사용자 정보
        st.markdown("---")
        st.markdown("**사무계 강사 조예찬**")
        st.markdown("온라인")
    
    # 중앙 영역 - 채팅
    with col2:
        # 채널 헤더
        st.markdown(f"""
        <div class="channel-header">
            <div class="channel-title">
                <span>🔊</span>
                <span># {st.session_state.selected_channel}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # 메시지 목록
        messages_container = st.container()
        with messages_container:
            for i, message in enumerate(st.session_state.messages):
                render_message(message, i)
        
        # 메시지 입력
        st.markdown("---")
        input_col1, input_col2 = st.columns([0.9, 0.1])
        
        with input_col1:
            user_input = st.text_input(
                f"# {st.session_state.selected_channel}에 메시지 보내기",
                key="message_input",
                label_visibility="collapsed",
                placeholder=f"# {st.session_state.selected_channel}에 메시지 보내기"
            )
        
        with input_col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("📎", help="파일 첨부"):
                pass
            if st.button("😊", help="이모지"):
                pass
        
        # 메시지 전송
        if user_input:
            new_message = {
                "author": "사무계 강사 조예찬",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "content": user_input,
                "reactions": []
            }
            st.session_state.messages.append(new_message)
            st.rerun()
    
    # 오른쪽 사이드바 - 사용자 목록
    with col3:
        render_user_list()


if __name__ == "__main__":
    main()


