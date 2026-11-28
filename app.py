import streamlit as st
from decimal import Decimal, InvalidOperation
import math

st.set_page_config(
    page_title="Tính lãi gửi tiết kiệm",
    page_icon="🏦",
    layout="centered",
)

# ---------- Giao diện ----------
st.title("🏦 Máy tính lãi gửi tiết kiệm")
st.caption("Ước tính tiền lãi và tổng số tiền nhận được theo lãi suất đơn hoặc lãi suất kép.")

st.info(
    "Nhập số tiền gốc, lãi suất năm và thời hạn gửi. "
    "Ứng dụng sẽ tính tiền lãi dự kiến và tổng tiền gốc + lãi."
)

def format_vnd(value: float) -> str:
    return f"{value:,.0f} đ".replace(",", ".")

with st.form("savings_calculator"):
    st.subheader("1. Thông tin khoản tiền gửi")

    principal_text = st.text_input(
        "Số tiền gửi ban đầu (VND)",
        value="100000000",
        help="Nhập số tiền bằng VND, không cần dấu chấm hoặc dấu phẩy.",
    )

    col1, col2 = st.columns(2)
    with col1:
        annual_rate = st.number_input(
            "Lãi suất (%/năm)",
            min_value=0.0,
            max_value=100.0,
            value=5.0,
            step=0.1,
            format="%.2f",
        )
    with col2:
        term_value = st.number_input(
            "Thời hạn gửi",
            min_value=1,
            max_value=600,
            value=12,
            step=1,
        )

    term_unit = st.selectbox("Đơn vị thời hạn", ["Tháng", "Năm", "Ngày"])

    st.subheader("2. Phương pháp tính lãi")
    method = st.radio(
        "Chọn cách tính",
        ["Lãi suất đơn", "Lãi suất kép"],
        horizontal=True,
    )

    frequency = "Cuối mỗi năm"
    if method == "Lãi suất kép":
        frequency = st.selectbox(
            "Tần suất nhập lãi vào gốc",
            [
                "Cuối mỗi ngày",
                "Cuối mỗi tháng",
                "Cuối mỗi quý",
                "Cuối mỗi năm",
            ],
            index=1,
            help="Lãi kép nhập tiền lãi vào gốc theo chu kỳ đã chọn.",
        )

    submitted = st.form_submit_button(
        "🧮 Tính tiền lãi",
        type="primary",
        use_container_width=True,
    )

if submitted:
    # Kiểm tra số tiền gốc
    try:
        cleaned_principal = principal_text.strip().replace(".", "").replace(",", "")
        principal_decimal = Decimal(cleaned_principal)
        if not principal_decimal.is_finite() or principal_decimal <= 0:
            raise ValueError
        principal = float(principal_decimal)
    except (InvalidOperation, ValueError):
        st.error("Số tiền gửi không hợp lệ. Vui lòng nhập số tiền lớn hơn 0.")
        st.stop()

    # Quy đổi thời hạn về năm
    if term_unit == "Tháng":
        years = term_value / 12
        total_days = term_value * (365 / 12)
    elif term_unit == "Ngày":
        years = term_value / 365
        total_days = term_value
    else:
        years = float(term_value)
        total_days = term_value * 365

    rate = annual_rate / 100.0

    # Tính toán
    if method == "Lãi suất đơn":
        interest = principal * rate * years
        total_amount = principal + interest
        explanation = "Tiền lãi được tính trên số tiền gốc ban đầu trong toàn bộ thời hạn gửi."
    else:
        periods_per_year = {
            "Cuối mỗi ngày": 365,
            "Cuối mỗi tháng": 12,
            "Cuối mỗi quý": 4,
            "Cuối mỗi năm": 1,
        }[frequency]

        # Số kỳ có thể là số thập phân nếu thời hạn không khớp trọn chu kỳ.
        # Công thức lãi kép chuẩn được áp dụng theo thời gian quy đổi về năm.
        total_amount = principal * (1 + rate / periods_per_year) ** (periods_per_year * years)
        interest = total_amount - principal
        explanation = (
            f"Tiền lãi được nhập vào gốc theo chu kỳ: {frequency.lower()}. "
          "Các kỳ được quy đổi theo thời hạn gửi đã nhập."
        )

    st.divider()
    st.subheader("3. Kết quả dự tính")

    col_a, col_b = st.columns(2)
    with col_a:
        st.metric("Tiền lãi nhận được", format_vnd(interest))
    with col_b:
        st.metric("Tổng tiền nhận được", format_vnd(total_amount))

    st.success(f"**Tổng tiền đáo hạn: {format_vnd(total_amount)}**")

    st.write("**Chi tiết khoản tiền gửi**")
    st.table(
        {
            "Nội dung": [
                "Tiền gốc ban đầu",
                "Lãi suất năm",
                "Thời hạn gửi",
                "Phương pháp tính",
                "Tiền lãi dự kiến",
                "Tổng tiền gốc và lãi",
            ],
            "Giá trị": [
                format_vnd(principal),
                f"{annual_rate:.2f}%/năm",
                f"{term_value} {term_unit.lower()}",
                method + (f" ({frequency.lower()})" if method == "Lãi suất kép" else ""),
                format_vnd(interest),
                format_vnd(total_amount),
            ],
        }
    )

    st.caption(explanation)
    st.warning(
        "Lưu ý: Đây là kết quả ước tính theo công thức toán học, chưa tính thuế, "
        "phí, quy định làm tròn, ngày gửi thực tế, tất toán trước hạn hoặc cách tính "
        "riêng của từng ngân hàng. Số tiền thực nhận có thể khác."
    )

with st.expander("📘 Công thức được sử dụng"):
    st.markdown(
        """
        **1. Lãi suất đơn**

        - Tiền lãi: `I = P × r × t`
        - Tổng tiền nhận: `A = P + I`

        **2. Lãi suất kép**

        - Tổng tiền nhận: `A = P × (1 + r/n)^(n×t)`
        - Tiền lãi: `I = A − P`

        Trong đó:

        - `P`: số tiền gốc ban đầu
        - `r`: lãi suất năm ở dạng số thập phân
        - `t`: thời hạn gửi tính theo năm
        - `n`: số lần nhập lãi vào gốc trong một năm
        - `A`: tổng tiền gốc và lãi
        - `I`: tiền lãi nhận được
        """
    )

st.markdown("---")
st.caption("Công cụ tham khảo học tập – không phải báo giá hay cam kết lợi nhuận của ngân hàng.")
            "Các kỳ được quy đổi theo thời hạn gửi đã nhập."
        )

    st.divider()
    st.subheader("3. Kết quả dự tính")
