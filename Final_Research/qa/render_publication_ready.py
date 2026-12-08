from pathlib import Path
import importlib.util, os, sys, shutil
root = Path(__file__).resolve().parents[1]
skill = Path('C:/Users/svign/.codex/plugins/cache/openai-primary-runtime/documents/26.1007.11041/skills/documents/render_docx.py')
spec = importlib.util.spec_from_file_location('renderer', skill)
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
renderer._resolve_soffice = lambda: str(root/'tools/LibreOffice/program/soffice.exe')
poppler = Path('C:/Users/svign/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin')
os.environ['PATH'] = str(poppler) + os.pathsep + os.environ.get('PATH','')
dest = root/'qa/publication_ready_20261009/render'
sys.argv = [str(skill),str(root/'paper/Publication_Review_Ready/Review_Manuscript.docx'),'--output_dir',str(dest),'--emit_pdf']
renderer.main()
shutil.copy2(dest/'Review_Manuscript.pdf',root/'paper/Publication_Review_Ready/Review_Manuscript.pdf')
