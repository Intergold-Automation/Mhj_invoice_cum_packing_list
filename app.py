import pandas as pd
import streamlit as st
from backend import create_zip_bundle, get_sheet_names, run_invoice_update

st.set_page_config(
    page_title="MHJ Invoice Packing list",
    page_icon="📊",
    layout="wide",
)

st.title("📊 MHJ Invoice Packing list")
st.markdown(
    "Upload **File A (Source/Lookup)** and **File B (Target Invoice(s))** to cross-reference order/PO numbers "
    "and map values while preserving all formatting, styles, and formulas."
)


def render_workflow_tab(
    tab_key: str,
    uploader_a_label: str,
    uploader_b_label: str,
    default_sheet_a: str,
    default_po_col_a: str,
    default_start_row_a: int,
    default_po_col_b: str,
    default_start_row_b: int,
    default_mappings: list[dict],
):
    # 1. File Uploaders
    col_file_a, col_file_b = st.columns(2)
    with col_file_a:
        file_a = st.file_uploader(
            uploader_a_label,
            type=["xlsx", "xlsm"],
            key=f"{tab_key}_file_a",
        )
    with col_file_b:
        files_b = st.file_uploader(
            uploader_b_label,
            type=["xlsx", "xlsm"],
            accept_multiple_files=True,
            key=f"{tab_key}_files_b",
        )

    # 2. Coordinate & Sheet Settings
    st.markdown("---")
    st.subheader("⚙️ Coordinate & Mapping Settings")

    sheet_names_a = get_sheet_names(file_a, [default_sheet_a])
    first_file_b = files_b[0] if files_b else None
    sheet_names_b = get_sheet_names(first_file_b, ["Invoice"])

    config_col1, config_col2 = st.columns(2)

    with config_col1:
        st.markdown("#### File A Settings (Source / Tag File)")
        default_a_idx = (
            sheet_names_a.index(default_sheet_a)
            if default_sheet_a in sheet_names_a
            else 0
        )
        selected_sheet_a = st.selectbox(
            "File A Sheet",
            sheet_names_a,
            index=default_a_idx,
            key=f"{tab_key}_sheet_a",
        )
        po_col_a = (
            st.text_input(
                "Lookup Column in File A",
                value=default_po_col_a,
                help="Column in File A containing Order / PO numbers to match against",
                key=f"{tab_key}_po_col_a",
            )
            .strip()
            .upper()
        )
        start_row_a = st.number_input(
            "Data Start Row in File A",
            min_value=1,
            value=default_start_row_a,
            step=1,
            key=f"{tab_key}_start_row_a",
        )

    with config_col2:
        st.markdown("#### File B Settings (Target Invoice)")
        selected_sheet_b = st.selectbox(
            "File B Sheet",
            sheet_names_b,
            index=0,
            key=f"{tab_key}_sheet_b",
        )
        po_col_b = (
            st.text_input(
                "Lookup Column in File B",
                value=default_po_col_b,
                help="Column in Invoice containing Order / PO numbers to search for",
                key=f"{tab_key}_po_col_b",
            )
            .strip()
            .upper()
        )
        start_row_b = st.number_input(
            "Data Start Row in File B",
            min_value=1,
            value=default_start_row_b,
            step=1,
            key=f"{tab_key}_start_row_b",
        )

    # 3. Editable Column Mapping Table
    st.markdown("#### 🔄 Column Mappings (File A ➔ File B)")
    st.caption(
        "Define which column in File A maps to which column in File B. You can modify, add, or remove rows below:"
    )

    edited_mapping_df = st.data_editor(
        pd.DataFrame(default_mappings),
        num_rows="dynamic",
        width="stretch",
        key=f"{tab_key}_mapping_editor",
        column_config={
            "File A Column": st.column_config.TextColumn(
                "File A Source Col", required=True
            ),
            "File B Column": st.column_config.TextColumn(
                "File B Target Col", required=True
            ),
            "Field Description": st.column_config.TextColumn("Description / Label"),
        },
    )

    # 4. Run Backend & Display Results
    st.markdown("---")
    if st.button(
        "🚀 Process & Update Invoice File(s)",
        type="primary",
        key=f"{tab_key}_process_btn",
    ):
        if not file_a or not files_b:
            st.error(
                "⚠️ Please upload both File A and at least one File B invoice to proceed."
            )
            return

        with st.spinner(f"Processing {len(files_b)} invoice file(s)..."):
            try:
                summary = run_invoice_update(
                    file_a=file_a,
                    files_b=files_b,
                    sheet_a=selected_sheet_a,
                    po_col_a=po_col_a,
                    start_row_a=start_row_a,
                    sheet_b=selected_sheet_b,
                    po_col_b=po_col_b,
                    start_row_b=start_row_b,
                    mapping_df=edited_mapping_df,
                )

                results = summary["results"]
                total_updated = summary["total_updated"]
                total_missing = summary["total_missing"]

                st.success(
                    f"✅ Processed **{len(results)}** invoice file(s) and updated **{total_updated}** total rows!"
                )

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Indexed Records in File A", summary["indexed_count"])
                m2.metric("Invoices Processed", len(results))
                m3.metric("Total Rows Updated", total_updated)
                m4.metric("Total Unmatched Rows", total_missing)

                # Bulk ZIP download for multiple invoices
                if len(results) > 1:
                    zip_buffer = create_zip_bundle(results)
                    st.download_button(
                        label=f"📦 Download All {len(results)} Updated Files (ZIP)",
                        data=zip_buffer,
                        file_name="MHJ_Updated_Invoices.zip",
                        mime="application/zip",
                        key=f"{tab_key}_download_all_zip",
                    )

                # Individual file breakdown
                st.markdown("#### 📄 Processed Invoice Files")
                for idx, res in enumerate(results):
                    with st.container(border=True):
                        c_info, c_stat, c_btn = st.columns([3, 2, 2])
                        with c_info:
                            st.markdown(f"**{res['original_name']}**")
                            st.caption(f"Output: `{res['output_filename']}`")
                        with c_stat:
                            st.write(
                                f"✅ Updated: **{res['updated_count']}** | "
                                f"⚠️ Unmatched: **{len(res['missing_records'])}**"
                            )
                        with c_btn:
                            st.download_button(
                                label="📥 Download Excel",
                                data=res["buffer"].getvalue(),
                                file_name=res["output_filename"],
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key=f"{tab_key}_dl_{idx}_{res['output_filename']}",
                            )

                        if res["missing_records"]:
                            with st.expander(
                                f"⚠️ View {len(res['missing_records'])} Unmatched Record(s) in {res['original_name']}"
                            ):
                                st.table(pd.DataFrame(res["missing_records"]))

            except Exception as e:
                st.error(f"❌ An error occurred during processing: {str(e)}")


# ----------------- Tabs & Presets -----------------
tab_ajinkya, tab_nilesh = st.tabs(["Tab A : Ajinkya Sir", "Tab B : Nilesh Sir"])

with tab_ajinkya:
    ajinkya_mappings = [
        {"File A Column": "D", "File B Column": "S", "Field Description": "Colour Code"},
        {"File A Column": "E", "File B Column": "T", "Field Description": "Size Code"},
        {"File A Column": "F", "File B Column": "L", "Field Description": "Barcode"},
        {"File A Column": "G", "File B Column": "M", "Field Description": "Item Description"},
        {"File A Column": "H", "File B Column": "K", "Field Description": "Style Code"},
        {"File A Column": "N", "File B Column": "R", "Field Description": "Product Code"},
    ]
    render_workflow_tab(
        tab_key="ajinkya",
        uploader_a_label="Upload File A (Lookup Source - e.g., MHJ SPO)",
        uploader_b_label="Upload File B (Target Invoice(s) - Multiple Allowed)",
        default_sheet_a="Tag",
        default_po_col_a="B",
        default_start_row_a=2,
        default_po_col_b="I",
        default_start_row_b=25,
        default_mappings=ajinkya_mappings,
    )

with tab_nilesh:
    nilesh_mappings = [
        {"File A Column": "G", "File B Column": "I", "Field Description": "Customer PO"},
        {"File A Column": "J", "File B Column": "L", "Field Description": "Sku#"},
        {"File A Column": "M", "File B Column": "J", "Field Description": "Sku SR"},
        {"File A Column": "N", "File B Column": "M", "Field Description": "Description on PO #"},
        {"File A Column": "AJ", "File B Column": "R", "Field Description": "Item number"},
        {"File A Column": "AL", "File B Column": "K", "Field Description": "Style code"},
        {"File A Column": "AN", "File B Column": "T", "Field Description": "Size"},
        {"File A Column": "AO", "File B Column": "S", "Field Description": "Colour"},
    ]
    render_workflow_tab(
        tab_key="nilesh",
        uploader_a_label="Upload File A (MHJ PO Tags / Shipment List)",
        uploader_b_label="Upload File B (MHJ Invoice(s) - Multiple Allowed)",
        default_sheet_a="MHJ OPS",
        default_po_col_a="E",
        default_start_row_a=4,
        default_po_col_b="G",
        default_start_row_b=25,
        default_mappings=nilesh_mappings,
    )