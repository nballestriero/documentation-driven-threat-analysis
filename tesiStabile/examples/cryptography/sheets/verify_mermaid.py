"""Read-only regeneration of the CRYPTOGRAPHY R2 sheets."""
from pathlib import Path
import subprocess, sys, tempfile, json
here = Path(__file__).resolve().parent
root = here.parents[2]
doc = (root/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory(prefix='ddta-crypto-r2-') as tmp:
    for ttl in sorted(here.glob('*.ttl')):
        outputs=[]
        for run in (1,2):
            out=Path(tmp)/ttl.stem/str(run)
            subprocess.run([sys.executable,str(root/'tools/visualization-tool/scripts/pipeline.py'),'--guides-md',str(root/'ontologies/core/DDTA_CORE_VISUALIZATION.md'),'--ttl',str(ttl),'--out-dir',str(out)],check=True)
            outputs.append((out/'05_graph.mmd').read_text(encoding='utf-8'))
            assert not json.loads((out/'06_diagnostics.json').read_text(encoding='utf-8'))['diagnostici'], ttl
        assert outputs[0]==outputs[1]==ttl.with_suffix('.mmd').read_text(encoding='utf-8'), ttl
        assert '```mermaid\n'+outputs[0].rstrip()+'\n```' in doc, ttl
        print(ttl.stem, 'OK: determinismo e corrispondenza con la guida')
