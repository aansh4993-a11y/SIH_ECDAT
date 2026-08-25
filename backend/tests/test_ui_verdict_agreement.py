import os

def test_frontend_ui_verdict_agreement():
    """
    Regression test checking that the frontend details screen source code
    properly handles classically_broken first and shows the correct text
    to avoid showing a conflicting Mosca timeline verdict for legacy ciphers.
    """
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))
    page_path = os.path.join(frontend_dir, "src", "app", "scans", "[id]", "artefacts", "[artefactId]", "page.tsx")
    
    # Ensure file exists
    assert os.path.exists(page_path), f"Frontend page.tsx not found at: {page_path}"
        
    with open(page_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    # 1. Assert that classically_broken is checked on the details page
    assert "classically_broken" in content, "Frontend page.tsx does not check for classically_broken"
    
    # 2. Assert that it renders the correct classically broken explanation sentence
    assert "is classically broken today" in content, "Frontend page.tsx is missing the classically broken verdict sentence"
    
    # 3. Assert that classically_broken takes precedence over quantum_vulnerable in the verdict text markup block
    verdict_section_start = content.find('className="text-xs text-slate-500 leading-relaxed pt-2"')
    assert verdict_section_start != -1, "Could not locate verdict text block in frontend code"
    
    verdict_section = content[verdict_section_start:]
    
    verdict_index = verdict_section.find("classically_broken")
    quantum_index = verdict_section.find("quantum_vulnerable")
    
    assert verdict_index != -1, "classically_broken check missing in verdict block"
    assert quantum_index != -1, "quantum_vulnerable check missing in verdict block"
    assert verdict_index < quantum_index, "classically_broken check must take precedence (appear before) quantum_vulnerable in details page verdict"
