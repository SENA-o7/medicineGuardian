"""
Authentication System
=====================
User login, session management, password hashing
"""

import bcrypt
import streamlit as st
from typing import Optional, Dict
from shared.database import db


class AuthManager:
    """Handles authentication and session management"""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

    @staticmethod
    def login(username: str, password: str) -> Optional[Dict]:
        """
        Authenticate user and return user info if successful.

        Returns:
            User dict if successful, None if failed
        """
        user = db.get_user_by_username(username)

        if not user:
            return None

        if not AuthManager.verify_password(password, user['password_hash']):
            return None

        return user

    @staticmethod
    def init_session_state():
        """Initialize session state variables"""
        if 'authenticated' not in st.session_state:
            st.session_state.authenticated = False

        if 'user_id' not in st.session_state:
            st.session_state.user_id = None

        if 'username' not in st.session_state:
            st.session_state.username = None

        if 'role' not in st.session_state:
            st.session_state.role = None

        if 'full_name' not in st.session_state:
            st.session_state.full_name = None

    @staticmethod
    def set_session(user: Dict):
        """Set session variables after successful login"""
        st.session_state.authenticated = True
        st.session_state.user_id = user['id']
        st.session_state.username = user['username']
        st.session_state.role = user['role']
        st.session_state.full_name = user['full_name']

    @staticmethod
    def clear_session():
        """Clear session (logout)"""
        st.session_state.authenticated = False
        st.session_state.user_id = None
        st.session_state.username = None
        st.session_state.role = None
        st.session_state.full_name = None

    @staticmethod
    def is_authenticated() -> bool:
        """Check if user is authenticated"""
        return st.session_state.get('authenticated', False)

    @staticmethod
    def require_authentication(required_role: str = None):
        """
        Require authentication for a page.
        Redirects to login if not authenticated.

        Args:
            required_role: If specified, checks if user has this role
        """
        AuthManager.init_session_state()

        if not AuthManager.is_authenticated():
            st.warning("⚠️ Lütfen giriş yapın")
            st.stop()

        if required_role and st.session_state.role != required_role:
            st.error(f"❌ Bu sayfaya erişim yetkiniz yok. Gerekli rol: {required_role}")
            st.stop()

    @staticmethod
    def show_login_form(portal_type: str = "patient"):
        """
        Display login form.

        Args:
            portal_type: "patient" or "doctor"
        """
        AuthManager.init_session_state()

        st.title("🔐 Giriş Yap")

        if portal_type == "patient":
            st.info("👤 Hasta Girişi")
        else:
            st.info("👨‍⚕️ Doktor Girişi")

        with st.form("login_form"):
            username = st.text_input("Kullanıcı Adı")
            password = st.text_input("Şifre", type="password")
            submit = st.form_submit_button("Giriş Yap")

            if submit:
                if not username or not password:
                    st.error("❌ Kullanıcı adı ve şifre gerekli")
                    return False

                user = AuthManager.login(username, password)

                if not user:
                    st.error("❌ Kullanıcı adı veya şifre hatalı")
                    return False

                # Check role matches portal
                expected_role = "patient" if portal_type == "patient" else "doctor"
                if user['role'] != expected_role:
                    st.error(f"❌ Bu portal için yetkiniz yok. Lütfen {expected_role} portalını kullanın.")
                    return False

                # Set session
                AuthManager.set_session(user)
                st.success(f"✅ Hoş geldiniz, {user['full_name']}!")
                st.rerun()

        return False


# Quick access functions
def require_auth(role: str = None):
    """Shortcut to require authentication"""
    AuthManager.require_authentication(role)


def is_logged_in() -> bool:
    """Shortcut to check if logged in"""
    return AuthManager.is_authenticated()


def get_current_user_id() -> Optional[int]:
    """Get current user ID from session"""
    return st.session_state.get('user_id')


def logout():
    """Logout current user"""
    AuthManager.clear_session()
    st.rerun()
