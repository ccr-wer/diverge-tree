#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_tree.py — 把 tree.json 渲染为自包含的动态工作树 HTML。

用法:
    python build_tree.py <tree.json> [-o <输出.html>]

行为:
    1. 按 references/schema.md 校验数据（字段、唯一性、两维口径、步骤数），
       校验失败打印全部错误并以非零码退出，不产出文件。
    2. 校验通过后，把数据内嵌进单文件 HTML 模板（无外部依赖、无网络请求），
       输出默认为与输入同目录的 <输入名>_tree.html。

HTML 能力:
    - 四层树：项目 → 分支 → 能力 → 步骤，分支/能力可折叠。
    - 步骤可勾选完成，进度存 localStorage，刷新不丢；支持导出/导入进度 JSON。
    - 顶部搜索框：按编号/名称/角色/动作过滤，自动展开命中项的祖先。
    - 按维度A过滤：全部 / 做 / 预留 / 不做。
    - 统计面板：分支数/能力数/步骤数、按口径分布、完成进度条（只统计「做」的步骤）。

维护提示: 模板中的占位符 __TITLE__ 与 __DATA__ 由本脚本替换；
          JSON 注入前会转义 "</" 以防闭合 script 标签。
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

DIM_A = ("做", "不做", "预留")
DIM_B = ("真实数据", "假数据回放", "仅界面静态展示", "不适用")

# ---------------------------------------------------------------- validation

def validate(data):
    """返回错误字符串列表；空列表表示通过。"""
    errors, warns = [], []
    seen = {}

    def reg(node_id, kind):
        if node_id in seen:
            errors.append("id 重复: %s（%s 与 %s）" % (node_id, kind, seen[node_id]))
        seen[node_id] = kind

    if not isinstance(data, dict):
        return ["顶层必须是对象"], warns
    for key in ("project", "tagline", "branches"):
        if not data.get(key):
            errors.append("缺少必填顶层字段: %s" % key)
    branches = data.get("branches") or []
    if branches and not (4 <= len(branches) <= 8):
        warns.append("一级分支数 %d 不在建议区间 4–8（不阻断）" % len(branches))

    for bi, br in enumerate(branches, 1):
        pref = "branches[%d]" % bi
        for key in ("id", "name"):
            if not br.get(key):
                errors.append("%s 缺少 %s" % (pref, key))
        if br.get("id"):
            reg(br["id"], "branch")
        caps = br.get("capabilities") or []
        if caps and not (3 <= len(caps) <= 6):
            warns.append("%s(%s) 能力点数 %d 不在建议区间 3–6" % (pref, br.get("id"), len(caps)))
        for ci, cap in enumerate(caps, 1):
            cpref = "%s.capabilities[%d]" % (pref, ci)
            for key in ("id", "name", "note"):
                if not cap.get(key):
                    errors.append("%s 缺少 %s" % (cpref, key))
            if cap.get("id"):
                reg(cap["id"], "capability")
            if cap.get("dim_a") and cap["dim_a"] not in DIM_A:
                errors.append("%s.dim_a 非法: %s" % (cpref, cap["dim_a"]))
            if cap.get("dim_b") and cap["dim_b"] not in DIM_B:
                errors.append("%s.dim_b 非法: %s" % (cpref, cap["dim_b"]))
            steps = cap.get("steps") or []
            if not (3 <= len(steps) <= 8):
                msg = "%s(%s) 步骤数 %d 不在 3–8" % (cpref, cap.get("id"), len(steps))
                (warns if data.get("allow_step_overflow") else errors).append(msg)
            for si, st in enumerate(steps, 1):
                spref = "%s.steps[%d]" % (cpref, si)
                for key in ("id", "name", "trigger", "actor", "action", "impl", "data", "error"):
                    if not str(st.get(key) or "").strip():
                        errors.append("%s(%s) 缺少 %s" % (spref, st.get("id"), key))
                if st.get("id"):
                    reg(st["id"], "step")
                    cap_id = cap.get("id") or ""
                    if cap_id and not st["id"].startswith(cap_id + "-"):
                        errors.append("%s 编号未以所属能力编号为前缀（应为 %s-XX）"
                                      % (spref, cap_id))
                if st.get("dim_a") and st["dim_a"] not in DIM_A:
                    errors.append("%s.dim_a 非法: %s" % (spref, st["dim_a"]))
                if st.get("dim_b") and st["dim_b"] not in DIM_B:
                    errors.append("%s.dim_b 非法: %s" % (spref, st["dim_b"]))
                if str(st.get("error") or "").strip() in ("无", "-", "N/A"):
                    errors.append("%s.error 异常分支不许为空话（%s）" % (spref, st.get("id")))
    return errors, warns


# ---------------------------------------------------------------- template

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ · 工作树</title>
<style>
:root{
  --ink:#1c2430; --sub:#5b6b7c; --line:#dde4ec; --bg:#f6f8fa; --card:#ffffff;
  --do:#2e7d32; --do-bg:#e6f2e7; --hold:#b58409; --hold-bg:#fdf3d8;
  --no:#6b7280; --no-bg:#eceef1; --undef:#c62828; --undef-bg:#fdeaea;
  --accent:#1663c7; --accent-weak:#e8f0fc;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;color:var(--ink);background:var(--bg);font-size:15px;line-height:1.5}
header{background:var(--card);border-bottom:1px solid var(--line);padding:18px 28px 12px;position:sticky;top:0;z-index:10}
.title-row{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
h1{font-size:24px}
.tagline{color:var(--sub);font-size:14px}
.controls{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;align-items:center}
#search{flex:1;min-width:220px;padding:7px 12px;border:1px solid var(--line);border-radius:8px;font-size:14px;outline:none}
#search:focus{border-color:var(--accent)}
.controls button,.importBtn{padding:6px 14px;border:1px solid var(--line);background:#fff;border-radius:8px;font-size:13px;cursor:pointer;color:var(--ink)}
.controls button:hover,.importBtn:hover{border-color:var(--accent);color:var(--accent)}
.filters{display:flex;gap:6px}
.filters button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.importBtn{position:relative;overflow:hidden}
.meta-row{display:flex;gap:16px;align-items:center;margin-top:12px;flex-wrap:wrap;font-size:13px;color:var(--sub)}
.progress{flex:1;min-width:180px;height:8px;background:#e8edf3;border-radius:99px;overflow:hidden}
#progressFill{height:100%;width:0;background:var(--do);transition:width .3s}
.legend{display:flex;gap:12px}
.legend span{display:flex;align-items:center;gap:5px}
.sw{width:12px;height:12px;border-radius:3px;display:inline-block}
.sw.do{background:var(--do)} .sw.hold{background:var(--hold)} .sw.no{background:var(--no)} .sw.undef{background:var(--undef)}
main{max-width:1080px;margin:0 auto;padding:20px 28px 60px}
.branch{background:var(--card);border:1px solid var(--line);border-radius:12px;margin-bottom:16px;overflow:hidden}
.branch-head{display:flex;align-items:center;gap:12px;padding:13px 18px;cursor:pointer;user-select:none}
.branch-dot{width:30px;height:30px;border-radius:8px;color:#fff;display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:700;flex:none}
.branch-name{font-size:17px;font-weight:700}
.branch-note{color:var(--sub);font-size:13px}
.branch-mini{margin-left:auto;display:flex;align-items:center;gap:10px;font-size:12px;color:var(--sub)}
.mini-bar{width:90px;height:6px;background:#e8edf3;border-radius:99px;overflow:hidden}
.mini-fill{height:100%;width:0;background:var(--do)}
.chev{transition:transform .2s;color:#9aa7b4;font-size:12px}
.open>.branch-head .chev,.cap.open .cap-head .chev{transform:rotate(90deg)}
.branch-body{display:none;border-top:1px solid var(--line)}
.branch.open .branch-body{display:block}
.cap{border-bottom:1px solid var(--line)}
.cap:last-child{border-bottom:none}
.cap-head{display:flex;align-items:center;gap:10px;padding:11px 18px 11px 34px;cursor:pointer;user-select:none;flex-wrap:wrap}
.cap-id{font-family:Consolas,monospace;font-size:12px;color:var(--accent);background:var(--accent-weak);padding:2px 8px;border-radius:6px;flex:none}
.cap-name{font-weight:700;font-size:15px}
.cap-note{color:var(--sub);font-size:13px}
.badge{font-size:12px;padding:2px 9px;border-radius:99px;flex:none}
.badge.do{color:var(--do);background:var(--do-bg)} .badge.hold{color:var(--hold);background:var(--hold-bg)}
.badge.no{color:var(--no);background:var(--no-bg)} .badge.undef{color:var(--undef);background:var(--undef-bg)}
.cap-mini{margin-left:auto;font-size:12px;color:var(--sub);flex:none}
.steps{display:none;padding:2px 18px 12px 34px}
.cap.open .steps{display:block}
.step{border:1px solid var(--line);border-radius:9px;margin-top:8px;background:#fbfcfe}
.step-row{display:flex;align-items:center;gap:10px;padding:8px 12px;cursor:pointer;flex-wrap:wrap}
.step.done .step-row{opacity:.55}
.step.done .s-name{text-decoration:line-through}
.step input[type=checkbox]{width:16px;height:16px;accent-color:var(--do);cursor:pointer;flex:none}
.s-id{font-family:Consolas,monospace;font-size:12px;color:var(--sub)}
.s-name{font-weight:600;font-size:14px}
.s-actor{font-size:12px;color:var(--accent);background:var(--accent-weak);padding:1px 8px;border-radius:99px}
.s-detail{display:none;border-top:1px dashed var(--line);padding:9px 12px 10px 38px;font-size:13px}
.step.open .s-detail{display:grid;grid-template-columns:76px 1fr;gap:5px 10px}
.s-detail dt{color:var(--sub)}
.s-detail dd{color:var(--ink)}
.s-detail .h{grid-column:1 / -1;color:var(--undef);font-size:12px;padding-top:3px;border-top:1px dashed var(--line);margin-top:3px}
.hidden{display:none!important}
mark{background:#ffe9a8;padding:0 2px;border-radius:3px}
footer{max-width:1080px;margin:0 auto;padding:0 28px 40px;color:var(--sub);font-size:12px}
footer code{background:#eef1f5;padding:1px 6px;border-radius:5px}
@media print{header .controls,footer{display:none}.branch-body,.steps,.s-detail{display:block!important}}
</style>
</head>
<body>
<header>
  <div class="title-row"><h1>__TITLE__</h1><span class="tagline" id="tagline"></span></div>
  <div class="controls">
    <input id="search" type="search" placeholder="搜索编号 / 名称 / 角色 / 动作…">
    <div class="filters" id="filters">
      <button data-f="all" class="on">全部</button>
      <button data-f="做">做</button>
      <button data-f="预留">预留</button>
      <button data-f="不做">不做</button>
    </div>
    <button id="expandAll">全部展开</button>
    <button id="collapseAll">收起步骤</button>
    <button id="exportBtn">导出进度</button>
    <label class="importBtn">导入进度<input type="file" id="importFile" accept=".json" hidden></label>
  </div>
  <div class="meta-row">
    <span id="statCounts"></span>
    <div class="progress"><div id="progressFill"></div></div>
    <span id="progressText"></span>
    <div class="legend">
      <span><i class="sw do"></i>做</span>
      <span><i class="sw hold"></i>预留</span>
      <span><i class="sw no"></i>不做</span>
      <span><i class="sw undef"></i>未定义</span>
    </div>
  </div>
</header>
<main id="tree"></main>
<footer>数据源：<code id="srcName"></code> · 改树 = 改 JSON 后重新生成 · 勾选进度保存在本浏览器，可用「导出进度」备份</footer>
<script>window.TREE_DATA = __DATA__;</script>
<script>
(function(){
"use strict";
var D = window.TREE_DATA;
var LSKEY = "dst:" + D.project + ":done";
var done = new Set();
try { done = new Set(JSON.parse(localStorage.getItem(LSKEY) || "[]")); } catch(e){}
var filter = "all", query = "";

function esc(s){ return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
function hl(s){
  var e = esc(s);
  if(!query) return e;
  var q = query.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
  return e.replace(new RegExp("(" + q + ")","gi"),"<mark>$1</mark>");
}
function badgeCls(a){ return a==="做"?"do" : a==="预留"?"hold" : a==="不做"?"no" : "undef"; }

/* 预计算：每步生效口径 */
D.branches.forEach(function(br){
  (br.capabilities||[]).forEach(function(cap){
    cap._a = cap.dim_a || "做";
    cap._b = cap.dim_b || "不适用";
    (cap.steps||[]).forEach(function(st,i){
      st._a = st.dim_a || cap._a;
      st._b = st.dim_b || cap._b;
      st._n = (i+1) + "/" + (cap.steps||[]).length;
    });
  });
});

function render(){
  var root = document.getElementById("tree");
  root.innerHTML = "";
  D.branches.forEach(function(br, bi){
    var sec = document.createElement("section");
    sec.className = "branch open";
    sec.dataset.bi = bi;
    var color = ["#1663c7","#2e7d32","#b58409","#7b4bb7","#c2554d","#0e8a8a","#8a6d3b","#5b6b7c"][bi % 8];
    var capsHtml = (br.capabilities||[]).map(function(cap, ci){
      var stepsHtml = (cap.steps||[]).map(function(st, si){
        return '<div class="step' + (done.has(st.id)?" done":"") + '" data-ci="'+ci+'" data-si="'+si+'">' +
          '<div class="step-row">' +
            '<input type="checkbox" data-sid="' + esc(st.id) + '"' + (done.has(st.id)?" checked":"") + '>' +
            '<span class="s-id">' + hl(st.id) + '</span>' +
            '<span class="s-name">' + hl(st.name) + '</span>' +
            '<span class="s-actor">' + hl(st.actor) + '</span>' +
            '<span class="badge ' + badgeCls(st._a) + '">' + esc(st._a) + '</span>' +
            '<span class="badge ' + badgeCls(st._b) + '" style="opacity:.75">' + esc(st._b) + '</span>' +
            '<span class="chev">▶</span>' +
          '</div>' +
          '<div class="s-detail">' +
            '<dt>触发条件</dt><dd>' + hl(st.trigger) + '</dd>' +
            '<dt>系统动作</dt><dd>' + hl(st.action) + '</dd>' +
            '<dt>实现方式</dt><dd>' + hl(st.impl) + '</dd>' +
            '<dt>数据接口</dt><dd>' + hl(st.data) + '</dd>' +
            '<dt>异常分支</dt><dd>' + hl(st.error) + '</dd>' +
            '<div class="h">异常分支必须落到明确处理者或升级路径；本步口径：' + esc(st._a) + ' / ' + esc(st._b) + '（第 ' + st._n + ' 步）</div>' +
          '</div></div>';
      }).join("");
      return '<div class="cap" data-ci="'+ci+'">' +
        '<div class="cap-head">' +
          '<span class="chev">▶</span>' +
          '<span class="cap-id">' + hl(cap.id) + '</span>' +
          '<span class="cap-name">' + hl(cap.name) + '</span>' +
          '<span class="cap-note">' + hl(cap.note) + '</span>' +
          '<span class="badge ' + badgeCls(cap._a) + '">' + esc(cap._a) + '</span>' +
          '<span class="badge ' + badgeCls(cap._b) + '" style="opacity:.75">' + esc(cap._b) + '</span>' +
          '<span class="cap-mini"></span>' +
        '</div>' +
        '<div class="steps">' + stepsHtml + '</div></div>';
    }).join("");
    sec.innerHTML =
      '<div class="branch-head">' +
        '<span class="branch-dot" style="background:' + color + '">' + (bi+1) + '</span>' +
        '<span class="branch-name">' + hl(br.name) + '</span>' +
        '<span class="branch-note">' + hl(br.note||"") + '</span>' +
        '<span class="branch-mini"><span class="b-count"></span><span class="mini-bar"><span class="mini-fill"></span></span></span>' +
        '<span class="chev">▶</span>' +
      '</div>' +
      '<div class="branch-body">' + capsHtml + '</div>';
    root.appendChild(sec);
  });
  bind();
  applyView();
}

function capsOf(sec){ return Array.prototype.slice.call(sec.querySelectorAll(".cap")); }
function stepsOf(cap){ return Array.prototype.slice.call(cap.querySelectorAll(".step")); }
function stepDone(st){ var cb = st.querySelector("input"); return cb && cb.checked; }

function applyView(){
  var q = query.toLowerCase();
  var totalDo=0, doneDo=0, totA={"做":0,"预留":0,"不做":0};
  document.querySelectorAll(".branch").forEach(function(sec){
    var bShow=false;
    capsOf(sec).forEach(function(cap){
      var capText = (cap.querySelector(".cap-id").textContent + " " +
                     cap.querySelector(".cap-name").textContent + " " +
                     cap.querySelector(".cap-note").textContent).toLowerCase();
      var capMatch = !q || capText.indexOf(q) >= 0;
      var dimOK = filter==="all" || cap._a === filter;
      var cShowAny = false, cDo=0, cDone=0;
      stepsOf(cap).forEach(function(st){
        var stText = st.textContent.toLowerCase();
        var stMatch = !q || stText.indexOf(q) >= 0;
        var show = dimOK && (capMatch || stMatch);
        st.classList.toggle("hidden", !show);
        if(show) cShowAny = true;
        var cb = st.querySelector("input");
        var sid = cb.dataset.sid;
        var eff = sid && D._effective && D._effective[sid] ? D._effective[sid][0] : null;
        if(!eff){ /* fallback: derive from DOM badges */ eff = cap._a; }
        if(eff === "做"){ cDo++; totalDo++; if(cb.checked){ cDone++; doneDo++; } }
      });
      totA[cap._a] = (totA[cap._a]||0);
      cap.classList.toggle("hidden", !(cShowAny || (dimOK && capMatch && stepsOf(cap).length===0)));
      if(capMatch && q) cap.classList.add("open");
      cap.querySelector(".cap-mini").textContent = cDone + " / " + cDo + " 步";
    });
    sec.classList.toggle("hidden", !bShow && capsOf(sec).every(function(c){ return c.classList.contains("hidden"); }));
    if(q) sec.classList.add("open");
    var bDo=0,bDone=0;
    capsOf(sec).forEach(function(cap){ if(cap.classList.contains("hidden")) return;
      stepsOf(cap).forEach(function(st){ if(st.classList.contains("hidden")) return;
        if(cap._a==="做"){ bDo++; if(stepDone(st)) bDone++; } });
    });
    var pct = bDo ? Math.round(bDone/bDo*100) : 0;
    sec.querySelector(".b-count").textContent = bDone + "/" + bDo;
    sec.querySelector(".mini-fill").style.width = pct + "%";
  });
  var pct = totalDo ? Math.round(doneDo/totalDo*100) : 0;
  document.getElementById("progressFill").style.width = pct + "%";
  document.getElementById("progressText").textContent = "已完成 " + doneDo + " / " + totalDo + " 步（" + pct + "%，仅计「做」）";
  var nb = D.branches.length, nc = 0, ns = 0;
  D.branches.forEach(function(br){ (br.capabilities||[]).forEach(function(c){ nc++; ns += (c.steps||[]).length; }); });
  document.getElementById("statCounts").textContent =
    nb + " 分支 · " + nc + " 能力 · " + ns + " 步骤｜做 " + (totA["做"]||0) + " · 预留 " + (totA["预留"]||0) + " · 不做 " + (totA["不做"]||0);
  document.getElementById("tagline").textContent = D.tagline || "";
}

function save(){ localStorage.setItem(LSKEY, JSON.stringify(Array.from(done))); }

function bind(){
  document.querySelectorAll(".branch-head").forEach(function(h){
    h.addEventListener("click", function(e){
      if(e.target.tagName === "INPUT") return;
      h.parentElement.classList.toggle("open");
    });
  });
  document.querySelectorAll(".cap-head").forEach(function(h){
    h.addEventListener("click", function(e){
      if(e.target.tagName === "INPUT") return;
      h.parentElement.classList.toggle("open");
    });
  });
  document.querySelectorAll(".step-row").forEach(function(r){
    r.addEventListener("click", function(e){
      if(e.target.tagName === "INPUT") return;
      r.parentElement.classList.toggle("open");
    });
  });
  document.querySelectorAll('.step input[type=checkbox]').forEach(function(cb){
    cb.addEventListener("change", function(){
      if(cb.checked) done.add(cb.dataset.sid); else done.delete(cb.dataset.sid);
      cb.closest(".step").classList.toggle("done", cb.checked);
      save(); applyView();
    });
  });
}

document.getElementById("search").addEventListener("input", function(){
  query = this.value.trim(); applyView();
});
document.getElementById("filters").addEventListener("click", function(e){
  var b = e.target.closest("button"); if(!b) return;
  filter = b.dataset.f;
  this.querySelectorAll("button").forEach(function(x){ x.classList.toggle("on", x===b); });
  applyView();
});
document.getElementById("expandAll").addEventListener("click", function(){
  document.querySelectorAll(".branch,.cap").forEach(function(x){ x.classList.add("open"); });
});
document.getElementById("collapseAll").addEventListener("click", function(){
  document.querySelectorAll(".cap").forEach(function(x){ x.classList.remove("open"); });
});
document.getElementById("exportBtn").addEventListener("click", function(){
  var blob = new Blob([JSON.stringify({project:D.project, exported:new Date().toISOString(), done:Array.from(done)}, null, 2)], {type:"application/json"});
  var a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = D.project + "_progress.json";
  a.click(); URL.revokeObjectURL(a.href);
});
document.getElementById("importFile").addEventListener("change", function(){
  var f = this.files[0]; if(!f) return;
  var fr = new FileReader();
  fr.onload = function(){
    try{
      var obj = JSON.parse(fr.result);
      if(!obj || !Array.isArray(obj.done)) throw 0;
      done = new Set(obj.done); save();
      document.querySelectorAll('.step input[type=checkbox]').forEach(function(cb){
        cb.checked = done.has(cb.dataset.sid);
        cb.closest(".step").classList.toggle("done", cb.checked);
      });
      applyView();
    }catch(e){ alert("进度文件格式不对"); }
  };
  fr.readAsText(f);
});

/* 口径映射：step id -> [dimA, dimB]，供进度统计判定「做」 */
D._effective = {};
D.branches.forEach(function(br){
  (br.capabilities||[]).forEach(function(cap){
    (cap.steps||[]).forEach(function(st){ D._effective[st.id] = [st._a, st._b]; });
  });
});

render();
})();
</script>
</body>
</html>
"""

# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="tree.json → 动态工作树 HTML")
    ap.add_argument("json_file", help="工作树数据 JSON（schema 见 references/schema.md）")
    ap.add_argument("-o", "--output", help="输出 HTML 路径（默认 <输入名>_tree.html）")
    args = ap.parse_args()

    src = Path(args.json_file)
    if not src.is_file():
        sys.exit("[build_tree] 找不到输入文件: %s" % src)
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit("[build_tree] JSON 解析失败: %s" % e)

    errors, warns = validate(data)
    for w in warns:
        print("[warn]", w)
    if errors:
        print("[build_tree] 校验未通过，共 %d 处：" % len(errors))
        for e in errors:
            print("  -", e)
        sys.exit(1)

    data.setdefault("generated", date.today().isoformat())
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("__TITLE__", str(data.get("project", "工作树"))).replace("__DATA__", blob)

    out = Path(args.output) if args.output else src.with_name(src.stem + "_tree.html")
    out.write_text(html, encoding="utf-8")

    nb = len(data.get("branches", []))
    nc = sum(len(b.get("capabilities", [])) for b in data.get("branches", []))
    ns = sum(len(c.get("steps", [])) for b in data.get("branches", [])
             for c in b.get("capabilities", []))
    print("nodes: %d branches / %d capabilities / %d steps" % (nb, nc, ns))
    print("html:", out)

if __name__ == "__main__":
    main()
