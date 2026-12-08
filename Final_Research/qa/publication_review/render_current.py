"""Use the packaged DOCX renderer with the existing portable Windows renderer."""
import importlib.util, os, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
skill=Path('C:/Users/svign/.codex/plugins/cache/openai-primary-runtime/documents/26.904.11930/skills/documents/render_docx.py')
spec=importlib.util.spec_from_file_location('packaged_renderer',skill)
renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
# The primary runtime has no bundled LibreOffice for Windows. Use the already
# retained portable research tool, never the user's interactive installation.
renderer._resolve_soffice=lambda:str(root/'tools/LibreOffice/program/soffice.exe')
poppler=Path('C:/Users/svign/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin')
os.environ['PATH']=str(poppler)+os.pathsep+os.environ.get('PATH','')
sys.argv=[str(skill),str(root/'paper/Final_Draft.docx'),'--output_dir',str(root/'qa/publication_review/docx'),'--emit_pdf']
renderer.main()
