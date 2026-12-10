"use strict";
const $=s=>document.getElementById(s), token=document.querySelector('meta[name=token]').content;
let project="", file="", dirty=false, busy=false;
const editor=$("editor");
function url(path,extra={}){return path+"?"+new URLSearchParams({token,project,...extra});}
async function api(path,body,extra={}){const res=await fetch(body?path:url(path,extra),body?{method:"POST",headers:{"Content-Type":"application/json","X-LaTeXuno-Token":token},body:JSON.stringify({project,...body})}:{});const data=await res.json();if(!res.ok)throw Error(data.error||"Request failed");return data;}
function status(s){$("status").textContent=s;}
function changed(v){dirty=v;$("dirty").textContent=v?"Unsaved":"";}
async function run(fn){if(busy)return;busy=true;try{await fn();}catch(e){status(e.message);$("log").textContent=e.message;}finally{busy=false;}}
async function save(){if(!file||!dirty)return;const value=editor.value;await api("/api/save",{file,text:value});if(editor.value===value)changed(false);status("Saved");}
async function list(){const names=await api("/api/files");$("files").replaceChildren();for(const name of names){const btn=document.createElement("button");btn.textContent=name;btn.classList.toggle("active",name===file);btn.onclick=()=>run(()=>open(name));$("files").append(btn);}}
async function open(name){await save();if(!/\.(tex|bib|sty|cls|txt|md|csv)$/i.test(name)){window.open(url("/api/file",{file:name}),"_blank","noopener");return;}const d=await api("/api/file",null,{file:name});file=name;editor.value=d.text;editor.disabled=false;$("filename").textContent=name;changed(false);await list();}
async function switchProject(name){await save();project=name;file="";editor.value="";editor.disabled=true;$("filename").textContent="No file open";$("pdf").hidden=true;$("pdf").removeAttribute("src");$("pdfLink").removeAttribute("href");$("empty").hidden=false;if(project){await list();await open("main.tex");}}
async function projects(select){const names=await api("/api/projects");$("projects").replaceChildren(new Option("Select project",""),...names.map(n=>new Option(n,n)));$("projects").value=select||names[0]||"";if($("projects").value)await switchProject($("projects").value);}
$("projects").onchange=()=>{const next=$("projects").value;run(async()=>{try{await switchProject(next);}finally{$("projects").value=project;}});};
$("create").onclick=()=>run(async()=>{const name=prompt("Project name");if(!name)return;await save();await api("/api/create",{project:name});await projects(name);});
$("newfile").onclick=()=>run(async()=>{if(!project)throw Error("Create a project first");const name=prompt("File path, e.g. sections/method.tex");if(!name)return;await save();if((await api("/api/files")).includes(name))throw Error("File already exists");await api("/api/save",{file:name,text:""});await open(name);});
editor.oninput=()=>changed(true);
window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue="";}});
$("save").onclick=()=>run(save);
document.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.key==="s"){e.preventDefault();run(save);}});
$("compile").onclick=()=>run(async()=>{if(!project)throw Error("Select a project");await save();status("Compiling…");$("compile").disabled=true;try{const d=await api("/api/compile",{});$("log").textContent=d.log;status(d.ok?"Compiled successfully":"Compilation failed");if(d.ok){const u=url("/api/pdf",{v:Date.now()});$("pdf").src=u;$("pdfLink").href=u;$("pdf").hidden=false;$("empty").hidden=true;}}finally{$("compile").disabled=false;}});
$("export").onclick=()=>run(async()=>{if(!project)throw Error("Select a project");await save();location.href=url("/api/export");});
function insert(t){if(!file)return;editor.setRangeText(t,editor.selectionStart,editor.selectionEnd,"end");changed(true);editor.focus();}
const snippets={section:"\\section{New section}\n",bold:"\\textbf{Text}",math:"\\begin{equation}\n E = mc^2\n\\end{equation}\n",table:"\\begin{tabular}{lc}\nMethod & Score \\\\\nBaseline & 0.85 \\\\\n\\end{tabular}\n"};
document.querySelectorAll("[data-insert]").forEach(b=>b.onclick=()=>insert(snippets[b.dataset.insert]));
async function upload(f){if(!project||!file)throw Error("Open a project and text file first");const name=f.name.replace(/[^a-zA-Z0-9_.-]/g,"_");const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(",")[1]);reader.onerror=reject;reader.readAsDataURL(f);});const result=await api("/api/image",{name,data});const label=name.replace(/\.[^.]+$/,"").replace(/[^a-zA-Z0-9-]/g,"-");insert("\n\\begin{figure}[htbp]\n  \\centering\n  \\includegraphics[width=0.8\\linewidth]{"+result.file+"}\n  \\caption{Add caption here}\n  \\label{fig:"+label+"}\n\\end{figure}\n");await list();status("Figure imported; save to keep inserted code");}
$("image").onchange=e=>{const f=e.target.files[0];if(f)run(()=>upload(f));e.target.value="";};
$("drop").ondragover=e=>e.preventDefault();$("drop").ondrop=e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)run(()=>upload(f));};
run(()=>projects());
