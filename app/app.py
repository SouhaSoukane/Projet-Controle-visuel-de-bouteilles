"""GenAI Quality Lab — démonstration locale, validations simulées."""
import base64, io
import sys, time, json, html, tempfile, shutil
from pathlib import Path
from copy import deepcopy
from threading import Lock
from importlib.util import find_spec
import gradio as gr
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from quality_assistant import config as cfg, report_builder as builder
from quality_assistant import human_validation as human, pdf_generator as pdf

OUT = cfg.ASSISTANT_DIR / 'application' / 'demonstrations'
OUT.mkdir(exist_ok=True, parents=True)
LOCK = Lock()
QWEN = cfg.LLM_MODEL_PATH.is_file() and find_spec('llama_cpp') is not None
CSS = """
.gradio-container{max-width:1120px!important;margin:auto}
#hero{background:#15324b;padding:24px 28px;border-radius:14px;color:#fff}
#hero h1{font-size:27px;color:white;margin:4px 0}
#hero small{color:#bae2ef;letter-spacing:1.6px}
#hero p{color:#e0eaf2;margin:5px 0}
.qc-block h3{margin:8px 0 14px;font-size:18px}
.qc-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}
.qc-grid .qc-ref{margin:0;padding:12px 8px;display:grid;justify-items:center;gap:6px;border:1px solid #d7e1ea;border-radius:12px;background:white;color:#15324b;font-size:14px}
.qc-ref img{width:100%;max-width:210px;aspect-ratio:1;object-fit:contain}
.qc-ref figcaption{font-weight:600;color:#174a73}
.qc-ref span{font-size:13px;font-variant-numeric:tabular-nums;color:#42617b}
@media(max-width:760px){.qc-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
#run,#confirm{background:#174a73;color:white}
"""
def summary(r):
    a = r['resultats']
    s, t = a['score_anomalie'], a['seuil_decision']
    color = '#a12932' if a['prediction'] else '#156046'
    cap = max(s,t)*1.13
    return f"""<div style="background:#eff5f9;color:#15324b;border-radius:12px;padding:20px">
    <small>DÉCISION AUTOMATIQUE</small>
    <div style="font-size:26px;font-weight:700;color:{color}">{html.escape(a['decision_automatique'])}</div>
    Score <b>{s:.4f}</b> &nbsp; · &nbsp; Seuil {t:.4f} &nbsp; · &nbsp; Écart {s-t:+.4f}
    <div style="position:relative;margin:18px 5px 12px;height:9px;border-radius:6px;background:linear-gradient(to right,#328562 {100*t/cap}%,#cb4c51 {100*t/cap}%)">
    <div style="position:absolute;left:{100*s/cap}%;top:-5px;transform:translateX(-50%);width:15px;height:15px;border:2px solid white;border-radius:50%;background:#102e48"></div></div>
    <small>Le point indique la distance moyenne aux cinq voisins. Le changement de couleur marque le seuil.</small></div>"""

def reset():
    return (None, '', '', '', '', None, '', None, None, '', '')

def analyze(path, mode):
    start = time.perf_counter()
    if not path:
        return (*reset()[:-2], 'Sélectionne une image.', '')
    folder = Path(tempfile.mkdtemp(prefix='qc_'))
    try:
        # Conserver une copie indépendante du fichier temporaire de Gradio.
        name = Path(path).stem
        name = ''.join(c for c in name if c.isalnum() or c in '-_')[:60] or 'bouteille'
        image = folder / (name+'.png')
        with Image.open(path) as im:
            if im.width * im.height > 20000000:
                raise ValueError('Image trop grande pour cette démonstration.')
            ImageOps.exif_transpose(im).convert('RGB').save(image)
        warning = ''
        if mode == 'generatif':
            try:
                from quality_assistant.llm_runtime import get_llm
                get_llm()
            except Exception as exc:
                warning = f'Qwen indisponible ({type(exc).__name__}). Mode rapide utilisé. '
                mode = 'rapide'
        r = builder.analyze_and_build_report(image, mode=mode)
        refs = []
        for v in r['justifications']['references']:
            with Image.open(cfg.REFERENCE_IMAGES_DIR / v['image']) as im:
                thumb = im.convert('RGB')
                thumb.thumbnail((320,320))
            with io.BytesIO() as buffer:
                thumb.save(buffer, format="PNG")
                payload = base64.b64encode(buffer.getvalue()).decode("ascii")
            label = html.escape(str(v["image"]), quote=True)
            rank = len(refs) + 1
            refs.append(
                f'<figure class="qc-ref"><figcaption>Voisin {rank}</figcaption>'
                f'<img src="data:image/png;base64,{payload}" alt="Référence {rank} · {label}">'
                f'<strong>{label}</strong><span>Distance {v["distance"]:.4f}</span></figure>'
            )
        refs = ('<section class="qc-block"><h3>Les cinq références conformes les plus proches</h3>'
                '<div class="qc-grid">' + ''.join(refs) + '</div></section>')
        i = r['interpretation_finale']
        explanation = i['texte'] + '\n\n' + '\n'.join(f'{n}. {x}' for n,x in enumerate(i['recommandations'],1))
        trace = f"Mode {mode} · {i['origine']} · {time.perf_counter()-start:.2f} s"
        if mode == 'generatif':
            v = r['verification_llm']
            trace += f" · Qwen {v['controles_reussis']}/{v['nombre_controles']} contrôles"
        trace += '\n'+r['identification']['rapport_id']
        return ((r,str(image)), summary(r), explanation, refs, '', None, '', None, None,
                warning+'En attente de validation simulée.',trace)
    except Exception as exc:
        shutil.rmtree(folder,ignore_errors=True)
        return (*reset()[:-2], f'Analyse impossible — {type(exc).__name__} · {exc}', '')

def validate(state, operator, decision, comment):
    if not state:
        raise gr.Error("Lance d'abord une analyse.")
    r, image = state
    if not operator.strip() or not decision:
        raise gr.Error("Renseigne ton identifiant et choisis une décision.")
    if decision != r['resultats']['decision_automatique'] and not comment.strip():
        raise gr.Error('Justifie la correction dans le commentaire.')
    target = OUT / r['identification']['rapport_id']
    with LOCK:
        if target.exists() or r['validation_humaine']['statut'] != 'En attente':
            raise gr.Error('Rapport déjà traité. Relance une analyse pour un autre essai.')
        try:
            final = human.validate_quality_report(deepcopy(r), operator_id=operator.strip(),
                final_decision=decision, comment=comment.strip(), simulation=True)
            data = json.dumps(final, ensure_ascii=False, indent=2, allow_nan=False)
            result = pdf.generate_complete_quality_pdf(final, Path(image))
            target.mkdir(exist_ok=False)
            (target/'provisoire.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
            (target/'simulation.json').write_text(data,encoding='utf8')
            # Transfert dans la session Gradio, sans URL de fichier Colab.
            pdf64 = base64.b64encode(Path(result['Chemin']).read_bytes()).decode('ascii')
            json64 = base64.b64encode(data.encode('utf8')).decode('ascii')
        except Exception as exc:
            raise gr.Error(f"Validation ou export impossible — {exc}") from exc
    return ((final,image),pdf64,json64,
            f'Validation simulée enregistrée · Décision finale simulée — {decision}')

with gr.Blocks(title='GenAI Quality Lab') as demo:
    state = gr.State()
    gr.HTML('<div id="hero"><small>GENAI QUALITY LAB &nbsp; / &nbsp; BOUTEILLES</small><h1>Contrôle qualité visuel</h1><p>Démonstration sur CPU · Toutes les interventions sont simulées.</p></div>')
    with gr.Row():
        with gr.Column(scale=4):
            photo = gr.Image(type='filepath',sources=['upload'],format='png',label='Bouteille à examiner',height=275)
            mode = gr.Radio([('Rapide','rapide')]+([('Génératif · Qwen','generatif')] if QWEN else []),
                value='rapide',label='Rédaction du rapport')
            if not QWEN:
                gr.Markdown('Mode rapide disponible. Pour Qwen, vérifie le fichier GGUF et llama-cpp-python puis relance l’interface.')
            run = gr.Button('Analyser la bouteille',variant='primary',elem_id='run')
        with gr.Column(scale=6):
            card = gr.HTML()
            explanation = gr.Textbox(label='Interprétation et recommandations',lines=7,interactive=False)
            trace = gr.Textbox(label='Origine du texte et durée avant export',interactive=False,lines=2)
    gallery = gr.HTML()
    gr.Markdown('### Validation simulée\nLa décision automatique reste conservée. Toute correction doit être justifiée.')
    with gr.Row():
        operator = gr.Textbox(label='Identifiant opérateur',placeholder='OP_TEST_001')
        decision = gr.Radio(['Conforme','Défectueux'], label='Décision de l’opérateur')
    comment = gr.Textbox(label='Observations et justification',lines=2)
    confirm = gr.Button('Valider la simulation et créer les rapports',elem_id='confirm')
    status = gr.Textbox(label='État du contrôle',interactive=False)
    pdf_file = gr.Textbox(visible=False,interactive=False)
    json_file = gr.Textbox(visible=False,interactive=False)
    def download_js(ext):
        return """(payload) => {
            if (!payload) {
                window.alert("Valide d’abord la simulation pour créer les fichiers.");
                return [];
            }
            const ext = "EXTENSION";
            const bytes = Uint8Array.from(atob(payload), ch => ch.charCodeAt(0));
            const blob = new Blob([bytes], {type: "application/" + ext});
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = "Controle_qualite_simulation." + ext;
            document.body.appendChild(link);
            link.click();
            link.remove();
            setTimeout(() => URL.revokeObjectURL(url), 60000);
            return [];
        }""".replace("EXTENSION",ext)
    with gr.Row():
        for label, field, ext in [("Télécharger le PDF",pdf_file,"pdf"),("Télécharger le JSON",json_file,"json")]:
            gr.Button(label).click(fn=None,inputs=[field],outputs=[],js=download_js(ext),queue=False)
    outputs = [state,card,explanation,gallery,operator,decision,comment,pdf_file,json_file,status,trace]
    for widget in (photo,mode):
        widget.change(reset,outputs=outputs,concurrency_id='qc',concurrency_limit=1)
    run.click(analyze,[photo,mode],outputs,concurrency_id='qc',concurrency_limit=1)
    confirm.click(validate,[state,operator,decision,comment],[state,pdf_file,json_file,status],concurrency_id='qc',concurrency_limit=1)

if __name__ == '__main__':
    demo.launch(share=False,css=CSS)
