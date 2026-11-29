"""order.csv (+ order_owned.csv) → order.xlsx  (요약 / 주문목록 / 보유·제외)

    python hardware/make_order_xlsx.py
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).parent
F = "Arial"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HEAD = PatternFill("solid", fgColor="2F4F6F")
YELLOW = PatternFill("solid", fgColor="FFFF00")
STAGE = {"1": "EAF2FB", "2": "F3F7EC", "3": "FBF1E6"}
NAMES = {1: "책상 시험 (측정부 + 탐침)", 2: "프레임 + 이동부 + 제어", 3: "리프트 + 자동 회전 + 마무리"}


def header(ws, row, titles):
    for j, h in enumerate(titles, 1):
        c = ws.cell(row, j, h)
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.fill = HEAD
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER


def main():
    buy = list(csv.reader(open(HERE / "order.csv", encoding="utf-8-sig")))[1:]
    owned_path = HERE / "order_owned.csv"
    owned = list(csv.reader(open(owned_path, encoding="utf-8-sig")))[1:] if owned_path.exists() else []

    wb = Workbook()
    ws = wb.active
    ws.title = "주문목록"
    header(ws, 1, ["차수", "분류", "품목", "규격 / 옵션", "수량", "단위", "예상가 최소(원)", "예상가 최대(원)",
                   "실제 구매가(원)", "구매완료", "알리", "네이버", "메모"])
    for r in buy:
        st, cat, item, spec, qty, unit, pmin, pmax, ali, nav, memo, *_ = r
        ws.append([int(st), cat, item, spec, int(qty), unit, int(pmin), int(pmax), None, "X", "알리 검색", "네이버 검색", memo])
        i = ws.max_row
        ws.cell(i, 11).hyperlink = ali
        ws.cell(i, 12).hyperlink = nav
        for col in range(1, 14):
            c = ws.cell(i, col)
            c.border = BORDER
            c.font = Font(name=F, color="0000FF" if col in (5, 7, 8) else "000000")
            c.fill = PatternFill("solid", fgColor=STAGE[st])
            c.alignment = Alignment(vertical="center", wrap_text=col in (3, 4, 13))
        for col in (7, 8, 9):
            ws.cell(i, col).number_format = '#,##0;-#,##0;"-"'
        ws.cell(i, 9).fill = YELLOW
        ws.cell(i, 10).fill = YELLOW
        ws.cell(i, 10).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(i, 1).alignment = Alignment(horizontal="center", vertical="center")
        for col in (11, 12):
            ws.cell(i, col).font = Font(name=F, color="0563C1", underline="single")
    last = ws.max_row
    t = last + 1
    ws.cell(t, 3, "합계")
    for col, L in ((7, "G"), (8, "H"), (9, "I")):
        ws.cell(t, col, f"=SUM({L}2:{L}{last})").number_format = "#,##0"
    ws.cell(t, 10, f'=COUNTIF(J2:J{last},"O")&"/"&COUNTA(J2:J{last})')
    for col in range(1, 14):
        c = ws.cell(t, col)
        c.font = Font(name=F, bold=True)
        c.border = BORDER
        c.fill = PatternFill("solid", fgColor="D9D9D9")
    dv = DataValidation(type="list", formula1='"O,X"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"J2:J{last}")
    ws.conditional_formatting.add(f"A2:M{last}", FormulaRule(formula=['$J2="O"'], fill=PatternFill("solid", fgColor="C6EFCE")))
    for i, w in enumerate([6, 9, 30, 46, 7, 6, 14, 14, 15, 9, 11, 11, 30], 1):
        ws.column_dimensions[chr(64 + i)].width = w
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:M{last}"
    ws.row_dimensions[1].height = 30
    ws.cell(1, 7).comment = Comment("2026년 11월 알리익스프레스·국내 쇼핑몰 시세를 바탕으로 한 Claude의 추정 (품목 수량 전체 금액).", "Claude")

    # 보유·제외
    if owned:
        wo = wb.create_sheet("보유·제외")
        header(wo, 1, ["차수", "분류", "품목", "규격 / 옵션", "수량", "단위", "예상가 최소(원)", "예상가 최대(원)", "제외 이유"])
        for r in owned:
            wo.append([int(r[0]), r[1], r[2], r[3], int(r[4]), r[5], int(r[6]), int(r[7]), r[11]])
            i = wo.max_row
            for col in range(1, 10):
                c = wo.cell(i, col)
                c.font = Font(name=F)
                c.border = BORDER
                c.alignment = Alignment(vertical="center", wrap_text=col in (3, 4, 9))
            for col in (7, 8):
                wo.cell(i, col).number_format = "#,##0"
        lo = wo.max_row
        wo.cell(lo + 1, 3, "절약한 금액")
        for col, L in ((7, "G"), (8, "H")):
            wo.cell(lo + 1, col, f"=SUM({L}2:{L}{lo})").number_format = "#,##0"
        for col in range(1, 10):
            wo.cell(lo + 1, col).font = Font(name=F, bold=True)
        for i, w in enumerate([6, 9, 30, 40, 7, 6, 14, 14, 52], 1):
            wo.column_dimensions[chr(64 + i)].width = w
        wo.freeze_panes = "A2"

    # 요약
    s = wb.create_sheet("요약", 0)
    s["A1"] = "PCB 분석기 부품 주문 요약"
    s["A1"].font = Font(name=F, bold=True, size=14)
    s["A2"] = "노란 칸(주문목록의 '실제 구매가', '구매완료')만 입력하세요. 예: 실제 구매가 7500, 구매완료 O → 행이 초록색으로 바뀝니다."
    s["A2"].font = Font(name=F, italic=True, color="595959")
    header(s, 4, ["차수", "내용", "품목 수", "구매 완료", "예상가 최소(원)", "예상가 최대(원)", "실제 구매 합계(원)"])
    R = f"주문목록!$A$2:$A${last}"
    for k, st in enumerate((1, 2, 3)):
        i = 5 + k
        vals = [st, NAMES[st], f"=COUNTIF({R},A{i})", f'=COUNTIFS({R},A{i},주문목록!$J$2:$J${last},"O")',
                f"=SUMIF({R},A{i},주문목록!$G$2:$G${last})", f"=SUMIF({R},A{i},주문목록!$H$2:$H${last})",
                f"=SUMIF({R},A{i},주문목록!$I$2:$I${last})"]
        for j, v in enumerate(vals, 1):
            c = s.cell(i, j, v)
            c.font = Font(name=F)
            c.border = BORDER
            if j >= 5:
                c.number_format = "#,##0"
    s["A8"] = "부품 합계"
    for j, L in ((3, "C"), (4, "D"), (5, "E"), (6, "F"), (7, "G")):
        s.cell(8, j, f"=SUM({L}5:{L}7)")
    s["A9"] = "배송비·불량 대비 비율"
    s["C9"] = 0.10
    s["C9"].comment = Comment("가정: 배송비와 불량 대비로 부품 합계의 10%. 바꾸면 총 예상이 다시 계산됩니다.", "Claude")
    s["A10"] = "배송·예비"
    s["E10"] = "=E8*$C$9"
    s["F10"] = "=F8*$C$9"
    s["A11"] = "총 예상 (카메라 별도, 이미 구매)"
    s["E11"] = "=E8+E10"
    s["F11"] = "=F8+F10"
    for i in (8, 9, 10, 11):
        for j in range(1, 8):
            c = s.cell(i, j)
            c.border = BORDER
            c.font = Font(name=F, bold=i in (8, 11))
            if j >= 5:
                c.number_format = "#,##0"
    s["C9"].number_format = "0%"
    s["C9"].font = Font(name=F, color="0000FF")
    s["C9"].fill = YELLOW
    row = 13
    if owned:
        s.cell(row, 1, "보유해서 뺀 부품 (보유·제외 탭)").font = Font(name=F, bold=True)
        s.cell(row, 5, f"=SUM('보유·제외'!G2:G{len(owned) + 1})").number_format = "#,##0"
        s.cell(row, 6, f"=SUM('보유·제외'!H2:H{len(owned) + 1})").number_format = "#,##0"
        for j in (5, 6):
            s.cell(row, j).font = Font(name=F)
        row += 2
    s.cell(row, 1, "주문할 때 꼭 확인").font = Font(name=F, bold=True)
    notes = ["주문 순서: 1차(책상 시험)는 지금 → 2차(프레임·이동)는 1차가 오기 전 같이 주문해도 됨 → 3차(리프트·회전)는 2차 조립 후.",
             "리니어 모듈 3종: 스트로크(700 / 100 / 300mm), 볼스크루(1610 / 1605), 'NEMA17 장착' 옵션을 꼭 확인. 배송비가 크면 한 판매자에게 묶어서.",
             "MGN12 레일: '블록 포함' 옵션, 길이 800mm. 받으면 블록이 덜컹거리지 않는지 확인.",
             "2040·2020 재단: 끝면 직각 + 끝면 M5 탭 가공 요청 (길이는 '규격 / 옵션' 칸 그대로).",
             "GT2 풀리: 구멍 8mm, 벨트 폭 6mm 옵션. MKS DLC32는 2장 같은 버전.",
             "보유한 24V 전원이 10A 이상인지 확인 (아니면 24V 15A SMPS 추가, 약 2.5~3.5만원).",
             "LED 링조명은 카메라 렌즈 지름을 잰 뒤에 구매.",
             "받은 모듈의 실제 치수(길이·폭·장착 구멍)를 알려주면 출력 어댑터를 정확한 구멍으로 다시 만들어 줌."]
    for k, n in enumerate(notes):
        s.cell(row + 1 + k, 1, "• " + n).font = Font(name=F)
    for col, w in zip("ABCDEFG", [34, 30, 9, 10, 16, 16, 18]):
        s.column_dimensions[col].width = w
    wb.save(HERE / "order.xlsx")
    print("주문", len(buy), "제외", len(owned))


if __name__ == "__main__":
    main()
