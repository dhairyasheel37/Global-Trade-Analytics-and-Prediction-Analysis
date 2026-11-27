"""
Verification script for all 10 OMML math equations.
"""
from docx import Document
from docx.oxml import parse_xml

doc = Document()

# OMML XML strings for all 10 equations
equations = [
    # Eq 1: K = <refYear, reporterISO, partnerISO, flowCode, cmdCode>
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:r><m:rPr><m:sty m:val="b"/></m:rPr><m:t>K</m:t></m:r>
      <m:r><m:t>=</m:t></m:r>
      <m:d>
        <m:dPr><m:begChr m:val="⟨"/><m:endChr m:val="⟩"/><m:grow/></m:dPr>
        <m:e>
          <m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>refYear</m:t></m:r>
          <m:r><m:t>, </m:t></m:r>
          <m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>reporterISO</m:t></m:r>
          <m:r><m:t>, </m:t></m:r>
          <m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>partnerISO</m:t></m:r>
          <m:r><m:t>, </m:t></m:r>
          <m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>flowCode</m:t></m:r>
          <m:r><m:t>, </m:t></m:r>
          <m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>cmdCode</m:t></m:r>
        </m:e>
      </m:d>
    </m:oMath>
    """,
    # Eq 2: TBI_ij = (X_ij - M_ij) / (X_ij + M_ij) * 100
    """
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
    """,
    # Eq 3: RCA_ik = (X_ik / sum_k X_ik) / (sum_i X_ik / sum_i sum_k X_ik)
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>RCA</m:t></m:r></m:e>
        <m:sub><m:r><m:t>ik</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:f>
        <m:num>
          <m:f>
            <m:num><m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ik</m:t></m:r></m:sub></m:sSub></m:num>
            <m:den>
              <m:nary>
                <m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="subSup"/><m:subHide/><m:supHide/></m:naryPr>
                <m:sub><m:r><m:t>k</m:t></m:r></m:sub>
                <m:sup/>
                <m:e><m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ik</m:t></m:r></m:sub></m:sSub></m:e>
              </m:nary>
            </m:den>
          </m:f>
        </m:num>
        <m:den>
          <m:f>
            <m:num>
              <m:nary>
                <m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="subSup"/><m:subHide/><m:supHide/></m:naryPr>
                <m:sub><m:r><m:t>i</m:t></m:r></m:sub>
                <m:sup/>
                <m:e><m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ik</m:t></m:r></m:sub></m:sSub></m:e>
              </m:nary>
            </m:num>
            <m:den>
              <m:nary>
                <m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="subSup"/><m:subHide/><m:supHide/></m:naryPr>
                <m:sub><m:r><m:t>i</m:t></m:r></m:sub>
                <m:sup/>
                <m:e>
                  <m:nary>
                    <m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="subSup"/><m:subHide/><m:supHide/></m:naryPr>
                    <m:sub><m:r><m:t>k</m:t></m:r></m:sub>
                    <m:sup/>
                    <m:e><m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ik</m:t></m:r></m:sub></m:sSub></m:e>
                  </m:nary>
                </m:e>
              </m:nary>
            </m:den>
          </m:f>
        </m:den>
      </m:f>
    </m:oMath>
    """,
    # Eq 4: GLI_ijk = 1 - |X_ijk - M_ijk| / (X_ijk + M_ijk)
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>GLI</m:t></m:r></m:e>
        <m:sub><m:r><m:t>ijk</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>=1−</m:t></m:r>
      <m:f>
        <m:num>
          <m:d>
            <m:dPr><m:begChr m:val="|"/><m:endChr m:val="|"/><m:grow/></m:dPr>
            <m:e>
              <m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ijk</m:t></m:r></m:sub></m:sSub>
              <m:r><m:t>−</m:t></m:r>
              <m:sSub><m:e><m:r><m:t>M</m:t></m:r></m:e><m:sub><m:r><m:t>ijk</m:t></m:r></m:sub></m:sSub>
            </m:e>
          </m:d>
        </m:num>
        <m:den>
          <m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ijk</m:t></m:r></m:sub></m:sSub>
          <m:r><m:t>+</m:t></m:r>
          <m:sSub><m:e><m:r><m:t>M</m:t></m:r></m:e><m:sub><m:r><m:t>ijk</m:t></m:r></m:sub></m:sSub>
        </m:den>
      </m:f>
    </m:oMath>
    """,
    # Eq 5: HHI_i = sum_j (X_ij / sum_j X_ij)^2 * 10,000
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>HHI</m:t></m:r></m:e>
        <m:sub><m:r><m:t>i</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:nary>
        <m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="subSup"/></m:naryPr>
        <m:sub><m:r><m:t>j=1</m:t></m:r></m:sub>
        <m:sup><m:r><m:t>N</m:t></m:r></m:sup>
        <m:e>
          <m:sSup>
            <m:e>
              <m:d>
                <m:dPr><m:begChr m:val="("/><m:endChr m:val=")"/><m:grow/></m:dPr>
                <m:e>
                  <m:f>
                    <m:num><m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ij</m:t></m:r></m:sub></m:sSub></m:num>
                    <m:den>
                      <m:nary>
                        <m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="subSup"/><m:subHide/><m:supHide/></m:naryPr>
                        <m:sub><m:r><m:t>j</m:t></m:r></m:sub>
                        <m:sup/>
                        <m:e><m:sSub><m:e><m:r><m:t>X</m:t></m:r></m:e><m:sub><m:r><m:t>ij</m:t></m:r></m:sub></m:sSub></m:e>
                      </m:nary>
                    </m:den>
                  </m:f>
                </m:e>
              </m:d>
            </m:e>
            <m:sup><m:r><m:t>2</m:t></m:r></m:sup>
          </m:sSup>
        </m:e>
      </m:nary>
      <m:r><m:t>×10,000</m:t></m:r>
    </m:oMath>
    """,
    # Eq 6: lag_1 = y_{t-1}, lag_2 = y_{t-2}, roll_3 = (y_{t-1} + y_{t-2} + y_{t-3}) / 3
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub><m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>lag</m:t></m:r></m:e><m:sub><m:r><m:t>1</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:sSub><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sub><m:r><m:t>t−1</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>, </m:t></m:r>
      <m:sSub><m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>lag</m:t></m:r></m:e><m:sub><m:r><m:t>2</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:sSub><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sub><m:r><m:t>t−2</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>, </m:t></m:r>
      <m:sSub><m:e><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>roll</m:t></m:r></m:e><m:sub><m:r><m:t>3</m:t></m:r></m:sub></m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:f>
        <m:num>
          <m:sSub><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sub><m:r><m:t>t−1</m:t></m:r></m:sub></m:sSub>
          <m:r><m:t>+</m:t></m:r>
          <m:sSub><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sub><m:r><m:t>t−2</m:t></m:r></m:sub></m:sSub>
          <m:r><m:t>+</m:t></m:r>
          <m:sSub><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sub><m:r><m:t>t−3</m:t></m:r></m:sub></m:sSub>
        </m:num>
        <m:den><m:r><m:t>3</m:t></m:r></m:den>
      </m:f>
    </m:oMath>
    """,
    # Eq 7: y_hat_{T+h} +- 1.96 * sigma_epsilon * sqrt(h)
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e>
          <m:acc>
            <m:accPr><m:chr m:val="̂"/></m:accPr>
            <m:e><m:r><m:t>y</m:t></m:r></m:e>
          </m:acc>
        </m:e>
        <m:sub><m:r><m:t>T+h</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>±1.96·</m:t></m:r>
      <m:sSub>
        <m:e><m:r><m:t>σ</m:t></m:r></m:e>
        <m:sub><m:r><m:t>ϵ</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>·</m:t></m:r>
      <m:rad>
        <m:radPr><m:degHide/></m:radPr>
        <m:deg/>
        <m:e><m:r><m:t>h</m:t></m:r></m:e>
      </m:rad>
    </m:oMath>
    """,
    # Eq 8: M_sim = M_base * (1 + tau)^epsilon * (1 + Delta_demand)
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e><m:r><m:t>M</m:t></m:r></m:e>
        <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>sim</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:sSub>
        <m:e><m:r><m:t>M</m:t></m:r></m:e>
        <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>base</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>×</m:t></m:r>
      <m:sSup>
        <m:e>
          <m:d>
            <m:dPr><m:begChr m:val="("/><m:endChr m:val=")"/><m:grow/></m:dPr>
            <m:e><m:r><m:t>1+τ</m:t></m:r></m:e>
          </m:d>
        </m:e>
        <m:sup><m:r><m:t>ε</m:t></m:r></m:sup>
      </m:sSup>
      <m:r><m:t>×</m:t></m:r>
      <m:d>
        <m:dPr><m:begChr m:val="("/><m:endChr m:val=")"/><m:grow/></m:dPr>
        <m:e>
          <m:r><m:t>1+Δ</m:t></m:r>
          <m:sSub>
            <m:e><m:r><m:t></m:t></m:r></m:e>
            <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>demand</m:t></m:r></m:sub>
          </m:sSub>
        </m:e>
      </m:d>
    </m:oMath>
    """,
    # Eq 9: R_customs = tau * M_sim
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e><m:r><m:t>R</m:t></m:r></m:e>
        <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>customs</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>=τ×</m:t></m:r>
      <m:sSub>
        <m:e><m:r><m:t>M</m:t></m:r></m:e>
        <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>sim</m:t></m:r></m:sub>
      </m:sSub>
    </m:oMath>
    """,
    # Eq 10: V_diverted = (M_base - M_sim) * delta_diversion
    """
    <m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
      <m:sSub>
        <m:e><m:r><m:t>V</m:t></m:r></m:e>
        <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>diverted</m:t></m:r></m:sub>
      </m:sSub>
      <m:r><m:t>=</m:t></m:r>
      <m:d>
        <m:dPr><m:begChr m:val="("/><m:endChr m:val=")"/><m:grow/></m:dPr>
        <m:e>
          <m:sSub><m:e><m:r><m:t>M</m:t></m:r></m:e><m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>base</m:t></m:r></m:sub></m:sSub>
          <m:r><m:t>−</m:t></m:r>
          <m:sSub><m:e><m:r><m:t>M</m:t></m:r></m:e><m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>sim</m:t></m:r></m:sub></m:sSub>
        </m:e>
      </m:d>
      <m:r><m:t>×δ</m:t></m:r>
      <m:sSub>
        <m:e><m:r><m:t></m:t></m:r></m:e>
        <m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>diversion</m:t></m:r></m:sub>
      </m:sSub>
    </m:oMath>
    """
]

for idx, eq in enumerate(equations, 1):
    try:
        p = doc.add_paragraph()
        elm = parse_xml(eq.strip())
        p._p.append(elm)
        print(f"Eq {idx} parsed successfully!")
    except Exception as e:
        print(f"Eq {idx} failed: {e}")

doc.save("test_all_omml.docx")
print("Saved test_all_omml.docx successfully!")
