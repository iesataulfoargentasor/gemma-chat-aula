"""Empaqueta únicamente los archivos públicos previstos en la pasarela."""
from pathlib import Path
import json
src=Path(__file__).resolve().parent
def bundle():
 files={'index.html':'text/html','chat.css':'text/css','chat.js':'text/javascript','gemma.svg':'image/svg+xml','valle.svg':'image/svg+xml','valle-movil.svg':'image/svg+xml'}
 files.update({name:'text/javascript' for name in ('adjuntos.js','pdf.min.mjs','pdf.worker.min.mjs','zip.min.mjs')})
 files.update({name:'text/plain' for name in ('pdf-license.txt','zip-license.txt')})
 assets={}
 for name,mime in files.items():
  path=src/'web'/name
  assert not path.is_symlink() and path.is_file()
  assets['/' if name=='index.html' else '/'+name]=[mime,path.read_text(encoding='utf-8')]
 return (src/'pasarela.mjs').read_text(encoding='utf-8').replace('/*ACCOUNTS_MODULE*/',(src/'usuarios.mjs').read_text(encoding='utf-8')).replace('/*ATTACHMENTS_MODULE*/',(src/'adjuntos.mjs').read_text(encoding='utf-8')).replace('/*HISTORY_MODULE*/',(src/'historial.mjs').read_text(encoding='utf-8')).replace('/*PUBLIC_FILES*/{}',json.dumps(assets,ensure_ascii=True)).encode()
if __name__=='__main__':(src/'gemma.mjs').write_bytes(bundle())
