
import streamlit as st
import re
import calendar
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP, localcontext

# =====================================================
# 1. CẤU HÌNH
# =====================================================

st.set_page_config(
    page_title="Phần mềm tính tiền gửi tiết kiệm",
    page_icon="💰",
    layout="wide"
)

st.title("💰 PHẦN MỀM TÍNH TIỀN GỬI TIẾT KIỆM")
st.caption(
    "Tính toán lãi suất đơn, lãi suất kép và các hình thức nhận lãi ngân hàng."
)

# =====================================================
# 2. CÁC HÀM HỖ TRỢ
# =====================================================

def parse_money(value):
    value = value.strip().replace(".", "").replace(",", "").replace(" ", "")

    if not value or not re.fullmatch(r"\d+", value):
        raise ValueError("Vui lòng nhập số tiền hợp lệ.")

    amount = Decimal(value)

    if amount <= 0:
        raise ValueError("Số tiền gửi phải lớn hơn 0.")

    return amount


def format_money(value):
    value = value.quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )

    return f"{value:,.0f}".replace(",", ".") + " VND"


def annual_rate(rate, unit):
    rate = Decimal(str(rate)) / Decimal("100")

    if unit == "%/tháng":
        return rate * Decimal("12")

    return rate


def add_months(original_date, months):
    month_index = original_date.month - 1 + months
    year = original_date.year + month_index // 12
    month = month_index % 12 + 1

    day = min(
        original_date.day,
        calendar.monthrange(year, month)[1]
    )

    return date(year, month, day)


def calculate_simple(principal, rate, days):
    interest = principal * rate * Decimal(days) / Decimal("365")
    total = principal + interest

    return interest, total


def calculate_compound(
    principal,
    rate,
    days,
    frequency
):
    periods = {
        "Hằng ngày": 365,
        "Hằng tháng": 12,
        "Hằng quý": 4,
        "Hằng năm": 1
    }

    n = Decimal(periods[frequency])
    t = Decimal(days) / Decimal("365")

    with localcontext() as ctx:
        ctx.prec = 40

        total = principal * (
            Decimal("1") + rate / n
        ) ** (n * t)

        interest = total - principal

    return interest, total


def monthly_interest_schedule(principal, rate, start, end):
    """
    Tính lãi đơn trả hằng tháng.
    Mỗi tháng tính theo số ngày thực tế.
    Phần thời gian chưa đủ tháng cuối cùng được tính theo ngày.
    """

    schedule = []
    current = start
    total_interest = Decimal("0")

    while current < end:
        next_date = add_months(current, 1)

        if next_date > end:
            next_date = end

        days = (next_date - current).days

        interest = (
            principal * rate * Decimal(days) / Decimal("365")
        )

        total_interest += interest

        schedule.append({
            "start": current,
            "end": next_date,
            "days": days,
            "interest": interest
        })

        current = next_date

    return total_interest, schedule


def calculate_payout(
    principal,
    rate,
    days,
    deposit_date,
    withdraw_date,
    payout_method,
    calculation_method,
    frequency
):
    """
    Phân biệt:
    - Nhận lãi hằng tháng: trả lãi định kỳ, gốc trả cuối kỳ.
    - Nhận lãi đầu kỳ: trả lãi trước, gốc trả cuối kỳ.
    - Nhận lãi cuối kỳ: trả gốc và lãi khi kết thúc.
    """

    if payout_method == "Nhận lãi hằng tháng":

        interest, schedule = monthly_interest_schedule(
            principal,
            rate,
            deposit_date,
            withdraw_date
        )

        return {
            "interest": interest,
            "total": principal + interest,
            "principal_at_end": principal,
            "interest_at_start": Decimal("0"),
            "schedule": schedule,
            "description": "Lãi trả định kỳ hằng tháng",
            "method_used": "Lãi đơn"
        }

    elif payout_method == "Nhận lãi đầu kỳ":

        interest, _ = calculate_simple(
            principal,
            rate,
            days
        )

        return {
            "interest": interest,
            "total": principal + interest,
            "principal_at_end": principal,
            "interest_at_start": interest,
            "schedule": [],
            "description": "Lãi được thanh toán tại ngày gửi",
            "method_used": "Lãi đơn"
        }

    else:

        if calculation_method == "Lãi suất đơn":
            interest, total = calculate_simple(
                principal,
                rate,
                days
            )
        else:
            interest, total = calculate_compound(
                principal,
                rate,
                days,
                frequency
            )

        return {
            "interest": interest,
            "total": total,
            "principal_at_end": total,
            "interest_at_start": Decimal("0"),
            "schedule": [],
            "description": "Nhận gốc và lãi khi đáo hạn",
            "method_used": calculation_method
        }


# =====================================================
# 3. THÔNG TIN KHOẢN TIỀN GỬI
# =====================================================

st.header("1️⃣ Thông tin khoản tiền gửi")

principal_input = st.text_input(
    "Số tiền gửi (VND)",
    value="100000000",
    help="Ví dụ: 100000000 hoặc 100.000.000"
)

try:
    preview = parse_money(principal_input)

    st.caption(
        f"💡 Số tiền bạn nhập: **{format_money(preview)}**"
    )

except ValueError:
    st.caption("💡 Vui lòng nhập số tiền hợp lệ.")

date_col1, date_col2 = st.columns(2)

with date_col1:
    deposit_date = st.date_input(
        "Ngày gửi tiền (Deposit date)",
        value=date.today(),
        format="DD/MM/YYYY"
    )

with date_col2:
    withdraw_date = st.date_input(
        "Ngày rút tiền (Withdraw date)",
        value=date.today() + timedelta(days=365),
        min_value=deposit_date,
        format="DD/MM/YYYY"
    )

days = (withdraw_date - deposit_date).days

if days > 0:
    st.info(f"📅 Thời gian gửi: **{days} ngày**")

# =====================================================
# 4. THÔNG TIN LÃI SUẤT
# =====================================================

st.header("2️⃣ Thông tin lãi suất")

rate_col1, rate_col2 = st.columns(2)

# ---------------- LÃI SUẤT CÓ KỲ HẠN ----------------

with rate_col1:

    st.subheader("Lãi suất có kỳ hạn")

    fixed_enabled = st.checkbox(
        "Lãi suất có kỳ hạn",
        value=True
    )

    fixed_rate = st.number_input(
        "Lãi suất có kỳ hạn (%)",
        min_value=0.0,
        max_value=100.0,
        value=6.0,
        step=0.1,
        disabled=not fixed_enabled
    )

    fixed_unit = st.selectbox(
        "Đơn vị lãi suất có kỳ hạn",
        ["%/năm", "%/tháng"],
        disabled=not fixed_enabled
    )

    fixed_term = st.number_input(
        "Kỳ hạn gửi (tháng)",
        min_value=1,
        max_value=600,
        value=12,
        disabled=not fixed_enabled
    )

    maturity_date = add_months(
        deposit_date,
        int(fixed_term)
    )

    if fixed_enabled:
        st.caption(
            f"📅 Ngày đáo hạn dự kiến: "
            f"**{maturity_date.strftime('%d/%m/%Y')}**"
        )

# ---------------- LÃI SUẤT KHÔNG KỲ HẠN ----------------

with rate_col2:

    st.subheader("Lãi suất không kỳ hạn")

    nonfixed_enabled = st.checkbox(
        "Lãi suất không kỳ hạn",
        value=True
    )

    nonfixed_rate = st.number_input(
        "Lãi suất không kỳ hạn (%)",
        min_value=0.0,
        max_value=100.0,
        value=0.5,
        step=0.1,
        disabled=not nonfixed_enabled
    )

    nonfixed_unit = st.selectbox(
        "Đơn vị lãi suất không kỳ hạn",
        ["%/năm", "%/tháng"],
        disabled=not nonfixed_enabled
    )

    st.caption(
        "Tiền gửi không kỳ hạn có thể rút linh hoạt."
    )

# =====================================================
# 5. PHƯƠNG PHÁP TÍNH LÃI
# =====================================================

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
        [
            "Hằng ngày",
            "Hằng tháng",
            "Hằng quý",
            "Hằng năm"
        ]
    )

# =====================================================
# 6. HÌNH THỨC NHẬN LÃI
# =====================================================

st.header("4️⃣ Hình thức nhận lãi")

payout_method = st.radio(
    "Chọn hình thức nhận lãi",
    [
        "Nhận lãi hằng tháng",
        "Nhận lãi đầu kỳ",
        "Nhận lãi cuối kỳ"
    ],
    horizontal=True
)

if payout_method == "Nhận lãi hằng tháng":

    st.info(
        "Lãi được thanh toán định kỳ mỗi tháng. "
        "Tiền gốc được hoàn trả khi kết thúc thời hạn gửi."
    )

elif payout_method == "Nhận lãi đầu kỳ":

    st.info(
        "Lãi dự kiến được thanh toán ngay tại thời điểm gửi tiền. "
        "Tiền gốc được hoàn trả khi kết thúc thời hạn gửi."
    )

else:

    st.info(
        "Tiền gốc và lãi được thanh toán cùng lúc khi kết thúc thời hạn gửi."
    )

if payout_method != "Nhận lãi cuối kỳ" and method == "Lãi suất kép":

    st.warning(
        "Với hình thức nhận lãi đầu kỳ hoặc hằng tháng, "
        "ứng dụng sử dụng lãi đơn vì tiền lãi được thanh toán ra ngoài, "
        "không nhập vào gốc."
    )

# =====================================================
# 7. TÍNH TOÁN
# =====================================================

st.header("5️⃣ Tính toán")

if st.button(
    "🧮 TÍNH TIỀN LÃI",
    type="primary",
    use_container_width=True
):

    try:

        principal = parse_money(principal_input)

        if days <= 0:
            st.error("Ngày rút tiền phải sau ngày gửi tiền.")
            st.stop()

        if not fixed_enabled and not nonfixed_enabled:
            st.error("Vui lòng chọn ít nhất một loại lãi suất.")
            st.stop()

        if fixed_enabled and withdraw_date > maturity_date:
            st.warning(
                "Ngày rút tiền sau ngày đáo hạn. "
                "Ứng dụng đang tính theo lãi suất đã nhập cho toàn bộ thời gian, "
                "chưa mô phỏng phần tái tục sau đáo hạn."
            )

        if fixed_enabled and withdraw_date < maturity_date:
            st.warning(
                "Ngày rút tiền trước ngày đáo hạn. "
                "Ngân hàng có thể áp dụng lãi suất rút trước hạn thấp hơn. "
                "Kết quả dưới đây vẫn dùng lãi suất bạn đã nhập."
            )

        results = []

        # ---------------------------------------------
        # TÍNH LÃI SUẤT CÓ KỲ HẠN
        # ---------------------------------------------

        if fixed_enabled:

            rate = annual_rate(
                fixed_rate,
                fixed_unit
            )

            result = calculate_payout(
                principal,
                rate,
                days,
                deposit_date,
                withdraw_date,
                payout_method,
                method,
                frequency
            )

            results.append({
                "name": "Lãi suất có kỳ hạn",
                "rate": fixed_rate,
                "unit": fixed_unit,
                "term": f"{fixed_term} tháng",
                "result": result
            })

        # ---------------------------------------------
        # TÍNH LÃI SUẤT KHÔNG KỲ HẠN
        # ---------------------------------------------

        if nonfixed_enabled:

            rate = annual_rate(
                nonfixed_rate,
                nonfixed_unit
            )

            result = calculate_payout(
                principal,
                rate,
                days,
                deposit_date,
                withdraw_date,
                payout_method,
                method,
                frequency
            )

            results.append({
                "name": "Lãi suất không kỳ hạn",
                "rate": nonfixed_rate,
                "unit": nonfixed_unit,
                "term": f"{days} ngày",
                "result": result
            })

        # =================================================
        # 8. HIỂN THỊ KẾT QUẢ
        # =================================================

        st.divider()

        st.header("6️⃣ Kết quả tính toán")

        for item in results:

            result = item["result"]

            st.subheader(item["name"])

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Tiền lãi dự kiến",
                    format_money(result["interest"])
                )

            with col2:
                st.metric(
                    "Tổng tiền gốc + lãi",
                    format_money(result["total"])
                )

            st.write("**Chi tiết khoản tiền gửi**")

            st.table({
                "Nội dung": [
                    "Tiền gốc ban đầu",
                    "Ngày gửi",
                    "Ngày rút",
                    "Thời gian gửi",
                    "Lãi suất",
                    "Kỳ hạn",
                    "Phương pháp tính",
                    "Hình thức nhận lãi",
                    "Tiền lãi",
                    "Tiền gốc nhận khi đáo hạn",
                    "Tổng tiền gốc và lãi"
                ],

                "Giá trị": [
                    format_money(principal),
                    deposit_date.strftime("%d/%m/%Y"),
                    withdraw_date.strftime("%d/%m/%Y"),
                    f"{days} ngày",
                    f'{item["rate"]:.2f}{item["unit"]}',
                    item["term"],
                    result["method_used"],
                    payout_method,
                    format_money(result["interest"]),
                    format_money(result["principal_at_end"]),
                    format_money(result["total"])
                ]
            })

            # LỊCH NHẬN LÃI HẰNG THÁNG

            if result["schedule"]:

                st.write("**Lịch nhận lãi hằng tháng**")

                schedule_data = []

                for index, period in enumerate(
                    result["schedule"],
                    start=1
                ):

                    schedule_data.append({
                        "Kỳ": index,
                        "Từ ngày": period["start"].strftime("%d/%m/%Y"),
                        "Đến ngày": period["end"].strftime("%d/%m/%Y"),
                        "Số ngày": period["days"],
                        "Tiền lãi": format_money(period["interest"])
                    })

                st.table(schedule_data)

            elif payout_method == "Nhận lãi đầu kỳ":

                st.success(
                    "Tiền lãi được nhận tại ngày gửi: "
                    + format_money(result["interest"])
                )

            elif payout_method == "Nhận lãi cuối kỳ":

                st.success(
                    "Tiền nhận khi đáo hạn: "
                    + format_money(result["total"])
                )

        st.warning(
            "Kết quả là số tiền ước tính theo công thức toán học. "
            "Ứng dụng quy ước 365 ngày/năm. Chưa tính thuế, phí, "
            "quy tắc làm tròn riêng, rút trước hạn hoặc tái tục tự động. "
            "Lãi suất có kỳ hạn và không kỳ hạn đang được tính như hai "
            "kịch bản độc lập nếu cùng được chọn."
        )

    except (ValueError, ArithmeticError) as error:

        st.error(f"Lỗi tính toán: {error}")

# =====================================================
# 9. CÔNG THỨC
# =====================================================

with st.expander("📘 Xem công thức tính lãi"):

    st.markdown("""
    ### 1. Lãi suất đơn

    Tiền lãi:

    `I = P × r × t`

    Tổng tiền:

    `A = P + I`

    ### 2. Lãi suất kép

    Tổng tiền:

    `A = P × (1 + r/n)^(n×t)`

    Tiền lãi:

    `I = A - P`

    ### 3. Nhận lãi hằng tháng

    `I_tháng = P × r × số_ngày / 365`

    Tổng lãi là tổng tiền lãi của từng tháng và phần ngày lẻ cuối kỳ.

    ### 4. Nhận lãi đầu kỳ

    `I = P × r × t`

    Lãi được thanh toán trước, gốc được hoàn trả cuối kỳ.

    ### 5. Ý nghĩa ký hiệu

    - P: Tiền gốc ban đầu.
    - r: Lãi suất năm ở dạng số thập phân.
    - t: Thời gian gửi tính theo năm.
    - n: Số lần nhập lãi vào gốc trong một năm.
    - I: Tiền lãi.
    - A: Tổng tiền gốc và lãi.

    **Quy ước:** 1 năm = 365 ngày.
    """)

st.divider()

st.caption(
    "PHẦN MỀM TÍNH TIỀN GỬI TIẾT KIỆM | "
    "Công cụ học tập và tham khảo."
)
