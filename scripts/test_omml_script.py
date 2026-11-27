import docx
from docx import Document
from docx.oxml import parse_xml
from docx.shared import Inches, Pt

doc = Document()
p = doc.add_paragraph()

# Test fraction in OMML:
# (X_ij - M_ij) / (X_ij + M_ij) * 100
omml_frac = """
<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <m:sSub>
    <m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>TBI</m:t></m:r></m:e>
    <m:sub><m:r><m:t>ij</m:t></m:r></m:sub>
  </m:sSub>
  <m:r><m:t>=</m:t></m:r>
  <m:f>
    <m:num>
      <m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ij</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>−</m:t></m:r>
      <m:sSub><m:e><m:r><m:t>M</m:t></m:r></m:e><m:sub><m:r><m:t>ij</m:t></m:r></m:sub></m:sSub>
    </m:num>
    <m:den>
      <m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ij</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>+</m:t></m:r>
      <m:sSub><m:e><m:r><m:t>M</m:t></m:r></m:e><m:sub><m:r><m:t>ij</m:t></m:r></m:sub></m:sSub>
    </m:den>
  </m:f>
  <m:r><m:t>×100</m:t></m:r>
</m:oMath>
"""
p._p.append(parse_xml(omml_frac))
doc.save("test_omml_valid.docx")
print("Saved test_omml_valid.docx successfully!")
