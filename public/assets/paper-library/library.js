"use strict";
let papers = [];
const names = {english1: "英语一", math1: "数学一", politics: "政治", "408": "408"};
const subject = document.querySelector("#subject"), year = document.querySelector("#year");
function link(label, href, className) {
  const a = document.createElement("a"); a.textContent = label; a.href = href;
  a.className = className; a.target = "_blank"; a.rel = "noopener"; return a;
}
function render() {
  const selected = papers.filter(p => (subject.value === "all" || subject.value === p.subject) && (year.value === "all" || Number(year.value) === p.year));
  document.querySelector("#count").textContent = `${selected.length} 套试卷`;
  const root = document.querySelector("#papers"); root.replaceChildren();
  for (const p of selected) {
    const card = document.createElement("article"); card.className = "card";
    const title = document.createElement("h2"); title.textContent = `${p.year} · ${names[p.subject]}`;
    const note = document.createElement("p");
    note.textContent = `${p.file ? "已导入本机" : p.source_format === "html" ? "网页整理版" : "来源外链"} · ${p.contains_answers ? "试题附参考答案/解析" : "试题卷"}${!p.file && p.combined ? " · 2010—2019 合订本，定位至本年首页" : ""}${p.coverage_note ? " · " + p.coverage_note : ""}`;
    const actions = document.createElement("div"); actions.className = "actions";
    actions.append(link("打开试卷", p.file || p.url, "open"));
    if(p.file) {const a=link("下载 PDF",p.file,"");a.download=`${p.year}-${p.subject}.pdf`;actions.append(a);}
    card.append(title,note,actions,link("查看来源",p.source,"source")); root.append(card);
  }
}
subject.addEventListener("change",render); year.addEventListener("change",render);
async function loadCatalog() {
  try {
    const response = await fetch("/api/paper-library");
    if (response.ok) return await response.json();
  } catch {}
  const response = await fetch("/assets/paper-library/catalog.json");
  if (!response.ok) throw Error("目录加载失败");
  const catalog = await response.json();
  for (const paper of catalog.papers) delete paper.file;
  return catalog;
}
loadCatalog().then(data=>{
  papers=data.papers;
  for(const y of [...new Set(papers.map(p=>p.year))].sort((a,b)=>b-a)){const o=document.createElement("option");o.value=y;o.textContent=`${y} 年`;year.append(o);}
  document.querySelector("#status").textContent=`${Object.entries(names).map(([id,name])=>`${name} ${papers.filter(p=>p.subject===id).length} 套`).join(" · ")} · 更新于 ${data.updated_at}`;
  render();
}).catch(e=>{document.querySelector("#status").textContent=e.message;});
