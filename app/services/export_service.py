"""
Export service: generates Excel files using openpyxl (styling) + xlsxwriter (charts).
Returns BytesIO buffers ready to stream via FastAPI FileResponse / StreamingResponse.
"""

import io
from datetime import datetime
from typing import List, Optional
import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter
import xlsxwriter


# ─── Style helpers ───────────────────────────────────────────────────────────

HEADER_FILL = PatternFill("solid", fgColor="1E3A5F")      # dark navy
ALT_FILL    = PatternFill("solid", fgColor="EEF2F7")       # light grey-blue
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
BODY_FONT   = Font(name="Calibri", size=10)
THIN = Side(border_style="thin", color="BBBBBB")
THIN_BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

def _style_header_row(ws, row: int, ncols: int):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER

def _style_data_row(ws, row: int, ncols: int, alternate: bool):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = BODY_FONT
        cell.border = THIN_BORDER
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        if alternate:
            cell.fill = ALT_FILL

def _auto_width(ws, min_width=10, max_width=40):
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = min(max(length + 2, min_width), max_width)

def _title_row(ws, title: str, ncols: int):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    cell = ws.cell(1, 1, title)
    cell.font = Font(name="Calibri", bold=True, size=14, color="1E3A5F")
    cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    sub = ws.cell(2, 1, f"Xuất lúc: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    sub.font = Font(name="Calibri", italic=True, size=9, color="888888")
    sub.alignment = Alignment(horizontal="center")


# ─── Export: Staff list ───────────────────────────────────────────────────────

def export_staffs(staffs: list) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Danh sách chuyên viên"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"

    HEADERS = [
        "STT", "Mã CV", "Họ và tên", "Điện thoại", "Email",
        "CCCD", "Ngày sinh", "Biệt đội", "Trạng thái",
        "Ngày vào", "Ngày nghỉ", "Ghi chú"
    ]
    _title_row(ws, "DANH SÁCH CHUYÊN VIÊN MÔI GIỚI", len(HEADERS))
    ws.append([])   # row 3 spacer

    ws.append(HEADERS)
    _style_header_row(ws, 4, len(HEADERS))
    ws.row_dimensions[4].height = 20

    for idx, s in enumerate(staffs, 1):
        row = [
            idx,
            s.get("code", ""),
            s.get("fullname", ""),
            s.get("phone", ""),
            s.get("email", ""),
            s.get("id_card", ""),
            s.get("date_of_birth").strftime("%d/%m/%Y") if s.get("date_of_birth") else "",
            s.get("team_name", ""),
            s.get("status_name", ""),
            s.get("date_joined").strftime("%d/%m/%Y") if s.get("date_joined") else "",
            s.get("date_left").strftime("%d/%m/%Y") if s.get("date_left") else "",
            s.get("note", ""),
        ]
        ws.append(row)
        _style_data_row(ws, idx + 4, len(HEADERS), idx % 2 == 0)

    _auto_width(ws)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ─── Export: Trainee list ─────────────────────────────────────────────────────

def export_trainees(trainees: list) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Danh sách học viên"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"

    HEADERS = [
        "STT", "Mã HV", "Họ và tên", "Điện thoại", "Email",
        "Biệt đội", "Chương trình", "Trạng thái",
        "Ngày bắt đầu", "Ngày kết thúc dự kiến",
        "Đã chuyển CV", "Ghi chú"
    ]
    _title_row(ws, "DANH SÁCH HỌC VIÊN", len(HEADERS))
    ws.append([])

    ws.append(HEADERS)
    _style_header_row(ws, 4, len(HEADERS))
    ws.row_dimensions[4].height = 20

    for idx, t in enumerate(trainees, 1):
        row = [
            idx,
            t.get("code", ""),
            t.get("fullname", ""),
            t.get("phone", ""),
            t.get("email", ""),
            t.get("team_name", ""),
            t.get("training_program", ""),
            t.get("status_name", ""),
            t.get("start_date").strftime("%d/%m/%Y") if t.get("start_date") else "",
            t.get("expected_end_date").strftime("%d/%m/%Y") if t.get("expected_end_date") else "",
            "Đã chuyển" if t.get("converted_to_staff_id") else "Chưa",
            t.get("note", ""),
        ]
        ws.append(row)
        _style_data_row(ws, idx + 4, len(HEADERS), idx % 2 == 0)

    _auto_width(ws)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ─── Export: Candidate list ───────────────────────────────────────────────────

def export_candidates(candidates: list) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Danh sách ứng viên"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"

    HEADERS = [
        "STT", "Họ và tên", "Điện thoại", "Email",
        "Vị trí", "Nguồn tuyển", "Biệt đội",
        "Trạng thái pipeline", "Ngày phỏng vấn",
        "Đã chuyển đổi", "Ghi chú"
    ]
    _title_row(ws, "DANH SÁCH ỨNG VIÊN TUYỂN DỤNG", len(HEADERS))
    ws.append([])

    ws.append(HEADERS)
    _style_header_row(ws, 4, len(HEADERS))
    ws.row_dimensions[4].height = 20

    PIPELINE_VI = {
        "new": "Mới nộp",
        "reviewing": "Đang xem xét",
        "interview_scheduled": "Đã hẹn PV",
        "interviewed": "Đã phỏng vấn",
        "accepted": "Đã nhận",
        "rejected": "Đã từ chối",
        "dropped": "Đã loại",
    }

    for idx, c in enumerate(candidates, 1):
        row = [
            idx,
            c.get("fullname", ""),
            c.get("phone", ""),
            c.get("email", ""),
            c.get("position", ""),
            c.get("source", ""),
            c.get("team_name", ""),
            PIPELINE_VI.get(c.get("pipeline_status", ""), c.get("pipeline_status", "")),
            c.get("interview_at").strftime("%d/%m/%Y %H:%M") if c.get("interview_at") else "",
            "Đã chuyển" if (c.get("converted_to_trainee_id") or c.get("converted_to_staff_id")) else "Chưa",
            c.get("note", ""),
        ]
        ws.append(row)
        _style_data_row(ws, idx + 4, len(HEADERS), idx % 2 == 0)

    _auto_width(ws)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ─── Export: Meeting attendance (with xlsxwriter chart) ──────────────────────

def export_meeting_attendance(meetings_stats: list, title: str = "Thống kê họp") -> io.BytesIO:
    """
    Uses xlsxwriter for chart support:
    - Sheet 1: raw data table
    - Sheet 2: bar chart attendance rate
    """
    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True})

    # ── Formats ──
    hdr_fmt = wb.add_format({
        "bold": True, "bg_color": "#1E3A5F", "font_color": "white",
        "border": 1, "align": "center", "valign": "vcenter", "text_wrap": True,
    })
    body_fmt = wb.add_format({"border": 1, "valign": "vcenter"})
    alt_fmt  = wb.add_format({"border": 1, "valign": "vcenter", "bg_color": "#EEF2F7"})
    pct_fmt  = wb.add_format({"border": 1, "valign": "vcenter", "num_format": "0.0\"%\""})
    title_fmt = wb.add_format({
        "bold": True, "font_size": 14, "font_color": "#1E3A5F",
        "align": "center", "valign": "vcenter",
    })
    date_fmt = wb.add_format({"border": 1, "num_format": "dd/mm/yyyy hh:mm", "valign": "vcenter"})

    # ── Sheet: Data ──
    ws = wb.add_worksheet("Chi tiết buổi họp")
    ws.set_zoom(90)
    ws.freeze_panes(3, 0)
    ws.set_row(0, 30)
    ws.merge_range("A1:J1", title.upper(), title_fmt)

    HEADERS = [
        "STT", "Tên buổi họp", "Loại", "Ngày tổ chức",
        "Đã mời", "Có mặt", "Vắng", "Phép", "Trễ", "Tỷ lệ (%)"
    ]
    col_widths = [5, 40, 15, 20, 10, 10, 10, 10, 10, 12]
    for ci, (h, w) in enumerate(zip(HEADERS, col_widths)):
        ws.write(2, ci, h, hdr_fmt)
        ws.set_column(ci, ci, w)
    ws.set_row(2, 22)

    for ri, m in enumerate(meetings_stats):
        fmt = alt_fmt if ri % 2 else body_fmt
        row = ri + 3
        ws.write(row, 0, ri + 1, fmt)
        ws.write(row, 1, m.get("meeting_title", ""), fmt)
        ws.write(row, 2, m.get("meeting_type", ""), fmt)
        scheduled = m.get("scheduled_at")
        if isinstance(scheduled, datetime):
            ws.write_datetime(row, 3, scheduled, date_fmt)
        else:
            ws.write(row, 3, str(scheduled or ""), fmt)
        ws.write(row, 4, m.get("total_invited", 0), fmt)
        ws.write(row, 5, m.get("confirmed", 0), fmt)
        ws.write(row, 6, m.get("absent", 0), fmt)
        ws.write(row, 7, m.get("excused", 0), fmt)
        ws.write(row, 8, m.get("late", 0), fmt)
        ws.write(row, 9, m.get("attendance_rate", 0), pct_fmt)

    # ── Sheet: Chart ──
    chart_ws = wb.add_worksheet("Biểu đồ tham dự")
    chart = wb.add_chart({"type": "bar"})
    n = len(meetings_stats)

    # Write names + rates to chart sheet for reference
    chart_ws.write_column("A1", [m.get("meeting_title", "")[:30] for m in meetings_stats])
    chart_ws.write_column("B1", [m.get("attendance_rate", 0) for m in meetings_stats])
    chart_ws.set_column("A:A", 35)
    chart_ws.set_column("B:B", 12)

    chart.add_series({
        "name": "Tỷ lệ tham dự (%)",
        "categories": ["Biểu đồ tham dự", 0, 0, n - 1, 0],
        "values":     ["Biểu đồ tham dự", 0, 1, n - 1, 1],
        "fill": {"color": "#2563EB"},
        "border": {"color": "#1E3A5F"},
    })
    chart.set_title({"name": "Tỷ lệ tham dự theo buổi họp"})
    chart.set_x_axis({"name": "Tỷ lệ (%)"})
    chart.set_size({"width": 700, "height": max(300, n * 22 + 100)})
    chart_ws.insert_chart("D1", chart)

    wb.close()
    buf.seek(0)
    return buf


# ─── Export: Team summary ─────────────────────────────────────────────────────

def export_team_summary(teams: list) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Tổng hợp biệt đội"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"

    HEADERS = [
        "STT", "Mã biệt đội", "Tên biệt đội", "Trưởng đội",
        "Khu vực", "Chuyên viên", "Học viên", "Ứng viên", "Ghi chú"
    ]
    _title_row(ws, "TỔNG HỢP BIỆT ĐỘI", len(HEADERS))
    ws.append([])
    ws.append(HEADERS)
    _style_header_row(ws, 4, len(HEADERS))

    for idx, t in enumerate(teams, 1):
        row = [
            idx,
            t.get("code", ""),
            t.get("name", ""),
            t.get("leader_name", ""),
            t.get("region", ""),
            t.get("staff_count", 0),
            t.get("trainee_count", 0),
            t.get("candidate_count", 0),
            t.get("description", ""),
        ]
        ws.append(row)
        _style_data_row(ws, idx + 4, len(HEADERS), idx % 2 == 0)

    _auto_width(ws)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
