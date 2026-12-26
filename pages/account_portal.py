"""CareerScope Account & Login portal (User Login/Register + Admin Login)."""
import streamlit as st
from auth.auth_service import (
    AuthError,
    change_password,
    clear_session_state,
    get_current_user,
    get_session_token,
    login_user,
    register_user,
    set_session_token,
)
from database import platform_repo as repo
from pages.common import heading


def _render_password_change_form(user: dict, forced: bool = False) -> None:
    if forced:
        st.warning('First login detected. You must change your temporary password before accessing CareerScope.')
    else:
        st.subheader('Change password')
    with st.form('change_password_form'):
        current_pw = st.text_input('Current password', type='password', key='cp_current')
        new_pw = st.text_input('New password (min 8 chars, include letters & numbers)', type='password', key='cp_new')
        confirm_pw = st.text_input('Confirm new password', type='password', key='cp_confirm')
        submitted = st.form_submit_button('Update password', type='primary')
    if submitted:
        try:
            updated = change_password(get_session_token(), current_pw, new_pw, confirm_pw)
        except (AuthError, PermissionError) as exc:
            st.error(str(exc))
        else:
            if forced:
                st.session_state['workspace_selected_page'] = (
                    'Prerna Super Admin' if updated['role'] == 'admin' else 'My Account Dashboard'
                )
                st.session_state['_last_entrypoint'] = None
            st.success(f"Password updated for {updated['username']}.")
            st.rerun()


def _sync_profile_to_session(user_id: int) -> None:
    prof = repo.get_profile(user_id)
    st.session_state.career_profile = {
        'name': prof['name'],
        'education': prof['education'],
        'degree': prof['degree'],
        'graduation_year': prof['graduation_year'],
        'level': prof['level'],
        'experience': prof['experience'],
        'skills': prof['skills'],
        'roles': prof['roles'],
        'locations': prof['locations'],
        'modes': prof['modes'],
        'salary': prof['salary'],
        'employment': prof['employment'],
    }
    st.session_state.profile_revision = st.session_state.get('profile_revision', 0) + 1


def render(df, profile, dark):
    heading(
        'ACCOUNT / AUTHENTICATION',
        'Account & Login',
        'Sign in as a job seeker or authorized administrator. Passwords are stored securely with bcrypt.',
    )
    user = get_current_user()
    if user:
        role_label = 'Super Admin' if user['role'] == 'admin' else 'Job Seeker'
        st.success(f"Signed in as **{user['username']}** ({role_label})")
        if user.get('must_change_password'):
            _render_password_change_form(user, forced=True)
            if st.button('Sign out'):
                clear_session_state()
                st.rerun()
            return

        c1, c2 = st.columns(2)
        c1.metric('Account Role', role_label)
        c2.metric('Total Logins', str(user.get('login_count', 0)))
        st.caption(f"Last login: {user.get('last_login_at') or 'Current session'} · Created: {user.get('created_at')}")

        st.divider()
        _render_password_change_form(user, forced=False)
        st.divider()
        if st.button('Log out securely', type='secondary'):
            clear_session_state()
            st.success('You have been logged out.')
            st.rerun()
        return

    user_tab, admin_tab = st.tabs(['User Login', 'Admin Login'])

    with user_tab:
        sub_login, sub_reg = st.tabs(['Sign In', 'Create Account'])
        with sub_login:
            with st.form('user_login_form'):
                u_name = st.text_input('Username', key='ul_username')
                u_pw = st.text_input('Password', type='password', key='ul_password')
                u_submit = st.form_submit_button('User Login', type='primary')
            if u_submit:
                try:
                    token, signed_in = login_user(u_name, u_pw, required_role='user')
                except AuthError as exc:
                    st.error(str(exc))
                else:
                    set_session_token(token)
                    _sync_profile_to_session(signed_in['user_id'])
                    st.session_state['workspace_selected_page'] = 'My Account Dashboard'
                    st.session_state['_last_entrypoint'] = None
                    st.success(f"Welcome back, {signed_in['username']}!")
                    st.rerun()

        with sub_reg:
            st.caption('Create a personal job-seeker account with your own saved profile, resumes, jobs, and analysis history.')
            with st.form('user_register_form'):
                r_name = st.text_input('Choose username (3–32 chars)', key='ur_username')
                r_pw = st.text_input('Password (min 8 chars, letter + number)', type='password', key='ur_password')
                r_confirm = st.text_input('Confirm password', type='password', key='ur_confirm')
                r_submit = st.form_submit_button('Register Account', type='primary')
            if r_submit:
                try:
                    created = register_user(r_name, r_pw, r_confirm)
                except AuthError as exc:
                    st.error(str(exc))
                else:
                    st.success(f"Account **{created['username']}** created! Switch to Sign In to access your dashboard.")

    with admin_tab:
        st.caption('Restricted portal for the authorized CareerScope Super Admin.')
        with st.form('admin_login_form'):
            a_name = st.text_input('Admin Username', key='al_username')
            a_pw = st.text_input('Admin Password', type='password', key='al_password')
            a_submit = st.form_submit_button('Admin Login', type='primary')
        if a_submit:
            try:
                token, signed_in = login_user(a_name, a_pw, required_role='admin')
            except AuthError as exc:
                st.error(str(exc))
            else:
                set_session_token(token)
                if not signed_in.get('must_change_password'):
                    st.session_state['workspace_selected_page'] = 'Prerna Super Admin'
                    st.session_state['_last_entrypoint'] = None
                st.success(f"Administrator **{signed_in['username']}** authenticated.")
                st.rerun()
        st.info(
            'Initial admin setup uses environment variables (`CAREERSCOPE_ADMIN_USERNAME` and '
            '`CAREERSCOPE_ADMIN_TEMP_PASSWORD`) or `.streamlit/secrets.toml` via `python -m auth.bootstrap_admin`. '
            'First login requires changing the temporary password.'
        )


if __name__ == '__main__':
    from workspace import run_workspace
    run_workspace('Account & Login')
