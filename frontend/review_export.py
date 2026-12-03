from copy import copy
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill


DIMENSIONS = ("semantic_type", "data_domain", "personal_data", "sensitivity")


def write_row(sheet, values):
    sheet.append(values)
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"


def reviewed_workbook(source, catalog, reviews, arabic):
    book = load_workbook(BytesIO(source))
    fields = {(r["table_name"], r["column_name"]): copy(r) for r in catalog["classifications"]}
    summary = book.create_sheet("تصنيف الأعمدة" if arabic else "Field classifications")
    log = book.create_sheet("سجل التصحيحات" if arabic else "Correction history")
    dimensions = ("نوع الحقل", "المجال", "بيانات شخصية", "الحساسية") if arabic else DIMENSIONS
    ids = ["الجدول", "العمود"] if arabic else ["Table", "Column"]
    governance_fields = ("pdpl_category", "pdpl_basis", "pdpl_reference", "ndmo_level", "ndmo_basis", "ndmo_reference", "ndmo_handling_level", "governance_review_required", "governance_possible_sensitive", "governance_review_reasons")
    governance_headers = (["الخصوصية الأصلية PDPL", "أساس الخصوصية الأصلي", "مرجع الخصوصية", "السرية الأصلية NDMO", "أساس السرية الأصلي", "مرجع السرية", "الحماية الأصلية", "مراجعة الحوكمة الأصلية", "حساسية محتملة أصلًا", "أسباب مراجعة الحوكمة", "حالة التقييم"] if arabic else ["Original PDPL", "Original PDPL basis", "PDPL reference", "Original NDMO", "Original NDMO basis", "NDMO reference", "Original handling level", "Original governance review", "Original possible sensitive", "Original governance reasons", "Assessment status"])
    write_row(summary, ids + list(dimensions) + (["المعنى الأصلي", "الثقة الأصلية", "الفائدة المحتملة الأصلية", "مطلوب مراجعة أصلاً"] if arabic else ["Original meaning", "Original confidence", "Original potential value", "Originally flagged"]) + governance_headers)
    audit_headers = ["الخاصية", "قبل", "بعد", "المراجع", "السبب", "التوقيت"] if arabic else [
        "Property", "Before", "After", "Reviewer", "Reason", "Time"
    ]
    write_row(log, ids + audit_headers)
    for review in reviews:
        key = (review["table"], review["field"])
        field = fields[key]
        for dimension, value in review["changes"].items():
            if dimension not in DIMENSIONS:
                raise ValueError("Unknown classification property")
            write_row(log, [*key, dimensions[DIMENSIONS.index(dimension)], field.get(dimension),
                            value, review["reviewer"], review["reason"], review["reviewed_at"]])
            field[dimension] = value
    corrected_keys = {(r["table"], r["field"]) for r in reviews}
    for key, field in fields.items():
        governance_values = [field.get(k) for k in governance_fields]
        if isinstance(governance_values[-1], list):
            governance_values[-1] = "; ".join(str(v) for v in governance_values[-1])
        if field.get("pdpl_category") is None:
            status = "لم يُقيّم" if arabic else "Not assessed"
        elif key in corrected_keys:
            status = "تقييم أصلي مبدئي؛ يلزم إعادة تقييم بعد التصحيح" if arabic else "Original provisional assessment; reassess after correction"
        else:
            status = "تقييم أصلي مبدئي؛ ليس اعتمادًا نظاميًا" if arabic else "Original provisional assessment; not legal approval"
        write_row(summary, [*key, *(field.get(d) for d in DIMENSIONS), field.get("field_meaning"), field.get("confidence"), field.get("potential_value"), field.get("review_required"), *governance_values, status])
    for sheet in (summary, log):
        sheet.freeze_panes = "A2"
        sheet.sheet_view.rightToLeft = arabic
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="463778")
            sheet.column_dimensions[cell.column_letter].width = 26
    output = BytesIO()
    book.save(output)
    book.close()
    return output.getvalue()
