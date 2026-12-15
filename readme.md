# 📊 MHJ Invoice Packing List Updater

A simple Streamlit web app that automates filling out MHJ invoice spreadsheets. It cross-references **Order / PO Numbers** between a source file (**File A**) and one or more target invoice files (**File B**), copying mapped fields over while keeping all original Excel styling, colors, borders, and formulas intact.

---

## 🎯 Purpose

Manually copying barcodes, style codes, descriptions, sizes, and colours from tag/shipment sheets into invoice packing lists is slow and error-prone. This tool automates the entire lookup and fill process in a few clicks—and highlights any PO numbers that could not be matched.

---

## 🗂️ Project Structure

```text
├── app.py              # Frontend UI (Streamlit layout, uploaders, presets, download buttons)
├── backend.py          # Backend logic (Excel reading, PO matching, cell updating, ZIP creation)
├── requirements.txt    # Python dependencies for Streamlit Cloud
└── README.md           # Project overview and usage guide