
import streamlit as st
import re
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP, localcontext

# ==============================
# 1. CẤU HÌNH ỨNG DỤNG
# ==============================
st.set_page_config(
    page_title="Phần mềm tính tiền gửi tiết kiệm",
    page_icon="💰",
    layout="wide"
)

st.title("💰 PHẦN MỀM TÍNH TIỀN GỬI TIẾT KIỆM")
st.caption("Tính toán lãi suất đơn và lãi suất kép cho khoản tiền gửi ngân hàng.")

# ==============================
# 2. HÀM XỬ LÝ
# ==============================
def parse_money(value):
    value = value.strip().replace(".", "").replace(",", "").replace(" ", "")
    if not value or not re.fullmatch(r"\d+", value):
        raise ValueError("Số tiền không hợp lệ.")
    amount = Decimal(value)
    if amount <= 0:
        raise ValueError("Số tiền phải lớn hơn 0.")
    return amount


def money_format(value):
    value = value.quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )
    return f"{value:,.0f}".replace(",", ".") + " VND"


def get_annual_rate(rate, unit):
    rate = Decimal(str(rate)) / Decimal("100")

    if unit == "%/tháng":
        return rate * Decimal("12")

    return rate


def calculate_interest(principal, rate, days, method, frequency):
    """
    rate: lãi suất năm ở dạng thập phân.
    days: số ngày gửi.
    """
    time = Decimal(days) / Decimal("365")

    if method == "Lãi suất đơn":
        interest = principal * rate * time
        total = principal + interest

    else:
        periods = {
            "Hằng ngày": 365,
            "Hằng tháng": 12,
            "Hằng quý": 4,
            "Hằng năm": 1
        }

        n = Decimal(periods[frequency])

        with localcontext() as ctx:
            ctx.prec = 40
            total = principal * (
                Decimal("1") + rate / n
            ) ** (n * time)

            interest = total - principal

    return interest, total


# ==============================
# 3. THÔNG TIN KHOẢN TIỀN GỬI
# ==============================
st.header("1️⃣ Thông tin khoản tiền gửi")

col1, col2 = st.columns(2)

with col1:
    principal_input = st.text_input(
        "Số tiền gửi (VND)",
        value="100000000",
        help="Ví dụ: 100000000 hoặc 100.000.000"
    )

    try:
        preview = parse_money(principal_input)
        st.caption(f"💡 Số tiền bạn nhập: **{money_format(preview)}**")
    except ValueError:
        st.caption("💡 Vui lòng nhập số tiền hợp lệ.")

with col2:
    st.write("**Thông tin thời gian gửi**")

    deposit_date = st.date_input(
        "Ngày gửi tiền (Deposit date)",
        value=date.today(),
        format="DD/MM/YYYY"
    )

    withdraw_date = st.date_input(
        "Ngày rút tiền (Withdraw date)",
        value=date.today() + timedelta(days=365),
        min_value=deposit_date,
        format="DD/MM/YYYY"
    )

days = (withdraw_date - deposit_date).days

if days > 0:
    st.info(f"📅 Thời gian gửi: **{days} ngày**")

# ==============================
# 4. THÔNG TIN LÃI SUẤT
# ==============================
st.header("2️⃣ Thông tin lãi suất")

rate_col1, rate_col2 = st.columns(2)

# -------- LÃI SUẤT CÓ KỲ HẠN --------
with rate_col1:
    st.subheader("Lãi suất có kỳ hạn")

    fixed_enabled = st.checkbox(
        "Sử dụng lãi suất có kỳ hạn",
        value=True,
        key="fixed_enabled"
    )

    fixed_rate = st.number_input(
        "Lãi suất có kỳ hạn (%)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1,
        disabled=not fixed_enabled,
        key="fixed_rate"
    )

    fixed_unit = st.selectbox(
        "Đơn vị lãi suất có kỳ hạn",
        ["Theo năm (%/năm)", "Theo tháng (%/tháng)"],
        disabled=not fixed_enabled,
        key="fixed_unit"
    )

    fixed_term = st.number_input(
        "Kỳ hạn gửi (tháng)",
        min_value=1,
        max_value=600,
        value=12,
        step=1,
        disabled=not fixed_enabled,
        key="fixed_term"
    )

# -------- LÃI SUẤT KHÔNG KỲ HẠN --------
with rate_col2:
    st.subheader("Lãi suất không kỳ hạn")

    nonfixed_enabled = st.checkbox(
        "Sử dụng lãi suất không kỳ hạn",
        value=True,
        key="nonfixed_enabled"
    )

    nonfixed_rate = st.number_input(
        "Lãi suất không kỳ hạn (%)",
        min_value=0.0,
        max_value=100.0,
        value=0.5,
        step=0.1,
        disabled=not nonfixed_enabled,
        key="nonfixed_rate"
    )

    nonfixed_unit = st.selectbox(
        "Đơn vị lãi suất không kỳ hạn",
        ["Theo năm (%/năm)", "Theo tháng (%/tháng)"],
        disabled=not nonfixed_enabled,
        key="nonfixed_unit"
    )

    st.write("")
    st.caption(
        "Tiền gửi không kỳ hạn không yêu cầu thời hạn gửi cố định."
    )

# ==============================
# 5. PHƯƠNG PHÁP TÍNH LÃI
# ==============================
st.header("3️⃣ Phương pháp tính lãi")

method = st.radio(
    "Chọn phương pháp tính",
    ["Lãi suất đơn", "Lãi suất kép"],
    horizontal=True
)

frequency = "Hằng tháng"

if method == "Lãi suất kép":
    frequency = st.selectbox(
        "Tần suất nhập lãi vào gốc",
        ["Hằng ngày", "Hằng tháng", "Hằng quý", "Hằng năm"]
    )

# ==============================
# 6. NÚT TÍNH TOÁN
# ==============================
if st.button("🧮 TÍNH TIỀN LÃI", type="primary", use_container_width=True):

    try:
        principal = parse_money(principal_input)

        if days <= 0:
            st.error("Ngày rút tiền phải sau ngày gửi tiền.")
            st.stop()

        if not fixed_enabled and not nonfixed_enabled:
            st.error("Vui lòng chọn ít nhất một loại lãi suất.")
            st.stop()

        results = []

        # TÍNH LÃI CÓ KỲ HẠN
        if fixed_enabled:
            rate = get_annual_rate(
                fixed_rate,
                fixed_unit.replace("Theo năm (", "").replace(")", "").replace("Theo tháng (", "")
            )

            interest, total = calculate_interest(
                principal,
                rate,
                days,
                method,
                frequency
            )

            results.append({
                "name": "Lãi suất có kỳ hạn",
                "rate": fixed_rate,
                "unit": fixed_unit,
                "term": f"{fixed_term} tháng",
                "interest": interest,
                "total": total
            })

        # TÍNH LÃI KHÔNG KỲ HẠN
        if nonfixed_enabled:
            rate = get_annual_rate(
                nonfixed_rate,
                nonfixed_unit.replace("Theo năm (", "").replace(")", "").replace("Theo tháng (", "")
            )

            interest, total = calculate_interest(
                principal,
                rate,
                days,
                method,
                frequency
            )

            results.append({
                "name": "Lãi suất không kỳ hạn",
                "rate": nonfixed_rate,
                "unit": nonfixed_unit,
                "term": f"{days} ngày",
                "interest": interest,
                "total": total
            })

        # ==============================
        # 7. HIỂN THỊ KẾT QUẢ
        # ==============================
        st.divider()
        st.header("4️⃣ Kết quả tính toán")

        for result in results:
            st.subheader(result["name"])

            c1, c2 = st.columns(2)

            with c1:
                st.metric(
                    "Tiền lãi nhận được",
                    money_format(result["interest"])
                )

            with c2:
                st.metric(
                    "Tổng tiền gốc + lãi",
                    money_format(result["total"])
                )

            st.table({
                "Thông tin": [
                    "Tiền gốc",
                    "Lãi suất",
                    "Thời gian gửi",
                    "Ngày gửi",
                    "Ngày rút",
                    "Phương pháp tính",
                    "Tiền lãi",
                    "Tổng tiền nhận"
                ],
                "Giá trị": [
                    money_format(principal),
                    f'{result["rate"]:.2f}% - {result["unit"]}',
                    result["term"],
                    deposit_date.strftime("%d/%m/%Y"),
                    withdraw_date.strftime("%d/%m/%Y"),
                    method,
                    money_format(result["interest"]),
                    money_format(result["total"])
                ]
            })

        st.warning(
            "Lưu ý: Kết quả là số tiền ước tính theo công thức toán học. "
            "Chưa xét quy định tất toán trước hạn, thuế, phí và cách tính "
            "ngày của từng ngân hàng. Kỳ hạn gửi được hiển thị riêng; "
            "ứng dụng hiện chưa tự động áp dụng mức lãi suất rút trước hạn."
        )

    except (ValueError, ArithmeticError) as error:
        st.error(f"Không thể tính toán: {error}")

# ==============================
# 8. CÔNG THỨC
# ==============================
with st.expander("📘 Công thức tính lãi"):

    st.markdown("""
    ### Lãi suất đơn

    Tiền lãi:

    `I = P × r × t`

    Tổng tiền nhận:

    `A = P + I`

    ### Lãi suất kép

    Tổng tiền nhận:

    `A = P × (1 + r/n)^(n×t)`

    Tiền lãi:

    `I = A - P`

    ### Ký hiệu

    - P: Tiền gốc ban đầu.
    - r: Lãi suất năm ở dạng số thập phân.
    - t: Thời gian gửi tính theo năm.
    - n: Số lần nhập lãi vào gốc mỗi năm.
    - I: Tiền lãi.
    - A: Tổng tiền gốc và lãi.

    Quy ước tính toán: 1 năm = 365 ngày.
    """)

st.divider()
st.caption("PHẦN MỀM TÍNH TIỀN GỬI TIẾT KIỆM – Công cụ tham khảo.")
