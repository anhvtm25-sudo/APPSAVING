import re
import streamlit as st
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

st.info(
    "Nhập số tiền gốc, lãi suất (%/năm), thời hạn gửi và phương pháp tính. "
    "Kết quả là số tiền dự kiến trước khi áp dụng các điều kiện riêng của ngân hàng."
)


# ---------------------------------------------------------
# HÀM HỖ TRỢ
# ---------------------------------------------------------
def parse_principal(value: str) -> Decimal:
    """
    Đọc số tiền VND nguyên.
    Chấp nhận: 1000000, 1.000.000 hoặc 1,000,000.
    Không chấp nhận số âm, số thập phân hoặc ký tự chữ.
    """
    cleaned = value.strip().replace(" ", "")

    if not cleaned or not re.fullmatch(r"\d[\d.,]*", cleaned):
        raise ValueError("Vui lòng chỉ nhập số tiền dương, không nhập chữ hoặc số âm.")

    # Dấu chấm/dấu phẩy chỉ được xem là dấu phân tách hàng nghìn.
    digits_only = cleaned.replace(".", "").replace(",", "")

    if not digits_only.isdigit():
        raise ValueError("Định dạng số tiền không hợp lệ.")

    amount = Decimal(digits_only)
    if amount <= 0:
        raise ValueError("Số tiền gửi phải lớn hơn 0.")

    return amount


def format_vnd(value: Decimal) -> str:
    """Làm tròn đến đồng gần nhất và định dạng theo cách viết Việt Nam."""
    rounded = value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{rounded:,.0f}".replace(",", ".") + " VND"


def calculate_simple_interest(
    principal: Decimal,
    annual_rate: Decimal,
    time_in_years: Decimal,
) -> tuple[Decimal, Decimal]:
    """I = P × r × t; A = P + I."""
    interest = principal * annual_rate * time_in_years
    total = principal + interest
    return interest, total


def calculate_compound_interest(
    principal: Decimal,
    annual_rate: Decimal,
    time_in_years: Decimal,
    periods_per_year: int,
) -> tuple[Decimal, Decimal]:
    """A = P × (1 + r/n)^(n×t); I = A - P."""
    n = Decimal(periods_per_year)
    number_of_periods = n * time_in_years
    periodic_rate = annual_rate / n

    # Decimal giúp hạn chế sai số làm tròn trong phép tính tiền.
    with localcontext() as context:
        context.prec = 40
        total = principal * (Decimal("1") + periodic_rate) ** number_of_periods
        interest = total - principal

    return interest, total


# ---------------------------------------------------------
# NHẬP DỮ LIỆU
# ---------------------------------------------------------
with st.form("savings_calculator"):
    st.subheader("1. Thông tin khoản tiền gửi")

    principal_input = st.text_input(
        "Số tiền gửi ban đầu (VND)",
        value="100000000",
        help="Có thể nhập 100000000, 100.000.000 hoặc 100,000,000.",
    )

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
        term_value = st.number_input(
            "Thời hạn gửi",
            min_value=1,
            max_value=6000,
            value=12,
            step=1,
        )

    term_unit = st.selectbox(
        "Đơn vị thời hạn",
        ["Tháng", "Năm", "Ngày"],
    )

    st.subheader("2. Phương pháp tính lãi")

    method = st.radio(
        "Chọn phương pháp",
        ["Lãi suất đơn", "Lãi suất kép"],
        horizontal=True,
    )

    frequency = None

    if method == "Lãi suất kép":
        frequency = st.selectbox(
            "Tần suất nhập lãi vào gốc",
            [
                "Hằng ngày",
                "Hằng tháng",
                "Hằng quý",
                "Hằng năm",
            ],
            index=1,
            help="Ví dụ: Hằng tháng nghĩa là lãi được nhập vào gốc sau mỗi tháng.",
        )

    submitted = st.form_submit_button(
        "🧮 TÍNH TIỀN LÃI",
        type="primary",
        use_container_width=True,
    )


# ---------------------------------------------------------
# XỬ LÝ VÀ HIỂN THỊ KẾT QUẢ
# ---------------------------------------------------------
if submitted:
    try:
        principal = parse_principal(principal_input)
    except (ValueError, InvalidOperation) as error:
        st.error(str(error))
        st.stop()

    # Đổi thời hạn sang năm.
    term = Decimal(int(term_value))

    if term_unit == "Tháng":
        time_in_years = term / Decimal("12")
    elif term_unit == "Ngày":
        time_in_years = term / Decimal("365")
    else:
        time_in_years = term

    annual_rate = Decimal(str(annual_rate_input)) / Decimal("100")

    try:
        if method == "Lãi suất đơn":
            interest, total_amount = calculate_simple_interest(
                principal,
                annual_rate,
                time_in_years,
            )
            calculation_note = (
                "Lãi được tính trên số tiền gốc ban đầu, không nhập lãi vào gốc."
            )

        else:
            periods_map = {
                "Hằng ngày": 365,
                "Hằng tháng": 12,
                "Hằng quý": 4,
                "Hằng năm": 1,
            }
            periods_per_year = periods_map[frequency]

            interest, total_amount = calculate_compound_interest(
                principal,
                annual_rate,
                time_in_years,
                periods_per_year,
            )
            calculation_note = (
                f"Lãi được nhập vào gốc theo chu kỳ {frequency.lower()}. "
                "Nếu thời hạn không tròn chu kỳ, công thức sử dụng số kỳ quy đổi "
                "theo thời gian gửi."
            )

    except (InvalidOperation, OverflowError, ValueError):
        st.error("Không thể tính với dữ liệu này. Vui lòng kiểm tra lại thông tin.")
        st.stop()

    st.divider()
    st.subheader("3. Kết quả tính toán")

    result_col1, result_col2 = st.columns(2)

    with result_col1:
        st.metric(
            label="Tiền lãi dự kiến",
            value=format_vnd(interest),
        )

    with result_col2:
        st.metric(
            label="Tổng tiền nhận được",
            value=format_vnd(total_amount),
        )

    st.success(f"### Tổng tiền gốc + lãi: {format_vnd(total_amount)}")

    st.write("**Thông tin chi tiết**")

    detail_rows = {
        "Nội dung": [
            "Tiền gốc ban đầu",
            "Lãi suất năm",
            "Thời hạn gửi",
            "Phương pháp tính",
            "Tiền lãi dự kiến",
            "Tổng tiền nhận được",
        ],
        "Giá trị": [
            format_vnd(principal),
            f"{annual_rate_input:.2f}%/năm",
            f"{int(term_value)} {term_unit.lower()}",
            (
                method
                if method == "Lãi suất đơn"
                else f"{method} – {frequency.lower()}"
            ),
            format_vnd(interest),
            format_vnd(total_amount),
        ],
    }

    st.table(detail_rows)
    st.caption(calculation_note)

    st.warning(
        "Lưu ý: Kết quả là ước tính theo công thức toán học. "
        "Ứng dụng quy đổi 1 năm = 365 ngày và chưa tính thuế, phí, "
        "làm tròn theo quy định ngân hàng, ngày nghỉ, ngày gửi thực tế, "
        "tất toán trước hạn hoặc điều kiện sản phẩm tiền gửi. "
        "Cách tính thực tế của ngân hàng có thể khác."
    )


# ---------------------------------------------------------
# GIẢI THÍCH CÔNG THỨC
# ---------------------------------------------------------
with st.expander("📘 Xem công thức tính"):
    st.markdown(
        """
        **1. Lãi suất đơn**

        - Tiền lãi: `I = P × r × t`
        - Tổng tiền nhận: `A = P + I`

        **2. Lãi suất kép**

        - Tổng tiền nhận: `A = P × (1 + r/n)^(n×t)`
        - Tiền lãi: `I = A − P`

        **Ý nghĩa các ký hiệu:**

        - `P`: Số tiền gốc ban đầu.
        - `r`: Lãi suất năm ở dạng số thập phân. Ví dụ 5% = 0,05.
        - `t`: Thời hạn gửi tính theo năm.
        - `n`: Số lần nhập lãi vào gốc trong một năm.
        - `I`: Tiền lãi nhận được.
        - `A`: Tổng tiền gốc và lãi.
        """
    )

st.divider()
st.caption(
    "Ứng dụng phục vụ mục đích học tập và tham khảo, "
    "không phải công cụ báo giá hay cam kết lợi nhuận của ngân hàng."
)
