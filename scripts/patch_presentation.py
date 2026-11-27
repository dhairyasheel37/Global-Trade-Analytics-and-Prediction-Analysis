import os
from pptx import Presentation

pptx_path = r"C:\Users\DNG\OneDrive\Desktop\trade-system\docs\Global_Trade_Analytics_Presentation.pptx"
prs = Presentation(pptx_path)

modifications = []

for idx, slide in enumerate(prs.slides):
    slide_num = idx + 1
    for shape in slide.shapes:
        if shape.has_text_frame:
            for p in shape.text_frame.paragraphs:
                orig_text = p.text
                new_text = orig_text
                
                # Slide 2: test count
                if slide_num == 2 and "167 Automated Pytest Tests" in orig_text:
                    new_text = orig_text.replace("167 Automated Pytest Tests", "168 Automated Pytest Tests")
                
                # Slide 8: ensemble wording
                if slide_num == 8 and "time-series and ensemble algorithms generating" in orig_text:
                    new_text = orig_text.replace(
                        "time-series and ensemble algorithms generating",
                        "time-series and Random Forest ensemble bagging algorithms generating"
                    )
                
                # Slide 9: consensus -> lowest-MAE selection
                if slide_num == 9 and "Consensus Mean Aggregation" in orig_text:
                    new_text = "• Multi-Model Forecast Comparison: Evaluates 4 candidate models side-by-side with automated lowest-MAE champion selection."
                
                # Slide 10: Laffer wording
                if slide_num == 10 and "Laffer-Style Sensitivity Curves" in orig_text:
                    new_text = "• Tariff Sensitivity & Revenue Yield Curves: Evaluates customs revenue yields across parametric tariff rates versus trade volume contraction."
                
                # Slide 14: 167 tests
                if slide_num == 14 and "167 PYTEST TESTS" in orig_text:
                    new_text = orig_text.replace("167 PYTEST TESTS", "168 PYTEST TESTS")
                if slide_num == 14 and "167 Passed, 0 Failed (~50s execution" in orig_text:
                    new_text = orig_text.replace(
                        "167 Passed, 0 Failed (~50s execution across 17 test modules).",
                        "168 Passed, 0 Failed (~35–50s execution across 18 test modules)."
                    )
                
                # Slide 15: 167 tests
                if slide_num == 15 and "167 automated tests" in orig_text:
                    new_text = orig_text.replace("167 automated tests", "168 automated tests")

                if new_text != orig_text:
                    # Update paragraph text while preserving formatting if possible
                    p.text = new_text
                    modifications.append({
                        "slide": slide_num,
                        "before": orig_text,
                        "after": new_text
                    })

prs.save(pptx_path)

print(f"Total modifications made to PPT: {len(modifications)}")
for mod in modifications:
    print(f"\n--- Slide {mod['slide']} ---")
    print(f"[-] {mod['before']}")
    print(f"[+] {mod['after']}")
