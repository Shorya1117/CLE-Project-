"""
Login / Signup View
====================
Editorial authentication gateway supporting:
- Direct email + password sign in
- Candidate registration with password confirmation & strength validation
- Admin portal authentication
"""

import requests
import streamlit as st


def render():
    st.markdown("""
    <style>
        header[data-testid="stHeader"] { visibility: hidden; }
        .block-container { padding-top: 2rem !important; max-width: 980px !important; }

        .auth-editorial-panel {
            background-color: #141413;
            color: #F5F2EC;
            padding: 3rem 2.2rem;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            border-right: 1px solid #2A2A28;
        }

        .auth-editorial-panel h2 {
            font-family: 'Instrument Serif', Georgia, serif !important;
            font-size: 2.35rem !important;
            color: #F5F2EC !important;
            line-height: 1.15 !important;
            margin: 1rem 0 0.8rem 0 !important;
            font-weight: 400 !important;
        }

        .auth-editorial-panel p {
            color: #A8A49C !important;
            font-size: 0.92rem !important;
            line-height: 1.65 !important;
        }

        .auth-header-label {
            font-family: 'Instrument Serif', Georgia, serif;
            font-size: 2.1rem;
            color: #141413;
            margin-bottom: 0.3rem;
            font-weight: 400;
        }

        .auth-sub-label {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            color: #8A8780;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 1.5rem;
        }
    </style>
    """, unsafe_allow_html=True)

    # -------- Session-state defaults --------
    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "signin"  # 'signin' | 'signup'

    api_base = st.session_state.get("api_base_url", "http://127.0.0.1:8000")

    col_side, col_form = st.columns([5, 6], gap="large")

    # ================================================================
    #  LEFT EDITORIAL PANEL
    # ================================================================
    with col_side:
        if st.session_state.auth_mode == "signup":
            panel_tag = "REGISTRATION // NEW CANDIDATE"
            panel_title = "Join Personal Learning and Skill-Gap Analysis Agent"
            panel_desc = (
                "Create an account to access RAG-grounded syllabus tutoring, "
                "curated topic question banks, and adaptive AI audio interviews."
            )
        else:
            panel_tag = "ACCESS // SIGN IN"
            panel_title = "Personal Learning and Skill-Gap Analysis Agent"
            panel_desc = (
                "An end-to-end preparation engine coupling hybrid RAG retrieval, "
                "topic-structured question banks, and adaptive AI audio interviews."
            )

        st.markdown(
            f"""
            <div class="auth-editorial-panel" style="border-radius: 6px;">
                <div>
                    <span class="editorial-tag" style="background: rgba(255,255,255,0.1); color: #F5F2EC;">{panel_tag}</span>
                    <h2>{panel_title}</h2>
                    <p>{panel_desc}</p>
                </div>
                <div style="border-top: 1px solid rgba(255,255,255,0.12); padding-top: 1.2rem; margin-top: 2rem;">
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: #8A8780; letter-spacing: 0.05em; line-height: 1.5;">
                        PROJECT: INTERNSHIP<br>
                        SECURITY: BCRYPT PASSWORD HASHING<br>
                        AI ENGINE: GROQ WHISPER + LLAMA / RAG
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ================================================================
    #  RIGHT FORM PANEL
    # ================================================================
    with col_form:
        # ------------------------------------------------------------
        #  SIGN UP MODE
        # ------------------------------------------------------------
        if st.session_state.auth_mode == "signup":
            st.markdown('<div class="auth-header-label">Candidate Registration</div>', unsafe_allow_html=True)
            st.markdown('<div class="auth-sub-label">CREATE ACCOUNT WITH EMAIL & PASSWORD</div>', unsafe_allow_html=True)

            with st.form("signup_form"):
                name = st.text_input("Full Name", placeholder="e.g. Prateek Goswami", key="su_name")
                email = st.text_input("Email Address", placeholder="e.g. prateek@jklu.edu.in", key="su_email")
                password = st.text_input(
                    "Password (min 8 chars, letters + numbers)",
                    type="password",
                    placeholder="••••••••",
                    key="su_pass",
                )
                confirm_pw = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="••••••••",
                    key="su_confirm_pass",
                )
                signup_btn = st.form_submit_button("CREATE ACCOUNT →", type="primary", use_container_width=True)

            if signup_btn:
                if not name.strip():
                    st.error("Full name is required.")
                elif not email or "@" not in email:
                    st.error("Enter a valid email address.")
                elif len(password) < 8:
                    st.error("Password must be at least 8 characters long.")
                elif password != confirm_pw:
                    st.error("Passwords do not match.")
                else:
                    with st.spinner("Creating your account…"):
                        try:
                            resp = requests.post(
                                f"{api_base}/api/v1/auth/signup",
                                json={
                                    "name": name.strip(),
                                    "email": email.strip(),
                                    "password": password,
                                    "confirm_password": confirm_pw,
                                },
                                timeout=20,
                            )
                            if resp.status_code == 200:
                                data = resp.json()
                                st.session_state.session_token = data["session_token"]
                                st.session_state.user_email = data["email"]
                                st.session_state.auth_mode = "signin"
                                st.success("✅ Account created! Welcome.")
                                st.rerun()
                            else:
                                st.error(f"❌ {resp.json().get('detail', 'Signup failed')}")
                        except requests.ConnectionError:
                            st.error(f"❌ Backend service unreachable at {api_base}.")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")

            st.markdown("<div style='margin-top: 0.8rem;'></div>", unsafe_allow_html=True)
            if st.button("ALREADY REGISTERED? SIGN IN", key="go_signin", use_container_width=True, type="secondary"):
                st.session_state.auth_mode = "signin"
                st.rerun()
            return

        # ------------------------------------------------------------
        #  SIGN IN MODE
        # ------------------------------------------------------------
        st.markdown('<div class="auth-header-label">Sign In</div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-sub-label">SIGN IN WITH YOUR EMAIL & PASSWORD</div>', unsafe_allow_html=True)

        with st.form("signin_form"):
            email = st.text_input("Email Address", placeholder="e.g. prateek@jklu.edu.in", key="si_email")
            password = st.text_input("Password", type="password", placeholder="••••••••", key="si_pass")
            signin_btn = st.form_submit_button("AUTHENTICATE →", type="primary", use_container_width=True)

        if signin_btn:
            if not email or "@" not in email:
                st.error("Enter a valid email address.")
            elif not password:
                st.error("Password cannot be blank.")
            else:
                with st.spinner("Validating credentials…"):
                    try:
                        resp = requests.post(
                            f"{api_base}/api/v1/auth/signin",
                            json={"email": email.strip(), "password": password},
                            timeout=20,
                        )
                        if resp.status_code == 200:
                            data = resp.json()
                            if data.get("is_admin"):
                                st.session_state.admin_token = data["admin_token"]
                                st.session_state.admin_mode = True
                                st.success("✅ Admin session authenticated.")
                                st.rerun()
                            elif data.get("session_token"):
                                st.session_state.session_token = data["session_token"]
                                st.session_state.user_email = data["email"]
                                st.success("✅ Signed in successfully.")
                                st.rerun()
                            else:
                                st.error("❌ Unexpected response from authentication service.")
                        else:
                            st.error(f"❌ {resp.json().get('detail', 'Authentication failed')}")
                    except requests.ConnectionError:
                        st.error(f"❌ Connection refused. Ensure FastAPI backend is active at {api_base}.")
                    except Exception as e:
                        st.error(f"Error: {str(e)}")

        st.markdown("<div style='margin-top: 0.8rem;'></div>", unsafe_allow_html=True)
        if st.button("NEW CANDIDATE? REGISTER", key="go_signup", use_container_width=True, type="secondary"):
            st.session_state.auth_mode = "signup"
            st.rerun()
