"use strict";
(() => {
  const review = JSON.parse(document.getElementById("review-data").textContent);
  const $ = id => document.getElementById(id);
  const text = (id, value) => { $(id).textContent = value; };
  const pretty = value => JSON.stringify(value, null, 2);
  let current = Object.keys(review.evidence.specimens)[0], visible = [];
  const role = name => name === "source_AIF_selected" ? "AIF-selected source fit" : "Minimum-Rwp-selected source fit";
  const element = (tag, value, cls) => { const node = document.createElement(tag); if(value !== undefined) node.textContent = value; if(cls) node.className = cls; return node; };
  function draw() {
    const bundle = review.evidence.specimens[current], raw = bundle.raw_pattern;
    const allx = raw.axis.derived_positions, n = allx.length;
    const start = Number($("start").value), end = Number($("end").value);
    const lo = Math.floor(start*(n-1)/1000), hi = Math.max(lo+1, Math.ceil(end*(n-1)/1000));
    const x0 = allx[lo], x1 = allx[Math.min(n-1,hi)], source = $("mode").value === "source";
    if(source) {
      const fits = review.source_plot_curves[current];
      visible = [{label:"Source plot Observed (raw + 1)",...fits[0].vectors.Observed,color:"#8de8c7"},
        ...fits.map((fit,i) => ({label:role(fit.reported_role),...fit.vectors.Calculated,color:["#ffb379","#a8b9ff"][i]}))];
    } else visible = [{label:"Instrument raw counts",x:allx,y:raw.counts,color:"#8de8c7"}];
    const canvas = $("plot"), rect = canvas.getBoundingClientRect(), ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width*ratio); canvas.height = Math.round(rect.height*ratio);
    const ctx = canvas.getContext("2d"); ctx.scale(ratio,ratio);
    const w = rect.width, h = rect.height, left=60,right=w-16,top=24,bottom=h-44;
    const transform = y => $("log").checked ? Math.log1p(Math.max(0,y)) : y;
    let ymax=0,ymin=0;
    visible.forEach(curve=>curve.y.forEach((v,i)=>{if(curve.x[i]>=x0 && curve.x[i]<=x1){ymax=Math.max(ymax,transform(v));ymin=Math.min(ymin,transform(v));}}));
    if(ymax===ymin) ymax=ymin+1;
    const px=x=>left+(x-x0)/(x1-x0)*(right-left), py=y=>bottom-(transform(y)-ymin)/(ymax-ymin)*(bottom-top);
    ctx.strokeStyle="#344155";ctx.fillStyle="#a9b7c9";ctx.font="11px system-ui";
    for(let t=0;t<=4;t++){const v=ymin+(ymax-ymin)*t/4,y=bottom-t*(bottom-top)/4;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.fillText(v.toFixed(v>99?0:2),2,y+4);}
    for(let t=0;t<=5;t++){const x=x0+(x1-x0)*t/5;ctx.fillText(x.toFixed(1),px(x)-10,bottom+20);}
    ctx.fillText("2θ / degrees",Math.max(left,w/2-30),h-4);
    ctx.save();ctx.beginPath();ctx.rect(left,top,right-left,bottom-top);ctx.clip();
    visible.forEach(curve=>{ctx.strokeStyle=curve.color;ctx.lineWidth=1;ctx.beginPath();let begun=false;curve.x.forEach((x,i)=>{if(x<x0 || x>x1)return;const y=py(curve.y[i]);if(!begun){ctx.moveTo(px(x),y);begun=true;}else ctx.lineTo(px(x),y);});ctx.stroke();});ctx.restore();
    canvas.setAttribute("aria-label",`${current}: ${source?"reported source fit curves":"historical raw counts"}, ${x0.toFixed(2)} to ${x1.toFixed(2)} degrees; all ${n} points retained in the download`);
    text("plot-legend",visible.map(c=>c.label).join(" · ")+($("log").checked?" · Display transform: log(1 + max(0, ordinate)); original numbers unchanged.":" · Linear ordinate; original numbers unchanged."));
    text("axis-scope",source?"Source plot ordinate; units not independently validated. Observed is raw + 1. Source fits retain their own slightly rounded angle grid. No fresh fit or background subtraction is performed.":"Instrument count unit: counts. Angle grid is explicitly derived from the source XRDML endpoints; every original count is retained without normalization.");
    canvas.onpointermove = event => {const x=x0+Math.max(0,Math.min(1,(event.clientX-rect.left-left)/(right-left)))*(x1-x0); const i=Math.max(0,Math.min(n-1,Math.round((x-allx[0])/(allx[n-1]-allx[0])*(n-1))));text("cursor",`Point ${i}: `+visible.map(c=>`${c.label}: θ=${c.x[i].toFixed(5)}°, value=${c.y[i]}`).join(" | "));};
  }
  function render() {
    const b=review.evidence.specimens[current];
    for(const button of $("specimens").children)button.setAttribute("aria-pressed",String(button.dataset.id===current));
    text("sample",`${current} · alias ${b.aif_alias}`);text("points",`${b.raw_pattern.counts.length.toLocaleString()} retained points`);
    text("numeric",pretty({raw:b.raw_pattern,source_plot_curves:review.source_plot_curves[current]}));
    $("fits").replaceChildren();
    b.reported_AIF_and_minimum_Rwp_fits.forEach(fit=>{const card=element("article",undefined,"fit");card.append(element("h3",role(fit.reported_role)),element("span",`Rwp ${fit.reported_rwp_percent}%`,"rwp"),element("p",fit.reported_phase_notations.join(" + ")),element("p",fit.artifact_name,"caption"));$("fits").append(card);});
    $("cases").replaceChildren();
    b.all_reported_selected_scan_cases.forEach(item=>{const card=element("article",undefined,"case"),v=item.verification;card.append(element("h3",`${item.origin} · reported Rwp ${item.rwp}`),element("p",v?`Source acceptance: ${v.is_accepted}; reported quality history: ${v.quality_score_history.join(", ")}`:"Unreviewed · no acceptance or rejection inferred."));const list=element("ul");Object.entries(item.phase_weights).forEach(([name,weight])=>list.append(element("li",`${name}: original source weight ${weight}`)));card.append(list);$("cases").append(card);});
    const record=b.source_sample_record;
    text("history",pretty({sample_id:record.sample_id,target_compound:record.target_compound,precursors:(record.precursors??[]).map(p=>({formula:p.formula,formula_clean:p.formula_clean,name:p.name})),synthesis:{...record.synthesis,temperature_profile:"Complete original time/temperature profile retained in record below."},unresolved_history_flags:b.history_flags}));
    text("record",pretty(record));text("sources",pretty({source_manifest:review.evidence.source_manifest,source_ledger_pointer:b.source_ledger_pointer,raw_source_member:b.raw_pattern.source_archive_member,wavelength:b.raw_pattern.source_wavelength_metadata,source_assessment_contract:b.source_assessment_contract}));
    text("offset","All four source Observed plot vectors equal their corresponding instrument raw counts + 1 at every point. The transformation cause is unestablished; raw counts are preserved.");
    text("scope",review.scope);text("digest",`Evidence projection SHA256: ${review.evidence_sha256}`);
    $("start").value=0;$("end").value=1000;draw();
  }
  Object.keys(review.evidence.specimens).forEach(id=>{const button=element("button",id);button.dataset.id=id;button.onclick=()=>{current=id;render();};$("specimens").append(button);});
  ["mode","log"].forEach(id=>$(id).onchange=draw);
  $("start").oninput=()=>{if(Number($("start").value)>=Number($("end").value))$("start").value=Number($("end").value)-1;draw();};
  $("end").oninput=()=>{if(Number($("end").value)<=Number($("start").value))$("end").value=Number($("start").value)+1;draw();};
  $("reset").onclick=()=>{$("start").value=0;$("end").value=1000;draw();};
  $("download").onclick=()=>{const url=URL.createObjectURL(new Blob([pretty(review)],{type:"application/json"}));const a=element("a");a.href=url;a.download="autolab-diffraction-review.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  window.addEventListener("resize",draw);render();
})();
