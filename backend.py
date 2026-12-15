import io
import zipfile
import openpyxl
from openpyxl.utils import column_index_from_string


def get_sheet_names(uploaded_file, fallback: list[str]) -> list[str]:
    """Return all sheet names from an uploaded Excel file, or a fallback list."""
    if uploaded_file is None:
        return fallback

    try:
        uploaded_file.seek(0)
        wb = openpyxl.load_workbook(uploaded_file, read_only=True)
        names = wb.sheetnames
        uploaded_file.seek(0)
        return names
    except Exception:
        uploaded_file.seek(0)
        return fallback


def parse_column_mappings(mapping_df) -> list[tuple]:
    """Convert column letters (e.g., 'A' -> 'S') from the UI table into 1-based column indices."""
    col_mappings = []
    for _, row in mapping_df.iterrows():
        src = str(row["File A Column"]).strip().upper()
        tgt = str(row["File B Column"]).strip().upper()

        if src and tgt and src != "NONE" and tgt != "NONE":
            src_idx = column_index_from_string(src)
            tgt_idx = column_index_from_string(tgt)
            desc = row.get("Field Description", "")
            col_mappings.append((src_idx, tgt_idx, src, tgt, desc))

    return col_mappings


def build_po_lookup(
    file_a,
    sheet_name: str,
    po_col: str,
    start_row: int,
    col_mappings: list[tuple],
) -> dict:
    """Read File A (with evaluated formula values) and index rows by Order/PO number."""
    file_a.seek(0)
    wb_a = openpyxl.load_workbook(file_a, data_only=True)
    ws_a = wb_a[sheet_name] if sheet_name in wb_a.sheetnames else wb_a.active

    po_idx_a = column_index_from_string(po_col)
    po_lookup = {}

    for r in range(start_row, ws_a.max_row + 1):
        po_val = ws_a.cell(row=r, column=po_idx_a).value
        if po_val is None:
            continue

        po_key = str(po_val).strip()
        # Keep the first matching record for each PO number
        if po_key and po_key not in po_lookup:
            po_lookup[po_key] = {
                src_idx: ws_a.cell(row=r, column=src_idx).value
                for src_idx, _, _, _, _ in col_mappings
            }

    return po_lookup


def process_single_invoice(
    file_b,
    po_lookup: dict,
    col_mappings: list[tuple],
    sheet_name: str,
    po_col: str,
    start_row: int,
) -> dict:
    """Update a single File B invoice in memory while keeping all styles and formulas intact."""
    file_b.seek(0)
    # data_only=False ensures existing Excel formulas in File B are preserved
    wb_b = openpyxl.load_workbook(file_b, data_only=False)
    ws_b = wb_b[sheet_name] if sheet_name in wb_b.sheetnames else wb_b.active

    po_idx_b = column_index_from_string(po_col)
    updated_count = 0
    missing_records = []

    for r in range(start_row, ws_b.max_row + 1):
        po_val = ws_b.cell(row=r, column=po_idx_b).value
        if po_val is None or not str(po_val).strip():
            continue

        po_key = str(po_val).strip()
        if po_key in po_lookup:
            for src_idx, tgt_idx, _, _, _ in col_mappings:
                cell_val = po_lookup[po_key][src_idx]
                if isinstance(cell_val, str):
                    cell_val = cell_val.strip()
                ws_b.cell(row=r, column=tgt_idx).value = cell_val
            updated_count += 1
        else:
            missing_records.append(
                {"Row in Invoice": r, "Order / PO Number": po_key}
            )

    output_buffer = io.BytesIO()
    wb_b.save(output_buffer)
    output_buffer.seek(0)

    original_name = file_b.name
    if original_name.lower().endswith(".xlsx"):
        output_filename = original_name[:-5] + "_updated.xlsx"
    elif original_name.lower().endswith(".xlsm"):
        output_filename = original_name[:-5] + "_updated.xlsm"
    else:
        output_filename = f"updated_{original_name}"

    return {
        "original_name": original_name,
        "output_filename": output_filename,
        "buffer": output_buffer,
        "updated_count": updated_count,
        "missing_records": missing_records,
    }


def create_zip_bundle(results: list[dict]) -> io.BytesIO:
    """Package multiple updated Excel files into a single downloadable ZIP archive."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for res in results:
            zf.writestr(res["output_filename"], res["buffer"].getvalue())
    zip_buffer.seek(0)
    return zip_buffer


def run_invoice_update(
    file_a,
    files_b: list,
    sheet_a: str,
    po_col_a: str,
    start_row_a: int,
    sheet_b: str,
    po_col_b: str,
    start_row_b: int,
    mapping_df,
) -> dict:
    """Main pipeline: parse mappings -> index File A -> update all File B invoices."""
    col_mappings = parse_column_mappings(mapping_df)
    po_lookup = build_po_lookup(
        file_a=file_a,
        sheet_name=sheet_a,
        po_col=po_col_a,
        start_row=start_row_a,
        col_mappings=col_mappings,
    )

    results = [
        process_single_invoice(
            file_b=fb,
            po_lookup=po_lookup,
            col_mappings=col_mappings,
            sheet_name=sheet_b,
            po_col=po_col_b,
            start_row=start_row_b,
        )
        for fb in files_b
    ]

    return {
        "indexed_count": len(po_lookup),
        "results": results,
        "total_updated": sum(r["updated_count"] for r in results),
        "total_missing": sum(len(r["missing_records"]) for r in results),
    }