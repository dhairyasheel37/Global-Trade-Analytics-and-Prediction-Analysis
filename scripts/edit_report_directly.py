"""
Direct In-Place Editor for B.Tech Capstone Project Report DOCX
Applies Option B Student PRN Ordering, updates Title to 'GLOBAL TRADE ANALYTICS AND PREDICTIVE SYSTEM',
updates Guide to 'K.S. KADAM', preserves all images, diagrams, formatting, tables, and page layout.
"""
import os
import sys
import copy
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DOCX = os.path.join(BASE_DIR, "docs", "BTech_Capstone_Project_Report_DKTE_CSE_2026_2027.docx")
TARGET_DOCX = os.path.join(BASE_DIR, "docs", "Global_Trade_Analytics_and_Predictive_System_Report.docx")

# Option B Student Ordering:
STUDENTS_OPTION_B = [
    ("MR.", "AJAY DESAI", "23UCS027"),
    ("MR.", "DHAIRYASHEEL GAIKWAD", "23UCS033"),
    ("MR.", "RAJ KADAM", "23UCS045"),
    ("MR.", "VIRAJ KADAM", "23UCS048"),
    ("MR.", "AMOGH PUJARI", "22UCS005")
]

STUDENTS_DECL_OPTION_B = [
    ("MR.", "AJAY DESAI", "23UCS027", "_________________"),
    ("MR.", "DHAIRYASHEEL GAIKWAD", "23UCS033", "_________________"),
    ("MR.", "RAJ KADAM", "23UCS045", "_________________"),
    ("MR.", "VIRAJ KADAM", "23UCS048", "_________________"),
    ("MR.", "AMOGH PUJARI", "22UCS005", "_________________")
]

OLD_TITLE_UPPER = "GLOBAL TRADE ANALYTICS AND PREDICTIVE INTELLIGENCE PLATFORM"
NEW_TITLE_UPPER = "GLOBAL TRADE ANALYTICS AND PREDICTIVE SYSTEM"

OLD_TITLE_TITLE = "Global Trade Analytics and Predictive Intelligence Platform"
NEW_TITLE_TITLE = "Global Trade Analytics and Predictive System"

OLD_GUIDE_1 = "DR. P. M. GAVALI"
NEW_GUIDE_1 = "K.S. KADAM"

OLD_GUIDE_2 = "Dr. P. M. Gavali"
NEW_GUIDE_2 = "Prof. K. S. Kadam"

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def style_cell(cell, text, bg_hex):
    set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
    p = cell.paragraphs[0]
    p.text = text
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.1
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(30, 41, 59)

def update_table_students(table, data, header_bg="1E3A5F"):
    # If table has 5 rows (1 header + 4 students), add a 6th row
    while len(table.rows) < len(data) + 1:
        table.add_row()

    # Style and fill rows 1 to 5
    for row_idx, row_vals in enumerate(data, start=1):
        row = table.rows[row_idx]
        bg_color = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, val in enumerate(row_vals):
            cell = row.cells[col_idx]
            style_cell(cell, val, bg_color)

def replace_in_runs(paragraph, search_text, replace_text):
    """Replaces text within individual runs to preserve formatting."""
    full_text = paragraph.text
    if search_text not in full_text:
        return False
    
    # Check if the search text is contained entirely within a single run
    replaced = False
    for run in paragraph.runs:
        if search_text in run.text:
            run.text = run.text.replace(search_text, replace_text)
            replaced = True
    
    # If search text spanned across multiple runs, replace run by run
    if not replaced:
        # Reconstruct by replacing in the full text and assigning to first run, clearing remaining
        combined = full_text.replace(search_text, replace_text)
        if paragraph.runs:
            first_run = paragraph.runs[0]
            first_run.text = combined
            for r in paragraph.runs[1:]:
                r.text = ""
        else:
            paragraph.text = combined
    return True

def edit_document():
    print(f"Loading document: {SRC_DOCX}")
    doc = Document(SRC_DOCX)
    
    # 1. Update Student Tables (Table 0, Table 1, Table 2)
    print("Updating student tables...")
    # Table 0: Cover Page
    update_table_students(doc.tables[0], STUDENTS_OPTION_B)
    # Table 1: Certificate Page
    update_table_students(doc.tables[1], STUDENTS_OPTION_B)
    # Table 2: Declaration Page
    update_table_students(doc.tables[2], STUDENTS_DECL_OPTION_B)
    
    # 2. Iterate through all paragraphs and perform targeted run-level replacements
    title_replacements = 0
    guide_replacements = 0
    
    for idx, p in enumerate(doc.paragraphs):
        txt = p.text
        
        # Check P[0]: Cover Page Title
        if idx == 0:
            for r in p.runs:
                if "PREDICTIVE INTELLIGENCE PLATFORM" in r.text:
                    r.text = r.text.replace("GLOBAL TRADE ANALYTICS AND PREDICTIVE INTELLIGENCE PLATFORM", NEW_TITLE_UPPER)
                    title_replacements += 1
        
        # Check P[3]: Cover Page Guide
        elif idx == 3:
            for r in p.runs:
                if "GAVALI" in r.text:
                    r.text = f"{NEW_GUIDE_1}\n(Dept. of Computer Science & Engineering)"
                    guide_replacements += 1
        
        # Check P[7]: Certificate Text
        elif idx == 7:
            for r in p.runs:
                if "PREDICTIVE INTELLIGENCE PLATFORM" in r.text:
                    r.text = r.text.replace(OLD_TITLE_UPPER, NEW_TITLE_UPPER)
                    title_replacements += 1
        
        # Check P[9]: Certificate Signatures
        elif idx == 9:
            for r in p.runs:
                if "GAVALI" in r.text:
                    r.text = r.text.replace("DR. P. M. GAVALI", NEW_GUIDE_1)
                    guide_replacements += 1
        
        # Check P[12]: Declaration Text
        elif idx == 12:
            for r in p.runs:
                if "PREDICTIVE INTELLIGENCE PLATFORM" in r.text:
                    r.text = r.text.replace(OLD_TITLE_UPPER, NEW_TITLE_UPPER)
                    title_replacements += 1
        
        # Check P[15]: Acknowledgement Guide Gratitude
        elif idx == 15:
            for r in p.runs:
                if "Gavali" in r.text or "GAVALI" in r.text:
                    r.text = r.text.replace("Dr. P. M. Gavali", NEW_GUIDE_2)
                    guide_replacements += 1
        
        # Check P[18]: Acknowledgement Student Sign-offs
        elif idx == 18:
            new_signoff = (
                "Thank you,\n\n"
                "MR.   AJAY DESAI                 23UCS027\n"
                "MR.   DHAIRYASHEEL GAIKWAD       23UCS033\n"
                "MR.   RAJ KADAM                  23UCS045\n"
                "MR.   VIRAJ KADAM                23UCS048\n"
                "MR.   AMOGH PUJARI               22UCS005"
            )
            p.text = new_signoff
            p.runs[0].font.name = "Times New Roman"
        
        # Check P[269]: Publication Authors
        elif idx == 269:
            p.text = (
                "Authors: Ajay Desai, Dhairyasheel Gaikwad, Raj Kadam, Viraj Kadam, Amogh Pujari, and Prof. K. S. Kadam\n"
                "Department of Computer Science & Engineering, D.K.T.E. Society’s Textile & Engineering Institute, Ichalkaranji"
            )
            p.runs[0].font.name = "Times New Roman"
            p.runs[0].font.size = Pt(12)
        
        # General replacements for remaining body text
        else:
            if OLD_TITLE_UPPER in txt:
                replace_in_runs(p, OLD_TITLE_UPPER, NEW_TITLE_UPPER)
                title_replacements += 1
            if OLD_TITLE_TITLE in txt:
                replace_in_runs(p, OLD_TITLE_TITLE, NEW_TITLE_TITLE)
                title_replacements += 1
            if OLD_GUIDE_1 in txt:
                replace_in_runs(p, OLD_GUIDE_1, NEW_GUIDE_1)
                guide_replacements += 1
            if OLD_GUIDE_2 in txt:
                replace_in_runs(p, OLD_GUIDE_2, NEW_GUIDE_2)
                guide_replacements += 1
    
    print(f"Title replacements made: {title_replacements}")
    print(f"Guide replacements made: {guide_replacements}")
    
    # Save target document
    doc.save(TARGET_DOCX)
    print(f"Successfully saved updated report to: {TARGET_DOCX}")
    
    # Also save to BTech_Capstone_Project_Report_DKTE_CSE_2026_2027_Updated.docx
    updated_path = os.path.join(BASE_DIR, "docs", "BTech_Capstone_Project_Report_DKTE_CSE_2026_2027_Updated.docx")
    try:
        doc.save(updated_path)
        print(f"Also saved copy to: {updated_path}")
    except Exception as e:
        print(f"Could not save to {updated_path}: {e}")

if __name__ == "__main__":
    edit_document()
