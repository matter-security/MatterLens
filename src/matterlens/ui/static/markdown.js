// A small Markdown renderer for the documents agents write: headings,
// paragraphs, lists, tables, fenced code, block quotes, rules, inline code,
// emphasis and links. Input is escaped first; no raw HTML passes through.

const escapeHtml = (s) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function inline(text, link) {
  const codes = [];
  let s = escapeHtml(text).replace(/`([^`]+)`/g, (_, c) => {
    codes.push(c);
    return `\u0000${codes.length - 1}\u0000`;
  });
  s = s
    .replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_, alt, href) => `<img alt="${alt}" src="${link(href, true)}">`)
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, href) => {
      const target = link(href, false);
      return `<a href="${target}" data-href="${escapeHtml(href)}">${label}</a>`;
    })
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*\w])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>")
    .replace(/(^|\W)_([^_\s][^_]*)_(?=\W|$)/g, "$1<em>$2</em>");
  return s.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[+i]}</code>`);
}

function splitRow(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split(/(?<!\\)\|/).map((c) => c.trim());
}

export function renderMarkdown(source, link = (href) => href) {
  const lines = source.replace(/\r\n/g, "\n").split("\n");
  const out = [];
  let i = 0;
  const isBlockStart = (l) =>
    /^(#{1,6}\s|```|>|\s*([-*+]|\d+[.)])\s|\s*\|)/.test(l) || /^\s*(-{3,}|\*{3,})\s*$/.test(l);

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }

    let m;
    if ((m = line.match(/^```(\S*)/))) {
      const body = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) body.push(lines[i++]);
      i++;
      out.push(`<pre class="code"><code>${escapeHtml(body.join("\n"))}</code></pre>`);
    } else if ((m = line.match(/^(#{1,6})\s+(.*)$/))) {
      const level = m[1].length;
      const id = m[2].toLowerCase().replace(/[^\w]+/g, "-").replace(/^-|-$/g, "");
      out.push(`<h${level} id="${id}">${inline(m[2], link)}</h${level}>`);
      i++;
    } else if (/^\s*(-{3,}|\*{3,})\s*$/.test(line)) {
      out.push("<hr>");
      i++;
    } else if (/^\s*\|/.test(line) && i + 1 < lines.length && /^\s*\|?\s*:?-{2,}/.test(lines[i + 1])) {
      const head = splitRow(line);
      i += 2;
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(splitRow(lines[i++]));
      out.push(
        `<div class="table-wrap"><table><thead><tr>${head.map((c) => `<th>${inline(c, link)}</th>`).join("")}</tr></thead>` +
          `<tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${inline(c, link)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
      );
    } else if (/^>/.test(line)) {
      const body = [];
      while (i < lines.length && /^>/.test(lines[i])) body.push(lines[i++].replace(/^>\s?/, ""));
      out.push(`<blockquote>${renderMarkdown(body.join("\n"), link)}</blockquote>`);
    } else if (/^\s*([-*+]|\d+[.)])\s/.test(line)) {
      // A list, with nesting by indentation.
      const items = [];
      while (i < lines.length && (lines[i].trim() === "" ? /^\s+\S/.test(lines[i + 1] || "") : true)) {
        const l = lines[i];
        const im = l.match(/^(\s*)([-*+]|\d+[.)])\s+(.*)$/);
        if (im) items.push({ indent: im[1].length, ordered: /\d/.test(im[2]), text: im[3] });
        else if (l.trim() && items.length && /^\s+/.test(l)) items[items.length - 1].text += "\n" + l.trim();
        else if (l.trim() && !im) break;
        i++;
        if (i < lines.length && !lines[i].trim() && !/^\s*([-*+]|\d+[.)])\s|^\s+\S/.test(lines[i + 1] || "")) break;
      }
      out.push(renderList(items, 0, link).html);
    } else {
      const body = [line];
      i++;
      while (i < lines.length && lines[i].trim() && !isBlockStart(lines[i])) body.push(lines[i++]);
      out.push(`<p>${inline(body.join(" "), link)}</p>`);
    }
  }
  return out.join("\n");
}

function renderList(items, start, link) {
  const base = items[start].indent;
  const tag = items[start].ordered ? "ol" : "ul";
  let html = `<${tag}>`;
  let i = start;
  while (i < items.length && items[i].indent >= base) {
    if (items[i].indent > base) {
      const nested = renderList(items, i, link);
      html = html.replace(/<\/li>$/, nested.html + "</li>");
      i = nested.next;
      continue;
    }
    html += `<li>${inline(items[i].text, link).replace(/\n/g, "<br>")}</li>`;
    i++;
  }
  return { html: html + `</${tag}>`, next: i };
}

export { escapeHtml };
