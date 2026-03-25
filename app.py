from io import StringIO
from pathlib import Path

import pandas as pd
import streamlit as st

from email_automator import (
    DEFAULT_BODY_TEMPLATE,
    DEFAULT_SUBJECT_TEMPLATE,
    REQUIRED_COLUMNS,
    build_email,
    normalize_dataframe,
    run_automation,
)


st.set_page_config(
    page_title="Mail Automation Studio",
    page_icon="mail",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=Manrope:wght@400;500;600;700&display=swap');

        :root {
            --bg-1: #04111f;
            --bg-2: #0b2a3f;
            --bg-3: #1d6f7a;
            --glass: rgba(255, 255, 255, 0.10);
            --glass-strong: rgba(255, 255, 255, 0.16);
            --stroke: rgba(255, 255, 255, 0.18);
            --text: #eef6ff;
            --muted: #aac3d8;
            --accent: #8df3cf;
            --accent-2: #7db7ff;
            --danger: #ff7a90;
        }

        html, body, [class*="css"]  {
            font-family: 'Manrope', sans-serif;
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(125, 183, 255, 0.24), transparent 34%),
                radial-gradient(circle at top right, rgba(141, 243, 207, 0.18), transparent 30%),
                linear-gradient(140deg, var(--bg-1), var(--bg-2) 52%, var(--bg-3));
            color: var(--text);
        }

        .stApp::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background-image:
                linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
            background-size: 42px 42px;
            mask-image: linear-gradient(to bottom, rgba(0,0,0,.35), rgba(0,0,0,.9));
        }

        section[data-testid="stSidebar"] {
            background: rgba(4, 17, 31, 0.72);
            backdrop-filter: blur(20px);
            border-right: 1px solid var(--stroke);
        }

        .glass-card {
            padding: 1.4rem;
            border-radius: 24px;
            background: linear-gradient(180deg, rgba(255,255,255,0.14), rgba(255,255,255,0.07));
            border: 1px solid var(--stroke);
            box-shadow: 0 20px 50px rgba(3, 8, 20, 0.30);
            backdrop-filter: blur(18px);
            animation: floatIn .55s ease;
        }

        .hero-card {
            padding: 2rem 2.2rem;
            border-radius: 30px;
            background:
                radial-gradient(circle at top right, rgba(141,243,207,0.18), transparent 24%),
                linear-gradient(135deg, rgba(255,255,255,0.16), rgba(255,255,255,0.07));
            border: 1px solid rgba(255,255,255,0.20);
            box-shadow: 0 30px 70px rgba(3, 8, 20, 0.34);
            backdrop-filter: blur(20px);
            animation: floatIn .75s ease;
        }

        .hero-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: clamp(2rem, 3vw, 3.4rem);
            font-weight: 700;
            line-height: 1;
            margin-bottom: 0.7rem;
            color: white;
        }

        .hero-copy, .mini-copy {
            color: var(--muted);
            font-size: 0.98rem;
            line-height: 1.7;
        }

        .metric-row {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 1rem;
            margin-top: 1.25rem;
        }

        .metric-pill {
            padding: 1rem;
            border-radius: 20px;
            background: rgba(255,255,255,0.08);
            border: 1px solid rgba(255,255,255,0.13);
        }

        .metric-value {
            color: white;
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.6rem;
            font-weight: 700;
        }

        .metric-label {
            color: var(--muted);
            font-size: 0.85rem;
            margin-top: 0.25rem;
        }

        .section-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.15rem;
            font-weight: 700;
            color: white;
            margin-bottom: .3rem;
        }

        .token {
            display: inline-block;
            margin: .2rem .3rem .2rem 0;
            padding: .35rem .7rem;
            border-radius: 999px;
            background: rgba(125, 183, 255, 0.12);
            border: 1px solid rgba(125, 183, 255, 0.22);
            color: #d8e8ff;
            font-size: .82rem;
        }

        div[data-testid="stFileUploaderDropzone"] {
            border-radius: 22px;
            background: rgba(255,255,255,0.08);
            border: 1px dashed rgba(255,255,255,0.26);
            min-height: 180px;
        }

        div[data-baseweb="input"], div[data-baseweb="textarea"], .stTextInput input, .stTextArea textarea, .stNumberInput input {
            background: rgba(255,255,255,0.08) !important;
            color: white !important;
            border-radius: 16px !important;
        }

        .stButton > button, .stDownloadButton > button {
            border-radius: 999px;
            border: 1px solid rgba(255,255,255,0.18);
            background: linear-gradient(135deg, rgba(141,243,207,0.22), rgba(125,183,255,0.22));
            color: white;
            font-weight: 700;
            padding: .65rem 1.2rem;
            box-shadow: 0 18px 40px rgba(2, 10, 22, 0.24);
            transition: transform .2s ease, box-shadow .2s ease;
        }

        .stButton > button:hover, .stDownloadButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 20px 44px rgba(2, 10, 22, 0.30);
        }

        .status-ok {
            color: var(--accent);
            font-weight: 700;
        }

        .status-bad {
            color: var(--danger);
            font-weight: 700;
        }

        @keyframes floatIn {
            from { opacity: 0; transform: translateY(16px) scale(.985); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }

        @media (max-width: 900px) {
            .metric-row {
                grid-template-columns: 1fr;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(df: pd.DataFrame | None) -> None:
    rows = len(df) if df is not None else 0
    companies = df["company_name"].nunique() if df is not None and "company_name" in df else 0
    valid_resumes = 0
    if df is not None and "resume_path" in df:
        valid_resumes = sum(Path(path).is_file() for path in df["resume_path"])

    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-title">Mail Automation Studio</div>
            <div class="hero-copy">
                Upload your job-application CSV, tune the email template, preview personalized messages,
                and launch the automation from a polished control room built around your existing Python workflow.
            </div>
            <div class="metric-row">
                <div class="metric-pill">
                    <div class="metric-value">{rows}</div>
                    <div class="metric-label">Rows loaded</div>
                </div>
                <div class="metric-pill">
                    <div class="metric-value">{companies}</div>
                    <div class="metric-label">Unique companies</div>
                </div>
                <div class="metric-pill">
                    <div class="metric-value">{valid_resumes}</div>
                    <div class="metric-label">Resume paths found</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def parse_uploaded_csv(uploaded_file) -> pd.DataFrame:
    text = uploaded_file.getvalue().decode("utf-8")
    return pd.read_csv(StringIO(text))


def render_tokens() -> None:
    st.markdown('<div class="section-title">Template Variables</div>', unsafe_allow_html=True)
    for token in ["{company_name}", "{role}", "{job_id}", "{email_address}"]:
        st.markdown(f'<span class="token">{token}</span>', unsafe_allow_html=True)


def dataframe_download(df: pd.DataFrame) -> str:
    return df.to_csv(index=False).encode("utf-8")


def main() -> None:
    inject_styles()

    if "subject_template" not in st.session_state:
        st.session_state.subject_template = DEFAULT_SUBJECT_TEMPLATE
    if "body_template" not in st.session_state:
        st.session_state.body_template = DEFAULT_BODY_TEMPLATE
    if "applications_df" not in st.session_state:
        st.session_state.applications_df = None
    if "last_result" not in st.session_state:
        st.session_state.last_result = None

    with st.sidebar:
        st.markdown('<div class="section-title">Workflow Notes</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="mini-copy">
            Required CSV columns: <strong>hr_email</strong>, <strong>company_name</strong>,
            <strong>role</strong>, <strong>resume_path</strong>.<br><br>
            Optional column: <strong>job_id</strong>.<br><br>
            Resume paths can be relative, like <code>resume\\SDE.pdf</code>.
            </div>
            """,
            unsafe_allow_html=True,
        )
        min_delay = st.slider("Minimum delay between emails", 0, 30, 5, 1)
        max_delay = st.slider("Maximum delay between emails", min_delay, 60, max(min_delay, 15), 1)

    render_hero(st.session_state.applications_df)

    left_col, right_col = st.columns([1.08, 0.92], gap="large")

    with left_col:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">1. Upload Applications CSV</div>', unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Drop your CSV here", type=["csv"], label_visibility="collapsed")

        sample_df = pd.DataFrame(
            [
                {
                    "hr_email": "hr@example.com",
                    "company_name": "Acme Labs",
                    "role": "Frontend Developer",
                    "resume_path": "resume\\SDE.pdf",
                    "job_id": "ACM-204",
                }
            ]
        )
        st.download_button(
            "Download sample CSV",
            data=dataframe_download(sample_df),
            file_name="sample_applications.csv",
            mime="text/csv",
        )

        if uploaded_file is not None:
            try:
                raw_df = parse_uploaded_csv(uploaded_file)
                normalized_df = normalize_dataframe(raw_df)
                st.session_state.applications_df = normalized_df
                st.success("CSV validated successfully.")
            except Exception as exc:
                st.session_state.applications_df = None
                st.error(str(exc))

        df = st.session_state.applications_df
        if df is not None:
            missing_files = [path for path in df["resume_path"] if not Path(path).is_file()]
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.markdown(
                f"""
                <div class="mini-copy">
                    Required fields present: <span class="status-ok">{", ".join(sorted(REQUIRED_COLUMNS))}</span><br>
                    Resume files missing: <span class="{'status-bad' if missing_files else 'status-ok'}">{len(missing_files)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">2. Customize The Email Template</div>', unsafe_allow_html=True)
        render_tokens()
        st.session_state.subject_template = st.text_input(
            "Email subject",
            value=st.session_state.subject_template,
            placeholder="Application for {role} Position at {company_name}",
        )
        st.session_state.body_template = st.text_area(
            "HTML email body",
            value=st.session_state.body_template,
            height=340,
        )
        if st.button("Reset to default template"):
            st.session_state.subject_template = DEFAULT_SUBJECT_TEMPLATE
            st.session_state.body_template = DEFAULT_BODY_TEMPLATE
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with right_col:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">3. Live Preview</div>', unsafe_allow_html=True)
        df = st.session_state.applications_df
        if df is not None and not df.empty:
            preview_index = st.slider("Preview row", 1, len(df), 1)
            preview_row = df.iloc[preview_index - 1]
            subject, html_body = build_email(
                company_name=preview_row["company_name"],
                role=preview_row["role"],
                job_id=preview_row["job_id"] if "job_id" in df.columns else "",
                subject_template=st.session_state.subject_template,
                body_template=st.session_state.body_template,
            )
            st.text_input("Rendered subject", value=subject, disabled=True)
            st.caption(f"To: {preview_row['hr_email']} | Resume: {preview_row['resume_path']}")
            st.components.v1.html(html_body, height=470, scrolling=True)
        else:
            st.info("Upload a valid CSV to preview a personalized email.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">4. Launch Automation</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="mini-copy">
            This uses the same SMTP credentials from <code>config.py</code>. Before sending,
            make sure your Gmail app password is valid and your resume paths point to real files.
            </div>
            """,
            unsafe_allow_html=True,
        )

        can_send = st.session_state.applications_df is not None and len(st.session_state.applications_df) > 0
        if st.button("Send emails now", disabled=not can_send, use_container_width=True):
            progress_bar = st.progress(0)
            status_box = st.empty()
            event_log = st.empty()
            history: list[str] = []

            def update_progress(event: dict) -> None:
                progress = int((event["current"] / event["total"]) * 100)
                progress_bar.progress(progress)
                row = event["row"]
                status_box.markdown(
                    f"Processing {event['current']} of {event['total']}: `{row['hr_email']}` -> **{event['status']}**"
                )
                history.insert(0, f"{row['company_name']} | {row['role']} | {row['status']}")
                event_log.markdown("\n".join(f"- {item}" for item in history[:8]))

            try:
                result = run_automation(
                    dataframe=st.session_state.applications_df,
                    min_delay=min_delay,
                    max_delay=max_delay,
                    subject_template=st.session_state.subject_template,
                    body_template=st.session_state.body_template,
                    progress_callback=update_progress,
                )
                st.session_state.last_result = result
                progress_bar.progress(100)
                st.success(
                    f"Finished sending. Sent: {result['sent']} | Failed: {result['failed']} | Total: {result['total']}"
                )
            except Exception as exc:
                st.error(f"Automation stopped: {exc}")

        if st.session_state.last_result:
            result = st.session_state.last_result
            st.markdown(
                f"""
                <div class="mini-copy">
                Last run summary: <span class="status-ok">{result['sent']} sent</span>,
                <span class="status-bad">{result['failed']} failed</span>.<br>
                Tracking log: <code>{result['tracking_path']}</code>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
