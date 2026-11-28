import re
import streamlit as st
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_UP

# ---------------------------------------------------------
# CẤU HÌNH TRANG
# ---------------------------------------------------------
st.set_page_config(
    page_title="Máy tính lãi gửi tiết kiệm",
    page_icon="🏦",
    layout="centered",
)

st.title("🏦 MÁY TÍNH LÃI GỬI TIẾT KIỆM")
st.write(
    "Tính tiền lãi và tổng số tiền nhận được theo phương pháp "
    "**lãi suất đơn** hoặc **lãi suất kép**."
)


# ---------------------------------------------------------
# HÀM HỖ TRỢ
# ---------------------------------------------------------
def parse_principal(value: str) -> Decimal:
    """Đọc số tiền VND nguyên, chấp nhận dấu chấm/phẩy phân cách hàng nghìn."""
    cleaned = value.strip().replace(" ", "")
    if not cleaned or not re.fullmatch(r"\d[\d.,]*", cleaned):
        raise ValueError("Vui lòng chỉ nhập số tiền dương, không nhập chữ hoặc số âm.")

    digits_only = cleaned.replace(".", "").replace(",", "")
    if not digits_only.isdigit():
        raise ValueError("Định dạng số tiền không hợp lệ.")

    amount = Decimal(digits_only)
    if amount <= 0:
        raise ValueError("Số tiền gửi phải lớn hơn 0.")
    return amount


def format_vnd(value: Decimal) -> str:
    rounded = value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{rounded:,.0f}".replace(",", ".") + " VND"


def calculate_simple_interest(
    principal: Decimal,
    annual_rate: Decimal,
    days: int,
) -> tuple[Decimal, Decimal]:
    """Lãi đơn theo số ngày thực tế, quy ước 365 ngày/năm."""
    interest = principal * annual_rate * Decimal(days) / Decimal("365")
    return interest, principal + interest


def calculate_compound_interest(
    principal: Decimal,
    annual_rate: Decimal,
    days: int,
    periods_per_year: int,
) -> tuple[Decimal, Decimal]:
    """
    Lãi kép theo công thức A=P(1+r/n)^(n*t), với t=days/365.
    Với kỳ gửi không tròn chu kỳ, số kỳ được quy đổi dạng phân số để ước tính.
    """
    n = Decimal(periods_per_year)
    t = Decimal(days) / Decimal("365")
    with localcontext() as context:
        context.prec = 40
        total = principal * (Decimal("1") + annual_rate / n) ** (n * t)
        return total - principal, total


# ---------------------------------------------------------
# NHẬP SỐ TIỀN (ĐẶT NGOÀI FORM ĐỂ GỢI Ý CẬP NHẬT NGAY)
# ---------------------------------------------------------
st.subheader("1. Thông tin khoản tiền gửi")

principal_input = st.text_input(
    "Số tiền gửi ban đầu (VND)",
    value="100000000",
    help="Có thể nhập 100000000, 100.000.000 hoặc 100,000,000.",
    key="principal_input",
)

# Gợi ý định dạng tiền ngay bên dưới ô nhập
try:
    preview_amount = parse_principal(principal_input)
    st.caption(f"💡 Số tiền bạn nhập: **{format_vnd(preview_amount)}**")
except (ValueError, InvalidOperation):
    if principal_input.strip():
        st.caption("💡 Vui lòng nhập số tiền hợp lệ để xem gợi ý định dạng.")
    else:
        st.caption("💡 Ví dụ: nhập 100000000 để tương ứng 100.000.000 VND.")

st.subheader("2. Ngày gửi và ngày rút tiền")

today = date.today()
date_col1, date_col2 = st.columns(2)

with date_col1:
    deposit_date = st.date_input(
        "Ngày gửi tiền (Deposit date)",
        value=today,
        format="DD/MM/YYYY",
        help="Ngày bắt đầu gửi tiền.",
        key="deposit_date",
    )

with date_col2:
    withdraw_date = st.date_input(
        "Ngày rút tiền (Withdraw date)",
        value=today + timedelta(days=365),
        min_value=deposit_date,
        format="DD/MM/YYYY",
        help="Ngày dự kiến rút tiền hoặc đáo hạn.",
        key="withdraw_date",
    )

# Số ngày được tính trực tiếp từ hai ngày người dùng chọn
holding_days = (withdraw_date - deposit_date).days

if withdraw_date <= deposit_date:
    st.error("Ngày rút tiền phải sau ngày gửi tiền.")
elif holding_days > 0:
    st.caption(
        f"📅 Thời gian gửi dự kiến: **{holding_days} ngày** "
        f"(từ {deposit_date.strftime('%d/%m/%Y')} đến {withdraw_date.strftime('%d/%m/%Y')})."
    )

st.subheader("3. Thông tin lãi suất")

with st.form("savings_calculator"):
    col1, col2 = st.columns(2)

    with col1:
        annual_rate_input = st.number_input(
            "Lãi suất (%/năm)",
            min_value=0.0,
            max_value=100.0,
            value=5.0,
            step=0.1,
            format="%.2f",
        )

    with col2:
        method = st.selectbox(
            "Phương pháp tính lãi",
            ["Lãi suất đơn", "Lãi suất kép"],
        )

    frequency = None
    if method == "Lãi suất kép":
        frequency = st.selectbox(
            "Tần suất nhập lãi vào gốc",
            ["Hằng ngày", "Hằng tháng", "Hằng quý", "Hằng năm"],
            index=1,
        )

    submitted = st.form_submit_button(
        "🧮 TÍNH TIỀN LÃI",
        type="primary",
        use_container_width=True,
    )


# ---------------------------------------------------------
# TÍNH TOÁN VÀ HIỂN THỊ
# ---------------------------------------------------------
if submitted:
    try:
        principal = parse_principal(principal_input)
    except (ValueError, InvalidOperation) as error:
        st.error(str(error))
        st.stop()

    if withdraw_date <= deposit_date:
        st.error("Ngày rút tiền phải sau ngày gửi tiền. Vui lòng kiểm tra lại.")
        st.stop()

    days = (withdraw_date - deposit_date).days
    annual_rate = Decimal(str(annual_rate_input)) / Decimal("100")

    try:
        if method == "Lãi suất đơn":
            interest, total_amount = calculate_simple_interest(
                principal, annual_rate, days
            )
            calculation_note = (
                "Lãi đơn được tính trên tiền gốc ban đầu theo số ngày thực tế, "
                "quy ước 365 ngày/năm."
            )
        else:
            periods_map = {
                "Hằng ngày": 365,
                "Hằng tháng": 12,
                "Hằng quý": 4,
                "Hằng năm": 1,
            }
            interest, total_amount = calculate_compound_interest(
                principal, annual_rate, days, periods_map[frequency]
            )
            calculation_note = (
                f"Lãi kép được tính với tần suất {frequency.lower()}. "
                "Nếu thời gian gửi không tròn chu kỳ, ứng dụng quy đổi số kỳ "
                "thành số thập phân để ước tính."
            )
    except (InvalidOperation, OverflowError, ValueError):
        st.error("Không thể tính với dữ liệu này. Vui lòng kiểm tra lại.")
        st.stop()

    st.divider()
    st.subheader("4. Kết quả tính toán")

    result_col1, result_col2 = st.columns(2)
    with result_col1:
        st.metric("Tiền lãi dự kiến", format_vnd(interest))
    with result_col2:
        st.metric("Tổng tiền nhận được", format_vnd(total_amount))

    st.success(f"### Tổng tiền gốc + lãi: {format_vnd(total_amount)}")

    st.write("**Chi tiết khoản tiền gửi**")
    st.table(
        {
            "Nội dung": [
                "Tiền gốc ban đầu",
                "Ngày gửi tiền",
                "Ngày rút tiền",
                "Thời gian gửi",
                "Lãi suất năm",
                "Phương pháp tính",
                "Tiền lãi dự kiến",
                "Tổng tiền nhận được",
            ],
            "Giá trị": [
                format_vnd(principal),
                deposit_date.strftime("%d/%m/%Y"),
                withdraw_date.strftime("%d/%m/%Y"),
                f"{days} ngày",
                f"{annual_rate_input:.2f}%/năm",
                method if method == "Lãi suất đơn" else f"{method} – {frequency.lower()}",
                format_vnd(interest),
                format_vnd(total_amount),
            ],
        }
    )

    st.caption(calculation_note)
    st.warning(
        "Lưu ý: Đây là kết quả ước tính theo công thức toán học, chưa tính "
        "thuế, phí, quy tắc làm tròn, lịch ngày làm việc, tất toán trước hạn "
        "hoặc cách tính riêng của từng ngân hàng. Công thức lãi kép với kỳ "
        "không tròn chu kỳ dùng số kỳ phân số, nên có thể khác cách ngân hàng "
        "thực tế xử lý phần thời gian lẻ."
    )


# ---------------------------------------------------------
# GIẢI THÍCH CÔNG THỨC
# ---------------------------------------------------------
with st.expander("📘 Xem công thức tính"):
    st.markdown(
        """
        **1. Lãi suất đơn**

        - Tiền lãi: `I = P × r × d / 365`
        - Tổng tiền nhận: `A = P + I`

        **2. Lãi suất kép**

        - Tổng tiền nhận: `A = P × (1 + r/n)^(n×t)`
        - Tiền lãi: `I = A − P`

        **Trong đó:**

        - `P`: Số tiền gốc ban đầu.
        - `r`: Lãi suất năm ở dạng số thập phân (5% = 0,05).
        - `d`: Số ngày từ ngày gửi đến ngày rút.
        - `t`: Thời hạn gửi tính theo năm (`d/365`).
        - `n`: Số lần nhập lãi vào gốc trong một năm.
        - `I`: Tiền lãi; `A`: Tổng tiền gốc và lãi.
        """
    )

st.divider()
st.caption(
    "Ứng dụng phục vụ mục đích học tập và tham khảo, "
    "không phải công cụ báo giá hay cam kết lợi nhuận của ngân hàng."
)
st.subheader("3. Thông tin lãi suất")

deposit_type = st.selectbox(
    "Loại hình gửi tiết kiệm",
    ["Có kỳ hạn", "Không kỳ hạn"]
)

if deposit_type == "Có kỳ hạn":
    st.info("Áp dụng cho khoản tiền gửi có thời hạn xác định.")

    term_rate = st.number_input(
        "Lãi suất có kỳ hạn (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=0.1
    )

    method = st.selectbox(
        "Phương pháp tính lãi",
        ["Lãi suất đơn", "Lãi suất kép"]
    )

else:
    st.info("Áp dụng cho khoản tiền gửi không có thời hạn cố định.")

    non_term_rate = st.number_input(
        "Lãi suất không kỳ hạn (%/năm)",
        min_value=0.0,
        max_value=100.0,
        value=0.2,
        step=0.1
    )

    method = "Lãi suất đơn"
