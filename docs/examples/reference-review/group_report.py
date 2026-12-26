"""Write the offline interactive whole-asset hierarchy report."""
import json
from pathlib import Path


def write_group_report(folder, report, reference_size, labels):
    """Keep every view on its original grid while selecting one hierarchy node."""
    data = {"tree": report["group_tree"], "views": report["views"],
            "reference": report["reference_file"], "referenceSize": reference_size,
            "labels": labels, "title": report["label"], "assessment": report.get("assessment", {}),
            "definitionNode": report["definition_node"], "inputs": report["inputs_sha256"]}
    # JSON is embedded in an HTML script element, so escape HTML metacharacters
    # and JavaScript line separators even when they occur in an authored label.
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    markup = Path(__file__).with_name("markup_report.html").read_text(encoding="utf-8")
    if markup.count("__REPORT_DATA__") != 1:
        raise ValueError("The markup editor must have one report data placeholder")
    (Path(folder) / "markup.html").write_text(markup.replace("__REPORT_DATA__", encoded), encoding="utf-8")
    page = r'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Проверка объекта и его частей</title><style>
*{box-sizing:border-box}body{max-width:1600px;margin:auto;padding:20px;background:#1a1d24;color:#eee;font:16px/1.5 system-ui,sans-serif}
a{color:#ffd39e}section,aside{margin:18px 0;padding:16px;background:#242833}button{font:inherit;text-align:left;background:#343c4b;color:#fff;border:1px solid #8892a6;border-radius:4px;padding:5px 10px;cursor:pointer}button[aria-pressed=true]{background:#66502c;border-color:#ffc77a}button:focus-visible,summary:focus-visible{outline:3px solid #ffd39e}summary{cursor:pointer}.tree ul{list-style:none;padding-left:22px;margin:6px 0}.tree>ul{padding:0}.tree li{margin:5px 0}.tree details>summary button{margin-left:5px}.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:16px}figure{margin:0;min-width:0}figcaption{margin-bottom:5px}.frame{position:relative;overflow:hidden;background:#101319;width:100%}.frame img{position:absolute;display:block}.frame .layer{inset:0;width:100%;height:100%}.frame .source{height:auto}.note{color:#d8dfe9}.warning{color:#ffd39e}.legend{margin-top:4px}.path{overflow-wrap:anywhere}code{color:#c8d8ef}
.note-editor{display:grid;gap:8px;max-width:640px;margin-top:12px}.note-editor textarea{width:100%;font:inherit;background:#101319;color:inherit;padding:8px;border:1px solid #8892a6;border-radius:4px}.note-editor p{margin:0}.note-editor button:disabled{opacity:.5;cursor:default}.note-marker{position:absolute;width:14px;height:14px;border:2px solid #101319;border-radius:50%;background:#ffbf69;transform:translate(-50%,-50%);pointer-events:none}.note-marker.pending{background:#e2eef9}body[data-marking] .frame[data-note-frame]{cursor:crosshair}
</style></head><body><h1 id="title">Проверка объекта и его частей</h1><p id="assessment"></p><p><a id="open-markup" href="markup.html">Разметить кадр</a> · <a href="assembly.json">Данные проверки</a></p><aside><h2>Состав объекта</h2><p>Выбор применяется ко всем ракурсам. Кадры и масштаб сохраняются.</p><nav class="tree" aria-label="Иерархия объекта" id="tree"></nav></aside><p class="path" id="selection" aria-live="polite"></p><details><summary>Замечания к кадрам</summary><form id="note-form" class="note-editor"><p><button type="button" id="point-button" aria-pressed="false">Указать точку</button></p><p id="point-status" aria-live="polite">Выберите точку на модели или референсе.</p><label for="note-text">Замечание</label><textarea id="note-text" rows="2" required></textarea><p><button type="submit" id="add-note" disabled>Добавить</button> <button type="button" id="export-notes" disabled>Выгрузить JSON</button></p><ol id="notes-list" aria-live="polite"></ol></form></details><main id="views"></main><noscript>Для выбора частей включите JavaScript. Исходные данные доступны по ссылке выше.</noscript>
<script type="application/json" id="report-data">''' + encoded + r'''</script><script>
'use strict';
const data=JSON.parse(document.getElementById('report-data').textContent);
const descriptions={assembly_rework:'Пересмотреть компоновку объекта',alignment_incomplete:'Проверить совмещение ракурсов',whole_asset_review_required:'Проверить объект целиком'};
const assessment=data.assessment || {};
document.getElementById('title').textContent=data.title;
document.title=data.title;
document.getElementById('assessment').textContent='Объект целиком: '+(descriptions[assessment.status] || assessment.status || 'требует проверки')+'.' + (assessment.flagged_groups && assessment.flagged_groups.length ? ' Группы с расхождениями: '+assessment.flagged_groups.join(', ')+'.' : '') + (assessment.flagged_envelopes && assessment.flagged_envelopes.length ? ' Габарит с расхождениями: '+assessment.flagged_envelopes.join(', ')+'.' : '') + (assessment.visual_only_views && assessment.visual_only_views.length ? ' Только визуально: '+assessment.visual_only_views.join(', ')+'.' : '');
const nodeIndex=new Map(), buttons=new Map();
function element(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function buildTree(node,ancestors){
  const path=ancestors.concat([node.label || data.labels[node.id] || node.id]);
  nodeIndex.set(node.id,{node,path});
  const li=element('li'), children=node.children || [];
  const button=element('button',node.label);
  button.type='button';button.dataset.nodeId=node.id;button.setAttribute('aria-pressed','false');button.addEventListener('click',()=>{
    select(node.id);
    history.replaceState(null,'','#node='+encodeURIComponent(node.id));
  });buttons.set(node.id,button);
  if(children.length){const details=element('details');details.open=ancestors.length<2;const summary=element('summary');summary.append(button);details.append(summary);const list=element('ul');for(const child of children)list.append(buildTree(child,path));details.append(list);li.append(details)}else li.append(button);
  return li;
}
const list=element('ul');list.append(buildTree(data.tree,[]));document.getElementById('tree').append(list);
const viewNames={profile:'Сбоку','front-quarter':'В три четверти'};
function recordFor(view,node){if(node.kind==='assembly')return view.assembly;if(node.kind==='group')return (view.groups || {})[node.id];return (view.parts || {})[node.id];}
function assetPath(v){return typeof v==='string'?v:(v && (v.path || v.file));}
const pointButton=document.getElementById('point-button');
const pointStatus=document.getElementById('point-status');
const addNoteButton=document.getElementById('add-note');
const exportNotesButton=document.getElementById('export-notes');
const noteText=document.getElementById('note-text');
const notes=[];
let marking=false, pendingNote=null, activeNode=data.tree.id;
function setMarking(value){
  marking=value;
  pointButton.setAttribute('aria-pressed',String(value));
  document.body.toggleAttribute('data-marking',value);
}
pointButton.addEventListener('click',()=>{
  setMarking(!marking);
  if(marking)pointStatus.textContent='Нажмите на нужное место на модели или референсе.';
});
function drawNotes(frame,nodeId,viewId,surface){
  for(const marker of frame.querySelectorAll('.note-marker'))marker.remove();
  for(const note of [...notes,...(pendingNote ? [pendingNote] : [])]){
    if(note.node_id!==nodeId || note.view_id!==viewId || note.surface!==surface)continue;
    const marker=element('span',undefined,note===pendingNote?'note-marker pending':'note-marker');
    marker.style.left=100*note.uv[0]+'%';
    marker.style.top=100*note.uv[1]+'%';
    frame.append(marker);
  }
}
function attachNotes(frame,nodeId,viewId,surface,view){
  frame.dataset.noteFrame=surface;
  frame.addEventListener('click',event=>{
    if(!marking)return;
    const rect=frame.getBoundingClientRect();
    const u=(event.clientX-rect.left)/rect.width,v=(event.clientY-rect.top)/rect.height;
    if(u<0 || u>1 || v<0 || v>1)return;
    pendingNote={node_id:nodeId,view_id:viewId,surface,uv:[u,v],reference_crop_px:view.crop_px,
      frame_sha256:surface==='reference'?data.inputs.reference_path:view.scene_frame.sha256};
    setMarking(false);
    pointStatus.textContent='Точка выбрана. '+(view.label || viewNames[viewId] || viewId)+'.';
    addNoteButton.disabled=false;
    for(const element of document.querySelectorAll('.note-marker.pending'))element.remove();
    drawNotes(frame,nodeId,viewId,surface);
    noteText.focus();
  });
  drawNotes(frame,nodeId,viewId,surface);
}
document.getElementById('note-form').addEventListener('submit',event=>{
  event.preventDefault();
  const comment=noteText.value.trim();
  if(!pendingNote || !comment)return;
  const note={...pendingNote,comment};
  notes.push(note);
  pendingNote=null;
  noteText.value='';
  document.getElementById('notes-list').append(element('li',nodeIndex.get(note.node_id).path.join(' → ')+' — '+comment));
  exportNotesButton.disabled=false;
  select(activeNode);
});
exportNotesButton.addEventListener('click',()=>{
  const text=JSON.stringify({schema_version:1,definition_node:data.definitionNode,
    reference_sha256:data.inputs.reference_path,candidate_sha256:data.inputs.candidate,notes},null,2);
  const href=URL.createObjectURL(new Blob([text+'\n'],{type:'application/json'}));
  const link=element('a');link.href=href;link.download='world-factory-review-notes.json';
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(href),0);
});
function figure(title,view,base,isReference,overlay,notesTarget){
  const [left,top,right,bottom]=view.crop_px,w=right-left,h=bottom-top;
  const fig=element('figure');fig.append(element('figcaption',title));const frame=element('div',undefined,'frame');frame.style.aspectRatio=`${w} / ${h}`;
  const image=element('img');image.alt=title;image.src=base;
  if(isReference){image.className='source';image.style.width=`${100*data.referenceSize[0]/w}%`;image.style.left=`${-100*left/w}%`;image.style.top=`${-100*top/h}%`}else image.className='layer';
  frame.append(image);if(overlay){const mask=element('img');mask.className='layer';mask.src=assetPath(overlay);mask.alt='Выделение выбранной области';frame.append(mask)}
  if(notesTarget)attachNotes(frame,notesTarget.nodeId,notesTarget.viewId,notesTarget.surface,view);
  fig.append(frame);return fig;
}
function formatMetric(record,alignment){
  if(alignment.status!=='measurable')return 'Только визуальная проверка: совмещение вне допуска; численные метрики скрыты.';
  if(!record || !record.metrics)return 'Численных метрик нет для этого ракурса.';
  const m=record.metrics;if(!m.size_delta_px || !m.center_delta_px)return 'Привязанная геометрия целиком скрыта или метрики недоступны.';
  const sign=n=>(n>=0?'+':'')+Number(n.toFixed(2));
  const union=m.reference_only_px+m.model_only_px+m.overlap_px;
  const overlap=Math.round(100*m.overlap_px/union);
  return `Изменение габарита ${sign(m.size_delta_px[0])} × ${sign(m.size_delta_px[1])} px. Смещение центра X ${sign(m.center_delta_px[0])}, Y ${sign(m.center_delta_px[1])} px. Перекрытие масок ${overlap}%.`;
}
function coverageText(c){if(!c)return '';const missing=(c.missing_parts || []).map(x=>data.labels[x] || x);return `Разметка референса — ${c.annotated_parts} из ${c.total_parts} частей. Привязка к модели — ${c.mapped_parts} из ${c.total_parts}.`+(missing.length?' Без разметки: '+missing.join(', ')+'.':'');}
function select(id){
  const entry=nodeIndex.get(id);if(!entry)return;
  activeNode=id;
  pendingNote=null;
  setMarking(false);
  pointStatus.textContent='Выберите точку на модели или референсе.';
  addNoteButton.disabled=true;
  for(const [key,button] of buttons)button.setAttribute('aria-pressed',String(key===id));
  for(let parent=buttons.get(id).parentElement;parent;parent=parent.parentElement){
    if(parent.tagName==='DETAILS')parent.open=true;
  }
  document.getElementById('selection').textContent='Выбрано: '+entry.path.join(' → ')+' ('+id+')';
  document.getElementById('open-markup').href='markup.html#node='+encodeURIComponent(id);
  const container=document.getElementById('views');container.replaceChildren();
  for(const [key,view] of Object.entries(data.views)){
    const record=recordFor(view,entry.node),section=element('section'),alignment=view.alignment || {};
    section.append(element('h2',view.label || viewNames[key] || key));
    if(alignment.max_error_px!=null && alignment.limit_px!=null)section.append(element('p',`Ошибка контрольных точек ${Number(alignment.max_error_px).toFixed(1)} px при допуске ${alignment.limit_px} px.`,'note'));
    section.append(element('p',formatMetric(record,alignment)));
    if(record && record.layout_flag)section.append(element('p','Расхождение выше рабочего порога.','warning'));
    if(record && record.coverage){const text=coverageText(record.coverage);if(text)section.append(element('p',text,record.coverage.annotated_parts<record.coverage.total_parts?'warning':'note'))}
    if(record && record.reference_missing)section.append(element('p','Элемент привязан к модели. Обводки на референсе пока нет.','note'));
    if(!record)section.append(element('p','Для выбранного элемента в этом ракурсе нет данных.','warning'));
    const highlights=record && record.highlights || {},row=element('div',undefined,'row');
    row.append(figure('Референс',view,assetPath(data.reference),true,highlights.reference,{nodeId:id,viewId:key,surface:'reference'}));
    row.append(figure('Модель в общем кадре',view,assetPath(view.scene_frame),false,highlights.model,{nodeId:id,viewId:key,surface:'candidate'}));
    if(record && record.overlay)row.append(figure('Разница контуров',view,assetPath(data.reference),true,record.overlay));
    section.append(row);
    if(record && record.overlay){
      const partial=record.coverage && record.coverage.annotated_parts<record.coverage.total_parts;
      const legend='Янтарный — рисунок, голубой — модель, светлый — совпадение.';
      section.append(element('p',partial?'Карта различий учитывает только размеченные части. '+legend:legend,'legend note'));
    }
    container.append(section);
  }
}
function selectFromLocation(){
  const requested=new URLSearchParams(location.hash.slice(1)).get('node');
  select(nodeIndex.has(requested)?requested:data.tree.id);
}
window.addEventListener('hashchange',selectFromLocation);
selectFromLocation();
</script></body></html>'''
    (Path(folder) / "index.html").write_text(page, encoding="utf-8")
