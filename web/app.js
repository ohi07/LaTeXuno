// Copyright 2026 Abdur Rahman Ohi
// SPDX-License-Identifier: Apache-2.0
"use strict";
const $=s=>document.getElementById(s), token=document.querySelector('meta[name=token]').content;
let project="", file="", dirty=false, busy=false, timer, names=[];
const editor=$("editor");
function url(path,extra={}){return path+"?"+new URLSearchParams({token,project,...extra});}
async function api(path,body,extra={}){
 const res=await fetch(body?path:url(path,extra),body?{method:"POST",headers:{"Content-Type":"application/json","X-LaTeXuno-Token":token},body:JSON.stringify({project,...body})}:{});
 const data=await res.json();
 if(res.status===409&&path==="/api/image"&&data.suggestion)return data;
 if(!res.ok)throw Error(data.error||"Request failed");
 return data;
}
function status(s){$("status").textContent=s;}
function changed(v){dirty=v;$("dirty").textContent=v?"Unsaved":"Saved";refreshEditor();clearTimeout(timer);if(v)timer=setTimeout(autoSave,900);}
function autoSave(){if(!dirty)return;if(busy){timer=setTimeout(autoSave,500);return;}run(save);}
function refreshEditor(){
 const out=$("highlight");out.replaceChildren();
 const rx=/(%[^\n]*|\\[a-zA-Z@]+|[{}])/g;let last=0;
 for(const m of editor.value.matchAll(rx)){out.append(document.createTextNode(editor.value.slice(last,m.index)));const span=document.createElement("span");span.className=m[0][0]==="%"?"tex-comment":m[0][0]==="\\"?"tex-command":"tex-brace";span.textContent=m[0];out.append(span);last=m.index+m[0].length;}
 out.append(document.createTextNode(editor.value.slice(last)+"\n"));out.scrollTop=editor.scrollTop;out.scrollLeft=editor.scrollLeft;
 const outline=$("outline");outline.replaceChildren();
 for(const m of editor.value.matchAll(/\\(?:section|subsection|subsubsection)\*?\{([^}]+)\}/g)){const b=document.createElement("button");b.textContent=m[1];b.onclick=()=>{editor.focus();editor.setSelectionRange(m.index,m.index+m[0].length);};outline.append(b);}
 position();
}
function position(){const p=editor.value.slice(0,editor.selectionStart).split("\n");$("position").textContent="Ln "+p.length+", Col "+(p.at(-1).length+1)+" · "+editor.value.trim().split(/\s+/).filter(Boolean).length+" words (source)";}
editor.addEventListener("scroll",()=>{$("highlight").scrollTop=editor.scrollTop;$("highlight").scrollLeft=editor.scrollLeft;});
editor.addEventListener("click",position);editor.addEventListener("keyup",position);
editor.addEventListener("keydown",e=>{if(e.key==="Tab"&&!busy){e.preventDefault();insert("  ");}});

async function run(fn){if(busy)return;busy=true;editor.readOnly=true;try{await fn();}catch(e){status(e.message);$("log").textContent=e.message;}finally{busy=false;editor.readOnly=false;}}
async function save(){if(!file||!dirty)return;const value=editor.value;await api("/api/save",{file,text:value});if(editor.value===value)changed(false);status("Saved");}
async function list(){names=await api("/api/files");const current=$("entry").value;$("entry").replaceChildren(...names.filter(n=>n.endsWith(".tex")).map(n=>new Option(n,n)));$("entry").value=names.includes(current)?current:names.includes("main.tex")?"main.tex":$("entry").options[0]?.value||"";renderFiles();}function renderFiles(){$("files").replaceChildren();for(const name of names.filter(n=>n.toLowerCase().includes($("filter").value.toLowerCase()))){const btn=document.createElement("button");btn.textContent=name;btn.classList.toggle("active",name===file);btn.onclick=()=>run(()=>open(name));$("files").append(btn);}}
async function open(name){await save();if(!/\.(tex|bib|sty|cls|txt|md|csv|bst|def|cfg|dat|tikz|ltx)$/i.test(name)){window.open(url("/api/file",{file:name}),"_blank","noopener");return;}const d=await api("/api/file",null,{file:name});file=name;editor.value=d.text;editor.disabled=false;$("filename").textContent=name;changed(false);await list();}
async function switchProject(name){await save();clearGlyphProbe();project=name;file="";editor.value="";changed(false);names=[];renderFiles();$("entry").replaceChildren();editor.disabled=true;$("filename").textContent="No file open";$("pdf").hidden=true;$("pdf").removeAttribute("src");$("pdfLink").removeAttribute("href");$("empty").hidden=false;$("previewStatus").textContent="";$("workspaceWarning").textContent="";if(project){try{$("workspaceWarning").textContent=(await api("/api/build-location")).warning||"";}catch(e){/* Advisory only. */}await list();if($("entry").value)await open($("entry").value);}}
async function projects(select){const names=await api("/api/projects");$("projects").replaceChildren(new Option("Select project",""),...names.map(n=>new Option(n,n)));$("projects").value=select||names[0]||"";if($("projects").value)await switchProject($("projects").value);}
$("projects").onchange=()=>{const next=$("projects").value;run(async()=>{try{await switchProject(next);}finally{$("projects").value=project;}});};
$("create").onclick=()=>run(async()=>{if(!await dialog("projectDialog"))return;const name=$("projectName").value.trim();if(!name)return;await save();await api("/api/create",{project:name,template:$("template").value});await projects(name);});
$("newfile").onclick=()=>run(async()=>{if(!project)throw Error("Create a project first");const name=prompt("File path, e.g. sections/method.tex");if(!name)return;await save();if((await api("/api/files")).includes(name))throw Error("File already exists");await api("/api/save",{file:name,text:""});await open(name);});
editor.oninput=()=>changed(true);
window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue="";}});
$("save").onclick=()=>run(save);
document.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.key==="s"){e.preventDefault();run(save);}});
function previousPreview(message){$("previewStatus").textContent=$("pdf").hidden?"":message;}
$("compile").onclick=()=>run(async()=>{
 if(!project)throw Error("Select a project first");
 try {
  const entry=$("entry").value,compiler=$("compiler").value;
  if(!entry)throw Error("Choose or create a TeX entrypoint before building.");
  try{await save();}catch(e){throw Error("Could not save changes. Build was not started. Keep the editor open, check workspace permissions or free space, and retry.");}
  status("Compiling…");previousPreview("Showing the last successful PDF while building.");
  $("compile").disabled=true;$("cancelBuild").disabled=false;
  const d=await api("/api/compile",{entry,compiler});
  $("log").textContent=(d.hints||[]).join("\n")+(d.hints?.length?"\n\n":"")+d.log;
  status(d.ok?(d.glyph_warning?"Compiled with glyph warnings":"Compiled successfully"):d.cancelled?"Build cancelled":"Compilation failed");
  showDiagnostics(d.diagnostics||[]);
  if(d.ok){const u=url("/api/pdf",{v:Date.now()});$("pdf").src=u;$("pdfLink").href=u;$("pdf").hidden=false;$("empty").hidden=true;$("previewStatus").textContent="";}
  else previousPreview("Showing the last successful PDF; the latest build did not succeed.");
 }catch(e){previousPreview("Showing the last successful PDF; no new PDF was saved.");throw e;}
 finally{$("compile").disabled=false;$("cancelBuild").disabled=true;}
});
$("export").onclick=()=>run(async()=>{if(!project)throw Error("Select a project");await save();location.href=url("/api/export");});
function insert(t){if(!file)return;editor.setRangeText(t,editor.selectionStart,editor.selectionEnd,"end");changed(true);editor.focus();}
const snippets={section:"\\section{New section}\n",bold:"\\textbf{Text}",math:"\\begin{equation}\n E = mc^2\n\\end{equation}\n",table:"\\begin{tabular}{lc}\nMethod & Score \\\\\nBaseline & 0.85 \\\\\n\\end{tabular}\n"};
document.querySelectorAll("[data-insert]").forEach(b=>b.onclick=()=>{if(!busy)insert(snippets[b.dataset.insert]);});
function read64(f){if(f.size>21_000_000)throw Error("File exceeds 21 MB upload limit");return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(",")[1]);r.onerror=()=>reject(r.error||Error("Could not read file"));r.readAsDataURL(f);});}
function dialog(id){const d=$(id);return new Promise(resolve=>{d.returnValue="cancel";d.addEventListener("close",()=>resolve(d.returnValue==="ok"),{once:true});d.showModal();});}
function escapeTex(v){return v.replace(/[\\{}%&#_$~^]/g,c=>({"\\":"\\textbackslash{}","~":"\\textasciitilde{}","^":"\\textasciicircum{}"}[c]||"\\"+c));}
async function upload(f){
 if(!project||!file)throw Error("Open a project and text file first");
 const extension=f.name.match(/\.(png|jpe?g|pdf)$/i);
 if(!extension)throw Error("Use PNG, JPEG or PDF");
 if(!await dialog("figureDialog"))return;
 const stem=f.name.slice(0,-extension[0].length).replace(/[^a-zA-Z0-9_.-]+/g,"_").replace(/^[_.-]+|[_.-]+$/g,"");
 let name=(stem||"figure")+extension[0];
 const data=await read64(f);
 await save();
 let result=await api("/api/image",{name,data});
 while(result.suggestion){
  $("figureConflict").textContent=name+" already exists. Keep the original and import this image as "+result.suggestion+"?";
  if(!await dialog("renameFigure")){status("Figure import cancelled");return;}
  name=result.suggestion;
  result=await api("/api/image",{name,data});
 }
 const previous=editor.value,start=editor.selectionStart,end=editor.selectionEnd;
 insert("\n\\begin{figure}["+$("placement").value+"]\n  \\centering\n  \\includegraphics[width="+Number($("width").value)/100+"\\linewidth]{"+result.file+"}\n  \\caption{"+escapeTex($("caption").value)+"}\n  \\label{"+result.label+"}\n\\end{figure}\n");
 try{await save();}
 catch(e){
  editor.value=previous;editor.setSelectionRange(start,end);changed(false);
  throw Error("Imported "+result.file+" but could not save "+file+". "+e.message);
 }
 await list();status("Figure imported and saved");
}
$("filter").oninput=renderFiles;
$("import").onclick=()=>$("zip").click();
$("zip").onchange=e=>{const f=e.target.files[0];e.target.value="";if(f)run(async()=>{const name=prompt("New project name",f.name.replace(/\.zip$/i,"").replace(/[^a-zA-Z0-9_. -]/g,"_"));if(!name)return;if(!confirm("Only import and compile projects you trust. Continue?"))return;await save();const result=await api("/api/import",{project:name,data:await read64(f)});await projects(name);status("Project imported");if(result.skipped.length)$("log").textContent="Skipped unsupported files:\n"+result.skipped.join("\n");});};
$("theme").onclick=()=>{document.body.classList.toggle("light");localStorage.setItem("latexuno-theme",document.body.classList.contains("light")?"light":"dark");};
if(localStorage.getItem("latexuno-theme")==="light")document.body.classList.add("light");
$("tableBuilder").onclick=()=>run(async()=>{if(!file)return;if(!await dialog("tableDialog"))return;const rows=$("tableData").value.trim().split(/\r?\n/).map(r=>r.split("\t"));if(!rows[0][0]||rows.some(r=>r.length!==rows[0].length))throw Error("Enter a rectangular tab-separated table");insert("\\begin{tabular}{"+"l".repeat(rows[0].length)+"}\n"+rows.map(r=>r.map(escapeTex).join(" & ")+" \\\\").join("\n")+"\n\\end{tabular}\n");});
$("image").onchange=e=>{const f=e.target.files[0];if(f)run(()=>upload(f));e.target.value="";};
$("drop").ondragover=e=>e.preventDefault();$("drop").ondrop=e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)run(()=>upload(f));};
let citations=[];
function showCitations(){const list=$("citationList");list.replaceChildren();const query=$("citationSearch").value;const matches=citations.filter(c=>c.key.toLowerCase().includes(query.toLowerCase()));$("citationEmpty").textContent=matches.length?"":citations.length?`No citation keys match "${query}".`:"No references yet. Add a BibTeX entry or import a .bib file.";for(const c of matches){const b=document.createElement("button");b.textContent=c.key+" · "+c.file;b.onclick=()=>{if(!file?.endsWith(".tex")){$("refsStatus").textContent="Open a TeX file before inserting citations";return;}$("refsDialog").close();insert("\\cite{"+c.key+"}");};list.append(b);}}
async function loadCitations(){citations=await api("/api/citations");showCitations();}
$("references").onclick=()=>run(async()=>{if(!project)throw Error("Choose a project");await save();await loadCitations();$("refsDialog").showModal();});
$("citationSearch").oninput=showCitations;
$("importBib").onclick=()=>$("bibFile").click();
$("bibFile").onchange=e=>{const f=e.target.files[0];e.target.value="";if(f)run(async()=>{try{if(f.size>5_000_000)throw Error("BibTeX file exceeds 5 MB");await save();await api("/api/bib-import",{name:f.name,text:await f.text()});await list();await loadCitations();$("refsStatus").textContent="Imported "+f.name+"; include it with a bibliography command.";}catch(e){$("refsStatus").textContent=e.message;}});};
$("closeRefs").onclick=()=>$("refsDialog").close();
$("lookup").onclick=()=>run(async()=>{if(!confirm("Send this DOI to Crossref? No document text is sent."))return;$("refsStatus").textContent="Looking up DOI…";try{const d=await api("/api/doi",{doi:$("doi").value});$("bib").value=d.bib;$("refsStatus").textContent="Review metadata before adding.";}catch(e){$("refsStatus").textContent=e.message;}});
$("addRef").onclick=()=>run(async()=>{try{await save();const d=await api("/api/reference",{bib:$("bib").value});if(file==="references.bib")await open(file);await list();await loadCitations();$("refsStatus").textContent="Added "+d.key;}catch(e){$("refsStatus").textContent=e.message;}});
async function loadHistory(){const items=await api("/api/history");$("historyList").replaceChildren();for(const h of items){const p=document.createElement("p");p.textContent=h.id+" · "+h.date+" · "+h.message;$("historyList").append(p);}}
$("history").onclick=()=>run(async()=>{if(!project)throw Error("Choose a project");await save();await loadHistory();$("historyDialog").showModal();});
$("snapshot").onclick=()=>run(async()=>{try{await save();const d=await api("/api/snapshot",{message:$("snapshotMessage").value});await loadHistory();$("historyStatus").textContent=d.changed?"Snapshot created":"No changes since last snapshot";}catch(e){$("historyStatus").textContent=e.message;}});
$("closeHistory").onclick=()=>$("historyDialog").close();
$("cancelBuild").onclick=async()=>{try{const d=await api("/api/cancel",{});status(d.ok?"Cancelling…":"No active build");}catch(e){status(e.message);}};
function showDiagnostics(items){const box=$("diagnostics");box.replaceChildren();for(const item of items){const b=document.createElement("button");b.textContent=item.file+":"+item.line+" — "+item.message;b.onclick=()=>run(async()=>{await open(item.file);const lines=editor.value.split("\n");const start=lines.slice(0,item.line-1).join("\n").length+(item.line>1?1:0);editor.focus();editor.setSelectionRange(start,start+(lines[item.line-1]||"").length);});box.append(b);}}
function refreshCompilers(d){const select=$("compiler"),previous=select.value;for(const o of select.options){o.disabled=!d.engines[o.value];o.textContent=o.value+(o.disabled?" (not installed)":"");}const first=[...select.options].find(o=>!o.disabled);if(d.engines[previous])select.value=previous;else if(first)select.value=first.value;if(!d.latexmk||!first)status("Install latexmk and a TeX engine");}
async function checkDoctor(){
 const report=$("doctorReport");
 report.textContent="Checking TeX…";
 $("testPdfResult").textContent="";
 $("doctorRetry").disabled=$("testPdf").disabled=true;
 try{
  await save();
  const d=await api("/api/doctor",null,{compiler:$("compiler").value||"pdflatex",entry:$("entry").value});
  refreshCompilers(d.compilers);
  report.textContent=d.checks.map(c=>c.status.toUpperCase()+" — "+c.name+"\n"+c.detail).join("\n\n");
 }catch(e){report.textContent=e.message;}
 finally{$("doctorRetry").disabled=$("testPdf").disabled=false;}
}
$("testPdf").onclick=()=>run(async()=>{
 const result=$("testPdfResult"), compiler=$("compiler").value||"pdflatex";
 $("testPdf").disabled=$("doctorRetry").disabled=true;
 result.textContent="Building a test PDF with "+compiler+"…";
 try{
  const d=await api("/api/test-pdf",{compiler});
  result.textContent=d.status.toUpperCase()+" — "+d.name+": "+d.detail;
 }catch(e){result.textContent="Test PDF failed: "+e.message;}
 finally{$("testPdf").disabled=$("doctorRetry").disabled=false;}
});
$("doctor").onclick=()=>run(async()=>{$("doctorDialog").showModal();await checkDoctor();});
$("doctorRetry").onclick=()=>{clearGlyphProbe();if(busy){pendingDoctorRetry=true;status("Retrying checks after the current one finishes…");return;}run(checkDoctor);};
$("compiler").onchange=()=>clearGlyphProbe();
$("glyphFont").oninput=()=>clearGlyphProbe();
let lastGlyphProbe=null, pendingDoctorRetry=false;
const probeGuard=ProbeGuard.createProbeGuard();
function clearGlyphProbe(){probeGuard.invalidate();lastGlyphProbe=null;const box=$("glyphProbeResult");if(box)box.replaceChildren();}
function renderGlyphProbe(d){
 const box=$("glyphProbeResult");box.replaceChildren();
 const wrap=document.createElement("div");wrap.className="doctor-warning "+(d.status||"warning");
 const title=document.createElement("p");
 const strong=document.createElement("strong");const heading=(d.status==="pass"?"Check passed: ":(d.status==="error"?"Check inconclusive: ":"Warning: "));strong.textContent=heading;
 title.append(strong, document.createTextNode(d.summary||d.detail||""));
 wrap.append(title);
 lastGlyphProbe={heading,summary:d.summary||d.detail||"",details:d.details||d.detail||""};
 const details=document.createElement("details");
 const summary=document.createElement("summary");summary.textContent="Show details";
 const pre=document.createElement("pre");pre.style.whiteSpace="pre-wrap";pre.style.margin="8px 0 0";pre.style.maxHeight="20vh";
 pre.textContent=d.details||d.detail||"";
 details.append(summary, pre);wrap.append(details);box.append(wrap);
}
$("glyphProbe").onclick=()=>run(async()=>{const box=$("glyphProbeResult");clearGlyphProbe();if(!project){box.textContent="Select a project first.";return;}const token=probeGuard.next();await save();$("glyphProbe").disabled=true;box.textContent="Testing sample glyphs…";try{const d=await api("/api/glyph-probe",{compiler:$("compiler").value||"pdflatex",font:$("glyphFont").value.trim()});if(!probeGuard.isCurrent(token))return;renderGlyphProbe(d);}catch(e){if(!probeGuard.isCurrent(token))return;box.textContent=e.message;}finally{$("glyphProbe").disabled=false;if(pendingDoctorRetry){pendingDoctorRetry=false;setTimeout(()=>run(checkDoctor),0);}}});
$("doctorClose").onclick=()=>$("doctorDialog").close();
$("doctorCopy").onclick=async()=>{
 const gp=lastGlyphProbe?[lastGlyphProbe.heading+lastGlyphProbe.summary,lastGlyphProbe.details].filter(Boolean).join("\n"):"";
 const parts=[$("doctorReport").textContent,$("testPdfResult").textContent,gp.trim()?("Glyph probe result:\n"+gp.trim()):""];
 try{await navigator.clipboard.writeText(parts.filter(Boolean).join("\n\n"));status("Diagnostic report copied");}
 catch(e){status("Select and copy the report manually");}
};
async function init(){await projects();refreshCompilers(await api("/api/compilers"));}
const handle=$("resize"), layout=document.querySelector("main");
function resize(p){const n=Math.max(25,Math.min(75,p));layout.style.setProperty("--editor-fraction",n+"%");layout.style.setProperty("--editor-track",n+"fr");layout.style.setProperty("--preview-track",(100-n)+"fr");}
handle.onpointerdown=e=>{handle.setPointerCapture(e.pointerId);};
handle.onpointermove=e=>{if(!handle.hasPointerCapture(e.pointerId))return;const box=layout.getBoundingClientRect(),start=document.querySelector("aside").getBoundingClientRect().right;resize(100*(e.clientX-start)/(box.right-start));};
handle.onkeydown=e=>{if(["ArrowLeft","ArrowRight"].includes(e.key)){e.preventDefault();const p=parseFloat(layout.style.getPropertyValue("--editor-fraction"))||50;resize(p+(e.key==="ArrowRight"?5:-5));}};
run(init);

