// Copyright 2026 Abdur Rahman Ohi
// SPDX-License-Identifier: Apache-2.0
"use strict";
const $=s=>document.getElementById(s), token=document.querySelector('meta[name=token]').content;
let project="", file="", dirty=false, busy=false, timer, names=[], rootInfo={}, defaultCompiler="pdflatex";
const editor=$("editor");
let renderedSource=null, countedSource=null, sourceWords=0, lineStarts=[0], plainSource=false;
const HIGHLIGHT_LIMIT=24000, OUTLINE_LIMIT=200;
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
 const source=editor.value;
 if(renderedSource===source){$("highlight").scrollTop=editor.scrollTop;$("highlight").scrollLeft=editor.scrollLeft;position();return;}
 const out=$("highlight");out.replaceChildren();
 // In large files the native textarea stays editable without a DOM node per token.
 plainSource=source.length>HIGHLIGHT_LIMIT;
 editor.classList.toggle("plain-source",plainSource);
 if(!plainSource){
  const rx=/(%[^\n]*|\\[a-zA-Z@]+|[{}])/g;let last=0;
  for(const m of source.matchAll(rx)){out.append(document.createTextNode(source.slice(last,m.index)));const span=document.createElement("span");span.className=m[0][0]==="%"?"tex-comment":m[0][0]==="\\"?"tex-command":"tex-brace";span.textContent=m[0];out.append(span);last=m.index+m[0].length;}
  out.append(document.createTextNode(source.slice(last)+"\n"));out.scrollTop=editor.scrollTop;out.scrollLeft=editor.scrollLeft;
 }
 const outline=$("outline");outline.replaceChildren();
 let count=0;
 for(const m of source.matchAll(/\\(?:section|subsection|subsubsection)\*?\{([^}]+)\}/g)){
  if(count++===OUTLINE_LIMIT){const note=document.createElement("p");note.textContent="Showing first "+OUTLINE_LIMIT+" headings.";outline.append(note);break;}
  const b=document.createElement("button");b.textContent=m[1];b.onclick=()=>{selectPane("source");editor.focus();editor.setSelectionRange(m.index,m.index+m[0].length);position();};outline.append(b);
 }
 renderedSource=source;
 position();
}
function position(){
 const source=editor.value;
 if(countedSource!==source){
  sourceWords=source.trim().split(/\s+/).filter(Boolean).length;lineStarts=[0];
  for(let i=0;i<source.length;i++)if(source.charCodeAt(i)===10)lineStarts.push(i+1);
  countedSource=source;
 }
 const caret=editor.selectionStart||0;
 let lo=0,hi=lineStarts.length;
 while(lo+1<hi){const mid=(lo+hi)>>1;if(lineStarts[mid]<=caret)lo=mid;else hi=mid;}
 $("position").textContent="Ln "+(lo+1)+", Col "+(caret-lineStarts[lo]+1)+" · "+sourceWords+" words (source)"+(plainSource?" · Large-file mode: plain text":"");
}
editor.addEventListener("scroll",()=>{$("highlight").scrollTop=editor.scrollTop;$("highlight").scrollLeft=editor.scrollLeft;});
editor.addEventListener("click",position);editor.addEventListener("keyup",position);
editor.addEventListener("keydown",e=>{if(e.key==="Tab"&&!e.shiftKey&&!busy&&!e.isComposing){e.preventDefault();insert("  ");}});

async function run(fn){if(busy)return;busy=true;editor.readOnly=true;$("entry").disabled=$("compiler").disabled=true;try{await fn();}catch(e){status(e.message);$("log").textContent=e.message;}finally{busy=false;editor.readOnly=false;$("entry").disabled=$("compiler").disabled=false;}}
async function save(){if(!file||!dirty)return;const value=editor.value;await api("/api/save",{file,text:value});if(editor.value===value)changed(false);status("Saved");}
function rootMessage(){
 const hint=rootInfo.hints?.[file], candidates=rootInfo.candidates||[];
 $("rootHint").textContent=hint?"Root directive suggests "+hint+". Choose it if appropriate.":rootInfo.missing?"The remembered root is missing. Choose a new entrypoint.":!$("entry").value&&candidates.length>1?"Multiple possible roots: "+candidates.join(", ")+". Choose one.":!$("entry").value?"Choose the main TeX document before building.":"";
}
async function list(initial=false){
 names=await api("/api/files");
 const current=$("entry").value, tex=names.filter(n=>/\.tex$/i.test(n));
 $("entry").replaceChildren(new Option("Choose root…",""),...tex.map(n=>new Option(n,n)));
 const requested=initial?(rootInfo.entry||(!rootInfo.confirmed&&!rootInfo.missing?rootInfo.suggested:"")):current;
 $("entry").value=tex.includes(requested)?requested:"";
 rootMessage();renderFiles();
}
async function rememberBuild(){
 if(!project)return;
 await api("/api/settings",{entry:$("entry").value,compiler:$("compiler").value});
 rootInfo.missing=false;rootInfo.confirmed=true;rootInfo.compiler=$("compiler").value;rootMessage();status("Build preferences saved");
}
function renderFiles(){$("files").replaceChildren();for(const name of names.filter(n=>n.toLowerCase().includes($("filter").value.toLowerCase()))){const btn=document.createElement("button");btn.textContent=name;btn.classList.toggle("active",name===file);btn.onclick=()=>run(()=>open(name));$("files").append(btn);}}
async function open(name){await save();if(!/\.(tex|bib|sty|cls|txt|md|csv|bst|def|cfg|dat|tikz|ltx|bbl|bbx|cbx|lbx|pgf|ist|clo)$/i.test(name)){window.open(url("/api/file",{file:name}),"_blank","noopener");return;}const d=await api("/api/file",null,{file:name});file=name;editor.value=d.text;editor.disabled=false;$("filename").textContent=name;changed(false);selectPane("source");await list();}
async function switchProject(name){await save();clearGlyphProbe();project=name;file="";rootInfo={};editor.value="";changed(false);names=[];renderFiles();$("entry").replaceChildren();editor.disabled=true;$("filename").textContent="No file open";$("pdf").hidden=true;$("pdf").removeAttribute("src");$("pdfLink").removeAttribute("href");$("empty").hidden=false;$("previewStatus").textContent="";$("workspaceWarning").textContent="";if(project){try{$("workspaceWarning").textContent=(await api("/api/build-location")).warning||"";}catch(e){/* Advisory only. */}try{rootInfo=await api("/api/settings");}catch(e){status("Could not load build preferences");}
  $("compiler").value=rootInfo.compiler||defaultCompiler;
  if(rootInfo.compiler&&[...$("compiler").options].some(o=>o.value===rootInfo.compiler&&o.disabled))status("Remembered compiler is not installed. Choose another or repair TeX.");
  await list(true);const first=$("entry").value||names.find(n=>/\.tex$/i.test(n));if(first)await open(first);
 }else rootMessage();}
async function projects(select){const names=await api("/api/projects");$("projects").replaceChildren(new Option("Select project",""),...names.map(n=>new Option(n,n)));$("projects").value=select||names[0]||"";if($("projects").value)await switchProject($("projects").value);}
$("projects").onchange=()=>{const next=$("projects").value;run(async()=>{try{await switchProject(next);}finally{$("projects").value=project;}});};
function templateOptions(){
 const choice=$("template").value, custom=$("posterSize").value==="custom";
 $("posterOptions").hidden=choice!=="poster";$("slideOptions").hidden=choice!=="slides";
 $("posterCustom").hidden=!custom;$("posterOrientation").hidden=custom;
 $("templateHint").textContent=({course:"A basic article with a sample table and no required external figures or citations.",ieee:"Requires IEEEtran. Original draft starter; verify conference rules.",acm:"Requires acmart. Original non-ACM draft; use official instructions for submission.",springer:"Requires llncs. Verify the venue's current instructions.",elsevier:"Requires elsarticle. Verify journal requirements.",dissertation:"Generic dissertation structure; check university formatting.",poster:"Physical dimensions are set in the source. Confirm the event's required size.",slides:"Requires Beamer."})[choice]||"";
}
$("template").onchange=$("posterSize").onchange=templateOptions;
$("create").onclick=()=>run(async()=>{templateOptions();if(!await dialog("projectDialog"))return;const name=$("projectName").value.trim();if(!name)return;await save();await api("/api/create",{project:name,template:$("template").value,poster_size:$("posterSize").value,orientation:$("orientation").value,width:$("posterWidth").value,height:$("posterHeight").value,aspect:$("slideAspect").value});await projects(name);});
$("gettingStarted").onclick=()=>{if(!busy)$("gettingStartedDialog").showModal();};
$("startDoctor").onclick=()=>{$("gettingStartedDialog").close();$("doctor").onclick();};
$("startProject").onclick=()=>{$("gettingStartedDialog").close();if(!busy){$("template").value="course";$("create").onclick();}};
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
  selectPane("source");status("Compiling…");previousPreview("Showing the last successful PDF while building.");
  $("compile").disabled=true;$("cancelBuild").disabled=false;
  const d=await api("/api/compile",{entry,compiler});
  $("log").textContent=(d.hints||[]).join("\n")+(d.hints?.length?"\n\n":"")+d.log;
  status(d.ok?(d.glyph_warning?"Compiled with glyph warnings":"Compiled successfully"):d.cancelled?"Build cancelled":"Compilation failed");
  showDiagnostics(d.diagnostics||[]);
  if(d.ok){const u=url("/api/pdf",{v:Date.now()});$("pdf").src=u;$("pdfLink").href=u;$("pdf").hidden=false;$("empty").hidden=true;$("previewStatus").textContent=d.glyph_warning?"Compiled with glyph warnings. Check the Source build log and PDF.":"";selectPane("pdf");}
  else previousPreview("Showing the last successful PDF; the latest build did not succeed.");
 }catch(e){previousPreview("Showing the last successful PDF; no new PDF was saved.");throw e;}
 finally{$("compile").disabled=false;$("cancelBuild").disabled=true;}
});
$("export").onclick=()=>run(async()=>{if(!project)throw Error("Select a project");await save();location.href=url("/api/export");});
function insert(t){if(!file)return;editor.setRangeText(t,editor.selectionStart,editor.selectionEnd,"end");changed(true);editor.focus();}
const snippets={section:"\\section{New section}\n",bold:"\\textbf{Text}",math:"\\begin{equation}\n E = mc^2\n\\end{equation}\n",table:"\\begin{tabular}{lc}\nMethod & Score \\\\\nBaseline & 0.85 \\\\\n\\end{tabular}\n"};
function wrapSelection(command){if(busy||!file||!/\.tex$/i.test(file))return;const selected=editor.value.slice(editor.selectionStart,editor.selectionEnd);insert("\\"+command+"{"+(selected||"Text")+"}");}
document.querySelectorAll("[data-insert]").forEach(b=>b.onclick=()=>{if(!busy){if(b.dataset.insert==="bold")wrapSelection("textbf");else insert(snippets[b.dataset.insert]);}});
$("italic").onclick=()=>wrapSelection("textit");
$("underline").onclick=()=>wrapSelection("underline");
function read64(f){if(f.size>21_000_000)throw Error("File exceeds 21 MB upload limit");return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(",")[1]);r.onerror=()=>reject(r.error||Error("Could not read file"));r.readAsDataURL(f);});}
function dialog(id){const d=$(id);return new Promise(resolve=>{d.returnValue="cancel";d.addEventListener("close",()=>resolve(d.returnValue==="ok"),{once:true});d.showModal();});}
function escapeTex(v){return v.replace(/[\\{}%&#_$~^]/g,c=>({"\\":"\\textbackslash{}","~":"\\textasciitilde{}","^":"\\textasciicircum{}"}[c]||"\\"+c));}
function figureMarkup(path,label=""){
 const image="  \\includegraphics[width="+Number($("width").value)/100+"\\linewidth]{"+path+"}\n";
 const caption=escapeTex($("caption").value), tag=label?"  \\label{"+label+"}\n":"";
 // Standard floats are not supported inside the poster's multicols layout.
 if(editor.value.includes("% Original LaTeXuno research poster starter.")){
  return "\n\\begin{center}\n"+image+"  \\captionof{figure}{"+caption+"}\n"+tag+"\\end{center}\n";
 }
 return "\n\\begin{figure}["+$("placement").value+"]\n  \\centering\n"+image+"  \\caption{"+caption+"}\n"+tag+"\\end{figure}\n";
}
async function upload(f){
 if(!project||!file||!/\.tex$/i.test(file))throw Error("Open a project and TeX file first");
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
 insert(figureMarkup(result.file,result.label));
 try{await save();}
 catch(e){
  editor.value=previous;editor.setSelectionRange(start,end);changed(false);
  throw Error("Imported "+result.file+" but could not save "+file+". "+e.message);
 }
 await list();status("Figure imported and saved");
}
function assetPaths(list){return list.filter(n=>/\.(png|jpe?g|pdf)$/i.test(n)&&n.split("/").every(part=>/^[A-Za-z0-9_][A-Za-z0-9_. -]*$/.test(part)));}
$("assets").onclick=()=>run(async()=>{
 if(!file||!/\.tex$/i.test(file))throw Error("Open a TeX file to insert an existing figure");
 await save();await list();
 const assets=assetPaths(names);
 if(!assets.length)throw Error("No figures in this project yet. Import one first.");
 $("assetSelect").replaceChildren(...assets.map(n=>new Option(n,n)));
 if(!await dialog("assetDialog"))return;
 const selected=$("assetSelect").value;
 if(!assets.includes(selected))throw Error("Select a project figure");
 if(!await dialog("figureDialog"))return;
 insert(figureMarkup(selected));
 status("Existing figure inserted; add a unique label if needed");
});
editor.addEventListener("paste",e=>{
 if(busy||!file||!/\.tex$/i.test(file))return;
 const image=[...(e.clipboardData?.files||[])].find(f=>/^image\/(png|jpeg)$/.test(f.type)&&/\.(png|jpe?g)$/i.test(f.name));
 if(image){e.preventDefault();run(()=>upload(image));}
});
$("filter").oninput=renderFiles;
$("import").onclick=()=>$("zip").click();
$("zip").onchange=e=>{const f=e.target.files[0];e.target.value="";if(f)run(async()=>{const name=prompt("New project name",f.name.replace(/\.zip$/i,"").replace(/[^a-zA-Z0-9_. -]/g,"_"));if(!name)return;if(!confirm("Only import and compile projects you trust. Continue?"))return;await save();const result=await api("/api/import",{project:name,data:await read64(f)});await projects(name);status("Project imported");if(result.skipped.length)$("log").textContent="Skipped unsupported files:\n"+result.skipped.join("\n");});};
$("theme").onclick=()=>{document.body.classList.toggle("light");localStorage.setItem("latexuno-theme",document.body.classList.contains("light")?"light":"dark");};
if(localStorage.getItem("latexuno-theme")==="light")document.body.classList.add("light");
function tableMarkup(text,alignment,header){
 const rows=text.replace(/\r\n/g,"\n").replace(/\n$/,"").split("\n").map(row=>row.split("\t"));
 if(!rows[0].some(cell=>cell.trim())||rows.length>100||rows[0].length>20||rows.some(row=>row.length!==rows[0].length))throw Error("Enter a rectangular table of up to 100 rows and 20 columns");
 if(!["l","c","r"].includes(alignment))throw Error("Choose table alignment");
 return "\\begin{tabular}{"+alignment.repeat(rows[0].length)+"}\n"+rows.map((row,i)=>row.map(escapeTex).join(" & ")+" \\\\"+(header&&i===0?"\n\\hline":"")).join("\n")+"\n\\end{tabular}\n";
}
$("tableBuilder").onclick=()=>run(async()=>{
 if(!file||!/\.tex$/i.test(file))throw Error("Open a TeX file to build a table");
 if(!await dialog("tableDialog"))return;
 insert(tableMarkup($("tableData").value,$("tableAlign").value,$("tableHeader").checked));
});
const extraSnippets={
 itemize:"\\begin{itemize}\n  \\item First item\n\\end{itemize}\n",
 enumerate:"\\begin{enumerate}\n  \\item First item\n\\end{enumerate}\n",
 inlineMath:"$x$", reference:"\\ref{label}", citation:"\\cite{key}",
 label:"\\label{label}", emphasis:"\\emph{Text}", input:"\\input{sections/file}"
};
$("commands").onclick=()=>run(async()=>{
 if(!file||!/\.tex$/i.test(file))throw Error("Open a TeX file first");
 const end=editor.selectionStart, prefix=editor.selectionStart===editor.selectionEnd?editor.value.slice(0,end).match(/\\[A-Za-z]+$/)?.[0]:null;
 const options=$("commandSelect");
 const matches=Object.keys(extraSnippets).filter(key=>prefix&&extraSnippets[key].startsWith(prefix));
 if(matches.length)options.value=matches[0];
 if(await dialog("commandDialog")){
  const snippet=extraSnippets[options.value];
  if(typeof snippet==="string"){
   if(prefix&&snippet.startsWith(prefix))editor.setSelectionRange(end-prefix.length,end);
   insert(snippet);
  }
 }
});
editor.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.code==="Space"&&!busy){e.preventDefault();$("commands").onclick();}});

$("image").onchange=e=>{const f=e.target.files[0];if(f)run(()=>upload(f));e.target.value="";};
$("drop").ondragover=e=>e.preventDefault();$("drop").ondrop=e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)run(()=>upload(f));};
let citations=[];
function showCitations(){const list=$("citationList");list.replaceChildren();const query=$("citationSearch").value;const matches=citations.filter(c=>c.key.toLowerCase().includes(query.toLowerCase()));$("citationEmpty").textContent=matches.length?"":citations.length?`No citation keys match "${query}".`:"No references yet. Add a BibTeX entry or import a .bib file.";for(const c of matches){const b=document.createElement("button");b.textContent=c.key+" · "+c.file;b.onclick=()=>{if(!file?.endsWith(".tex")){$("refsStatus").textContent="Open a TeX file before inserting citations";return;}$("refsDialog").close();insert("\\cite{"+c.key+"}");};list.append(b);}}
async function loadCitations(){citations=await api("/api/citations");showCitations();}
$("references").onclick=()=>run(async()=>{if(!project)throw Error("Choose a project");await save();await loadCitations();$("citationReport").replaceChildren();$("refsStatus").textContent="";$("refsDialog").showModal();});
$("citationSearch").oninput=showCitations;
$("importBib").onclick=()=>$("bibFile").click();
$("bibFile").onchange=e=>{const f=e.target.files[0];e.target.value="";if(f)run(async()=>{try{if(f.size>5_000_000)throw Error("Reference file exceeds 5 MB");await save();const ris=/\.ris$/i.test(f.name), name=ris?f.name.replace(/\.ris$/i,"-imported.bib"):f.name;await api(ris?"/api/ris-import":"/api/bib-import",{name,text:await f.text()});await list();await loadCitations();$("refsStatus").textContent="Imported "+name+"; include it with a bibliography command.";}catch(e){$("refsStatus").textContent=e.message;}});};
$("closeRefs").onclick=()=>$("refsDialog").close();
$("lookup").onclick=()=>run(async()=>{if(!confirm("Send this DOI to Crossref? No document text is sent."))return;$("refsStatus").textContent="Looking up DOI…";try{const d=await api("/api/doi",{doi:$("doi").value});$("bib").value=d.bib;$("refsStatus").textContent="Review metadata before adding.";}catch(e){$("refsStatus").textContent=e.message;}});
$("addRef").onclick=()=>run(async()=>{try{await save();const d=await api("/api/reference",{bib:$("bib").value});if(file==="references.bib")await open(file);await list();await loadCitations();$("refsStatus").textContent="Added "+d.key;}catch(e){$("refsStatus").textContent=e.message;}});
async function jumpTo(name,line){
 await open(name);
 const rows=editor.value.split("\n"), index=Math.max(0,Math.min(rows.length-1,line-1));
 const start=rows.slice(0,index).join("\n").length+(index?1:0);
 editor.focus();editor.setSelectionRange(start,start+rows[index].length);
}
$("projectSearch").onclick=()=>run(async()=>{if(!project)throw Error("Choose a project");$("searchResults").replaceChildren();$("searchStatus").textContent="";$("searchDialog").showModal();});
$("searchClose").onclick=()=>$("searchDialog").close();
$("searchRun").onclick=()=>run(async()=>{
 const box=$("searchResults");box.replaceChildren();$("searchStatus").textContent="Searching…";
 try{await save();const d=await api("/api/search",{query:$("searchQuery").value});
 for(const item of d.results){const b=document.createElement("button");b.textContent=item.file+":"+item.line+" — "+item.excerpt;b.onclick=()=>run(async()=>{$("searchDialog").close();await jumpTo(item.file,item.line);});box.append(b);}
 $("searchStatus").textContent=d.results.length+" matching lines."+(d.truncated?" Result limit reached.":"")+(d.omitted?" "+d.omitted+" files skipped (scan limits or unreadable).":"");
 }catch(e){$("searchStatus").textContent=e.message;}
});
$("searchQuery").addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();$("searchRun").onclick();}});
$("checkCitations").onclick=()=>run(async()=>{
 const box=$("citationReport");box.replaceChildren();
 try{await save();const d=await api("/api/citation-check");
 $("refsStatus").textContent=d.keys+" known bibliography keys; "+d.findings.length+" advisory findings."+(d.omitted?" "+d.omitted+" files skipped.":"")+(d.truncated?" Results capped.":"")+" Dynamic commands and external libraries are not checked.";
 for(const item of d.findings){const b=document.createElement("button");b.textContent=(item.kind==="duplicate"?"Duplicate key: ":"Missing key: ")+item.key+" — "+item.file+(item.line?":"+item.line:"")+(item.other?" (also "+item.other+")":"");b.onclick=()=>run(async()=>{$("refsDialog").close();await jumpTo(item.file,item.line||1);});box.append(b);}
 }catch(e){$("refsStatus").textContent=e.message;}
});
let reviewData=null, reviewFile="";
function renderReview(d){
 reviewData=d;
 $("reviewTrack").disabled=d.tracked;$("reviewAccept").disabled=!d.changed;
 $("reviewCopy").disabled=!d.tracked;$("reviewStop").disabled=!d.tracked;
 $("reviewState").textContent=!d.tracked?"No baseline. Start tracking to compare future saved changes.":d.changed?"Saved source differs from the baseline.":"No changes from the baseline.";
 if(d.truncated)$("reviewState").textContent+=" Diff display limit reached; compare the baseline copy for details.";
 const diff=$("reviewDiff");diff.replaceChildren();
 for(const row of d.diff){const span=document.createElement("span");span.className=row.startsWith("+")?"diff-add":row.startsWith("-")?"diff-remove":"";span.textContent=row.endsWith("\n")?row:row+"\n";diff.append(span);}
 const box=$("reviewComments");box.replaceChildren();
 if(!d.comments.length){box.textContent="No comments on this file.";}
 for(const c of d.comments){
  const item=document.createElement("div");item.className="review-comment";
  const title=document.createElement("strong");title.textContent=c.author+" · line "+c.line+(c.resolved?" · resolved":"")+(c.stale?" · source changed; verify anchor":"");
  const text=document.createElement("p");text.textContent=c.body;
  const jump=document.createElement("button");jump.textContent="Go to line";jump.disabled=c.stale;jump.onclick=()=>run(async()=>{$("reviewDialog").close();await jumpTo(reviewFile,c.line);});
  const resolve=document.createElement("button");resolve.textContent=c.resolved?"Reopen":"Resolve";resolve.onclick=()=>run(()=>reviewAction("resolve",{id:c.id,resolved:!c.resolved}));
  item.append(title,text,jump,resolve);box.append(item);
 }
}
async function loadReview(){await save();const d=await api("/api/review",null,{file:reviewFile});renderReview(d);}
async function reviewAction(action,extra={}){
 if(!reviewData||file!==reviewFile)return;
 try{
  await save();
  const d=await api("/api/review",{file:reviewFile,revision:reviewData.revision,action,...extra});
  if(action==="restore-copy"){await list();$("reviewStatus").textContent="Recovered "+d.file+". Original source unchanged.";return;}
  renderReview(d);$("reviewStatus").textContent="Review updated";
 }catch(e){$("reviewStatus").textContent=e.message;}
}
$("review").onclick=()=>run(async()=>{
 if(!project||!file)throw Error("Open a source file first.");
 reviewFile=file;reviewData=null;$("reviewFile").textContent=reviewFile;$("reviewStatus").textContent="";
 $("reviewLine").value=String(editor.value.slice(0,editor.selectionStart).split("\n").length);$("reviewBody").value="";
 await loadReview();$("reviewDialog").showModal();
});
$("reviewAdd").onclick=()=>run(async()=>{
 const old=reviewData?.comments.length;
 await reviewAction("comment",{line:Number($("reviewLine").value),body:$("reviewBody").value,author:$("reviewAuthor").value});
 if(reviewData?.comments.length>old)$("reviewBody").value="";
});
$("reviewTrack").onclick=()=>run(()=>reviewAction("track"));
$("reviewAccept").onclick=()=>run(async()=>{if(confirm("Accept all saved changes in this file as the new review baseline?"))await reviewAction("accept");});
$("reviewStop").onclick=()=>run(async()=>{if(confirm("Stop tracking this file and discard its review baseline? Comments remain."))await reviewAction("stop");});
$("reviewCopy").onclick=()=>run(async()=>{
 const at=reviewFile.lastIndexOf("."), suggestion=reviewFile.slice(0,at)+"-baseline"+reviewFile.slice(at);
 const target=prompt("Recover baseline into a NEW source file (current source is not changed)",suggestion);
 if(target)await reviewAction("restore-copy",{target});
});
$("reviewRefresh").onclick=()=>run(async()=>{try{await loadReview();$("reviewStatus").textContent="Review refreshed";}catch(e){$("reviewStatus").textContent=e.message;}});
$("reviewClose").onclick=()=>$("reviewDialog").close();
async function loadHistory(){const items=await api("/api/history");$("historyList").replaceChildren();for(const h of items){const p=document.createElement("p");p.textContent=h.id+" · "+h.date+" · "+h.message;const b=document.createElement("button");b.textContent="Restore as new project";b.onclick=()=>run(async()=>{const name=prompt("New project name",project+"-restored");if(!name)return;if(!confirm("Restore this snapshot into a new project? Your current project will not be changed."))return;await save();await api("/api/restore-snapshot",{snapshot:h.id,name});$("historyDialog").close();await projects(name);status("Snapshot restored into new project");});p.append(b);$("historyList").append(p);}}
$("history").onclick=()=>run(async()=>{if(!project)throw Error("Choose a project");await save();await loadHistory();$("historyDialog").showModal();});
$("snapshot").onclick=()=>run(async()=>{try{await save();const d=await api("/api/snapshot",{message:$("snapshotMessage").value});await loadHistory();$("historyStatus").textContent=d.changed?"Snapshot created":"No changes since last snapshot";}catch(e){$("historyStatus").textContent=e.message;}});
$("closeHistory").onclick=()=>$("historyDialog").close();
$("cancelBuild").onclick=async()=>{try{const d=await api("/api/cancel",{});status(d.ok?"Cancelling…":"No active build");}catch(e){status(e.message);}};
function showDiagnostics(items){const box=$("diagnostics");box.replaceChildren();for(const item of items){const b=document.createElement("button");b.textContent=item.file+":"+item.line+" — "+item.message;b.onclick=()=>run(async()=>{await open(item.file);const lines=editor.value.split("\n");const start=lines.slice(0,item.line-1).join("\n").length+(item.line>1?1:0);editor.focus();editor.setSelectionRange(start,start+(lines[item.line-1]||"").length);});box.append(b);}}
function refreshCompilers(d){const select=$("compiler"),previous=select.value;for(const o of select.options){o.disabled=!d.engines[o.value];o.textContent=o.value+(o.disabled?" (not installed)":"");}const first=[...select.options].find(o=>!o.disabled);defaultCompiler=first?.value||"pdflatex";if(rootInfo.compiler&&[...select.options].some(o=>o.value===rootInfo.compiler))select.value=rootInfo.compiler;else if(d.engines[previous])select.value=previous;else if(first)select.value=first.value;if(!d.latexmk||!first)status("Install latexmk and a TeX engine");}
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
$("compiler").onchange=()=>{clearGlyphProbe();if(project&&!busy)run(rememberBuild);};
$("entry").onchange=()=>{rootInfo.missing=false;rootMessage();if(project&&!busy)run(rememberBuild);};
$("rememberBuild").onclick=()=>run(rememberBuild);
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
async function init(){refreshCompilers(await api("/api/compilers"));await projects();}
const handle=$("resize"), layout=document.querySelector("main");
function selectPane(pane){
 const main=$("workspaceLayout");
 main.dataset.pane=pane;
 for(const name of ["files","source","pdf"])$("pane-"+name).setAttribute("aria-pressed",String(name===pane));
}
for(const name of ["files","source","pdf"])$("pane-"+name).onclick=()=>selectPane(name);
$("toggleFiles").onclick=()=>{
 const main=$("workspaceLayout"), closed=main.dataset.sidebar==="closed";
 main.dataset.sidebar=closed?"open":"closed";
 $("toggleFiles").setAttribute("aria-expanded",String(closed));
};

function resize(p){const n=Math.max(25,Math.min(75,p));layout.style.setProperty("--editor-fraction",n+"%");layout.style.setProperty("--editor-track",n+"fr");layout.style.setProperty("--preview-track",(100-n)+"fr");}
handle.onpointerdown=e=>{handle.setPointerCapture(e.pointerId);};
handle.onpointermove=e=>{if(!handle.hasPointerCapture(e.pointerId))return;const box=layout.getBoundingClientRect(),start=document.querySelector("aside").getBoundingClientRect().right;resize(100*(e.clientX-start)/(box.right-start));};
handle.onkeydown=e=>{if(["ArrowLeft","ArrowRight"].includes(e.key)){e.preventDefault();const p=parseFloat(layout.style.getPropertyValue("--editor-fraction"))||50;resize(p+(e.key==="ArrowRight"?5:-5));}};
run(init);

