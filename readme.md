# 📊 MHJ Invoice Packing List Updater

🌐 **Live Web App:** [https://mhj-invoice-packing-list.streamlit.app/](https://mhj-invoice-packing-list.streamlit.app/)

A Streamlit web app that automates filling out MHJ invoice packing lists. It cross-references **Order / PO Numbers** between a source sheet (**File A**) and one or more target invoice files (**File B**), copying mapped fields over while keeping all original Excel styling, colors, borders, and formulas intact.

---

## 🎯 Purpose

Manually copying barcodes, style codes, descriptions, sizes, and colours from tag/shipment sheets into invoice packing lists takes time and risks copy-paste errors. This tool automates the lookup and fill process in a few clicks and flags any PO numbers that could not be matched.

---

## 🔄 Step-by-Step Workflow (For Users)

1. **Open the App:** Visit [mhj-invoice-packing-list.streamlit.app](https://mhj-invoice-packing-list.streamlit.app/).
2. **Choose a Workflow Tab:**
   - **Tab A (Ajinkya Sir):** Pre-configured for `Tag` sheet (`PO Col: B`, `Start Row: 2`) ➔ Invoice (`PO Col: I`, `Start Row: 25`).
   - **Tab B (Nilesh Sir):** Pre-configured for `MHJ OPS` sheet (`PO Col: E`, `Start Row: 4`) ➔ Invoice (`PO Col: G`, `Start Row: 25`).
3. **Upload Files:**
   - Upload **1 Source / Lookup File (File A)** (`.xlsx` or `.xlsm`).
   - Upload **1 or more Target Invoice Files (File B)** (`.xlsx` or `.xlsm`).
4. **Verify Settings (Optional):** Adjust sheet names, lookup columns, start rows, or add/edit column mappings in the interactive table if a file layout changes.
5. **Process & Download:**
   - Click **🚀 Process & Update Invoice File(s)**.
   - Review the summary metrics (indexed records, updated rows, unmatched rows).
   - Expand any file card to inspect unmatched PO numbers.
   - Download individual `*_updated.xlsx` files or download all updated invoices at once as `MHJ_Updated_Invoices.zip`.

---

## 🗂️ Project Structure & How the Files Work Together

```text
├── app.py              # Frontend UI (Streamlit layout, file uploaders, presets, download buttons)
├── backend.py          # Backend logic (Excel reading, PO matching, cell updating, ZIP creation)
├── requirements.txt    # Python dependencies for Streamlit Community Cloud
└── README.md           # Project overview, user guide, and local setup
```

* **`app.py` (Frontend):** Renders the two preset workflow tabs, collects uploaded `.xlsx`/`.xlsm` files, lets users tweak sheet names, start rows, or column mappings, passes those inputs to `backend.py`, and displays metrics and download buttons.
* **`backend.py` (Backend):**
  * `get_sheet_names()` — Reads available sheet names from uploaded Excel files.
  * `parse_column_mappings()` — Converts column letters (such as `D` ➔ `S`) from the UI table into 1-based Excel column numbers.
  * `build_po_lookup()` — Reads **File A** (`data_only=True` so evaluated formula values are captured) and builds a fast lookup dictionary keyed by PO number.
  * `process_single_invoice()` — Opens each **File B** (`data_only=False` so existing invoice formulas stay intact), fills matching rows, and logs any unmatched PO numbers.
  * `create_zip_bundle()` — Packages multiple updated invoices into a single `.zip` archive.
  * `run_invoice_update()` — Coordinates the full pipeline from start to finish.

---

## 💻 Running Locally (For Developers)

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd <your-repo-folder>
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Start the app:**
   ```bash
   streamlit run app.py
   ```