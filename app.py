import requests
import streamlit as st

API_BASE = "http://localhost:8000/api"

st.set_page_config(page_title="用户管理后台", layout="wide")

st.title("管理后台")

ROLES = ["admin", "editor", "viewer"]


def fetch_users(skip=0, limit=10):
    r = requests.get(f"{API_BASE}/users", params={"skip": skip, "limit": limit}, timeout=10)
    r.raise_for_status()
    return r.json()


def create_user(data):
    r = requests.post(f"{API_BASE}/users", json=data, timeout=10)
    r.raise_for_status()
    return r.json()


def update_user(user_id, data):
    r = requests.put(f"{API_BASE}/users/{user_id}", json=data, timeout=10)
    r.raise_for_status()
    return r.json()


def delete_user(user_id):
    r = requests.delete(f"{API_BASE}/users/{user_id}", timeout=10)
    r.raise_for_status()
    return r.json()


with st.sidebar:
    st.header("添加用户")
    with st.form("add_user_form", clear_on_submit=True):
        name = st.text_input("姓名")
        email = st.text_input("邮箱")
        role = st.selectbox("角色", ROLES)
        submitted = st.form_submit_button("提交")
        if submitted:
            if not name or not email:
                st.error("姓名和邮箱不能为空")
            else:
                try:
                    create_user({"name": name, "email": email, "role": role})
                    st.success("用户添加成功")
                    st.rerun()
                except requests.HTTPError as e:
                    st.error(f"添加失败: {e.response.json().get('detail', str(e))}")

if "page" not in st.session_state:
    st.session_state.page = 0
if "page_size" not in st.session_state:
    st.session_state.page_size = 10

page = st.session_state.page
page_size = st.session_state.page_size

try:
    data = fetch_users(skip=page * page_size, limit=page_size)
    items = data.get("items", [])
    total = data.get("total", 0)
except Exception as e:
    st.error(f"获取用户列表失败: {e}")
    items = []
    total = 0

st.subheader(f"用户列表（共 {total} 条）")

for user in items:
    cols = st.columns([1, 2, 3, 2, 3, 2])
    cols[0].write(user["id"])
    cols[1].write(user["name"])
    cols[2].write(user["email"])
    cols[3].write(user["role"])

    edit_key = f"edit_{user['id']}"
    delete_key = f"delete_{user['id']}"

    with cols[4]:
        if st.button("编辑", key=edit_key):
            st.session_state[f"editing_{user['id']}"] = True

    with cols[5]:
        if st.button("删除", key=delete_key):
            try:
                delete_user(user["id"])
                st.success(f"用户 {user['id']} 已删除")
                st.rerun()
            except requests.HTTPError as e:
                st.error(f"删除失败: {e.response.json().get('detail', str(e))}")

    if st.session_state.get(f"editing_{user['id']}", False):
        with st.expander(f"编辑用户 #{user['id']}", expanded=True):
            with st.form(f"edit_form_{user['id']}"):
                new_name = st.text_input("姓名", value=user["name"])
                new_email = st.text_input("邮箱", value=user["email"])
                new_role = st.selectbox("角色", ROLES, index=ROLES.index(user["role"]))
                c1, c2 = st.columns(2)
                with c1:
                    save = st.form_submit_button("保存")
                with c2:
                    cancel = st.form_submit_button("取消")
                if save:
                    try:
                        update_user(user["id"], {"name": new_name, "email": new_email, "role": new_role})
                        st.success("更新成功")
                        del st.session_state[f"editing_{user['id']}"]
                        st.rerun()
                    except requests.HTTPError as e:
                        st.error(f"更新失败: {e.response.json().get('detail', str(e))}")
                if cancel:
                    del st.session_state[f"editing_{user['id']}"]
                    st.rerun()

cols = st.columns([1, 1, 4, 1, 1])
with cols[1]:
    if st.button("上一页", disabled=page == 0):
        st.session_state.page -= 1
        st.rerun()
with cols[2]:
    st.write(f"第 {page + 1} 页 / 共 {max(1, (total + page_size - 1) // page_size)} 页")
with cols[3]:
    if st.button("下一页", disabled=(page + 1) * page_size >= total):
        st.session_state.page += 1
        st.rerun()
